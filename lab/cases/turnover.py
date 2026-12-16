"""Read three printed wheels, two direction lamps and the crank from RGB."""
from functools import lru_cache
from importlib import metadata

import numpy as np

from lab.core import require

FORMAT = (1920, 1080, 300, False)
VERSION = '4.13.0.92'
EXTRA_INPUTS = ('lab/motion/requirements.txt', 'tools/turnover_pair.py')
WHEELS = ('hundreds', 'tens', 'units')
LIMITS = {'wrong_digit': 0, 'direction': 0, 'hub_px': .9, 'throw_px': .9,
          'angle_deg': .28, 'angle_step_deg': .35,
          'hundreds_px': .5, 'tens_px': .5, 'units_px': .5,
          'engagement_px': 2., 'wheel_step_px': .5}


@lru_cache(maxsize=1)
def backend():
    try:
        import cv2
        version = metadata.version('opencv-python-headless')
    except (ImportError, OSError, metadata.PackageNotFoundError) as exc:
        raise ValueError('unknown: install lab/motion/requirements.txt for Turnover') from exc
    require(version == VERSION and cv2.__version__ == '4.13.0',
            'unknown: Turnover requires opencv-python-headless ' + VERSION)
    return cv2


def validate(b):
    require(b.get('coupling') in ('together', 'cascade'), 'coupling must be together or cascade')


def keyframes(b):
    return [0, 69, 75, 81, 111, 219, 225, 299]


def crank(f, rgb):
    cv = backend()
    dial = rgb[352:736,1248:1632]
    xy = []
    for name, lo, hi, radius in (
            ('hub', (20,190,155), (132,255,250), 28),
            ('pin', (195,5,86), (255,116,171), 27)):
        mask = cv.inRange(dial, lo, hi)
        _, labels, stats, _ = cv.connectedComponentsWithStats(mask)
        ids = np.flatnonzero(stats[1:,4] > 25)+1
        why = f'unknown: hidden or ambiguous {name} F{f}'
        require(len(ids)==1, why)
        j = ids[0]
        x, y, w, h, area = stats[j]
        require(2*radius-3 <= min(w,h) <= max(w,h) <= 2*radius+4 and
                min(x,y)>0 and max(x+w,y+h)<384,why)
        a = np.uint8(labels[y:y+h,x:x+w]==j)
        cn = cv.findContours(a,cv.RETR_EXTERNAL,cv.CHAIN_APPROX_NONE)[0][0]
        (u,v), axes, _ = cv.fitEllipse(cn)
        require(min(axes) > 2*radius-3 and max(axes)<2*radius+3 and
                max(axes)-min(axes)<2 and area > .86*np.pi*radius**2,why)
        yy,xx=np.ogrid[:h,:w]
        dist = (xx-u)**2 + (yy-v)**2
        require(a[(dist>(radius-6)**2)&(dist<(radius-2)**2)].all(),why)
        xy.extend((x+u-191.5, y+v-191.5))
    return xy


def index(f, face):
    """Each drum carries the same pair of red and green registration dashes."""
    cv = backend()
    shifts = []
    why = f'unknown: incomplete or contradictory index F{f}'
    for pos in (22,218):
        patch = face[:,pos-14:pos+14]
        observed = []
        for row, lo, hi in ((160,(138,10,5),(254,107,94)), (440,(0,81,60),(72,193,160))):
            mask = cv.inRange(patch,lo,hi)
            _,_,stats,ctr = cv.connectedComponentsWithStats(mask)
            ids = np.flatnonzero(stats[1:,4] >= 12)+1
            require(len(ids)<=1,why)
            if not len(ids):
                continue
            j = ids[0]
            x,y,w,h,size = stats[j]
            if y<1 or y+h>319:
                continue
            require(18<=w<=22 and 12<=h<=16 and 235<=size<=302 and
                    abs(ctr[j,0]-13.5)<.55,why)
            # Chroma resolves which face, not the exact edge in a 4:2:0 file.
            # Recover all 14 stamp rows on luma in the central twelve columns.
            sy, ey = max(y-2,0), min(320,y+h+2)
            grey = cv.cvtColor(patch[sy:ey,8:20],cv.COLOR_RGB2GRAY)
            rows = np.flatnonzero(np.max(grey,axis=1)<152)+sy
            require(len(rows)==14 and rows[-1]-rows[0]==13,why)
            observed.append(int(row-rows[0]-7))
        require(observed and len(set(observed))==1,why)
        s = observed[0]
        # Both marks are required wherever the full stamp fits with margin.
        for row,lo,hi in ((160,(138,10,5),(254,107,94)), (440,(0,81,60),(72,193,160))):
            y = row-s
            if 9<=y<=311:
                require(cv.inRange(patch[y-5:y+5,6:22],lo,hi).all(),why)
        shifts.append(s)
    require(shifts[0]==shifts[1] and 0<=shifts[0]<=280,why)
    return shifts[0]


