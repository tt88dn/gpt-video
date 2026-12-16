"""Recover the enamel centre in paper coordinates. Never use it to fit the paper."""
from functools import lru_cache
from importlib import metadata

import numpy as np

from lab.core import require

FORMAT = (1920,1080,300,False)
EXTRA_INPUTS = ('lab/motion/requirements.txt','tools/windrose_pair.py')
VERSION = '4.13.0.92'
TRIM = np.array([(0,-310),(310,0),(0,310),(-310,0)],float)
TACKS = np.array([(-177,0),(177,0)],float)
LIMITS = dict(corner_px=1.05, flower_units=1.65, flower_px=1.1,
              corner_step_px=1.30, flower_step_px=1.30)
# Distinct colours establish the order even when the foreshortening reverses.
SPOTS = [('north',(5,50,214),(86,129,255),15), ('east',(211,43,144),(255,126,221),15),
         ('south',(77,202,6),(165,255,92),15), ('west',(126,44,200),(205,129,255),15),
         ('tack',(217,192,0),(255,255,73),11), ('flower',(0,188,176),(59,255,255),13)]


@lru_cache(maxsize=1)
def backend():
    try:
        import cv2
        installed = metadata.version('opencv-python-headless')
    except (ImportError,OSError,metadata.PackageNotFoundError) as exc:
        raise ValueError('unknown: install lab/motion/requirements.txt for Windrose') from exc
    require(installed==VERSION and cv2.__version__=='4.13.0',
            'unknown: Windrose requires opencv-python-headless '+VERSION)
    return cv2


def validate(b):
    require(b.get('flower') in ('centre','low'), 'flower must be centre or low')


def keyframes(b):
    return [0,37,75,118,150,185,225,299]


def anchor(b):
    return np.array([0.,26. if b['flower']=='low' else 0.])


def reference(b):
    """The trajectory contract is used only after extracting the observations."""
    t = np.arange(b['frames'])*np.pi/150
    yaw, bank = np.deg2rad(48*np.sin(t)), np.deg2rad(11*np.cos(t))
    centre = np.column_stack((959.75+290*np.sin(t),435.75-42*np.sin(2*t)))
    left = np.column_stack((np.cos(bank),np.sin(bank)))
    result = []
    for u,v in np.vstack([TRIM,TACKS,anchor(b)]):
        delta = left*(u*np.cos(yaw))[:,None]+left[:,::-1]*[-v,v]
        result.append(centre+delta/(1+u*np.sin(yaw)[:,None]/930))
    return np.stack(result,axis=1)


def read(field,f,name,low,high,radius):
    cv = backend()
    mask = cv.inRange(field,low,high)
    why = f'unknown: {name} hidden, cropped or ambiguous F{f}'
    a,b,w,h = cv.boundingRect(mask)
    require(w*h>0,why)
    _,labels,stats,centres = cv.connectedComponentsWithStats(mask[b:b+h,a:a+w],connectivity=8)
    ids = np.flatnonzero(stats[1:,cv.CC_STAT_AREA]>=24)+1
    require(len(ids)==(2 if name=='tack' else 1),why)
    for idx in ids:
        x,y,dx,dy,count = stats[idx]
        r = radius
        require(min(x+a,y+b)>0 and x+a+dx<field.shape[1] and y+b+dy<field.shape[0]
                and 2*r-3<=min(dx,dy)<=max(dx,dy)<=2*r+3
                and .78*np.pi*r*r<count<1.14*np.pi*r*r,why)
        yy,xx = np.ogrid[y:y+dy,x:x+dx]
        d = np.hypot(xx-centres[idx,0], yy-centres[idx,1])
        patch = labels[y:y+dy,x:x+dx]==idx
        require(patch[d<r-2.2].all() and not patch[d>r+2.2].any(),why)
    return centres[ids[np.argsort(centres[ids,0])]]+[a,b]


def transform(points,H,why):
    require(np.isfinite(H).all() and (points@H[2,:2]+H[2,2]>.58).all(),why)
    q = backend().perspectiveTransform(np.float64(points).reshape(1,-1,2),H)[0]
    require(np.isfinite(q).all(),why)
    return q


