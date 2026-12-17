"""Read two choices, one applied monogram, a status icon and the moving woven insert."""
from functools import lru_cache
from importlib import metadata
from math import cos, sin, pi, isfinite
from typing import NamedTuple

import numpy as np

from lab.core import require

FORMAT = (1080,1920,300,False)
VERSION = '4.13.0.92'
EXTRA_INPUTS = ('lab/motion/requirements.txt','tools/silkmark_pair.py')
# Five-bit rows, top down. The colour bar below each letter has its own alphabet.
LETTERS = {(14,17,17,31,17,17,27):'A',(30,17,17,30,17,17,30):'B'}
BRAID = {'10110010':'A','01100101':'B'}
ENDS = np.float32([(-149,-180),(149,-180),(149,180),(-149,180)])
TEST = np.float32([(-149,0),(149,0)])
HARDWARE = np.vstack([ENDS,TEST])
TURQUOISE = ((0,176,153),(66,255,255))
PINK = ((207,67,184),(255,170,255))
WINE = ((65,0,12),(152,77,110))
IVORY = ((201,180,147),(255,255,255))
HONEY = ((207,149,58),(255,226,152))
MAX_POSITION, MAX_TEST = 1.7, 2.2


class Reading(NamedTuple):
    selected: str
    applied: str
    ready: bool
    view: str
    letter: str | None
    braid: str | None
    pin_px: float | None
    holdout: float | None
    area_px2: float | None


@lru_cache(maxsize=1)
def backend():
    try:
        import cv2
        installed = metadata.version('opencv-python-headless')
    except (ImportError,OSError,metadata.PackageNotFoundError) as exc:
        raise ValueError('unknown: install lab/motion/requirements.txt for Silkmark') from exc
    require(installed==VERSION and cv2.__version__=='4.13.0',
            'unknown: Silkmark needs opencv-python-headless '+VERSION)
    return cv2


def validate(b):
    require(set(b)=={'id','width','height','fps','frames','audio','marks','select_b',
                     'apply_b','undo','apply_a','view','pending'},
            'unknown: missing or undeclared parameter')
    require(b['marks']==['A','B'] and b['view']=='outside to lining; fixed mobile layout'
            and b['pending']=='keep the applied mark','unknown: state model or camera')
    for key,values in [('select_b',(24,)),('apply_b',(45,104)),('undo',(175,)),('apply_a',(200,210))]:
        require(type(b[key]) is int and b[key] in values,'unknown: '+key+' outside tested beats')


def keyframes(b):
    return [0,32,52,64,76,98,155,191,299]


def enough(image,band,fraction=.98):
    return backend().countNonZero(backend().inRange(image,*band))>=fraction*image.shape[0]*image.shape[1]


def tiles(image,x,y,pitch,dark,light,why):
    # Sample nearly the whole interior of each cell. Reject mixed or blank colours.
    a,h = 5*pitch//2,7*pitch//2
    patch = image[y-h:y+h,x-a:x+a]
    margin = 3 if pitch==16 else 5
    def full(band):
        masks = backend().inRange(patch,*band).reshape(7,pitch,5,pitch)
        return (masks[:,margin:-margin,:,margin:-margin]>0).mean(axis=(1,3))>=.98
    ink,paper = full(dark),full(light)
    require((ink^paper).all(),why)
    key = tuple(ink@np.array([16,8,4,2,1]))
    require(key in LETTERS,why)
    return LETTERS[key]


