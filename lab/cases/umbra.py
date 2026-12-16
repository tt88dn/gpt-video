"""Recover the lamp and hare anchors before reading their projected shadows."""
from functools import lru_cache
from importlib import metadata
from math import cos, sin, tau, radians

import numpy as np

from lab.core import require

FORMAT = (1920,1080,300,False)
VERSION = '4.13.0.92'
EXTRA_INPUTS = ('lab/motion/requirements.txt','tools/umbra_pair.py')
NAMES = ('rose','jade')
LIMITS = {'lamp_px':.9,'cutout_px':.5,'shape_loss':.035,'remote_pixels':8,
          'overlap_xor_px':1400}
# The coordinate systems of the two paper planes are registered. Positions
# in these rectangles always refer to observed pixels, not the animation clock.
SX,SY = 610,360
RX,RY,RW,RH = 250,578,1420,354


@lru_cache(maxsize=1)
def backend():
    try:
        import cv2
        version=metadata.version('opencv-python-headless')
    except (ImportError,OSError,metadata.PackageNotFoundError) as exc:
        raise ValueError('unknown: install lab/motion/requirements.txt for Umbra') from exc
    require(version==VERSION and cv2.__version__=='4.13.0',
            'unknown: Umbra requires opencv-python-headless '+VERSION)
    return cv2


def validate(b):
    require(b.get('left') in NAMES,'left must be rose or jade')
    for k,lo,hi in [('nearest',84,120),('travel',80,126)]:
        require(type(b.get(k)) is int and lo<=b[k]<=hi,f'{k} must be an integer in {lo}..{hi}')


def keyframes(b):
    return [0,50,87,125,150,194,250,299]


def reference(f,b):
    a=f*tau/300
    d=(340+b['nearest']+(340-b['nearest'])*cos(a))/2
    lamps=np.array([[960-d,112-9*sin(a)],[960+d,112+9*sin(a)]])
    if b['left']=='jade':
        lamps=lamps[::-1]
    t=radians(-3.5*sin(3*a))
    # Local silhouette centroid calibrated on an isolated upright cutout.
    # Pixel-centre correction for reducing a fourfold canvas: 3/8 pixel.
    offset=np.array([[cos(t),-sin(t)],[sin(t),cos(t)]])@np.array([-2.12,-9.83])
    centre=np.array([960-b['travel']*cos(a/2),493+14*cos(3*a)])+offset-.375
    return np.vstack([lamps,centre])


def component(mask,msg):
    cv=backend()
    _,labels,stats,centres=cv.connectedComponentsWithStats(mask,connectivity=8)
    ids=np.flatnonzero(stats[1:,cv.CC_STAT_AREA]>100)+1
    require(len(ids)==1,msg)
    i=ids[0]
    return centres[i],stats[i],np.uint8(labels==i)


def anchors(f,rgb):
    cv=backend()
    points=[]
    for j,(lo,hi) in enumerate([((195,45,75),(255,125,153)),((0,115,83),(52,187,154))]):
        msg=f'unknown: {NAMES[j]} light missing or ambiguous F{f}'
        mask=cv.inRange(rgb[22:194,500:1420],lo,hi)
        centre,(_,_,w,h,n),_=component(mask,msg)
        require(71<=min(w,h) and max(w,h)<=83 and 3820<=n<=4600,msg)
        points.append(centre+[500,22])

    msg=f'unknown: cutout missing or ambiguous F{f}'
    src=cv.inRange(rgb[SY:RY,SX:1310],(0,0,0),(135,131,154))
    # The gilt decoration is opaque. Restore the interior but retain the
    # outline of both ears, the tail and the gaps between the feet.
    outlines,_=cv.findContours(src,cv.RETR_EXTERNAL,cv.CHAIN_APPROX_NONE)
    matte=cv.drawContours(np.zeros_like(src),outlines,-1,255,cv.FILLED)
    centre,(x,y,w,h,n),matte=component(matte,msg)
    require(230<=w<=248 and 130<=h<=160 and 19300<=n<=19750 and
            x>2 and y>2 and x+w<698 and y+h<RY-SY-2,msg)
    points.append(centre+[SX,SY])
    return np.asarray(points),matte


def projections(positions,matte):
    cv=backend()
    result=[]
    for u,v in positions[:2]:
        # Source z=0, occluder z=4, screen z=7. Extend each observed
        # lamp-to-contour ray to the receiver plane, then remove ROI origins.
        m=np.array([[1.75,0,1.75*SX-.75*u-RX],[0,1.75,1.75*SY-.75*v-RY]])
        result.append(cv.warpAffine(matte,m,(RW,RH),flags=cv.INTER_NEAREST))
    return result


