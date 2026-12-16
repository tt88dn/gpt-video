"""Recover ellipsoid radii only under two calibrated orthographic elevations."""
from functools import lru_cache
from importlib import metadata
from math import cos, dist, pi, sin, tau

import numpy as np
from lab.core import require

FORMAT = (1920,1080,240,False)
EXTRA_INPUTS = ('lab/motion/requirements.txt','tools/yolkdrop_pair.py')
VERSION = '4.13.0.92'
BOARDS = (496,1424)
REST = 154*136*126
ACCEPT = .0075
REJECT = .0125


@lru_cache(maxsize=1)
def backend():
    try:
        import cv2
        version = metadata.version('opencv-python-headless')
    except (ImportError, OSError, metadata.PackageNotFoundError) as exc:
        raise ValueError('unknown: install lab/motion/requirements.txt for Yolkdrop') from exc
    require(version==VERSION and cv2.__version__=='4.13.0',
            'unknown: Yolkdrop needs opencv-python-headless '+VERSION)
    return cv2


def validate(b):
    require(set(b)=={'id','width','height','frames','audio','fps','shape','views',
                     'scale','rest_radii','squash_height'}
            and b['shape']=='one axis-aligned ellipsoid'
            and b['views']=='synchronous front and right orthographic'
            and b['scale']=='one pixel per unit'
            and b['rest_radii']==[154,136,126] and all(type(x) is int for x in b['rest_radii'])
            and type(b['squash_height']) is int and b['squash_height'] in (65,82),
            'unknown: unsupported geometry, pairing or compression')


def keyframes(b):
    return [0,27,40,80,113,120,200,239]


def register(f,rgb,x):
    cv=backend()
    # The four fuchsia screws span 672 x 676 at the prescribed scale.
    pinmask=cv.inRange(rgb[180:920,x-366:x+366],(185,0,151),(255,118,255))
    _,_,st,c=cv.connectedComponentsWithStats(pinmask)
    dots=np.nonzero(st[1:,4]>70)[0]+1
    expected={(30,30),(30,706),(702,30),(702,706)}
    for j in dots:
        u,v=map(round,c[j])
        require((u,v) in expected and 407<=st[j,4]<=535,
                f'unknown: registration F{f}')
        expected.remove((u,v))
    require(not expected,f'unknown: registration F{f}')
    require(np.min(rgb[887:892,x-265:x+265,0])>130,f'unknown: platform F{f}')
    # Clocks are visible sync references, not a substitute for the outer edge.
    clock=cv.inRange(rgb[47:178,x-65:x+66],(30,196,150),(150,255,255))
    _,_,st,c=cv.connectedComponentsWithStats(clock)
    ii=np.nonzero(st[1:,4]>20)[0]+1
    target=(65+round(46*sin(tau*f/240)),65-round(46*cos(tau*f/240)))
    require(len(ii)==1 and 150<=st[ii[0],4]<=249 and dist(c[ii[0]],target)<.6,
            f'unknown: clock F{f}')


def silhouette(tile,k,f):
    """Use all outer pixel boundaries, never extrapolate a hidden axis."""
    cv=backend()
    bad=f'unknown: {"side" if k else "front"} silhouette F{f}'
    mask=cv.inRange(tile[:,:,0],149,255)
    contours,tree=cv.findContours(mask,cv.RETR_CCOMP,cv.CHAIN_APPROX_NONE)
    require(tree is not None,bad)
    ext=[i for i,c in enumerate(contours) if tree[0,i,3]<0 and cv.contourArea(c)>640]
    require(len(ext)==1,bad)
    idx=ext[0]
    outline=contours[idx]
    x0,y0,w,h=cv.boundingRect(outline)
    require(x0>1 and x0+w<tile.shape[1]-1 and y0>1 and 180<=w<=515 and 115<=h<=330,bad)
    # Fill only the external outline. Each pixel covers a unit square.
    solid=cv.drawContours(np.zeros_like(mask),[outline],0,255,-1)
    pad=np.pad(solid,1)
    iy,ix=np.nonzero(pad[1:,:]!=pad[:-1,:])
    jy,jx=np.nonzero(pad[:,1:]!=pad[:,:-1])
    points=np.column_stack((np.r_[ix-.5,jx],np.r_[iy,jy-.5])).astype(np.float32)
    ((u,v),(a,b),angle)=cv.fitEllipse(points)
    # Convert principal axes to horizontal and vertical support, even near a circle.
    cs,sn=cos(angle*pi/180),sin(angle*pi/180)
    rx=float(np.hypot(a*cs,b*sn)/2)
    ry=float(np.hypot(a*sn,b*cs)/2)
    xx=(points[:,0]-u)/rx
    yy=(points[:,1]-v)/ry
    # Use Euclidean distance to the *axis-aligned* boundary. Multiplying
    # normalized error by the major radius overstates errors at the crown.
    aligned=((u,v),(2*rx,2*ry),0.)
    foot=cv.getClosestEllipsePoints(aligned,points).reshape(-1,2)
    err=float(np.linalg.norm(foot-points,axis=1).max())
    sectors=np.histogram(np.arctan2(yy,xx),bins=96,range=(-pi,pi))[0]
    require(np.min(sectors)>=3 and err<2.0 and abs(v+ry-(y0+h))<1.1
            and abs(v-ry-y0)<1.1 and abs(u-rx-x0)<1.1 and abs(u+rx-(x0+w))<1.1,bad)
    # Require a recognisable face: two forward pupils or the single near one.
    holes=[]
    for i,c in enumerate(contours):
        if tree[0,i,3]!=idx or cv.contourArea(c)<17:
            continue
        x,y,m,n=cv.boundingRect(c)
        require(.14<m/rx<.26 and .18<n/ry<.34 and abs((y+n/2-v)/ry+.06)<.05,
                f'unknown: eye contour F{f}')
        holes.append((x+m/2-u)/rx)
    pattern=(.417,) if k else (-.385,.385)
    require(len(holes)==len(pattern) and all(abs(p-q)<.045 for p,q in zip(sorted(holes),pattern)),
            f'unknown: view identity F{f}')
    return tuple(round(t,6) for t in (u-268,v+212,rx,ry,err))


