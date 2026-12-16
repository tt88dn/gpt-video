"""A needle pass is not evidence of embroidery. Read the cloth too."""
from functools import lru_cache
from importlib import metadata

import numpy as np

from lab.core import require

FORMAT=(1920,1080,360,False)
EXTRA_INPUTS=('lab/motion/requirements.txt','tools/heartline_pair.py')
VERSION='4.13.0.92'
LIMITS=dict(hoop_px=.95,hoop_step_px=1.35,needle_px=1.25,relative_px=1.0,
            relative_step_px=1.45,contact_errors=0,stitch_fraction=.045,bridge_fraction=.015)
# Sewing chart in material coordinates. Neither drawing offsets nor rig
# telemetry are used when finding the cloth, needle or thread in a frame.
LEFT=np.array([(-66,-42),(-114,-126),(-162,-126),(-208,-79),(-256,-126),
               (-304,-126),(-352,-42),(-302,48),(-208,132),(-114,48),(-66,-42)])
CHART=np.array([LEFT,LEFT*[-1,1]])
STUDS=np.array([(0,-419),(-419,0),(419,0),(0,419)])


@lru_cache(maxsize=1)
def backend():
    try:
        import cv2
        version=metadata.version('opencv-python-headless')
    except (ImportError,OSError,metadata.PackageNotFoundError) as exc:
        raise ValueError('unknown: install lab/motion/requirements.txt for Heartline') from exc
    require(version==VERSION and cv2.__version__=='4.13.0',
            'unknown: Heartline requires opencv-python-headless '+VERSION)
    return cv2


def validate(b):
    require(type(b.get('return_at')) is int and b['return_at'] in (185,203),
            'return_at must be 185 or 203')


def keyframes(b):
    r=b['return_at']
    return [0,61,133,159,r,r+72,r+120,359]


def discs(mask,n,area,core,why):
    cv=backend()
    _,labels,stats,centres=cv.connectedComponentsWithStats(mask,connectivity=8)
    ids=np.flatnonzero(stats[1:,4]>38)+1
    require(len(ids)==n,why)
    y,x=np.mgrid[-core:core+1,-core:core+1]
    for k in ids:
        i,j,w,h,size=stats[k]
        require(area[0]<=size<=area[1] and i>0 and j>0 and
                i+w<mask.shape[1] and j+h<mask.shape[0],why)
        u,v=np.rint(centres[k]).astype(int)
        require(core<=v<len(mask)-core and core<=u<mask.shape[1]-core and
                (labels[y+v,x+u][x*x+y*y<=core*core]==k).all(),why)
    return centres[ids]


@lru_cache(maxsize=1)
def chart_samples():
    starts=np.vstack((CHART[:,:-1].reshape(-1,2),(-66,-42)))
    ends=np.vstack((CHART[:,1:].reshape(-1,2),(66,-42)))
    spans=ends-starts
    unit=spans/np.linalg.norm(spans,axis=1)[:,None]
    along=starts[:,None]+12*unit[:,None]+(spans-24*unit)[:,None]*np.linspace(0,1,49)[None,:,None]
    normal=unit[:,::-1]*[-1,1]
    return along[:,:,None]+normal[:,None,None]*np.array([-1.25,0,1.25])[None,None,:,None]


def read_cloth(rgb,centre,tip,f):
    cv=backend()
    pts=chart_samples()+centre
    xy=pts.reshape(21,-1,2).astype('float32')
    pixels=cv.remap(rgb,xy,None,cv.INTER_LINEAR).reshape(21,49,3,3)
    # Discount only the narrow silhouette of the observed needle. Do not
    # count a covered point as either missing thread or present thread.
    dx,dy=(pts[:,:,1]-tip).transpose(2,0,1)
    masked=((np.abs(dx)<9)&(dy>=-127)&(dy<0))|(np.hypot(dx,dy)<17)
    exposed=~masked
    counts=exposed.sum(axis=1)
    require(counts.min()>=20,f'unknown: covered seam F{f}')
    red,green,blue=pixels.transpose(3,0,1,2)
    require(np.all((pixels.max(axis=(-1,-2))>32)[exposed]),f'unknown: dark seam F{f}')
    bright=((red>204)&(green>169)&(blue<225)).sum(axis=2)>=2
    return (exposed&bright).sum(axis=1)/counts,counts


def measure(f,b,rgb):
    require(rgb.shape==(1080,1920,3) and rgb.dtype==np.uint8,'unknown: raster format')
    cv=backend()
    jewels=cv.inRange(rgb[:,360:1560],(0,195,175),(119,255,255))
    refs=discs(jewels,4,(372,524),9,f'unknown: hoop F{f}')+[360,0]
    refs=refs[[refs[:,1].argmin(),refs[:,0].argmin(),refs[:,0].argmax(),refs[:,1].argmax()]]
    offsets=refs-STUDS
    require(np.ptp(offsets,axis=0).max()<=1.05,f'unknown: rigid hoop F{f}')
    centre=offsets.mean(axis=0)
    glass=cv.inRange(rgb[200:770,370:1550],(0,0,161),(255,107,255))
    tip,=discs(glass,1,(196,313),6,f'unknown: needle F{f}')+[370,200]
    x,y=np.rint(tip).astype(int)
    press=rgb[y-4:y+5,x-4:x+5,0]
    require(press.min()>155 or press.max()<148,f'unknown: contact F{f}')
    shaft=rgb[y-83:y-18,x-4:x+5]
    metal=cv.inRange(shaft,(120,127,157),(255,255,255))
    require((np.count_nonzero(metal,axis=1)>=3).all(),f'unknown: shaft F{f}')
    ratios,counts=read_cloth(rgb,centre,tip,f)
    return np.r_[centre,tip,press.max()<148,ratios,counts]


