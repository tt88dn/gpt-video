"""Recover each cabin independently of the two window edges used to judge focus."""
from functools import lru_cache
from importlib import metadata
from statistics import NormalDist

import numpy as np

from lab.core import require

FORMAT=(1920,1080,300,False)
EXTRA_INPUTS=('lab/motion/requirements.txt','tools/crosslight_pair.py')
VERSION='4.13.0.92'
LIMITS={'path_px':1.25,'focus_sigma_px':.65,'subject_sigma_px':.40,'cross_gap_px':.25}
NAMES=('coral','jade')
# The ESF of a Gaussian-blurred step is its CDF; for an ideal step this
# converts each symmetric quantile span to sigma in pixels.
QUANTILES=(.10,.15,.20,.25)
FACTORS=np.array([2*NormalDist().inv_cdf(1-q) for q in QUANTILES])


@lru_cache(maxsize=1)
def backend():
    try:
        import cv2
        version=metadata.version('opencv-python-headless')
    except (ImportError,OSError,metadata.PackageNotFoundError) as exc:
        raise ValueError('unknown: install lab/motion/requirements.txt for Crosslight') from exc
    require(version==VERSION and cv2.__version__=='4.13.0',
            'unknown: Crosslight requires opencv-python-headless '+VERSION)
    return cv2


def validate(b):
    require(b.get('first') in NAMES,'first must be coral or jade')
    for key,lo,hi in [('cross_at',138,162),('half_pull',54,74)]:
        require(type(b.get(key)) is int and lo<=b[key]<=hi,
                f'{key} must be an integer in {lo}..{hi}')


