"""Register the cloth first, then measure the ink without fitting it away."""
from functools import lru_cache
from importlib import metadata
from math import sin, cos, pi, radians

import numpy as np

from lab.core import require

FORMAT=(1920,1080,300,False)
EXTRA_INPUTS=('lab/motion/requirements.txt','tools/inkfold_pair.py')
VERSION='4.13.0.92'
LIMITS={'path_px':1.25,'ink_units':2.0}
TRIM=np.float32([(48,48),(592,48),(592,712),(48,712)])
CHECK=np.float32([(320,86),(320,674)])
INK=np.float32([[(455,356),(225,361)],[(185,356),(415,361)]])


@lru_cache(maxsize=1)
def backend():
    try:
        import cv2
        version=metadata.version('opencv-python-headless')
    except (ImportError,OSError,metadata.PackageNotFoundError) as exc:
        raise ValueError('unknown: install lab/motion/requirements.txt for Inkfold') from exc
    require(version==VERSION and cv2.__version__=='4.13.0',
            'unknown: Inkfold requires opencv-python-headless '+VERSION)
    return cv2


def validate(b):
    for key,lo,hi in [('travel_px',96,160),('fold_degrees',36,46)]:
        require(type(b.get(key)) is int and lo<=b[key]<=hi,
                f'{key} must be an integer in {lo}..{hi}')


def keyframes(b):
    return [0,54,102,150,172,207,254,299]


def expected(f,b,face,uv):
    # The brief prescribes a hinge path, not a substitute for observed trim.
    u=f/299
    a=radians([6+(b['fold_degrees']-6)*sin(pi*u)**2,
               8+(b['fold_degrees']-15)*sin(pi*u-.36)**2][face])
    xx,yy=np.asarray(uv,dtype=float).T
    signed=xx-(640 if face==0 else 0)
    div=1+np.abs(signed)*sin(a)/2900
    return np.column_stack((960+b['travel_px']*(u-.5)+signed*cos(a)/div,
                            540+21*sin(2*pi*u)+(yy-380)/div))


def spots(f,rgb,lo,hi,n,which):
    cv=backend()
    mask=cv.inRange(rgb[132:948,186:1734],lo,hi)
    _,_,stats,centres=cv.connectedComponentsWithStats(mask,connectivity=8)
    found=np.flatnonzero(stats[1:,cv.CC_STAT_AREA]>86)+1
    require(len(found)==n,f'unknown: {which} hidden or ambiguous F{f}')
    pos=centres[found]+np.array([186.,132.])
    return pos,stats[found]


def project(f,pts,H):
    require(np.isfinite(H).all() and np.isfinite(pts).all(),
            f'unknown: nonfinite calibration F{f}')
    m=backend().perspectiveTransform(np.float64(pts).reshape(1,-1,2),H)[0]
    require(np.isfinite(m).all(),f'unknown: invalid projection F{f}')
    return m


def lens(f,points,witness):
    cv=backend()
    x=np.float32(points)
    require(x.shape==(4,2) and np.isfinite(x).all() and
            cv.isContourConvex(x) and cv.contourArea(x,oriented=True)>133000,
            f'unknown: degenerate face F{f}')
    # Inspect the normalized fit, not a raw matrix with large pixel offsets.
    centered=(x-x.mean(axis=0))/600
    H=cv.getPerspectiveTransform(centered,(TRIM-[320,380]).astype('float32')/600)
    require(np.linalg.cond(H)<3 and np.all(centered@H[2,:2]+H[2,2]>.70),
            f'unknown: unstable face F{f}')
    to_uv=cv.getPerspectiveTransform(x,TRIM)
    residual=float(np.linalg.norm(project(f,witness,to_uv)-CHECK,axis=1).max())
    require(residual<=2.1,f'unknown: held-out stitches inconsistent F{f}')
    return to_uv,residual


def check_size(f,pts,stats,H,radius,tag):
    # Area and extents are checked after normalizing for local foreshortening.
    x,y,w,h,area=stats.T
    centre=project(f,pts,H)
    L=project(f,np.column_stack((x+186-.5,pts[:,1])),H)
    R=project(f,np.column_stack((x+w+186-.5,pts[:,1])),H)
    T=project(f,np.column_stack((pts[:,0],y+132-.5)),H)
    B=project(f,np.column_stack((pts[:,0],y+h+132-.5)),H)
    radii=np.stack([np.linalg.norm(a-centre,axis=1) for a in (L,R,T,B)])
    require(np.all(abs(radii-radius)<=3.2) and np.all((area/(w*h)>.66)&(area/(w*h)<.89)),
            f'unknown: incomplete {tag} F{f}')


