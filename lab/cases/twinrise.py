"""Register the two pictures with their own corner screws, then read each emblem."""
from functools import lru_cache
from importlib import metadata

import numpy as np

from lab.core import require

FORMAT = (1920,1080,300,False)
EXTRA_INPUTS = ('lab/motion/requirements.txt','tools/twinrise_pair.py')
VERSION = '4.13.0.92'
Y,X = abs(np.mgrid[-28:29,-28:29])
# A four-point cross and a hollow circular annulus. No artist or track imports.
STAR = np.maximum(X,Y)+3.67*np.minimum(X,Y)<=26
RING = (np.hypot(X,Y)>12.5)&(np.hypot(X,Y)<=22.5)
WINDOW = (440,384,244,100,1236,92)


@lru_cache(maxsize=1)
def backend():
    try:
        import cv2
        version = metadata.version('opencv-python-headless')
    except (ImportError, OSError, metadata.PackageNotFoundError) as exc:
        raise ValueError('unknown: install lab/motion/requirements.txt for Twinrise') from exc
    require(version==VERSION and cv2.__version__=='4.13.0',
            'unknown: Twinrise requires opencv-python-headless '+VERSION)
    return cv2


def validate(b):
    require(b.get('star') in ('near','far'),'star must be near or far')


def keyframes(b):
    return [0,49,96,147,150,153,225,299]


def register(f,screws):
    """Translation only. No interpolation of missing or contradictory corners."""
    require(len(screws)==4,f'unknown: screen screw count F{f}')
    offsets = {(x-(49 if x<480 else 911),y-(50 if y<540 else 1030)) for x,y in screws}
    require(len(set(screws))==4 and len(offsets)==1,f'unknown: inconsistent registration F{f}')
    dx,dy = offsets.pop()
    require(abs(dx)<=24 and abs(dy)<=12,f'unknown: screen translation F{f}')
    return dx,dy


def view(f,part):
    cv = backend()
    mask = cv.inRange(cv.cvtColor(part,cv.COLOR_RGB2HSV),(0,0,180),(179,50,255))
    stats = cv.connectedComponentsWithStats(mask,connectivity=8)[2][1:]
    screws,studs,emblems = [],[],{}
    mismatch = 0
    candidates = (stats[:,4]>=60)&(abs(stats[:,2]-stats[:,3])<=2)
    for x,y,w,h,area in stats[candidates].tolist():
        x,y = x+w//2,y+h//2
        if w==h==15 and area>=216:
            screws.append((x,y))
        elif w==h==9 and area>=72:
            studs.append((x,y))
        else:
            require(28<=x<932 and 28<=y<1052,f'unknown: clipped mark F{f}')
            patch = mask[y-28:y+29,x-28:x+29]>0
            # Require contour span, ink, topology at the centre and a bounded mask error.
            if w==h==53 and 600<=area<=632 and patch[24:33,24:33].all():
                name,template = 'star',STAR
            elif w==h==45 and 1070<=area<=1110 and not patch[20:37,20:37].any():
                name,template = 'ring',RING
            else:
                raise ValueError(f'unknown: unrecognized emblem or mark F{f}')
            err = int(np.count_nonzero(patch^template))
            require(err<=(65 if name=='star' else 35),f'unknown: emblem mask F{f}')
            require(name not in emblems,f'unknown: duplicate emblem F{f}')
            mismatch = max(mismatch,err)
            emblems[name] = (x,y)
    dx,dy = register(f,screws)
    require(set(emblems)=={'star','ring'},f'unknown: missing emblem F{f}')
    remaining = set(studs)
    require(len(remaining)==len(studs)==8,f'unknown: stud count F{f}')
    features = []
    for key in ('star','ring'):
        x,y = emblems[key]
        # Size and attachment are independent of the intended placement or depth.
        for u,v in ((-100,0),(100,0),(0,-109),(0,164)):
            require((x+u,y+v) in remaining,f'unknown: stud geometry F{f}')
            remaining.remove((x+u,y+v))
        features.extend((x-dx,y-dy))
    return dx,dy,*features,mismatch


