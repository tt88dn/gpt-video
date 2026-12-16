"""Daybeam: read the arm before consulting its timeline. Image y grows down."""
from functools import lru_cache
from importlib import metadata

import numpy as np

from lab.core import require

FORMAT = (1920, 1080, 300, False)
EXTRA_INPUTS = ('lab/motion/requirements.txt', 'tools/daybeam_pair.py')
VERSION = '4.13.0.92'
LIMITS = dict(wrong_side=0, base_px=.95, shade_px=.95, length_px=1.1, elbow_px=1.15,
              axis_px=1.25, stripe_mid_px=1.05, axis_deg=.20,
              pivot_step_px=1.25, axis_step_deg=.26)
# The three solid enamel centres and the inlaid stripes occupy distinct colours.
FEATURES = [('base', (24,78,198), (129,169,255)),
            ('elbow', (205,7,125), (255,107,228)),
            ('shade', (146,199,0), (229,255,88)),
            ('mint', (0,184,135), (68,255,227)),
            ('orange', (211,70,0), (255,150,61))]


@lru_cache(maxsize=1)
def backend():
    try:
        import cv2
        installed = metadata.version('opencv-python-headless')
    except (ImportError, OSError, metadata.PackageNotFoundError) as exc:
        raise ValueError('unknown: install lab/motion/requirements.txt for Daybeam') from exc
    require(installed == VERSION and cv2.__version__ == '4.13.0',
            'unknown: Daybeam needs opencv-python-headless '+VERSION)
    return cv2


def validate(b):
    require(b.get('elbow') in ('above','below'), 'elbow must be above or below')


def keyframes(b):
    return [0, 54, 75, 123, 150, 173, 225, 299]


def feature(rgb, f, name, low, high):
    cv = backend()
    mask = cv.inRange(rgb, low, high)
    _, labels, stats, centres = cv.connectedComponentsWithStats(mask, connectivity=8)
    ids = np.flatnonzero(stats[1:, cv.CC_STAT_AREA] >= 105)+1
    why = f'unknown: {name} hidden, cropped or ambiguous F{f}'
    require(len(ids) == 1, why)
    i = ids[0]
    x, y, w, h, area = stats[i]
    require(x>0 and y>0 and x+w<mask.shape[1] and y+h<mask.shape[0], why)
    region = labels[y:y+h, x:x+w] == i
    c = centres[i]
    if name in ('base','elbow','shade'):
        require(40<=w<=48 and 40<=h<=48 and 1310<=area<=1650, why)
        yx = np.ogrid[y:y+h, x:x+w]
        radius = np.hypot(yx[0]-c[1], yx[1]-c[0])
        require(region[radius<18].all() and not region[radius>24].any(), why)
        return [c]
    require(4350<=area<=6120, why)
    pts = cv.findNonZero(region.astype(np.uint8)).reshape(-1,2)
    # The endpoints, expected bend and other stripe never enter this fit.
    # A fat diagonal can gain unequal edge pixels during colour subsampling.
    # Use one vote per interior column rather than over-weighting a thick end.
    require(w>160, why)
    mid = region[:,20:-20]
    first = mid.argmax(axis=0)
    last = h-1-mid[::-1].argmax(axis=0)
    require(((last-first>=11) & (last-first<=27)).all(), why)
    spine = np.column_stack((np.arange(20,w-20),.5*(first+last))).astype(np.float32)
    dx,dy,cx,cy = cv.fitLine(spine, cv.DIST_L2, 0, .01, .01).ravel()
    d = np.array([dx,dy], float)
    if dx<0:
        d *= -1
    offset = pts-[cx,cy]
    n = d[::-1]*[-1,1]
    s = offset@d
    require(d[0]>.5 and 344<=np.ptp(s)<=360 and np.abs(offset@n).max()<10.5, why)
    # Reject a short hole or kink even when the least-squares line looks right.
    sample = np.arange(s.min()+5,s.max()-4,.75)
    u,v = np.rint(np.array([cx,cy])[:,None,None]+d[:,None,None]*sample[None,:,None]
                  +n[:,None,None]*np.arange(-4,5)).astype(int)
    require(u.min()>=0 and u.max()<w and v.min()>=0 and v.max()<h and region[v,u].all(), why)
    return [np.array([x+cx,y+cy])+.5*(s.min()+s.max())*d, d]


def measure(f,b,rgb):
    require(rgb.shape==(1080,1920,3) and rgb.dtype==np.uint8, 'unknown: Daybeam RGB required')
    field = rgb[24:920, 280:1430]
    p = np.vstack([feature(field, f, *item) for item in FEATURES])
    p[[0,1,2,3,5]] += [280,24]
    geometry(p[None], f)
    return p


def reference(b):
    # Positions in decoded pixel-centre coordinates. No renderer dependency.
    angle = np.arange(b['frames'])*np.pi/150
    left = 434.75+52*np.sin(angle)
    width = 780-138*np.cos(angle)
    height = np.sqrt(480**2-(width/2)**2)
    y = np.full(len(left),479.5)
    a = np.column_stack([left,y])
    e = np.column_stack([left+width/2, y+(-height if b['elbow']=='above' else height)])
    z = np.column_stack([left+width,y])
    return np.stack([a,e,z,(a+e)/2,(e-a)/480,(e+z)/2,(z-e)/480], axis=1)


