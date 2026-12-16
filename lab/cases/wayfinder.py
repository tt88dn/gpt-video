"""A round lens over a translating, flat chart. Measure both before looking inside."""
from functools import lru_cache
from importlib import metadata
from math import sin, cos, tau

import numpy as np

from lab.core import require

FORMAT = (1920,1080,300,False)
VERSION = '4.13.0.92'
EXTRA_INPUTS = ('lab/motion/requirements.txt','tools/wayfinder_pair.py')
# Independent print survey in chart pixels. No positions supplied by the artist at runtime.
JEWELS = np.array([[-540,-296],[-540,296],[540,-296],[540,296]])
PORTS = np.array([[-56,-27],[45,-40],[13,54]])
NAMES = ('star','diamond','cross')
COLOURS = (((193,0,82),(255,92,173)),((127,38,181),(206,123,255)),
           ((129,190,0),(212,255,83)))
LIMITS = {'map_px':.55,'rim_px':.25,'power_error':.0075,'position_px':.95}


@lru_cache(maxsize=1)
def backend():
    try:
        import cv2
        version=metadata.version('opencv-python-headless')
    except (ImportError,OSError,metadata.PackageNotFoundError) as exc:
        raise ValueError('unknown: install lab/motion/requirements.txt for Wayfinder') from exc
    require(version==VERSION and cv2.__version__=='4.13.0',
            'unknown: Wayfinder requires opencv-python-headless '+VERSION)
    return cv2


def validate(b):
    require(type(b.get('power')) in (int,float) and b['power'] in (1.6,2.0),
            'power must be 1.6 or 2.0')


def keyframes(b):
    return [0,38,75,112,150,188,225,299]


def reference(f):
    # Only for the two independent path checks and for aiming the challenge crop.
    a=tau*f/300
    chart=np.array([960+145*sin(a),540+48*cos(2*a)])
    return chart,chart+np.array([58*sin(2*a),-37*sin(3*a)])


def sample_ring(mask,centre,r,n):
    a=np.arange(n)*tau/n
    x,y=np.rint(centre[:,None]+r*np.array([np.cos(a),np.sin(a)])).astype(int)
    h,w=mask.shape
    return min(x)>=0 and max(x)<w and min(y)>=0 and max(y)<h and np.all(mask[y,x])


def medallion(mask,msg,outer=False):
    cv=backend()
    _,_,stats,centres=cv.connectedComponentsWithStats(mask,connectivity=8)
    ids=np.flatnonzero(stats[1:,cv.CC_STAT_AREA]>80)+1
    require(len(ids)==1,msg)
    i=ids[0]
    x,y,w,h,n=stats[i]
    centre=centres[i]
    require(x>0 and y>0 and x+w<mask.shape[1] and y+h<mask.shape[0] and
            abs(w-h)<=4 and .55<=n/(w*h)<=.88,msg)
    if outer:
        require(26<=w<=33 and 535<=n<=775,msg)
    else:
        require(30<=w<=48 and 680<=n<=1460,msg)
    require(sample_ring(mask,centre,.36*min(w,h),64),msg)
    return centre


def bezel(f,rgb):
    cv=backend()
    mask=cv.inRange(rgb[100:980,340:1580],(0,172,185),(114,255,255))
    contours,_=cv.findContours(mask,cv.RETR_EXTERNAL,cv.CHAIN_APPROX_NONE)
    rings=[c for c in contours if cv.contourArea(c)>3000]
    msg=f'unknown: rim missing, incomplete or ambiguous F{f}'
    require(len(rings)==1 and len(rings[0])>1500,msg)
    (x,y),(a,b),_=cv.fitEllipse(rings[0])
    centre=np.array([x,y])
    require(670<=min(a,b)<=max(a,b)<=677 and 16500<=cv.countNonZero(mask)<=23500,msg)
    # A good fit through a partial arc cannot certify an intact rim.
    require(sample_ring(mask,centre,332,1440),msg)
    return centre+[340,100]


def measure(f,b,rgb):
    require(rgb.shape==(1080,1920,3) and rgb.dtype==np.uint8,'unknown: raster format')
    cv=backend()
    points=[]
    for i,(x,y) in enumerate(JEWELS):
        x,y=x+960-185,y+540-88
        mask=cv.inRange(rgb[y:y+176,x:x+370],(12,22,149),(103,111,255))
        c=medallion(mask,f'unknown: map jewel {i+1} F{f}',True)
        points.append(c+[x,y])
    origins=points-JEWELS
    require(np.max(np.linalg.norm(origins-origins.mean(axis=0),axis=1))<.95,
            f'unknown: map references disagree F{f}')
    centre=bezel(f,rgb)
    points.append(centre)
    x,y=np.rint(centre).astype(int)-310
    region=rgb[y:y+620,x:x+620]
    for key,(lo,hi) in zip(NAMES,COLOURS):
        msg=f'unknown: {key} missing, clipped or ambiguous F{f}'
        c=medallion(cv.inRange(region,lo,hi),msg)+[x,y]
        require(np.linalg.norm(c-centre)<284,msg)
        points.append(c)
    return np.array(points)


