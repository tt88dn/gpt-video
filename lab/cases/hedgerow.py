"""Read the winding, then challenge it with the paint on the exposed span."""
from functools import lru_cache
from importlib import metadata
from math import atan2, cos, pi, sin, tau

import numpy as np

from lab.core import require

FORMAT=(1920,1080,300,False)
EXTRA_INPUTS=('lab/motion/requirements.txt','tools/hedgerow_pair.py')
VERSION='4.13.0.92'
LIMITS=dict(border_px=1.1,radius_px=.65,area_px2=1140.,angle_deg=.36,
            rim_step_px=1.65,paint_px=1.12,paint_step_px=1.35,
            registration_px=2.0,slip_px=2.05)


@lru_cache(maxsize=1)
def backend():
    try:
        import cv2
        version=metadata.version('opencv-python-headless')
    except (ImportError,OSError,metadata.PackageNotFoundError) as exc:
        raise ValueError('unknown: install lab/motion/requirements.txt for Hedgerow') from exc
    require(version==VERSION and cv2.__version__=='4.13.0',
            'unknown: Hedgerow requires opencv-python-headless '+VERSION)
    return cv2


def validate(b):
    require(type(b.get('travel')) is int and b['travel'] in (208,256),
            'travel must be 208 or 256')


def keyframes(b):
    return [0,35,72,120,147,181,230,299]


def single(mask,why,area):
    cv=backend()
    _,labels,stats,centres=cv.connectedComponentsWithStats(mask,connectivity=8)
    ids=np.flatnonzero(stats[1:,4]>65)+1
    require(len(ids)==1,why)
    i=ids[0]
    x,y,w,h,n=stats[i]
    require(area[0]<=n<=area[1] and x>0 and y>0 and
            x+w<mask.shape[1] and y+h<mask.shape[0],why)
    return centres[i],(labels==i).astype('uint8')


@lru_cache(maxsize=1)
def rays():
    a=np.arange(1440)[:,None]*(tau/1440)
    r=np.arange(152,251,.5)
    return tuple((249.75+r*v).astype('float32') for v in (np.cos(a),np.sin(a)))


def spool(tile,f,label):
    cv=backend()
    # All rays must see a single uninterrupted cyan edge, not just enough
    # for a circle fitter to interpolate across missing paint.
    why=f'unknown: {label} rim F{f}'
    polar=cv.remap(tile,*rays(),cv.INTER_LINEAR)
    edge=cv.inRange(polar,(0,198,178),(120,255,255))
    edge=cv.morphologyEx(edge,cv.MORPH_OPEN,np.ones((1,3),np.uint8))
    count=np.count_nonzero(edge,axis=1)
    hi=edge.shape[1]-edge[:,::-1].argmax(axis=1)
    lo=edge.argmax(axis=1)
    require(np.all((count>=17)&(count<=31)&(lo>0)&(hi<edge.shape[1])&(hi-lo==count))
            and np.ptp(hi)<=6,why)
    radius=152+.5*hi.mean()
    why=f'unknown: {label} index F{f}'
    mask=cv.inRange(tile,(145,0,168),(255,123,255))
    centre,ink=single(mask,why,(772,1010))
    u,v=centre-249.75
    require(abs(np.hypot(u,v)-117)<1.25,why)
    y,x=np.ogrid[:500,:500]
    require(ink[(x-centre[0])**2+(y-centre[1])**2<14**2].all(),why)
    return radius,atan2(v,u)


@lru_cache(maxsize=2)
def stencil(name):
    # Independent binary print specifications. No reference to the drawing
    # code or support from the brief's expected position during detection.
    cv=backend()
    guide=np.zeros((129,129),np.uint8)
    if name=='swallow':
        points=np.array([[-57,-19],[-16,-9],[-35,-49],[9,-29],[22,-11],[39,-17],
                         [58,-4],[39,0],[22,22],[-18,19],[-48,35],[-33,5]],np.int32)
        cv.fillPoly(guide,[points+64],1)
        cv.circle(guide,(96,58),4,0,-1)
    else:
        cv.circle(guide,(64,64),26,1,-1)
        for i in range(7):
            a=i*tau/7-.13
            cv.circle(guide,(64+round(32*cos(a)),64+round(32*sin(a))),20,1,-1)
        cv.circle(guide,(64,64),15,0,-1)
    centroid=np.mean(np.nonzero(guide),axis=1)[::-1]
    return guide,centroid-64,cv.erode(guide,np.ones((7,7),np.uint8))


def mark(span,f,name):
    cv=backend()
    guide,bias,core=stencil(name)
    why=f'unknown: {name} print F{f}'
    mask=(cv.inRange(span,(0,0,135),(140,153,255)) if name=='swallow'
          else cv.inRange(span,(165,0,65),(255,75,156)))
    centre,ink=single(mask,why,(guide.sum()*.89,guide.sum()*1.07))
    scores=cv.matchTemplate(ink,guide,cv.TM_CCORR_NORMED)
    _,score,_,(u,v)=cv.minMaxLoc(scores)
    require(score>=.935 and abs(centre-bias-[u+64,v+64]).max()<1.3,why)
    patch=ink[v:v+129,u:u+129]
    require(patch[core!=0].all(),why)
    return centre-bias+[656,510]


