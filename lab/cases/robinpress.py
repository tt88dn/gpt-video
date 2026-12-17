"""Recover each surface from its hardware before testing ink parity and timing."""
from functools import lru_cache
from importlib import metadata
from math import dist, hypot, isfinite

import numpy as np
from lab.core import require

FORMAT = (1920,1080,240,False)
EXTRA_INPUTS = ('lab/motion/requirements.txt','tools/robinpress_pair.py')
VERSION = '4.13.0.92'
MARKS = ((88,-32),(-18,84),(-70,-52))  # right-reading master, in screen pixels
INKS = (('eye',(36,0,177),(139,115,255)),
        ('breast',(0,168,79),(65,255,170)),
        ('tail',(190,0,99),(255,97,169)))


@lru_cache(maxsize=1)
def backend():
    try:
        import cv2
        version=metadata.version('opencv-python-headless')
    except (ImportError, OSError, metadata.PackageNotFoundError) as exc:
        raise ValueError('unknown: install lab/motion/requirements.txt for Robinpress') from exc
    require(version==VERSION and cv2.__version__=='4.13.0',
            'unknown: Robinpress needs opencv-python-headless '+VERSION)
    return cv2


def validate(b):
    require(set(b)=={'id','width','height','frames','audio','fps','transfers','faces','labels'}
            and b['transfers']==[[64,70,77],[160,166,173]]
            and all(type(t) is int for row in b['transfers'] for t in row)
            and b['faces'] in (['front','front','front'],['front','front','back'])
            and b['labels']==['eye','breast','tail'],
            'unknown: unsupported timing, viewing side or mark order')


def keyframes(b):
    return [0,63,69,70,122,165,166,225]


def parts(a,lo,hi):
    cv=backend()
    _,_,st,c=cv.connectedComponentsWithStats(cv.inRange(a,lo,hi),connectivity=8)
    return [(x+.5,y+.5,int(s[4]),int(s[2]),int(s[3])) for s,(x,y) in zip(st[1:],c[1:])
            if s[4]>=30]


def register(f,tile,left):
    pins=parts(tile,(0,163,192),(97,255,255))
    why=f'unknown: registration F{f}'
    require(len(pins)==4 and all(235<=a<=361 and 17<=w<=22 and 17<=h<=22
                                 for x,y,a,w,h in pins),why)
    x=sum(p[0] for p in pins)/4
    y=sum(p[1] for p in pins)/4
    corners={(sx,sy) for sx in (-170,170) for sy in (-142,142)}
    for u,v,*_ in pins:
        target=min(corners,key=lambda p: dist((u-x,v-y),p))
        require(dist((u-x,v-y),target)<.85,why)
        corners.remove(target)
    require(abs(y-204)<.45 and 188<x<436 and abs(x-round(x))<.45,why)
    return left+round(x)


def face(f,a):
    tabs=parts(a,(171,0,174),(255,100,255))
    why=f'unknown: viewing tab F{f}'
    require(len(tabs)==1,why)
    x,y,n,w,h=tabs[0]
    require(349<=n<=485 and 21<=w<=26 and 21<=h<=26
            and dist((abs(x-100),y),(54,22))<.9,why)
    return 1 if x<100 else -1


def impression(f,tile,expected):
    # A clean cream field may be blank only before the scheduled impression.
    if not expected:
        y,x=np.ogrid[-150:150,-156:156]
        dark=backend().inRange(tile,(211,202,156),(255,255,244))==0
        if not np.any(dark & (x*x+y*y<180**2)):
            return []
    pts=[]
    for name,lo,hi in INKS:
        blobs=parts(tile,lo,hi)
        why=f'unknown: {name} F{f}'
        require(len(blobs)==1,why)
        x,y,n,w,h=blobs[0]
        require(521<=n<=786 and 26<=w<=33 and 26<=h<=33 and .64<=n/(w*h)<=.89,why)
        pts.extend([round(float(x-156),5),round(float(y-150),5)])
    return pts


def contacts(f,tile):
    edges=[]
    for lo,hi in (((104,184,0),(213,255,94)),((209,55,138),(255,144,201))):
        blocks=parts(tile,lo,hi)
        why=f'unknown: contact shoe F{f}'
        require(len(blocks)==1,why)
        x,y,n,w,h=blocks[0]
        require(1150<=n<=1392 and 26<=w<=30 and 46<=h<=50 and abs(y-42)<.55
                and abs(x-round(x))<.45 and n>=.91*w*h,why)
        # At even positions both chroma samples of each edge are visible.
        # At odd positions the 4:2:0 core can be one pixel narrower on either side.
        if not round(x)%2:
            require(w==28 and h==48 and n>1320,why)
        edges.append(round(x))
    return edges


def triangle(f,flat):
    require(isinstance(flat,(tuple,list)) and len(flat)==6 and
            all(type(v) in (float,int) and isfinite(v) and abs(v)<160 for v in flat),
            f'unknown: incomplete triangle F{f}')
    pts=list(zip(flat[::2],flat[1::2]))
    lengths=[dist(pts[k-1],pts[k]) for k in range(3)]
    area=backend().contourArea(np.asarray(pts,np.float32),oriented=True)
    # Refuse a sign when marks coincide or a triangle is nearly a line.
    require(min(lengths)>35 and abs(area)>.065*max(lengths)**2,
            f'unknown: ill-conditioned triangle F{f}')
    sign=1 if area>0 else -1
    return dict(sign=sign,area=round(area,3),
                centre=round(hypot(sum(flat[::2]),sum(flat[1::2]))/3,4),
                size=round(max(abs(d-dist(MARKS[k-1],MARKS[k])) for k,d in enumerate(lengths)),4),
                alignment=round(max(dist((sign*x,y),ref) for (x,y),ref in zip(pts,MARKS)),4))


