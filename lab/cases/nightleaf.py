"""Separate the bird's printed silhouette from two observed moving apertures."""
from functools import lru_cache
from importlib import metadata

import numpy as np

from lab.core import require

FORMAT = (1920, 1080, 300, False)
VERSION = '4.13.0.92'
EXTRA_INPUTS = ('lab/motion/requirements.txt', 'tools/nightleaf_pair.py')
# x, y bounds within which the owl is the only warm ink.
X, Y, W, H = 732, 238, 456, 490
LIMITS = dict(leak=0, loss=0, pupil=0, edge_px=1.15, ring_px=1.15,
              radius_px=.70, edge_step_px=1.25, ring_step_px=1.25)


@lru_cache(maxsize=1)
def backend():
    try:
        import cv2
        version = metadata.version('opencv-python-headless')
    except (ImportError, OSError, metadata.PackageNotFoundError) as exc:
        raise ValueError('unknown: install lab/motion/requirements.txt for Nightleaf') from exc
    require(version == VERSION and cv2.__version__ == '4.13.0',
            'unknown: Nightleaf requires opencv-python-headless ' + VERSION)
    return cv2


def validate(b):
    require(type(b.get('radius')) is int and b['radius'] in (62, 78),
            'radius must be 62 or 78')


def keyframes(b):
    return [0, 54, 103, 130, 167, 214, 260, 299]


@lru_cache(maxsize=1)
def stencil():
    """Reference from the approved flat outline, not a frame of the rendered film."""
    cv = backend()
    raw = np.zeros((H, W), np.uint8)
    for u, v, a, b in [(0, 397, 191, 132), (0, 527, 174, 160),
                       (145, 543, 58, 112), (76, 685, 49, 25)]:
        for s in [-1, 1]:
            cv.ellipse(raw, (960+s*u-X, v-Y), (a, b), 0, 0, 360, 255, -1)
    for s in [-1, 1]:
        cv.fillConvexPoly(raw, np.int32([(960+s*u-X, v-Y)
                                        for u,v in [(81,324),(178,246),(173,394)]]), 255)
    return raw


@lru_cache(maxsize=1)
def pupils():
    """Exclude highlights and the antialiased outline from each plum eye."""
    cv = backend()
    masks = []
    for x in (872,1048):
        m = np.zeros((H,W),np.uint8)
        for u,v,r,colour in ((0,0,35,255), (13,-15,19,0), (-12,9,11,0)):
            cv.circle(m,(x+u-X,410+v-Y),r,colour,-1)
        masks.append(m)
    return masks


def apertures(f, rgb):
    """Read an uninterrupted leading edge, then two separately closed inner rims."""
    cv = backend()
    raw = cv.inRange(rgb[Y:Y+H], (0, 192, 181), (106, 255, 255))
    ink = cv.morphologyEx(raw,cv.MORPH_OPEN,np.ones((3,3),np.uint8))
    _, labels, stats, centers = cv.connectedComponentsWithStats(ink)
    ids = np.flatnonzero(stats[1:, 4] >= 16)+1
    reason = f'unknown: unreadable forest edge F{f}'
    rails = [i for i in ids if stats[i, 3] == H]
    require(len(rails) == 1, reason)
    i = rails[0]
    x, _, w, _, _ = stats[i]
    require(10 <= w <= 16 and 6 < x < 1300, reason)
    roi = ink[:, x:x+w]
    left = np.argmax(roi, axis=1) + x
    width = np.count_nonzero(roi, axis=1)
    require(np.ptp(left) <= 2 and width.min() >= 9 and width.max() <= 14 and
            roi[:, 2:-2].all(), reason)
    edge = np.median(left+(width-12.5)/2)
    rings = []
    for j in sorted((i for i in ids if i not in rails), key=lambda idx: centers[idx, 1]):
        x, y, w, h, _ = stats[j]
        why = f'unknown: interrupted or ambiguous cutout F{f}'
        require(134 <= min(w,h) <= max(w,h) <= 181 and abs(w-h)<=3 and
                min(x,y)>0 and x+w<1920 and y+h<H, why)
        tile = np.uint8(labels[y:y+h, x:x+w]==j)
        contours, tree = cv.findContours(tile, cv.RETR_CCOMP, cv.CHAIN_APPROX_NONE)
        require(tree is not None, why)
        k = [i for i,c in enumerate(contours) if tree[0,i,3]>=0 and cv.contourArea(c)>8]
        require(len(k)==1 and len(contours[k[0]])>280, why)
        centre, axes, _ = cv.fitEllipse(contours[k[0]])
        radius = sum(axes)/4-.9
        require(abs(axes[0]-axes[1]) < 2, why)
        yy, xx = np.ogrid[:h,:w]
        d = np.sqrt((xx-centre[0])**2+(yy-centre[1])**2)-radius
        require(tile[(d>3)&(d<7)].all() and not tile[(d < -2)|(d > 12)].any(),why)
        rings.extend([centre[0]+x, centre[1]+y+Y, radius])
    require(len(rings)==6, f'unknown: missing cutout F{f}')
    return np.array([edge]+rings, dtype=float)


