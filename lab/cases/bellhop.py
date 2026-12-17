"""Read stage registration, travelling identities and physical hammer/pad clearance."""
from functools import lru_cache
from importlib import metadata
from math import cos, hypot, pi, sin, sqrt
from typing import NamedTuple

import numpy as np

from lab.core import require

FORMAT=(1920,1080,256,True)
EXTRA_INPUTS=('lab/motion/requirements.txt','tools/bellhop_pair.py')
TONES=('coral','aqua')
PINS=(((195,0,162),(255,116,255)),((204,0,93),(255,68,146)),((0,172,183),(75,255,255)))
STUDS=((186,537),(1734,537),(960,1032))
VERSION='4.13.0.92'


@lru_cache(maxsize=1)
def backend():
    try:
        import cv2
        installed=metadata.version('opencv-python-headless')
    except (ImportError,OSError,metadata.PackageNotFoundError) as ex:
        raise ValueError('unknown: install lab/motion/requirements.txt for Bellhop') from ex
    require(installed==VERSION and cv2.__version__=='4.13.0','unknown: untested OpenCV version')
    return cv2


def validate(b):
    require(set(b)=={'id','width','height','frames','fps','audio','listener',*TONES,'turns'},
            'unknown: incomplete or additional parameter')
    require(b['listener'] in ('audience','backstage'),'unknown: no listening perspective')
    for t,notes in zip(TONES,([8,56,120,144,232],[32,56,120,144,208])):
        require(b[t]==notes and all(type(k) is int for k in b[t]),'unknown: uncalibrated score')
    require(b['turns']==[[56,112],[144,200]] and
            all(type(k) is int for q in b['turns'] for k in q),'unknown: turn times')


def keyframes(b):
    return [8,36,56,78,84,120,152,172,208,232]


def pins(rgb,index,needed):
    """Search the entire frame, then refine visible centres without predicted positions."""
    cv=backend()
    lo,hi=PINS[index]
    mask=cv.inRange(rgb[::4,::4].copy(),lo,hi)
    _,_,stats,centres=cv.connectedComponentsWithStats(mask)
    seeds=[pt*4 for st,pt in zip(stats[1:],centres[1:]) if st[-1]>=13]
    require(len(seeds)==needed,'unknown: missing or duplicate jewel')
    out=[]
    for point in seeds:
        x,y=np.rint(point).astype(int)
        require(24<=x<1896 and 24<=y<1056,'unknown: cropped jewel')
        fine=cv.inRange(rgb[y-24:y+24,x-24:x+24],lo,hi)
        _,labels,areas,_=cv.connectedComponentsWithStats(fine)
        require(len(areas)>1,'unknown: unreadable jewel')
        focus=labels==1+np.argmax(areas[1:,-1])
        v,u=np.nonzero(focus)
        require(635<=len(u)<=1130 and 28<=np.ptp(u)<=37 and 28<=np.ptp(v)<=37 and
                focus[16:32,16:32].mean()>.96,'unknown: partial jewel')
        out.append((float(x+u.mean()-24),float(y+v.mean()-24)))
    return out


def clearance(rgb,x,y,tone):
    """Read 46 independent vertical traces; a dark slot is not a hidden hammer."""
    require(176<x<1744 and 210<y<887,'unknown: foreshortened bell')
    for d in (-144,144):
        post=rgb[y-100:y+60,x+d-6:x+d+6]
        require(np.mean((post[:,:,0]>170)&(post[:,:,1]>85)&(post[:,:,2]<150))>.97,
                'unknown: missing support')
    r,g,bl=np.moveaxis(rgb[y-185:y-104,x-23:x+23],2,0)
    face=(r>205)&(g>208)&(bl>158)
    pad=(r>128)&(r<226)&(g>179)&(bl<140)
    require(np.all((face.sum(axis=0)>=14)&(face.sum(axis=0)<=19)) and
            np.all((pad.sum(axis=0)>=11)&(pad.sum(axis=0)<=16)),'unknown: hidden strike')
    face[1:]&=face[:-1].copy()
    bottom=len(r)-1-face[::-1].argmax(axis=0)
    top=pad.argmax(axis=0)
    gap=top-bottom-1
    require(np.ptp(gap)<=2 and np.ptp(bottom)<=1 and np.ptp(top)<=1 and
            abs(np.median(top)-68)<=1.2,'unknown: crooked strike')
    slot=(np.arange(len(r))[:,None]>bottom+2)&(np.arange(len(r))[:,None]<top-2)
    require(np.all((r[slot]<107)&(g[slot]<105)&(bl[slot]<124)),'unknown: blocked slot')
    d=float(np.median(gap))
    require(-.5<=d<=1.5 or 5<=d<=42,'unknown: ambiguous clearance')
    if d<=1.5:
        # YUV 4:2:0 can put an unclassified row even at contact. A darkened seam
        # across a single column is not enough evidence of a physical strike.
        seam=rgb[y-123:y-115,x-23:x+23]@[.2126,.7152,.0722]
        require(seam.min()>190,'unknown: unproven seam')
    # Observe enamel independently of the central identity jewel.
    r,g,bl=np.moveaxis(rgb[y-38:y-23,x+25:x+51],2,0)
    enamel=((r>175)&(g<125)&(bl<128)) if tone=='coral' else ((r<90)&(g>100)&(bl>105))
    require(enamel.mean()>.98,'unknown: enamel conflicts with mark')
    return d


