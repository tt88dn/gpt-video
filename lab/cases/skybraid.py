"""Infer each crossing from four exposed arms, then read its visible order."""
from functools import lru_cache
from importlib import metadata

import numpy as np
from lab.core import require

FORMAT=(1920,1080,300,False)
EXTRA_INPUTS=('lab/motion/requirements.txt','tools/skybraid_pair.py')
VERSION='4.13.0.92'
SWATCHES=(((0,151,143),(119,255,255)),((188,30,64),(255,142,161)))
NAMES=('jade','rose')
ROWS=np.r_[418:458,622:662]
LIMITS=dict(crossing_px=.85,slope_error=.005,arm_residual_px=1.15,
            endpoint_px=1.,crossing_step_px=1.1,endpoint_step_px=1.1,order_errors=0)


@lru_cache(maxsize=1)
def backend():
    try:
        import cv2
        version=metadata.version('opencv-python-headless')
    except (ImportError,OSError,metadata.PackageNotFoundError) as exc:
        raise ValueError('unknown: install lab/motion/requirements.txt for Skybraid') from exc
    require(version==VERSION and cv2.__version__=='4.13.0',
            'unknown: Skybraid requires opencv-python-headless '+VERSION)
    return cv2


def validate(b):
    require(b.get('first_over') in NAMES,'first_over must be jade or rose')


def keyframes(b):
    return [0,38,75,112,150,188,225,299]


def terminals(rgb,f):
    cv=backend()
    points=[]
    for x in (0,1650):
        for y in (240,640):
            mask=cv.inRange(rgb[y:y+200,x:x+270],(110,18,183),(178,104,255))
            _,labels,stats,centres=cv.connectedComponentsWithStats(mask,connectivity=8)
            ids=np.flatnonzero(stats[1:,4]>40)+1
            why=f'unknown: flower F{f}'
            require(len(ids)==1,why)
            k=ids[0]
            a,b,w,h,n=stats[k]
            require(745<n<1035 and 29<=w<=39 and 29<=h<=39 and a>0 and b>0 and
                    a+w<270 and b+h<200,why)
            i,j=np.rint(centres[k]).astype(int)
            require((labels[j-8:j+9,i-8:i+9]==k).all(),why)
            points.extend(centres[k]+[x,y])
    return points


def fit(strip,origin,swatch,why):
    cv=backend()
    # Remove little decorative fragments, never close holes in a ribbon.
    mask=cv.inRange(strip,*swatch)
    mask=cv.morphologyEx(mask,cv.MORPH_OPEN,np.ones((1,45),np.uint8))
    a=mask.argmax(axis=1)
    z=mask.shape[1]-1-mask[:,::-1].argmax(axis=1)
    width=z-a+1
    require((a>0).all() and (z<mask.shape[1]-1).all() and
            (width>=70).all() and (width<=80).all() and
            (np.count_nonzero(mask,axis=1)==width).all(),why)
    mid=origin+(a+z)*.5
    dy=ROWS-539.5
    points=np.column_stack((dy,mid)).astype('float32')
    vy,vx,y,x=cv.fitLine(points,cv.DIST_L2,0,.01,.01).ravel()
    require(abs(vy)>.4,why)
    slope=float(vx/vy)
    intercept=float(x-y*slope)
    residual=np.abs(mid-(intercept+dy*slope)).max()
    return intercept,slope,residual,width.min(),width.max()


def which_over(rgb,x,y,slopes,why):
    """The upper core must traverse the whole held-out patch unbroken."""
    cv=backend()
    off=np.arange(-81,82)[:,None]
    across=np.arange(-16,17)[None,:]
    candidates=[]
    for i,m in enumerate(slopes):
        xx=x+off*m+across
        yy=np.broadcast_to(y+off,xx.shape)
        samples=cv.remap(rgb,np.stack((xx,yy),axis=2).astype('float32'),None,cv.INTER_LINEAR)
        own=cv.inRange(samples,*SWATCHES[i])>0
        if i==1:  # Reject anti-aliased gold trim that shares the broad rose hue.
            own &= samples[:,:,2]>=samples[:,:,1]
        other=cv.inRange(samples,*SWATCHES[1-i])>0
        if own.all():
            candidates.append(i)
            continue
        # The lower core must disappear inside the other ribbon and return
        # on the opposite side, once in each sampled longitudinal lane.
        distance=np.abs(xx-x-off*slopes[1-i])
        require(own[distance>=62].all() and other[distance<=30].all() and
                (np.count_nonzero(np.diff(own,axis=0),axis=0)==2).all() and
                samples.max(axis=2).min()>12,why)
    require(len(candidates)==1,why)
    return candidates[0]