def measure(f,b,rgb):
    require(rgb.shape==(1080,1920,3) and rgb.dtype==np.uint8,'unknown: raster format')
    cv=backend()
    left=spool(rgb[340:840,100:600],f,'left')
    right=spool(rgb[340:840,1320:1820],f,'right')
    span=rgb[510:670,656:1264]
    marks=[mark(span,f,name) for name in ('swallow','rose')]
    borders=[]
    for y in (490,674):
        mask=cv.inRange(rgb[y:y+16,660:1260],(210,208,150),(255,255,250))
        n=np.count_nonzero(mask,axis=0)
        lo,hi=mask.argmax(axis=0),15-mask[::-1].argmax(axis=0)
        require(np.all((n>=4)&(n<=10)&(lo>0)&(hi<15)&(hi-lo+1==n)),
                f'unknown: border F{f}')
        mid=y+(lo+hi)*.5
        borders.extend([mid.min(),mid.max()])
    return np.r_[left,right,*marks,borders]


def travel(b):
    f=np.arange(b['frames'])
    progress=np.clip(np.minimum(f/120,(299-f)/146),0,1)
    return b['travel']*np.sin(.5*pi*progress)**2


def step(x):
    return np.diff(x,axis=0,prepend=x[:1])


def errors(b,probes):
    try:
        p=np.asarray(probes,dtype=float)
    except (ValueError,TypeError) as exc:
        raise ValueError('unknown: incomplete observations') from exc
    require(p.shape==(b['frames'],12) and np.isfinite(p).all(),
            'unknown: incomplete observations')
    s=travel(b)[:,None]
    r0=np.array([240,176])
    a0=np.array([-2.26,-1.92])
    r=p[:,[0,2]]
    a=p[:,[1,3]]
    marks=p[:,4:8].reshape(-1,2,2)
    require((r>150).all() and (r<252).all() and (np.abs(a)<=pi).all() and
            (marks>0).all() and (marks<[1920,1080]).all() and (p[:,8:]>0).all(),
            'unknown: invalid observations')
    expected_r=np.sqrt(r0**2+s*[-104,104])
    # ds = r d(theta); r^2 is linear in travel. Mean radius times
    # change of angle is exact on this drawing, including on the way back.
    expected_a=a0+2*s/(expected_r+r0)
    winding=(a-a0)*(r+r0)/2
    rolling=step(a)*(r-step(r)/2)
    advance=marks[:,:,0]-[733.75,929.75]
    def worst(x):
        return np.abs(x).reshape(len(p),-1).max(axis=1)
    return dict(border_px=worst(p[:,8:]-[498.25,498.25,681.25,681.25]),
                radius_px=worst(r-expected_r),
                area_px2=pi*worst((r**2-r0**2).sum(axis=1)),
                angle_deg=worst(np.rad2deg(a-expected_a)),
                rim_step_px=worst(rolling-step(s)),
                paint_px=np.hypot(advance-s,marks[:,:,1]-589.75).max(axis=1),
                paint_step_px=worst(step(advance)-step(s)),
                registration_px=worst(advance[:,:,None]-winding[:,None,:]),
                slip_px=worst(step(advance)[:,:,None]-rolling[:,None,:]))


def summarize(b,probes):
    findings=errors(b,probes)
    for key,limit in LIMITS.items():
        bad=np.flatnonzero(findings[key]>limit)
        if len(bad):
            f=int(bad[0])
            raise ValueError(f'{key} F{f}: {findings[key][f]:.5f} > {limit:g}')
    p=np.asarray(probes)
    advance=p[:,[4,6]]
    n=len(p)
    return dict(library='opencv-python-headless '+VERSION,opencv=backend().__version__,
                travel=b['travel'],hold=[120,153],angles=n*2,radii=n*2,
                rim_rays=n*2880,prints=n*2,border_columns=n*1200,
                signed_pairs=(n-1)*4,limits=LIMITS,
                outward_px=np.round(advance[120]-advance[0],5).tolist(),
                return_px=np.round(advance[-1]-advance[153],5).tolist(),
                hold_range_px=np.round(np.ptp(advance[120:154],axis=0),5).tolist(),
                maxima={k:round(float(v.max()),6) for k,v in findings.items()},
                worst_frames={k:int(v.argmax()) for k,v in findings.items()})


def mutate(b,mode):
    if mode=='print':
        # The overlaid tile contains the moving ink, not either cream border.
        graph=("split[a][b];[b]crop=624:168:648:506,trim=start_frame=67:end_frame=68,"
               "setpts=PTS-STARTPTS[p];[a][p]overlay=648:506:enable='between(n,68,72)'")
    elif mode=='coil':
        # Keep the new hub and index. Only the visible winding stays behind.
        graph=("split[a][b];[b]crop=500:500:1320:340,split[q][c];"
               "[c]trim=start_frame=67:end_frame=68,setpts=PTS-STARTPTS[h];"
               "[q][h]blend=all_expr='if(between(hypot(X/W-0.5,Y/H-0.5),0.32,0.48),B,A)'"
               ":enable='between(n,68,72)'[p];[a][p]overlay=1320:340")
    elif mode in ('rim','rose'):
        x,y=(1552,345) if mode=='rim' else (int(930+travel(b)[72])-30,546)
        graph=f"drawbox={x}:{y}:60:88:black:fill:enable='eq(n,72)'"
    else:
        raise ValueError('unknown control')
    graph+=',setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709'
    return ['-vf',graph,'-c:v','libx264','-threads','3','-preset','veryfast',
            '-qp','0','-pix_fmt','yuv420p','-r','60','-fps_mode','cfr']


def fault(b):
    return 'hold the print at F67 for F68-72, not the reels','paint_px F68:',mutate(b,'print')