@lru_cache(maxsize=3)
def glyph_masks(digit):
    """Independent block-letter blueprints. Guard two pixels around ink edges."""
    cv = backend()
    yy,xx = np.mgrid[-140:140,-80:80]
    def octagon(x,y,width,height,corner):
        a, b = np.abs(xx-x), np.abs(yy-y)
        return (a<=width)&(b<=height)&(a+b<=width+height-corner)
    ink = octagon(0,0,68,102,25)
    if digit==0:
        ink &= ~octagon(0,0,26,66,8)
    elif digit==9:
        ink &= ~octagon(0,-39.5,26,26.5,8)
        ink &= ~((xx<=26)&(yy>=23)&(yy<=66))
    else:
        ink = ((xx>=-18)&(xx<=26)&(yy>=-102)&(yy<=102))
        ink &= (xx>=-5)|(yy>=-102+(-xx-5)*37/45)
        ink |= (xx>=-52)&(xx<=60)&(yy>=66)&(yy<=102)
        ink |= (xx>=-50)&(xx<=-18)&(yy>=-65-(xx+50)*37/45)&(yy<=-27-(xx+50)*.75)
    plane = ink.astype('uint8')*255
    guard = np.ones((5,5),np.uint8)
    return cv.erode(plane,guard), cv.dilate(plane,guard)


def print_error(f,face,shift,high):
    cv = backend()
    strip = face[:,40:200]
    why = f'unknown: obscured or unrecognised numeral F{f}'
    # Do not classify a black cover or a grey patch as printed navy.
    ambiguous = cv.inRange(strip,(0,0,0),(21,22,24))
    ambiguous |= cv.inRange(cv.absdiff(strip[:,:,0],strip[:,:,2]),0,10)
    interior = cv.erode(ambiguous,np.ones((7,7),np.uint8),
                        borderType=cv.BORDER_CONSTANT,borderValue=0)
    require(not cv.countNonZero(interior),why)
    ink = cv.inRange(cv.cvtColor(strip,cv.COLOR_RGB2GRAY),0,112)
    errors = 0
    for row,target in enumerate((0,1) if high else (9,0)):
        top = 20+row*280-shift
        sy, ey = max(0,top), min(320,top+280)
        if sy>=ey:
            continue
        section = ink[sy:ey]
        valid = []
        for digit in (0,1,9):
            low, high_mask = (m[sy-top:ey-top] for m in glyph_masks(digit))
            if not cv.countNonZero((low & ~section) | (section & ~high_mask)):
                valid.append(digit)
        require(valid,why)
        if target not in valid:
            # A recognisable but wrong glyph is a hard failure. A tiny,
            # clipped fragment cannot identify an arbitrary neighbouring digit.
            require(len(valid)==1,why)
            errors += 1
        if sy<=top+140<ey:
            require(len(valid)==1,why)
    return errors


def measure(f,b,rgb):
    require(rgb.shape==(1080,1920,3) and rgb.dtype==np.uint8,'unknown: RGB frame required')
    pivots = crank(f,rgb)
    lamp = []
    cv = backend()
    dy,dx = np.abs(np.mgrid[-17:18,-17:18])
    for sign,x in enumerate((1363,1517)):
        patch = rgb[249:284,x-17:x+18]
        # Test the strokes and the surrounding navy. A grey patch may match
        # the red channel of an unlit lamp without showing a sign at all.
        core = (dx<=10)&(dy<=2)
        gap = ((dx>14)|(dy>5)) & (dx**2+dy**2<=19**2)
        if sign:
            core |= (dy<=10)&(dx<=2)
            gap &= (dy>14)|(dx>5)
        on = cv.inRange(patch,(210,203,148),(255,255,224))[core].all()
        off = cv.inRange(patch,(95,57,56),(166,101,112))[core].all()
        dark = cv.inRange(patch,(0,16,34),(52,69,105))[gap].all()
        require(dark and (on or off), f'unknown: lamp F{f}')
        lamp.append(int(on))
    require(sum(lamp)==1,f'unknown: direction F{f}')
    positions, errors = [], []
    for n, cx in enumerate((464,744,1024)):
        face = rgb[384:704,cx-120:cx+120]
        shift = index(f,face)
        positions.append(shift)
        errors.append(print_error(f,face,shift,n==0))
    return np.array(pivots+lamp[1:]+positions+errors,dtype=float)