def observe(f, rgb):
    """Measure warm ink on each side of the measured mask, without inferring hidden pose."""
    cv = backend()
    require(rgb.shape == (1080,1920,3) and rgb.dtype == np.uint8,
            'unknown: RGB picture required')
    geo = apertures(f,rgb)
    field = rgb[Y:Y+H, X:X+W]
    r,_,blue = cv.split(field)
    # Pale highlights survive as high red. Preserve dark plum with a separate
    # red-minus-blue test instead of confusing it with the blue-green slide.
    warm = cv.bitwise_or(cv.compare(r,146,cv.CMP_GT),
                         cv.compare(cv.subtract(r,blue),42,cv.CMP_GT))
    left, upper, lower = np.split(geo, [1,4])
    open_mask = np.zeros_like(warm)
    open_mask[:, :int(max(0,left[0]-X))] = 255
    for cx,cy,r in (upper, lower):
        cv.circle(open_mask, (round(cx-X),round(cy-Y)), round(r), 255, -1)
    should = cv.bitwise_and(stencil(),open_mask)
    band = cv.getStructuringElement(cv.MORPH_ELLIPSE,(9,9))
    # Keep a rasterization guard around each curve. Error counts are pixels
    # outside that guard, not an allowed percentage of the whole drawing.
    core = cv.bitwise_and(cv.erode(stencil(),band),cv.erode(open_mask,band))
    possible = cv.bitwise_and(cv.dilate(stencil(),band),cv.dilate(open_mask,band))
    unknown = f'unknown: unsupported or obscured ink F{f}'
    dark = cv.inRange(field, (0,0,0), (32,30,36))
    require(not cv.countNonZero(cv.erode(dark, np.ones((3,3),np.uint8))),unknown)
    # Do not promote a low-contrast patch midway between the two ink families.
    amb = cv.inRange(cv.absdiff(field[:,:,0],field[:,:,2]),0,10)
    require(not cv.countNonZero(cv.erode(amb, np.ones((5,5),np.uint8))),unknown)
    leak = cv.bitwise_and(warm,cv.bitwise_not(possible))
    loss = cv.bitwise_and(core,cv.bitwise_not(warm))
    def solid(m):
        return cv.countNonZero(cv.morphologyEx(m,cv.MORPH_OPEN,np.ones((3,3),np.uint8)))
    counts = [solid(leak),solid(loss)]+[cv.countNonZero(m) for m in (core,possible,should,warm)]
    moments = cv.moments(warm,binaryImage=True)
    # Only the confidently exposed part of each pupil can furnish a test.
    eyes = [cv.bitwise_and(core,m) for m in pupils()]
    plum = cv.inRange(field,(102,0,0),(214,85,102))
    pupil_counts = [cv.countNonZero(m) for m in eyes]
    missed = [solid(cv.bitwise_and(m,cv.bitwise_not(plum))) for m in eyes]
    return np.r_[geo,counts,moments['m10'],moments['m01'],pupil_counts,missed],warm



def measure(f,b,rgb):
    return observe(f,rgb)[0]


def reference(b):
    t = np.arange(300)
    def ramp(start,end):
        x=np.clip((t-start)/(end-start),0,1)
        return x*x*(3-2*x)
    lead = 1216-560*ramp(0,96)-504*ramp(110,167)+1064*ramp(167,300)
    return np.column_stack((lead,lead+216,t*0+410,t*0+b['radius'],
                            lead+392,t*0+598,t*0+b['radius']))