def keyframes(b):
    c,h=b['cross_at'],b['half_pull']
    return [0,50,c-h,c-h//2,c,c+h//2,c+h,299]


def path(f):
    return np.array([(296+1.1*f,381+.34*f),(1624-1.3*f,727-.40*f)])


def target(f,b):
    u=np.clip(.5+(f-b['cross_at'])/(2*b['half_pull']),0.,1.)
    t=u*u*(3-2*u)
    pair=np.array([.95+7.05*t,8.-7.05*t])
    return pair if b['first']=='coral' else pair[::-1]


def lamp(f,rgb,j):
    cv=backend()
    lo,hi=[((0,174,132),(75,255,235)),((160,0,151),(255,95,255))][j]
    left=960*j
    mask=cv.inRange(rgb[380:960,left:left+960],lo,hi)
    _,_,stats,centres=cv.connectedComponentsWithStats(mask,connectivity=8)
    ids=np.flatnonzero(stats[1:,cv.CC_STAT_AREA]>125)+1
    msg=f'unknown: {NAMES[j]} lamp hidden or ambiguous F{f}'
    require(len(ids)==1,msg)
    i=ids[0]
    x,y,w,h,area=stats[i]
    require(45<=min(w,h) and max(w,h)<=57 and abs(w-h)<=5 and
            .72<area/(w*h)<.86 and 1780<area<2400,msg)
    return centres[i]+[left,380-113]


def spread(f,profiles):
    # 57 samples per stripe, outward through the glass. Estimate the two
    # plateaus locally, not by assuming all high-contrast features are edges.
    p=np.asarray(profiles,dtype=float)
    msg=f'unknown: window edge incomplete or ambiguous F{f}'
    require(p.ndim==2 and p.shape[1]==57 and np.isfinite(p).all(),msg)
    lo,hi=p[:,:4].mean(1),p[:,-4:].mean(1)
    require(np.all((lo>22)&(lo<55)&(hi>211)&(hi<249)),msg)
    e=(p-lo[:,None])/(hi-lo)[:,None]
    require(np.all(np.diff(e,axis=1)>-.07) and np.all((e>-.08)&(e<1.08)),msg)

    def crossing(v):
        over=e>=v
        require(np.all(~over[:,0]&over[:,-1]) and
                np.all(np.count_nonzero(np.diff(over,axis=1),axis=1)==1),msg)
        i=over.argmax(axis=1)
        rows=np.arange(len(i))
        a,c=e[rows,i-1],e[rows,i]
        return i-1+(v-a)/(c-a)

    require(np.all(abs(crossing(.5)-28)<2.8),msg)
    # A single codec plateau can bias one tail crossing. Average four
    # independently normalised spans, preserving every local stripe.
    spans=np.array([crossing(1-q)-crossing(q) for q in QUANTILES])
    return (spans/FACTORS[:,None]).mean(axis=0)


def calibrate():
    # Fractional step positions, generated separately from the artist's
    # textures, pass through a Gaussian filter and the same crossing reader.
    cv=backend()
    steps=[.95,1.5,2.,3.,4.,4.475,5.,6.,7.,8.]
    phases=np.arange(-.5,.51,.25)[:,None]
    signal=38.+194.*np.clip(np.arange(-65,66)[None,:]+.5-phases,0.,1.)
    ladder=[]
    for sigma in steps:
        plane=cv.GaussianBlur(signal,(81,1),sigmaX=sigma)
        ladder.append(spread('calibration',np.rint(plane[:,37:94])))
    ladder=np.asarray(ladder)
    max_error=float(np.max(abs(ladder-np.array(steps)[:,None])))
    require(np.all(np.diff(ladder,axis=0)>0) and max_error<.25,
            'unknown: synthetic blur ladder failed')
    return dict(sigma_px=steps,phases_px=phases[:,0].tolist(),
                recovered_mean_sigma_px=np.round(ladder.mean(axis=1),5).tolist(),
                worst_error_px=round(max_error,5))


def measure(f,b,rgb):
    require(rgb.shape==(1080,1920,3) and rgb.dtype==np.uint8,'unknown: raster format')
    pos=np.array([lamp(f,rgb,j) for j in range(2)])
    strips=[]
    for x,y in np.rint(pos).astype(int):
        require(68<=x<1852 and 74<=y<1080,f'unknown: clipped window F{f}')
        tile=backend().cvtColor(rgb[y-74:y-14,x-66:x+67],backend().COLOR_RGB2GRAY)
        for face in (tile[:,56::-1],tile[:,76:]):
            # Do not average across the length of the whole edge.
            rows=face.reshape(3,20,57)
            require(np.max(np.ptp(rows,axis=1))<32,f'unknown: obstructed stripe F{f}')
            strips.extend(rows.mean(axis=1))
    return pos,spread(f,strips).reshape(2,2,3)


def diagnostics(b,probes):
    n=b['frames']
    require(len(probes)==n,'unknown: incomplete history')
    try:
        pos=np.asarray([row[0] for row in probes],dtype=float)
        obs=np.asarray([row[1] for row in probes],dtype=float)
    except (IndexError,TypeError,ValueError) as exc:
        raise ValueError('unknown: incomplete measurements') from exc
    require(pos.shape==(n,2,2) and obs.shape==(n,2,2,3) and
            np.isfinite(pos).all() and np.isfinite(obs).all() and np.all(obs>0),
            'unknown: invalid measurements')
    locations=np.array([path(f) for f in range(n)])
    expected=np.array([target(f,b) for f in range(n)])
    means=obs.mean(axis=(2,3))
    gap=np.zeros(n)
    c=b['cross_at']
    gap[c]=abs(means[c,0]-means[c,1])
    return dict(path_px=np.linalg.norm(pos-locations,axis=2).max(axis=1),
                focus_sigma_px=abs(obs-expected[:,:,None,None]).max(axis=(1,2,3)),
                subject_sigma_px=abs(means-expected).max(axis=1),cross_gap_px=gap)


def summarize(b,probes):
    errors=diagnostics(b,probes)
    for name,limit in LIMITS.items():
        misses=np.flatnonzero(errors[name]>limit)
        if len(misses):
            f=int(misses[0])
            raise ValueError(f'{name} F{f}: {errors[name][f]:.3f} > {limit:g}')
    n=len(probes)
    obs=np.asarray([row[1] for row in probes]).mean(axis=(2,3))
    return dict(library='opencv-python-headless '+VERSION,opencv=backend().__version__,
                calibration=calibrate(),lamps=2*n,edges=4*n,profiles=12*n,
                lower_quantiles=list(QUANTILES),sigma_divisors=np.round(FACTORS,8).tolist(),
                subjects=list(NAMES),mean_sigma_px={str(f):np.round(obs[f],5).tolist()
                                                    for f in keyframes(b)},
                limits=LIMITS,maxima={k:round(float(v.max()),5) for k,v in errors.items()},
                worst_frames={k:int(v.argmax()) for k,v in errors.items()})


def windows(f):
    return (np.rint(path(f)/2).astype(int)*2)-[184,130]


def mutate(b,mode):
    if mode=='swap':
        parts=[]
        for f in range(48,53):
            (x,y),(u,v)=windows(f)
            parts.append(f"swaprect=368:186:{x}:{y}:{u}:{v}:enable='eq(n,{f})'")
        graph=','.join(parts)
    else:
        require(mode in ('lamp','edge'),'invalid control')
        f=b['cross_at']
        x,y=np.rint(path(f)[0]).astype(int)
        box=(x-40,y+73,80,80) if mode=='lamp' else (x+14,y-74,48,21)
        graph="drawbox=%d:%d:%d:%d:black:fill:enable='eq(n,%d)'"%(*box,f)
    graph+=',setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709'
    return ['-vf',graph,'-c:v','libx264','-threads','3','-preset','veryfast','-qp','0',
            '-pix_fmt','yuv420p','-r','60','-fps_mode','cfr']


def fault(b):
    return ('exchange only the glass panels at F48-52','focus_sigma_px F48:',mutate(b,'swap'))