def transfer(b, deg):
    """Approved travel in pixels, for a given *measured* turn of the crank."""
    middle = np.array([180,180,180] if b['coupling']=='together' else [200,180,160])
    t = np.clip((deg[:,None]-middle)/72+.5,0,1)
    return 280*(3*t**2-2*t**3)


def reference(b):
    angles = 180-180*np.cos(np.arange(300)*np.pi/150)
    return angles,np.rint(transfer(b,angles))


def analyse(b, probes):
    try:
        p = np.asarray(probes,float)
    except (TypeError, ValueError) as exc:
        raise ValueError('unknown: bad samples') from exc
    require(p.shape==(300,11) and np.isfinite(p).all() and
            np.isin(p[:,4],[0,1]).all() and np.isin(p[:,8:],[0,1,2]).all() and
            (p[:,5:8]>=0).all() and (p[:,5:8]<=280).all() and
            (p[:,5:8]==np.round(p[:,5:8])).all(), 'unknown: invalid observations')
    x,y = (p[:,2:4]-p[:,:2]).T
    deg = np.degrees(np.unwrap(np.arctan2(x,-y)))
    target, positions = reference(b)
    def error_steps(a):
        return np.abs(a-np.roll(a,1,axis=0))
    residual = p[:,5:8]-positions
    return dict(wrong_digit=np.max(p[:,8:],axis=1), direction=np.abs(p[:,4]-(np.arange(300)<150)),
                hub_px=np.hypot(*p[:,:2].T),throw_px=np.abs(np.hypot(x,y)-143),
                angle_deg=np.abs(deg-target),angle_step_deg=error_steps(deg-target),
                **{k+'_px':np.abs(residual[:,i]) for i,k in enumerate(WHEELS)},
                engagement_px=np.max(np.abs(p[:,5:8]-transfer(b,deg)),axis=1),
                wheel_step_px=np.max(error_steps(residual),axis=1))


def travel(probes):
    p = np.asarray(probes)[:,5:8]
    mid = p>=140
    require(mid.any(axis=0).all(),'unknown: no crossing')
    return dict(centres_at_0_150_299=p[[0,150,299]].astype(int).tolist(),
                total_abs_travel_px=np.abs(np.diff(p,axis=0)).sum(axis=0).astype(int).tolist(),
                first_halfway_or_higher=mid.argmax(axis=0).tolist(),
                last_halfway_or_higher=(len(p)-1-mid[::-1].argmax(axis=0)).tolist())


def summarize(b,probes):
    e = analyse(b,probes)
    for k,limit in LIMITS.items():
        bad = np.flatnonzero(e[k]>limit)
        if bad.size:
            f = int(bad[0])
            raise ValueError(f'{k} F{f}: {e[k][f]:.4f} > {limit:g}')
    return dict(library='opencv-python-headless '+VERSION,opencv=backend().__version__,
                coupling=b['coupling'],crank_samples=300,wheel_samples=900,loop_step=True,
                order=list(WHEELS),limits=LIMITS,travel=travel(probes),
                maxima={k:round(float(v.max()),6) for k,v in e.items()},
                worst_frames={k:int(v.argmax()) for k,v in e.items()})


def mutate(b,mode):
    if mode in ('lead','borrow','crank'):
        y, w, h = 384,240,320
        if mode=='lead':
            x, offset = 344,12
            p = reference(b)[1][:,0]
            edit = np.flatnonzero(p[:128]!=p[offset:128+offset])
            start,end = int(edit[0]),int(edit[-1])
        elif mode=='borrow':
            x, offset, start, end = 904,1,225,225
        else:
            x, y, w, h = 1248,352,384,384
            offset, start, end = 1,225,225
        graph = (f"split[clean][copy];[copy]crop={w}:{h}:{x}:{y},trim=start_frame={offset},"
                 f"setpts=PTS-STARTPTS[early];[clean][early]overlay={x}:{y}:"
                 f"enable='between(n,{start},{end})':eof_action=pass:format=yuv420")
    else:
        graph = {'glyph': 'swaprect=160:320:384:384:664:384',
                 'cover': 'drawbox=390:470:110:90:black:fill',
                 'stamp': 'drawbox=354:524:24:40:black:fill',
                 'lamp': 'drawbox=1349:252:28:28:0x737373:fill',
                 'pin': 'drawbox=1400:362:80:84:black:fill'}[mode]
        graph += ":enable='eq(n,0)'"
    graph += ',setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709'
    return ['-vf',graph,'-c:v','libx264','-threads','3','-preset','veryfast','-qp','0',
            '-pix_fmt','yuv420p','-r','60','-fps_mode','cfr']


def fault(b):
    start = 54 if b['coupling']=='together' else 60
    return ('lead the hundreds by twelve frames on the way up only',
            f'hundreds_px F{start}:',mutate(b,'lead'))