def measure(f,b,rgb):
    validate(b)
    require(isinstance(rgb,np.ndarray) and rgb.shape==(1080,1920,3) and rgb.dtype==np.uint8,
            f'unknown: raster F{f}')
    rows=[]
    for k,x in enumerate(BOARDS):
        register(f,rgb,x)
        rows.append(silhouette(rgb[212:886,x-268:x+268],k,f))
    require(max(abs(rows[0][i]-rows[1][i]) for i in (1,3))<.75,
            f'unknown: conflicting elevations F{f}')
    return tuple(rows)


def reading(f,b,row):
    require(isinstance(row,(list,tuple)) and len(row)==2 and
            all(isinstance(view,(list,tuple)) and len(view)==5 and
                all(type(t) in (int,float) and np.isfinite(t) for t in view)
                and min(view[2:4])>0 and 0<=view[-1]<2.0 for view in row)
            and max(abs(row[0][i]-row[1][i]) for i in (1,3))<.75,
            f'unknown: invalid elevations F{f}')
    (x,y,w,h,err),(z,t,d,g,other)=row
    # The gate never predicts d. The toy can look right from the front but
    # lose material in profile. The two vertical measurements must agree.
    height=(h+g)/2
    volume=w*height*d/REST
    # Check the performance separately, including clearance on both boards.
    i,offset=divmod(f,80)
    apex=min(offset,80-offset)
    if apex>=30:
        strength=(.68,1.,.82)[i]
        expected=136-(136-b['squash_height'])*strength*sin((apex-30)*pi/20)**2
        rise=0
    else:
        expected=136+21*sin(apex*pi/30)**2
        fall=apex/30
        rise=(344,273,339,308)[i+(offset>40)]*(1-3*fall**2+2*fall**3)
    return dict(volume_ratio=round(volume,8), change_pct=round(100*(volume-1),5),
                centre=max(abs(x),abs(z)), clearance=max(abs(v+r+rise-886) for v,r in ((y,h),(t,g))),
                height=max(abs(height-expected),abs(g-expected),abs(h-expected)),
                width=abs(w-154*(136/expected)**.61), residual=max(err,other),
                mismatch=max(abs(y-t),abs(h-g)))


def assess(b,rows):
    validate(b)
    require(len(rows)==240,'unknown: incomplete trace')
    result=dict(missing=[],boundary=[],over_limit=[],motion=[],
                peaks={k:0.0 for k in ('height','width','centre','clearance','residual','mismatch','change_pct')})
    for f,row in enumerate(rows):
        if row is None:
            result['missing'].append(f)
            continue
        obs=reading(f,b,row)
        for k in result['peaks']:
            result['peaks'][k]=max(result['peaks'][k],round(abs(obs[k]),6))
        if max(obs[k] for k in ('height','width','centre','clearance'))>.85:
            result['motion'].append(f)
        error=abs(obs['change_pct'])
        if error>100*REJECT:
            result['over_limit'].append(f)
        elif error>=100*ACCEPT:
            result['boundary'].append(f)
    return result


def summarize(b,rows):
    report=assess(b,rows)
    for k,why in (('over_limit','volume'),('motion','bounce')):
        if report[k]:
            raise ValueError(f'{why} F{report[k][0]}')
    require(not report['boundary'] and not report['missing'],'unknown: volume not established')
    return dict(library='opencv-python-headless '+VERSION,opencv=backend().__version__,
                silhouettes=480,registered_screws=1920,clock_hands=480,
                matched_frames=240,volume_tolerance_pct=[100*ACCEPT,100*REJECT],
                motion_limit_px=.85,peaks=report['peaks'],F120=reading(120,b,rows[120]))


def fault(b):
    # Centre a 20% horizontal enlargement on the side elevation only.
    vf=("split[stage][copy];[copy]crop=400:320:1224:566,scale=480:320:flags=bicubic[wide];"
        "[stage][wide]overlay=1184:566:enable='eq(n,120)',"
        "setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709")
    return ('inflate only the side elevation for one sample at F120','volume F120',
            ['-vf',vf,'-c:v','libx264','-threads','2','-preset','veryfast','-qp','0',
             '-pix_fmt','yuv420p','-r','60','-fps_mode','cfr'])