def geometry(probes):
    maps=(probes[:,:4]-JEWELS).mean(axis=1)
    rims=probes[:,4]
    islands=probes[:,5:]
    # Three pair distances test scale without fitting away a translation.
    sides=np.linalg.norm(islands-np.roll(islands,1,axis=1),axis=2)
    powers=sides/np.linalg.norm(PORTS-np.roll(PORTS,1,axis=0),axis=1)
    return maps,rims,islands,powers


def diagnostics(b,probes):
    try:
        p=np.asarray(probes,dtype=float)
    except (TypeError,ValueError) as exc:
        raise ValueError('unknown: incomplete observations') from exc
    n=b['frames']
    require(p.shape==(n,8,2) and np.isfinite(p).all() and (p>=0).all()
            and (p<[1920,1080]).all(),'unknown: incomplete or invalid observations')
    maps,rims,islands,powers=geometry(p)
    target_chart,target_rim=np.array([reference(f) for f in range(n)]).transpose(1,0,2)
    # Do not substitute either target path, re-centre the image or estimate a
    # free similarity. The optical origin moves with the *observed* bezel.
    projected=rims[:,None]+b['power']*(PORTS+(maps-rims)[:,None])
    return dict(map_px=np.linalg.norm(p[:,:4]-JEWELS-target_chart[:,None],axis=2).max(axis=1),
                rim_px=np.linalg.norm(rims-target_rim,axis=1),
                power_error=np.abs(powers-b['power']).max(axis=1),
                position_px=np.linalg.norm(islands-projected,axis=2).max(axis=1))


def summarize(b,probes):
    errors=diagnostics(b,probes)
    for k,limit in LIMITS.items():
        bad=np.flatnonzero(errors[k]>limit)
        if len(bad):
            f=int(bad[0])
            raise ValueError(f'{k} F{f}: {errors[k][f]:.5f} > {limit:g}')
    maps,rims,islands,powers=geometry(np.asarray(probes))
    rel=rims-maps
    return dict(library='opencv-python-headless '+VERSION,opencv=backend().__version__,
                map_jewels=4*len(probes),bezel_fits=len(probes),ports=3*len(probes),
                triangle_sides=int(powers.size),power=b['power'],limits=LIMITS,
                power_range=[round(float(v),7) for v in (powers.min(),powers.max())],
                relative_travel_xy_px=np.round(np.ptp(rel,axis=0),5).tolist(),
                maxima={k:round(float(v.max()),7) for k,v in errors.items()},
                worst_frames={k:int(v.argmax()) for k,v in errors.items()})


def mutate(b,mode):
    if mode=='stale':
        # Crop the eight-frame-old image about its OWN lens. Carry that
        # interior along with today's bezel, aligning to 4:2:0 sample pairs.
        a='(t*2*PI/5)'
        x=f'2*round((960+145*sin({a})+58*sin(2*{a}))/2)-300'
        y=f'2*round((540+48*cos(2*{a})-37*sin(3*{a}))/2)-300'
        graph=("split[base][old];[old]trim=start_frame=140:end_frame=146,"
               f"crop=600:600:'{x}':'{y}',format=yuva420p,"
               "geq=lum='lum(X,Y)':cb='cb(X,Y)':cr='cr(X,Y)':"
               "a='255*lte(hypot(X-300,Y-300),292)',setpts=PTS+8/(60*TB)[late];"
               f"[base][late]overlay=x='{x}':y='{y}':enable='between(t,147.5/60,152.5/60)':"
               "eof_action=pass:repeatlast=0")
    else:
        require(mode in ('rim','jewel','port'),'unknown control')
        x,y={'rim':(960,256),'jewel':(420,292),'port':(960-56*b['power'],588-27*b['power'])}[mode]
        graph=f"drawbox={round(x)-26}:{round(y)-26}:52:52:black:fill:enable='eq(n,150)'"
    graph+=',setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709'
    return ['-vf',graph,'-c:v','libx264','-threads','3','-preset','veryfast','-qp','0',
            '-pix_fmt','yuv420p','-r','60','-fps_mode','cfr']


def fault(b):
    return 'carry the eight-frame-old lens view at F148-152','position_px F148:',mutate(b,'stale')