def read_screen(f,rgb):
    cv=backend()
    patch=rgb[RY:RY+RH,RX:RX+RW]
    light=cv.transform(patch,np.array([[.2126,.7152,.0722]],dtype=np.float32))
    inside=light<175
    dark=light<85
    core=cv.erode(np.uint8(dark),np.ones((11,11),np.uint8))
    violet=cv.inRange(patch,(38,28,62),(75,66,104))
    require(cv.countNonZero(core & ~violet)<=12,
            f'unknown: unrecognised shadow overlap F{f}')
    r,g=patch[:,:,0],patch[:,:,1]
    rose=(cv.subtract(r,g)>48)&inside&~dark
    jade=(cv.subtract(g,r)>48)&inside&~dark
    msg=f'unknown: shadow identities not separable F{f}'
    require(min(np.count_nonzero(rose),np.count_nonzero(jade))>=16500 and
            np.count_nonzero(inside&~(rose|jade|dark))<2300,msg)
    # A jade patch is a shadow of the rose lamp. Both lamps are blocked
    # in the dark overlap. Never assign a neutral or lost region by proximity.
    return [np.uint8(jade|dark),np.uint8(rose|dark)]


def scores(expected,observed):
    cv=backend()
    result=[]
    kernel=cv.getStructuringElement(cv.MORPH_ELLIPSE,(9,9))
    for a,b in zip(expected,observed):
        support=cv.countNonZero(a|b)
        require(support>0,'unknown: no silhouette')
        loss=cv.countNonZero(a^b)/support
        remote=cv.countNonZero(cv.subtract(a,cv.dilate(b,kernel))) + \
            cv.countNonZero(cv.subtract(b,cv.dilate(a,kernel)))
        result.append([loss,remote])
    xor=cv.countNonZero((expected[0]&expected[1])^(observed[0]&observed[1]))
    return np.asarray(result),xor,cv.countNonZero(observed[0]&observed[1])


def measure(f,b,rgb):
    require(rgb.shape==(1080,1920,3) and rgb.dtype==np.uint8,'unknown: raster format')
    pos,matte=anchors(f,rgb)
    expected=projections(pos,matte)
    observed=read_screen(f,rgb)
    return (pos,*scores(expected,observed))


def diagnostics(b,probes):
    n=b['frames']
    try:
        pos,metrics,xor,area=[np.asarray(x,dtype=float) for x in zip(*probes,strict=True)]
    except (TypeError,ValueError) as exc:
        raise ValueError('unknown: incomplete observations') from exc
    require(pos.shape==(n,3,2) and metrics.shape==(n,2,2) and xor.shape==area.shape==(n,)
            and all(np.isfinite(x).all() and (x>=0).all() for x in (pos,metrics,xor,area)),
            'unknown: incomplete or invalid observations')
    drift=np.linalg.norm(pos-np.array([reference(f,b) for f in range(n)]),axis=2)
    return dict(lamp_px=drift[:,:2].max(axis=1),cutout_px=drift[:,2],
                shape_loss=metrics[:,:,0].max(axis=1),remote_pixels=metrics[:,:,1].max(axis=1),
                overlap_xor_px=xor)


def summarize(b,probes):
    errors=diagnostics(b,probes)
    for key,limit in LIMITS.items():
        misses=np.flatnonzero(errors[key]>limit)
        if len(misses):
            f=int(misses[0])
            raise ValueError(f'{key} F{f}: {errors[key][f]:.5f} > {limit:g}')
    area=np.array([p[3] for p in probes])
    require(area[0]<100 and area[150]>10000 and area[-1]<100,
            'unknown: missing separate or shared state')
    return dict(library='opencv-python-headless '+VERSION,opencv=backend().__version__,
                light_centres=2*len(probes),cutouts=len(probes),projections=2*len(probes),
                overlap_at_least_1000_px=int((area>=1000).sum()),peak_overlap_px=int(area.max()),
                peak_frame=int(area.argmax()),limits=LIMITS,
                maxima={k:round(float(v.max()),7) for k,v in errors.items()},
                worst_frames={k:int(v.argmax()) for k,v in errors.items()},
                minimum_iou={name:round(1-float(max(p[1][j,0] for p in probes)),7)
                             for j,name in enumerate(NAMES)})


def mutate(b,mode):
    if mode in ('swap','neutral'):
        # Reflect only Cr, preserving every Y sample in the native delivery
        # format. Keep the near-neutral screen, frame and overlap unchanged.
        lookup="if(gt(abs(val-128),23),256-val,val)" if mode=='swap' else '128'
        frames="between(n,148,152)" if mode=='swap' else "eq(n,150)"
        graph=(f"split[a][b];[b]crop={RW}:{RH}:{RX}:{RY},lutyuv=v='{lookup}'[p];"
               f"[a][p]overlay=x={RX}:y={RY}:enable='{frames}'")
    else:
        require(mode in ('lamp','cutout','tip'),'invalid control')
        px=960+(-1 if b['left']=='rose' else 1)*b['nearest']
        if mode=='lamp':
            box=(px-48,64,96,96,'black')
        elif mode=='cutout':
            box=(810,365,300,210,'black')
        else:
            box=(960-.75*b['nearest']-85,598,32,20,'0xffebc4')
        graph="drawbox=%d:%d:%d:%d:%s:fill:enable='eq(n,150)'"%box
    graph+=',setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709'
    return ['-vf',graph,'-c:v','libx264','-threads','3','-preset','veryfast','-qp','0',
            '-pix_fmt','yuv420p','-r','60','-fps_mode','cfr']


def fault(b):
    return 'reverse shadow chroma at F148-152','shape_loss F148:',mutate(b,'swap')