def analyse(b,probes):
    try:
        p = np.array(probes,float)
    except (TypeError,ValueError) as exc:
        raise ValueError('unknown: bad observations') from exc
    require(p.shape==(300,19) and np.isfinite(p).all() and np.all(p[:,7:]>=0) and
            np.all(p[:,9]<=p[:,11]) and np.all(p[:,11]<=p[:,10]) and
            np.all(p[:,10]<=W*H) and (p[:,12]<=W*H).all() and
            np.all(p[:,15:17]>=p[:,17:19]) and
            (p[:,15:17].sum(axis=1)<=p[:,9]).all() and
            (p[:,13]<=p[:,12]*(W-1)).all() and (p[:,14]<=p[:,12]*(H-1)).all() and
            (p[[0,299],9]>140000).all() and (p[[0,299],15:17]>2000).all(),
            'unknown: incomplete history')
    d = p[:,:7]-reference(b)
    s = d - np.roll(d,1,axis=0)
    def ring(z):
        return np.maximum(np.hypot(z[:,1],z[:,2]), np.hypot(z[:,4],z[:,5]))
    return dict(leak=p[:,7],loss=p[:,8],pupil=p[:,17:19].max(axis=1),edge_px=np.abs(d[:,0]),ring_px=ring(d),
                radius_px=np.abs(d[:,[3,6]]).max(axis=1),
                edge_step_px=np.abs(s[:,0]),ring_step_px=ring(s))


def summarize(b,probes):
    e = analyse(b,probes)
    for k,limit in LIMITS.items():
        wrong = np.flatnonzero(e[k]>limit)
        if wrong.size:
            f = int(wrong[0])
            raise ValueError(f'{k} F{f}: {e[k][f]:.4f} > {limit:g}')
    p = np.asarray(probes)
    covered = np.flatnonzero(p[:,10]==0)
    require(len(covered)>0 and (p[covered,12]==0).all(), 'unknown: no complete cover')
    require(np.all(p[:,12]>=p[:,9]) and np.all(p[:,12]<=p[:,10]),
            'unknown: inconsistent area')
    return dict(library='opencv-python-headless '+VERSION,opencv=backend().__version__,
                radius=b['radius'],apertures=len(p)*2,edges=len(p),loop_step=True,
                guard_px=4,min_patch_side_px=3,limits=LIMITS,
                frames_with_exposed_pupil_samples=[int(np.sum(p[:,i]>0)) for i in (15,16)],
                covered_absence_only=covered.tolist(),
                uncertain_sliver=np.flatnonzero((p[:,9]==0)&(p[:,10]>0)).tolist(),
                hidden_pose='NOT VERIFIED',visible_ink_at_peek_px=int(p[103,12]),
                maxima={k:round(float(v.max()),6) for k,v in e.items()},
                worst_frames={k:int(v.argmax()) for k,v in e.items()})


def mutate(b,mode):
    one = "enable='eq(n,103)'"
    if mode == 'swap':
        interval = "enable='between(n,101,105)'"
        graph = ','.join(f'swaprect=72:72:836:{y}:1012:{y}:{interval}' for y in [374,562])
    elif mode == 'edge':
        graph = 'drawbox=646:472:30:22:black:fill:'+one
    elif mode == 'rim':
        graph = 'drawbox=854:312:36:51:black:fill:'+one
    elif mode == 'veil':
        graph = 'drawbox=855:394:34:32:black:fill:'+one
    elif mode == 'eye':
        graph = 'drawbox=858:394:12:12:0xffac31:fill:'+one
    elif mode == 'loss':
        graph = 'drawbox=866:404:12:12:0x103b53:fill:'+one
    elif mode == 'leak':
        graph = "drawbox=866:404:12:12:0xffac31:fill:enable='eq(n,167)'"
    else:
        raise ValueError('unknown control')
    graph += ',setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709'
    return ['-vf',graph,'-c:v','libx264','-threads','3','-preset','veryfast','-qp','0',
            '-pix_fmt','yuv420p','-r','60','-fps_mode','cfr']


def fault(b):
    return ('exchange two equal squares of owl with the opposite paper F101-105',
            'leak F101:',mutate(b,'swap'))