def interface(rgb,tag):
    cv = backend()
    choice = []
    for x,label in [(202,'A'),(429,'B')]:
        why = 'unknown: selector '+label+tag
        y = 1694
        crop = rgb[y-92:y+92,x-92:x+92]
        # The pulse is outside the selection disk.
        j,i = np.ogrid[-92:92,-92:92]
        ring = ((i+.5)**2+(j+.5)**2>=72**2)&((i+.5)**2+(j+.5)**2<=85**2)
        dark,light = [(cv.inRange(crop,*band)[ring]!=0).mean()>.98 for band in (WINE,IVORY)]
        require(dark!=light,why)
        if dark:
            choice.append(label)
        bands = (IVORY,WINE) if dark else (WINE,IVORY)
        require(tiles(rgb,x,y,16,*bands,why)==label,why)
    require(len(choice)==1,'unknown: ambiguous selection'+tag)
    saved = tiles(rgb,702,1694,16,WINE,IVORY,'unknown: applied initial'+tag)
    face = rgb[1621:1703,818:900]
    pending = ((128,29,36),(195,105,126))
    ready = ((0,30,30),(58,106,113))
    signals = []
    for state,band in [(True,ready),(False,pending)]:
        if not 4480<=cv.countNonZero(cv.inRange(face,*band))<=5100:
            continue
        icon = cv.inRange(face,*IVORY)
        r,c = np.ogrid[-41:41,-41:41]
        icon[r*r+c*c>=34**2]=0
        _,_,stats,centres = cv.connectedComponentsWithStats(icon)
        valid = np.flatnonzero(stats[1:,4]>=38)+1
        if state and len(valid)==1:
            x,y,w,h,area = stats[valid[0]]
            if (43<=w<=56 and 30<=h<=42 and 460<=area<=710 and
                    all(icon[y-1:y+2,x-1:x+2].all() for x,y in ((21,40),(34,53),(59,28)))):
                signals.append(state)
        if not state and len(valid)==3:
            pts = centres[valid[np.argsort(centres[valid,0])]]
            if (np.max(np.abs(pts-[[20.5,40.5],[40.5,40.5],[60.5,40.5]]))<=1 and
                    all(75<=stats[k,4]<=127 for k in valid)):
                signals.append(state)
    require(len(signals)==1,'unknown: applied check or pending dots'+tag)
    return choice[0],saved,signals[0]


def reference(f):
    """Only to check camera and visibility. Never use predicted pins to read an initial."""
    t = f*pi/60
    s = np.clip((f-40)/48,0,1)
    a = pi*(s*s*(3-2*s)+.1*sin(t-64*pi/60))
    bank = (3*sin(t)+cos(t))*pi/60
    R = np.array([[cos(bank),-sin(bank)],[sin(bank),cos(bank)]])
    centre = np.array([540+39*sin(t),822+10*cos(t)])
    sign = 1 if f<64 else -1
    den = 1+HARDWARE[:,:1].astype(float)*sin(a)*sign/1800
    points = (HARDWARE*[abs(cos(a)),1])@R.T
    return centre+(1-.18*sin(a)**2)*points/den


def edge(rgb,f,tag):
    # Cross-sections of the moving dark edge only. There is no grade for hidden lettering.
    region = rgb[756:896,240:840]
    rough = region[:,:,0]<181
    widths,mid = [],[]
    for j in (0,35,70,105,139):
        loc = np.flatnonzero(rough[j])
        require(len(loc)>7,'unknown: missing profile'+tag)
        widths.append(int(np.ptp(loc))+1)
        mid.append(float(loc[0]+loc[-1])/2+240)
    u = reference(f)
    span = float(u[5,0]-u[4,0])
    require(abs(np.median(widths)-max(31,1.5*span+13))<19
            and abs(np.mean(mid)-np.mean(u[4:,0]))<16
            and max(widths)-min(widths)<19,'unknown: profile width or centre'+tag)


def hardware(rgb,back,tag):
    cv = backend()
    region = rgb[546:1098,258:822]
    band,other = (TURQUOISE,PINK) if back else (PINK,TURQUOISE)
    why = 'unknown: missing or ambiguous hardware'+tag
    require(cv.countNonZero(cv.inRange(region,*other))<24,why)
    mask = cv.inRange(region,*band)
    _,_,stats,centres = cv.connectedComponentsWithStats(mask,connectivity=8)
    idx = np.flatnonzero(stats[1:,4]>=26)+1
    require(len(idx)==6,why)
    for i in idx:
        x,y,w,h,n = stats[i]
        require(6<=w<=23 and 12<=h<=24 and .61*w*h<n<.94*w*h and 66<=n<=351,why)
        u,v = np.rint(centres[i]).astype(int)
        require(mask[v-3:v+4,u-2:u+3].all(),why)
    pts = centres[idx]+[258,546]
    rows = np.split(pts[np.argsort(pts[:,1])],3)
    (nw,ne),(left,right),(sw,se) = [row[np.argsort(row[:,0])] for row in rows]
    return np.array([nw,ne,se,sw,left,right])