def measure(f,b,rgb):
    require(isinstance(rgb,np.ndarray) and rgb.shape==(1080,1920,3) and rgb.dtype==np.uint8,
            f'unknown: RGB raster F{f}')
    left,right = view(f,rgb[:,:960]),view(f,rgb[:,960:])
    # Keep both observed screen origins, then each identity's registered L/R pair.
    return (*left[:2],*right[:2],*left[2:4],*right[2:4],*left[4:6],*right[4:6],
            left[6],right[6])


def summarize(b,probes):
    try:
        p = np.asarray(probes,dtype=float)
    except (TypeError,ValueError) as exc:
        raise ValueError('unknown: malformed observations') from exc
    require(p.shape==(300,14) and np.isfinite(p).all() and np.all(p==np.rint(p))
            and np.all(abs(p[:,:4])<=(24,12,24,12)) and np.all((p[:,4:12]>=100)&(p[:,4:12]<=852))
            and np.all((p[:,12:]>=0)&(p[:,12:]<=65)),'unknown: incomplete or invalid observations')
    f = np.arange(300)
    t = f*np.pi/150
    step = np.rint(f*8/5)
    star = 24 if b['star']=='near' else -24
    traces = {}
    for key,k,x,y,target in [
            ('star',4,240+step,330-np.rint(f/3+30*np.sin(t)),star),
            ('ring',8,720-step,634+np.rint(f/4-22*np.cos(t)),-16)]:
        lx,ly,rx,ry = p[:,k:k+4].T
        depth = lx-rx
        for name,observed,wanted in [('vertical',ly-ry,0),('midpoint_x',(lx+rx)/2,x),
                                     ('midpoint_y',(ly+ry)/2,y),('disparity',depth,target)]:
            bad = np.flatnonzero(observed!=wanted)
            if len(bad):
                j = int(bad[0])
                raise ValueError(f'{key}_{name} F{j}: {observed[j]:g} px')
        raw = depth+p[:,0]-p[:,2]
        traces[key] = dict(disparity_px=int(depth[0]),raw_disparity_range_px=[int(raw.min()),int(raw.max())],
                           wrong_raw_sign_frames=int(np.sum(np.sign(raw)!=np.sign(depth))),
                           max_vertical_error_px=0,max_midpoint_error_px=0,max_disparity_error_px=0)
    return dict(library='opencv-python-headless '+VERSION,opencv=backend().__version__,
                star_brief=b['star'],frames=300,registered_views=600,screen_screws=2400,
                matched_pairs=600,emblems_checked=1200,studs_checked=4800,stud_span_px=[200,273],
                max_template_xor_px=int(p[:,12:].max()),template_xor_limits_px=dict(star=65,ring=35),
                sign_convention='left minus right, after screen translation',
                max_allowed_track_error_px=0,tracks=traces)


def mutate(b,mode):
    # Copy the registered upper sky window, not the raw half-panel coordinates.
    # F150: nominal star (480,280), ring (480,694). The left view starts at (-16,4).
    if mode in ('swap','blink'):
        when = 'between(n,148,152)' if mode=='swap' else 'eq(n,185)'
        filt = 'swaprect='+':'.join(map(str,WINDOW))+f":enable='{when}'"
    elif mode=='screw':
        filt = "drawbox=22:44:24:22:black:fill:enable='eq(n,150)'"
    else:
        x = 464+(12 if b['star']=='near' else -12)
        if mode=='cover':
            filt = f"drawbox={x-30}:254:60:60:black:fill:enable='eq(n,150)'"
        elif mode=='duplicate':
            filt = (f'split[base][src];[src]crop=60:60:426:668[ring];'
                    f"[base][ring]overlay={x-30}:254:enable='eq(n,150)':format=yuv420")
        else:
            raise ValueError('unknown control')
    filt += ',setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709'
    return ['-vf',filt,'-c:v','libx264','-threads','3','-preset','veryfast','-qp','0',
            '-pix_fmt','yuv420p','-r','60','-fps_mode','cfr']


def fault(b):
    return ('exchange only the star balloon between registered views on F148 to F152',
            'star_disparity F148:',mutate(b,'swap'))