def norm(v):
    return np.linalg.norm(v,axis=-1)


def cross(a,b):
    return a[...,0]*b[...,1]-a[...,1]*b[...,0]


def geometry(p, first=0):
    pivots = p[:,:3]
    links = np.diff(pivots, axis=1)
    span = p[:,2]-p[:,0]
    axes = p[:,[4,6]]
    points = p[:,[3,5]]
    require(np.allclose(norm(axes),1,atol=1e-5) and (axes[:,:,0]>.5).all()
            and (span[:,0]>300).all() and (norm(links)>100).all(),
            'unknown: unresolved axes or collapsed baseline')
    bend = cross(span,links[:,0])/norm(span)
    # Refuse to choose between almost coincident branches on either reading.
    ambiguous = np.flatnonzero((np.abs(bend)<35) | (np.abs(cross(axes[:,0],axes[:,1]))<.13))
    if len(ambiguous):
        raise ValueError(f'unknown: near-straight arm F{first+ambiguous[0]}')
    distance = np.maximum(np.abs(cross(axes,pivots[:,1:]-points)),
                          np.abs(cross(axes,pivots[:,:2]-points)))
    return dict(bend=bend, lengths=norm(links), registration=distance,
                centres=norm(points-(pivots[:,1:]+pivots[:,:2])/2),
                angles=np.degrees(np.arctan2(axes[:,:,1],axes[:,:,0])))


def diagnostics(b,probes):
    try:
        p = np.asarray(probes,dtype=float)
    except (ValueError,TypeError) as exc:
        raise ValueError('unknown: incomplete observations') from exc
    require(p.shape==(b['frames'],7,2) and np.isfinite(p).all(),
            'unknown: missing or nonfinite observations')
    positions = p[:,[0,1,2,3,5]]
    require((positions>0).all() and (positions<[1920,1080]).all(),
            'unknown: offscreen observations')
    target = reference(b)
    g = geometry(p)
    # Compare signed vectors before taking magnitudes. F0 follows F299.
    residual = p[:,:3]-target[:,:3]
    steps = norm(residual-np.roll(residual,1,axis=0))
    degrees = g['angles']-geometry(target)['angles']
    turns = degrees-np.roll(degrees,1,axis=0)
    bad_side = (g['bend']>0) != (b['elbow']=='below')
    return dict(wrong_side=bad_side.astype(int),
                base_px=norm(residual[:,0]), shade_px=norm(residual[:,2]),
                length_px=np.abs(g['lengths']-480).max(axis=1), elbow_px=norm(residual[:,1]),
                axis_px=g['registration'].max(axis=1), stripe_mid_px=g['centres'].max(axis=1),
                axis_deg=np.abs(degrees).max(axis=1), pivot_step_px=steps.max(axis=1),
                axis_step_deg=np.abs(turns).max(axis=1))


def summarize(b,probes):
    errors = diagnostics(b,probes)
    for key,limit in LIMITS.items():
        bad = np.flatnonzero(errors[key]>limit)
        if len(bad):
            f = int(bad[0])
            raise ValueError(f'{key} F{f}: {errors[key][f]:.5f} > {limit:g}')
    g = geometry(np.asarray(probes))
    n = len(probes)
    return dict(library='opencv-python-headless '+VERSION, opencv=backend().__version__,
                pivots=n*3, link_axes=n*2, lengths=n*2, elbow=b['elbow'], signed_bends=n,
                pivot_steps=n*3, axis_steps=n*2, loop_step=True, limits=LIMITS,
                signed_height_range_px=np.round([g['bend'].min(),g['bend'].max()],5).tolist(),
                per_link_length_range_px=np.round([g['lengths'].min(0),g['lengths'].max(0)],5).T.tolist(),
                maxima={k:round(float(v.max()),6) for k,v in errors.items()},
                worst_frames={k:int(v.argmax()) for k,v in errors.items()})


def mutate(b,mode):
    if mode=='reflect':
        # During the turn this panel covers only the bend and both inlays.
        # Flip about the centre of rows 479 and 480 on the 4:2:0 grid.
        graph=("split[a][b];[b]crop=852:444:468:258,vflip[c];"
               "[a][c]overlay=468:258:enable='between(n,148,152)'")
    elif mode=='stripe':
        top = 320 if b['elbow']=='above' else 468
        graph=(f'split[a][b];[b]crop=356:172:486:{top}[c];'
               f"[a][c]overlay=486:{top+4}:enable='eq(n,150)'")
    else:
        require(mode in ('elbow','mint','orange'), 'bad control mode')
        x,y = reference(b)[150,{'elbow':1,'mint':3,'orange':5}[mode]]
        graph=f"drawbox={round(x)-28}:{round(y)-28}:56:56:black:fill:enable='eq(n,150)'"
    graph+=',setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709'
    return ['-vf',graph,'-c:v','libx264','-threads','3','-preset','veryfast','-qp','0',
            '-pix_fmt','yuv420p','-r','60','-fps_mode','cfr']


def fault(b):
    return ('reflect the elbow and both stripes at F148-152; keep the ends fixed',
            'wrong_side F148:', mutate(b,'reflect'))