def measure(f,b,rgb):
    require(rgb.shape==(1080,1920,3) and rgb.dtype==np.uint8,'unknown: raster format')
    trim,ts=spots(f,rgb,(192,182,0),(255,255,86),8,'trim')
    check,cs=spots(f,rgb,(100,43,181),(201,145,255),4,'stitch')
    planes=[]
    for j in range(2):
        # The two adjacent corners at the hinge are distinct physical studs.
        idx=np.argsort(trim[:,0])[4*j:4*j+4]
        left,right=[k[np.argsort(trim[k,1])] for k in (idx[:2],idx[2:])]
        idx=np.r_[left[0],right[0],right[1],left[1]]
        xy=trim[idx]
        k=np.argsort(check[:,0])[2*j:2*j+2]
        k=k[np.argsort(check[k,1])]
        H,hold=lens(f,xy,check[k])
        check_size(f,xy,ts[idx],H,16,'trim')
        check_size(f,check[k],cs[k],H,13,'stitch')
        planes.append((H,hold,xy))
    # Print centres are never correspondences in either fit.
    eyes,es=spots(f,rgb,(0,188,138),(70,255,245),2,'eye')
    seals,ss=spots(f,rgb,(185,19,132),(255,105,198),2,'seal')
    result=[]
    for j,(H,hold,xy) in enumerate(planes):
        ei,si=np.argsort(eyes[:,0])[j],np.argsort(seals[:,0])[j]
        ink=np.array([eyes[ei],seals[si]])
        check_size(f,ink,np.stack([es[ei],ss[si]]),H,14,'printed spot')
        recovered=project(f,ink,H)
        require(np.all((recovered>10)&(recovered<[630,750])),
                f'unknown: print outside face F{f}')
        result.append(dict(trim=xy,held=hold,ink=ink,uv=recovered))
    return result


def diagnostics(b,probes):
    require(len(probes)==b['frames'],'unknown: incomplete history')
    observed=np.asarray([[p['trim'] for p in frame] for frame in probes])
    targets=np.asarray([[expected(f,b,i,TRIM) for i in range(2)] for f in range(len(probes))])
    uv=np.asarray([[p['uv'] for p in frame] for frame in probes])
    hold=np.asarray([[p['held'] for p in frame] for frame in probes])
    require(observed.shape==targets.shape and uv.shape==(b['frames'],2,2,2)
            and hold.shape==(b['frames'],2) and np.all((hold>=0)&(hold<=2.1))
            and np.isfinite(uv).all() and np.isfinite(observed).all(),'unknown: invalid face data')
    return dict(path_px=np.linalg.norm(observed-targets,axis=3).max(axis=(1,2)),
                ink_units=np.linalg.norm(uv-INK,axis=3).max(axis=(1,2)))


def summarize(b,probes):
    errors=diagnostics(b,probes)
    for name,limit in LIMITS.items():
        misses=np.flatnonzero(errors[name]>limit)
        if len(misses):
            f=int(misses[0])
            raise ValueError(f'{name} F{f}: {errors[name][f]:.3f} > {limit:g}')
    n=len(probes)
    widths=np.asarray([[p['trim'][1,0]-p['trim'][0,0] for p in row] for row in probes])
    return dict(library='opencv-python-headless '+VERSION,opencv=backend().__version__,
                fitted_planes=2*n,corner_observations=8*n,held_out_stitches=4*n,
                print_observations=4*n,held_out_limit_units=2.1,
                max_held_out_units=round(max(p['held'] for row in probes for p in row),5),
                top_stud_span_range_px=np.round([widths.min(axis=0),widths.max(axis=0)],3).tolist(),
                limits=LIMITS,maxima={k:round(float(v.max()),5) for k,v in errors.items()},
                worst_frames={k:int(v.argmax()) for k,v in errors.items()})


def mutate(b,mode):
    if mode=='slip':
        # Move two bounded fields by equal and opposite *screen* distances.
        # Keep the edge stitching, camera and all medal centres untouched.
        windows=[]
        for i in range(2):
            uv=np.float32([[96,380],[571,380]])
            if i:
                uv[:,0]=640-uv[:,0]
            x1,x2=np.sort(expected(150,b,i,uv)[:,0])
            windows.append((round(x1/2)*2,round(x2/2)*2))
        (xl,xm),(xn,xr)=windows
        enable="enable='between(n,148,152)'"
        graph=("[0:v]split=3[base][l][r];"
               f"[l]crop={xm-xl}:456:{xl}:312,pad={xm-xl+12}:456:0:0:color=0x142442[left];"
               f"[r]crop={xr-xn}:456:{xn}:312,pad={xr-xn+12}:456:12:0:color=0x142442[right];"
               f"[base][left]overlay={xl-12}:312:{enable}[one];"
               f"[one][right]overlay={xn}:312:{enable},")
    elif mode=='creep':
        x,y=np.rint(expected(150,b,0,CHECK[:1])[0]/2).astype(int)*2
        graph=("[0:v]split[base][part];"
               f"[part]crop=46:50:{x-22}:{y-24},pad=54:50:8:0:color=0x142442[move];"
               f"[base][move]overlay={x-22}:{y-24}:enable='eq(n,150)',")
    else:
        require(mode in ('eye','stitch'),'invalid control')
        target=INK[0,:1] if mode=='eye' else CHECK[:1]
        x,y=np.rint(expected(150,b,0,target)[0]).astype(int)
        graph=f"[0:v]drawbox=x={x-24}:y={y-24}:w=48:h=48:color=black:t=fill:enable='eq(n,150)',"
    graph+='setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709'
    return ['-filter_complex_threads','2','-filter_complex',graph,'-c:v','libx264',
            '-threads','3','-preset','veryfast','-qp','0','-pix_fmt','yuv420p',
            '-r','60','-fps_mode','cfr']


def fault(b):
    return ('separate both printed motifs by 12 px per side at F148-152',
            'ink_units F148:',mutate(b,'slip'))