def register(p,f):
    cv = backend()
    why = f'unknown: distorted or oblique insert F{f}'
    require(p.shape==(6,2) and np.isfinite(p).all(),why)
    q = np.float32(p[:4])
    area = cv.contourArea(q,oriented=True)
    require(42000<area<116000 and cv.isContourConvex(q),why)
    z = (p-p[:4].mean(axis=0))/180
    H = cv.getPerspectiveTransform(np.float32(z[:4]),ENDS/180)
    require(np.isfinite(H).all() and np.linalg.cond(H)<2.36 and
            (z@H[2,:2]+H[2,2]>.7).all(),why)
    measured = 180*cv.perspectiveTransform(z[4:][None,:,:],H)[0]
    consistency = np.linalg.norm(measured-TEST,axis=1).max()
    require(consistency<=MAX_TEST,f'unknown: holdout does not fit F{f}')
    dist = np.linalg.norm(p-reference(f),axis=1).max()
    require(dist<=MAX_POSITION,f'unknown: wrong path or pin position F{f}')
    return tuple(round(float(x),5) for x in (dist,consistency,area))


def check_shape(patch,letter,bits,tag):
    """Allow a narrow resampling band, not holes between sampled letter cells."""
    cv = backend()
    raster = np.zeros((360,300),np.uint8)
    key = next(row for row,name in LETTERS.items() if name==letter)
    cells = np.array(key)[:,None] & (1<<np.arange(4,-1,-1))
    raster[52:262,75:225] = np.repeat(np.repeat(cells>0,30,axis=0),30,axis=1)
    for i,bit in enumerate(bits):
        raster[309:329,35+30*i:55+30*i]=int(bit)
    # Test the entire required interior, including where cells meet.
    core = cv.erode(raster,np.ones((9,9),np.uint8))
    spill = cv.dilate(raster,np.ones((9,9),np.uint8))
    mask = cv.inRange(patch,*WINE)
    zone = np.zeros_like(mask,dtype=bool)
    zone[44:270,67:233] = True
    zone[302:336,29:271] = True
    require((mask[core>0]>0).all() and not mask[zone & (spill==0)].any(),
            'unknown: damaged letter or braid outline'+tag)


def lining(rgb,p,tag):
    cv = backend()
    # Fit the corners only, after the two free observations passed.
    H = cv.getPerspectiveTransform(np.float32(p[:4]),np.float32(ENDS+[150,180]))
    patch = cv.warpPerspective(rgb,H,(300,360),flags=cv.INTER_LINEAR)
    letter = tiles(patch,150,157,30,WINE,IVORY,'unknown: monogram shape'+tag)
    bits = ''
    for x in range(45,256,30):
        tile = patch[133+180:145+180,x-6:x+6]
        ink,gold = (enough(tile,band) for band in (WINE,HONEY))
        require(ink!=gold,'unknown: unclear braid'+tag)
        bits+='1' if ink else '0'
    require(bits in BRAID,'unknown: mixed braid'+tag)
    check_shape(patch,letter,bits,tag)
    return letter,bits


def measure(f,b,rgb):
    tag = f' F{f}'
    require(isinstance(rgb,np.ndarray) and rgb.shape==(1920,1080,3)
            and rgb.dtype==np.uint8,'unknown: raster'+tag)
    chosen,applied,ready = interface(rgb,tag)
    if 59<=f<=69:
        edge(rgb,f,tag)
        return Reading(chosen,applied,ready,'edge',None,None,None,None,None)
    back = f>=70
    p = hardware(rgb,back,tag)
    stats = register(p,f)
    letter,braid = lining(rgb,p,tag) if back else (None,None)
    return Reading(chosen,applied,ready,'inside' if back else 'outside',letter,braid,*stats)