def measure(f,b,rgb):
    validate(b)
    require(type(f) is int and 0<=f<240 and isinstance(rgb,np.ndarray)
            and rgb.shape==(1080,1920,3) and rgb.dtype==np.uint8,f'unknown: raster F{f}')
    centres,sides,art=[],[],[]
    for j,left in enumerate((24,648,1272)):
        x=register(f,rgb[336:744,left:left+624],left)
        centres.append(x)
        sides.append(face(f,rgb[338:382,x-100:x+100]))
        marks=impression(f,rgb[390:690,x-156:x+156],j==0 or f>=b['transfers'][j-1][1])
        if marks:
            triangle(f,marks)
        art.append(marks)
    require(sides==[1,1,1 if b['faces'][2]=='front' else -1],f'unknown: viewing side F{f}')
    shoes=[contacts(f,rgb[498:582,u:u+192]) for u in (544,1184)]
    return [f,centres,sides,shoes,art]


def reading(f,b,row):
    require(isinstance(row,(list,tuple)) and len(row)==5 and type(row[0]) is int
            and row[0]==f,f'unknown: trace order F{f}')
    _,x,side,shoes,printed=row
    def ints(a,n):
        return isinstance(a,(list,tuple)) and len(a)==n and all(type(k) is int for k in a)
    require(ints(x,3) and ints(side,3) and side==[1,1,1 if b['faces'][2]=='front' else -1]
            and isinstance(shoes,(list,tuple)) and len(shoes)==2 and all(ints(p,2) for p in shoes)
            and isinstance(printed,(list,tuple)) and len(printed)==3,
            f'unknown: hardware or view F{f}')
    expected=[336,960,1584]
    gaps=[]
    motion=False
    for j,(start,cue,end) in enumerate(b['transfers']):
        step=max(0,48-max(0,start-f,f-end))
        expected[2*j]+=(1-2*j)*round(step*step/24)
        u,v=shoes[j]
        left=(544,1184)[j]
        gap=v-u-28
        gaps.append(gap)
        if (left+u!=x[j]+250 or left+v!=x[j+1]-250 or gap<0
                or (gap==0)!=(start<=f<=end)):
            motion=True
    marks=[]
    for k,pts in enumerate(printed):
        if pts==[]:
            require(k>0 and f<b['transfers'][k-1][1],f'unknown: missing print F{f}')
            marks.append(None)
        else:
            marks.append(triangle(f,pts))
    ink=[m is not None for m in marks]
    timing=ink!=[True]+[f>=tick for _,tick,_ in b['transfers']]
    # Multiplying by the observed face sign puts all three in front coordinates.
    # Each successive touch must reverse the previous impression, not copy it.
    corrected=[s*m['sign'] if m else 0 for s,m in zip(side,marks)]
    parity=[0] if corrected[0]!=1 else []
    for j in (1,2):
        if ink[j] and corrected[j]!=-corrected[j-1]:
            parity.append(j)
    peaks={k:max(m[k] for m in marks if m) for k in ('size','centre','alignment')}
    return dict(gaps=gaps,marks=marks,front_signs=corrected,parity=parity,chronology=timing,
                contact=motion or x!=expected,peaks=peaks,geometry=max(peaks.values())>1.15)


def assess(b,rows):
    validate(b)
    require(len(rows)==240,'unknown: incomplete trace')
    report=dict(missing=[],contact=[],chronology=[],parity=[],geometry=[],
                zero_gaps=[[],[]],prints=[0,0,0],peaks={k:0. for k in ('size','centre','alignment')})
    for f,row in enumerate(rows):
        if row is None:
            report['missing'].append(f)
            continue
        r=reading(f,b,row)
        for key in ('contact','chronology','parity','geometry'):
            if r[key]:
                report[key].append(f)
        for i,g in enumerate(r['gaps']):
            if g==0:
                report['zero_gaps'][i].append(f)
        for i,m in enumerate(r['marks']):
            report['prints'][i]+=int(m is not None)
        for k,v in r['peaks'].items():
            report['peaks'][k]=max(report['peaks'][k],v)
    return report


def summarize(b,rows):
    result=assess(b,rows)
    for k in ('contact','chronology','parity','geometry'):
        if result[k]:
            raise ValueError(f"{k} F{result[k][0]}")
    require(not result['missing'],'unknown: incomplete observations')
    return dict(library='opencv-python-headless '+VERSION,opencv=backend().__version__,
                surfaces=720,pins=2880,shoe_pairs=480,limit_px=1.15,
                F225=reading(225,b,rows[225]),**result)


def fault(b):
    vf=("split[body][copy];[copy]crop=312:300:1428:390,hflip[ink];"
        "[body][ink]overlay=1428:390:enable='eq(n,225)',"
        "setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709")
    return ('reflect only the paper artwork at F225','parity F225',
            ['-vf',vf,'-c:v','libx264','-threads','2','-preset','veryfast','-qp','0',
             '-pix_fmt','yuv420p','-r','60','-fps_mode','cfr'])