def measure(f,b,rgb):
    require(rgb.shape==(1080,1920,3) and rgb.dtype==np.uint8,'unknown: raster format')
    probes=[]
    for j,centre in enumerate((460,960,1460)):
        origin=centre-236
        strip=rgb[ROWS,origin:centre+236]
        why=f'unknown: free span C{j+1} F{f}'
        fits=[fit(strip,origin,c,why) for c in SWATCHES]
        (a,m,*_),(z,n,*_)=fits
        require(m*n<-.5,why)
        dy=(z-a)/(m-n)
        x,y=a+dy*m,539.5+dy
        require(abs(dy)<15 and abs(x-centre)<80,why)
        top=which_over(rgb,x,y,(m,n),f'unknown: overlap C{j+1} F{f}')
        probes.extend([x,y,m,n,max(r[2] for r in fits),min(r[3] for r in fits),
                       max(r[4] for r in fits),top])
    return np.array(probes+terminals(rgb,f))


def planned(b):
    t=np.arange(300)*np.pi/150
    dx=52*np.sin(t)
    xy=np.zeros((300,3,2))
    xy[:,:,0]=dx[:,None]+[459.75,959.75,1459.75]
    xy[:,:,1]=539.75
    ends=np.zeros((300,4,2))
    ends[:,:,0]=dx[:,None]+[149.75,149.75,1769.75,1769.75]
    ends[:,:,1]=539.75+np.tile([-1,1],2)*(208+39*np.sin(2*t[:,None]+[0,0,1.3,1.3]))
    order=(np.arange(3)+NAMES.index(b['first_over']))%2
    return xy,ends,order


def errors(b,observations):
    try:
        p=np.array(observations,dtype=float)
    except (ValueError,TypeError) as exc:
        raise ValueError('unknown: incomplete observations') from exc
    require(p.shape==(300,32) and np.isfinite(p).all(),'unknown: incomplete observations')
    c=p[:,:24].reshape(300,3,8)
    require(np.isin(c[:,:,7],[0,1]).all() and (c[:,:,4]>=0).all() and
            np.isin(c[:,:,5:7],np.arange(70,81)).all() and (c[:,:,5]<=c[:,:,6]).all(),
            'unknown: malformed observations')
    xy,ends,order=planned(b)
    cross=c[:,:,:2]-xy
    flowers=p[:,24:].reshape(300,4,2)-ends
    def worst(vec):
        return np.linalg.norm(vec,axis=2).max(axis=1)
    def steps(vec):
        return worst(np.diff(vec,axis=0,prepend=vec[:1]))
    slopes=c[:,:,2:4]-np.array([[1,-1],[-1,1],[1,-1]])
    return dict(crossing_px=worst(cross),slope_error=np.abs(slopes).max(axis=(1,2)),
                arm_residual_px=c[:,:,4].max(axis=1),endpoint_px=worst(flowers),
                crossing_step_px=steps(cross),endpoint_step_px=steps(flowers),
                order_errors=(c[:,:,7]!=order).sum(axis=1))


def summarize(b,probes):
    e=errors(b,probes)
    for key,limit in LIMITS.items():
        bad=np.flatnonzero(e[key]>limit)
        if len(bad):
            f=int(bad[0])
            raise ValueError(f'{key} F{f}: {e[key][f]:.5f} > {limit:g}')
    c=np.asarray(probes)[:,:24].reshape(300,3,8)
    return dict(library='opencv-python-headless '+VERSION,opencv=backend().__version__,
                limits=LIMITS,over_left_to_right=[NAMES[int(i)] for i in c[0,:,7]],
                observed_crossings=900,observed_terminals=1200,free_spans=3600,
                rows_per_span=40,lanes_per_ribbon=33,sites_per_lane=163,
                core_widths_px=[int(c[:,:,5].min()),int(c[:,:,6].max())],
                maxima={k:round(float(v.max()),6) for k,v in e.items()},
                worst_frames={k:int(v.argmax()) for k,v in e.items()})


def mutate(mode):
    if mode=='swap':
        # The first crossing has the opposite slope and order. Reflect just
        # its centre to keep the target's two diagonal paths intact.
        graph=("split=3[a][b][c];[b]crop=136:136:392:472,vflip[d];"
               "[c]crop=136:136:892:472[e];[e][d]blend=all_expr="
               "'if(lte(abs(X+.5-W/2)+abs(Y+.5-H/2),W*.46),B,A)'[t];"
               "[a][t]overlay=x=892:y=472:enable='between(n,148,152)'")
    elif mode=='arm':
        graph="drawbox=1048:416:33:47:black:fill:enable='eq(n,150)'"
    elif mode=='centre':
        graph="drawbox=942:522:36:36:black:fill:enable='eq(n,150)'"
    else:
        raise ValueError('unknown control')
    graph+=',setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709'
    return ['-vf',graph,'-c:v','libx264','-threads','3','-preset','veryfast',
            '-qp','0','-pix_fmt','yuv420p','-r','60','-fps_mode','cfr']


def fault(b):
    return 'flip only the middle weave at F148-152','order_errors F148:',mutate('swap')