def assess(b,probes):
    validate(b)
    require(isinstance(probes,(tuple,list)) and len(probes)==300,'unknown: incomplete strip')
    faults = {k:[] for k in ('selection','applied','readiness','monogram','braid')}
    for f,p in enumerate(probes):
        view = 'outside' if f<59 else 'edge' if f<70 else 'inside'
        why = f'unknown: invalid observation F{f}'
        require(isinstance(p,Reading) and p.view==view and p.selected in b['marks']
                and p.applied in b['marks'] and type(p.ready) is bool,why)
        if view=='edge':
            require(p[4:]==(None,)*5,why)
        else:
            require(all(type(v) in (int,float) and isfinite(v) for v in p[6:]) and
                    0<=p.pin_px<=MAX_POSITION and 0<=p.holdout<=MAX_TEST
                    and 42000<p.area_px2<116000,why)
        selection = 'B' if b['select_b']<=f<b['undo'] else 'A'
        applied = 'B' if b['apply_b']<=f<b['apply_a'] else 'A'
        for kind,observed,wanted in (('selection',p.selected,selection),
                                      ('applied',p.applied,applied),
                                      ('readiness',p.ready,selection==applied)):
            if observed!=wanted:
                faults[kind].append(f)
        if view=='inside':
            require(p.letter in b['marks'] and isinstance(p.braid,str) and p.braid in BRAID,why)
            if p.letter!=p.applied:
                faults['monogram'].append(f)
            if BRAID[p.braid]!=p.applied:
                faults['braid'].append(f)
        else:
            require(p.letter is None and p.braid is None,why)
    return faults


def summarize(b,probes):
    faults = assess(b,probes)
    for key,frames in faults.items():
        if frames:
            raise ValueError(f'{key} mismatch F{frames[0]} ({len(frames)} frames)')
    pins = [p for p in probes if p.view!='edge']
    inside = [p for p in probes if p.view=='inside']
    return dict(library='opencv-python-headless '+VERSION,opencv=backend().__version__,
                selection_frames=len(probes),applied_frames=len(probes),
                pending_frames=sum(not p.ready for p in probes),not_observed='F0-58 exterior, F59-69 profile',
                registered_frames=len(pins),corners=4*len(pins),holdouts=2*len(pins),
                graded_inserts=len(inside),initial_cells=len(inside)*35,braid_cells=len(inside)*8,
                visible_pending=sum(not p.ready for p in inside),
                legible={c:sum(p.letter==c for p in inside) for c in b['marks']},
                max_pin_error_px=max(p.pin_px for p in pins),max_holdout_units=max(p.holdout for p in pins),
                min_area_px2=min(p.area_px2 for p in pins),pin_limit_px=MAX_POSITION,
                holdout_limit_units=MAX_TEST,area_bounds_px2=[42000,116000])


def copied_fields(b):
    if b['apply_b']==45:
        return 96,[(400,680,200,244),(400,926,236,72)]
    return 120,[(450,680,196,246),(410,936,252,60)]


def fault(b):
    start,boxes = copied_fields(b)
    graph = 'split[base][a];[a]trim=start_frame=120,setpts=PTS-STARTPTS,split[m][t];'
    for i,(x,y,w,h) in enumerate(boxes):
        graph += (f"[{'mt'[i]}]crop={w}:{h}:{x}:{y}[patch{i}];"
                  f"[{'base' if i==0 else 'middle'}][patch{i}]overlay={x}:{y}:"
                  f"enable='between(n,{start},{start+4})':eof_action=pass:format=yuv420")
        graph += '[middle];' if i==0 else ','
    graph += 'setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709'
    return (f'stale lining A after B applied F{start}-{start+4}',
            f'monogram mismatch F{start} (5 frames)',
            ['-vf',graph,'-c:v','libx264','-threads','2','-preset','veryfast','-qp','0',
             '-pix_fmt','yuv420p','-r','60','-fps_mode','cfr'])