def planned(b):
    f=np.arange(360)
    hoop=np.stack((959.75+96*np.cos(np.pi*f/180),545.75+27*np.sin(np.pi*f/90)),axis=1)
    r=b['return_at']
    def smooth(a,z):
        t=np.clip((f-a)/(z-a),0,1)
        return t*t*(3-2*t)
    track=np.zeros((360,2))
    contact=np.zeros(360,dtype=bool)
    events=[]
    for shape,start in zip(CHART,[13,r]):
        for j,point in enumerate(shape):
            k=start+12*j
            contact[k:k+4]=True
            track[k:k+4]=point
            if j:
                events.append(k)
                t=smooth(k-9,k)
                motion=shape[j-1]+t[:,None]*(point-shape[j-1])
                motion[:,1]-=96*t*(1-t)
                track[k-8:k]=motion[k-8:k]
    track[:13,0]=-66
    track[:13,1]=-158+116*smooth(0,13)[:13]
    t=smooth(136,r)[137:r]
    track[137:r]=np.stack((132*t-66,-42-448*t*(1-t)),axis=1)
    t=smooth(r+123,359)[r+124:]
    track[r+124:]=np.stack((66*(1-t),-42-131*t),axis=1)
    return hoop,track,contact,np.asarray(events)


def errors(b,probes):
    try:
        p=np.asarray(probes,dtype=float)
    except (ValueError,TypeError) as exc:
        raise ValueError('unknown: incomplete observations') from exc
    require(p.shape==(360,47) and np.isfinite(p).all(),'unknown: incomplete observations')
    require((p[:,:4]>0).all() and (p[:,:4]<[1920,1080]*2).all() and
            np.isin(p[:,4],[0,1]).all() and (p[:,5:26]>=0).all() and
            (p[:,5:26]<=1).all() and np.isin(p[:,26:],np.arange(20,50)).all(),
            'unknown: malformed observations')
    hoop,track,contact,events=planned(b)
    delta=p[:,:2]-hoop
    relative=p[:,2:4]-p[:,:2]-track
    expected=np.arange(360)[:,None]>=events
    def norm(x):
        return np.linalg.norm(x,axis=1)
    def steps(x):
        return norm(np.diff(x,axis=0,prepend=x[:1]))
    return dict(hoop_px=norm(delta),hoop_step_px=steps(delta),
                needle_px=norm(p[:,2:4]-hoop-track),relative_px=norm(relative),
                relative_step_px=steps(relative),contact_errors=np.abs(p[:,4]-contact),
                stitch_fraction=np.abs(p[:,5:25]-expected).max(axis=1),
                bridge_fraction=p[:,25])


def summarize(b,probes):
    findings=errors(b,probes)
    for key,limit in LIMITS.items():
        bad=np.flatnonzero(findings[key]>limit)
        if len(bad):
            f=int(bad[0])
            raise ValueError(f'{key} F{f}: {findings[key][f]:.5f} > {limit:g}')
    p=np.asarray(probes)
    onsets=np.argmax(p[:,5:25]>.5,axis=0)
    presses=np.flatnonzero(np.diff(p[:,4],prepend=0)==1)
    return dict(library='opencv-python-headless '+VERSION,opencv=backend().__version__,
                limits=LIMITS,first_thread_frames=onsets.tolist(),contacts=presses.tolist(),
                jump_frames=[137,b['return_at']-1],hoop_studs=4*360,needle_observations=360,
                stitch_states=20*360,bridge_states=360,visible_sites=int(p[:,26:].sum()),
                minimum_visible_per_line=int(p[:,26:].min()),sites_per_line=49,
                maxima={k:round(float(v.max()),6) for k,v in findings.items()},
                worst_frames={k:int(v.argmax()) for k,v in findings.items()})


def mutate(b,mode):
    if mode in ('bridge','early'):
        r=b['return_at']
        w,x,y,a,z=(136,-68,-42,157,161) if mode=='bridge' else (48,114,-126,r+4,r+7)
        graph=(f"split[a][b];[b]crop={w}:10:0:0,drawbox=0:0:iw:ih:0xffc151:fill,"
               "drawbox=0:2:iw:6:0xffedb5:fill[t];"
               f"[a][t]overlay=x='960+96*cos(PI*n/180)+({x})':"
               f"y='541+27*sin(PI*n/90)+({y})':enable='between(n,{a},{z})'")
    elif mode in ('needle','hoop'):
        hoop,track,_,_=planned(b)
        x,y=hoop[159]+(track[159] if mode=='needle' else STUDS[1])
        graph=f"drawbox={round(x)-20}:{round(y)-20}:40:40:black:fill:enable='eq(n,159)'"
    else:
        raise ValueError('unknown control')
    graph+=',setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709'
    return ['-vf',graph,'-c:v','libx264','-threads','3','-preset','veryfast',
            '-qp','0','-pix_fmt','yuv420p','-r','60','-fps_mode','cfr']


def fault(b):
    return 'bridge the cut at F157-161','bridge_fraction F157:',mutate(b,'bridge')