def calibrate(p,f):
    cv = backend()
    corners = np.float32(p[:4])
    why = f'unknown: crossed or edge-on kite F{f}'
    require(cv.isContourConvex(corners) and cv.contourArea(corners,oriented=True)>110000,why)
    # Mean is a convenient numerical origin ONLY, not a prediction for the flower.
    origin = corners.mean(axis=0)
    z = (p-origin)/310
    H = cv.getPerspectiveTransform(np.float32(z[:4]),np.float32(TRIM/310))
    require(np.isfinite(H).all() and np.linalg.cond(H)<2.4,why)
    recovered = transform(z,H,why)*310
    tack_error = np.linalg.norm(recovered[4:6]-TACKS,axis=1).max()
    require(tack_error<=1.9,f'unknown: inconsistent tack F{f}')
    require(cv.pointPolygonTest(corners,tuple(map(float,p[-1])),False)>0,
            f'unknown: flower off paper F{f}')
    return recovered[-1], tack_error


def measure(f,b,rgb):
    require(rgb.shape==(1080,1920,3) and rgb.dtype==np.uint8,'unknown: Windrose RGB required')
    field = rgb[16:870,308:1612]
    p = np.vstack([read(field,f,*spec) for spec in SPOTS])+[308,16]
    calibrate(p,f)
    return p


def analyse(b,probes):
    try:
        p = np.asarray(probes,dtype=float)
    except (ValueError,TypeError) as exc:
        raise ValueError('unknown: incomplete observation') from exc
    require(p.shape==(b['frames'],7,2) and np.isfinite(p).all() and
            (p>[308,16]).all() and (p<[1612,870]).all(),'unknown: invalid landmark history')
    uv,checks = zip(*(calibrate(row,i) for i,row in enumerate(p)))
    delta = p-reference(b)
    steps = delta-np.roll(delta,1,axis=0)
    def norm(v):
        return np.linalg.norm(v,axis=-1)
    errors = dict(corner_px=norm(delta[:,:4]).max(axis=1),
                  flower_units=norm(np.asarray(uv)-anchor(b)),flower_px=norm(delta[:,-1]),
                  corner_step_px=norm(steps[:,:4]).max(axis=1),flower_step_px=norm(steps[:,-1]))
    return errors,np.array(uv),np.array(checks),norm(p[:,:4].mean(axis=1)-p[:,-1])


def summarize(b,probes):
    errors,uv,checks,gaps = analyse(b,probes)
    for key,limit in LIMITS.items():
        bad = np.flatnonzero(errors[key]>limit)
        if len(bad):
            f = int(bad[0])
            raise ValueError(f'{key} F{f}: {errors[key][f]:.5f} > {limit:g}')
    n=len(probes)
    return dict(library='opencv-python-headless '+VERSION,opencv=backend().__version__,
                flower=b['flower'],corners=4*n,held_out_tacks=2*n,flowers=n,planes=n,
                loop_step=True,limits=LIMITS,tack_limit_units=1.9,
                max_tack_error_units=round(float(checks.max()),6),
                max_flower_to_screen_mean_px=round(float(gaps.max()),6),
                maxima={k:round(float(v.max()),6) for k,v in errors.items()},
                worst_frames={k:int(v.argmax()) for k,v in errors.items()})


def mutate(b,mode):
    p = reference(b)[75]
    if mode=='mean':
        # At this turn the screen mean is 27.37 px left of the centre. Snap
        # to the nearest even displacement over the five-frame H.264 patch.
        dx,dy = (2*np.rint((p[-1]-p[:4].mean(0))/2)).astype(int)
        y = 376+dy
        borders = f'right={dx}:bottom={dy}:mode=smear'
        graph=(f'split[a][b];[b]crop=88:120:1206:{y},pad={88+dx}:{120+dy}:0:0,'
               f"fillborders={borders}[c];[a][c]overlay={1206-dx}:376:enable='between(n,73,77)'")
    elif mode=='shift':
        x,y = np.rint(p[4]/2).astype(int)*2
        graph=(f'split[a][b];[b]crop=40:40:{x-20}:{y-20},pad=40:48:0:8,'
               f"fillborders=top=8:mode=smear[c];[a][c]overlay={x-20}:{y-20}:enable='eq(n,75)'")
    else:
        require(mode in ('east','flower'),'invalid control')
        x,y = np.rint(p[1 if mode=='east' else -1]).astype(int)
        graph=f"drawbox={x-21}:{y-21}:42:42:black:fill:enable='eq(n,75)'"
    graph+=',setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709'
    return ['-vf',graph,'-c:v','libx264','-threads','3','-preset','veryfast','-qp','0',
            '-pix_fmt','yuv420p','-r','60','-fps_mode','cfr']


def fault(b):
    return ('move the flower to the rounded screen mean at F73-77',
            'flower_units F73:',mutate(b,'mean'))