def target(f,tone,b):
    """Analytic rail and stroke limits, independent of the raster implementation."""
    def ramp(u):
        u=min(1,max(0,u))
        return u*u*(3-2*u)
    a=pi*(ramp((f-56)/56)+ramp((f-144)/56))+.075*sin(pi*f/32)
    sign=-1 if tone=='coral' else 1
    lift=min(39*sqrt(ramp(abs(f-k)/(7 if f<k else 6))) for k in b[tone])
    return 510*sign*cos(a),222*sign*sin(a),lift


class Bell(NamedTuple):
    frame: int
    tone: str
    x: float
    y: float
    gap: float
    stage: float

    @property
    def contact(self):
        return self.gap<=1.5


def measure(f,b,rgb):
    require(isinstance(rgb,np.ndarray) and rgb.shape==(1080,1920,3) and rgb.dtype==np.uint8,'unknown: raster')
    try:
        studs=sorted(pins(rgb,0,3))
        left,third,right=studs
        stage=max(hypot(x-a,y-bb) for (x,y),(a,bb) in zip((left,right,third),STUDS))
        ox,oy=(np.array(left)+right)/2
        require(stage<=1.25 and abs(ox-third[0])<=1 and abs(oy+495-third[1])<=1,
                'unknown: conflicting anchors')
        out=[]
        for i,t in enumerate(TONES):
            (x,y),=pins(rgb,i+1,1)
            gap=clearance(rgb,round(x),round(y),t)
            row=Bell(f,t,float(x-ox),float(y-oy),gap,stage)
            require(not row.contact or abs(row.x)>100,'unknown: centred bell')
            out.append(row)
        return out
    except ValueError as ex:
        raise ValueError(f'{ex} F{f}') from ex


def assess(b,rows):
    require(len(rows)==256 and all([(q.frame,q.tone) for q in pair]==[(f,t) for t in TONES]
            for f,pair in enumerate(rows)),'unknown: incomplete frame ledger')
    faults={'rail':[],'contact':[],'stroke':[]}
    strikes={}
    rails=[]
    lifts=[]
    for pair in rows:
        for q in pair:
            require(np.isfinite((q.x,q.y,q.gap,q.stage)).all() and 0<=q.stage<=1.25
                    and (-.5<=q.gap<=1.5 or 5<=q.gap<=42),
                    'unknown: uncalibrated observation')
            t,f=q.tone,q.frame
            x,y,d=target(f,t,b)
            rails.append(hypot(q.x-x,q.y-y))
            lifts.append(abs(q.gap-d))
            if rails[-1]>1.25:
                faults['rail'].append(f)
            if q.contact:
                strikes[f,t]=q.x
            if q.contact!=(f in b[t]):
                faults['contact'].append(f)
            elif lifts[-1]>1.8:
                faults['stroke'].append(f)
    return faults,strikes,max(rails),max(lifts)


def summarize(b,rows):
    faults,hits,rail,lift=assess(b,rows)
    for name,fs in faults.items():
        if fs:
            raise ValueError(f'{name} mismatch F{fs[0]} ({len(fs)} observations)')
    return dict(opencv=backend().__version__,package='opencv-python-headless '+VERSION,
                anchors=768,bell_observations=512,contact_columns=46,
                max_stage_px=max(pair[0].stage for pair in rows),max_rail_px=rail,
                max_clearance_error_px=lift,stage_limit_px=1.25,rail_limit_px=1.25,
                clearance_limit_px=1.8,
                hits=[dict(frame=f,tone=t,x=x) for (f,t),x in hits.items()])


def fault(b):
    # Only the two chords between rotations are stale; leave the rest of the show alone.
    af=("aeval=exprs='if(between(n,89600,134399),val(1),val(0))|"
        "if(between(n,89600,134399),val(0),val(1))':c=stereo,"
        "channelmap=map=0-FL|1-FR:channel_layout=stereo")
    return ('retain opening directions for the two exchanged chords','pan mismatch F120 (4 sources)',
            ['-c:v','copy','-af',af,'-c:a','aac','-b:a','256k'])
