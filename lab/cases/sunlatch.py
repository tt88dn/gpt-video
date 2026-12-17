"""A two-stop memory test. Never recover a missing input from its output."""
from functools import lru_cache
from importlib import metadata
from math import atan2, degrees, hypot, isfinite, sin, tau
from typing import NamedTuple

import numpy as np

from lab.core import require

FORMAT = (1920, 1080, 288, False)
EXTRA_INPUTS = ('lab/motion/requirements.txt', 'tools/sunlatch_pair.py')
VERSION = '4.13.0.92'
# A triangular velocity kernel, in pixels per exposure. Its integral is 126.
WEIGHTS = tuple(3*min(i, 13-i) for i in range(1, 13))
GUARD = .60
LIMITS = {'needle_deg': (.30, .60), 'stops_deg': (.30, .60),
          'axis_px': (.65, 1.25), 'crown_px': (.85, 1.5), 'opening_px': (.65, 1.25)}
KEYS = {
    'axis': ((220, 0, 50), (255, 78, 120)),
    'blue': ((0, 42, 218), (113, 130, 255)),
    'lower': ((0, 200, 205), (75, 255, 255)),
    'upper': ((230, 195, 0), (255, 247, 49)),
    'bolt': ((140, 210, 0), (202, 255, 78)),
    'crown': ((216, 0, 40), (255, 72, 111)),
}


@lru_cache(maxsize=1)
def backend():
    try:
        import cv2
        dist = metadata.version('opencv-python-headless')
    except (ImportError, OSError, metadata.PackageNotFoundError) as exc:
        raise ValueError('unknown: install lab/motion/requirements.txt for Sunlatch') from exc
    require(dist == VERSION and cv2.__version__ == '4.13.0', 'unknown: untested OpenCV')
    return cv2


def validate(b):
    fixed = dict(width=1920, height=1080, frames=288, fps=60, period_frames=144,
                 travel_px=126, travel_frames=12)
    require(isinstance(b, dict) and set(b) == set(fixed) | {
        'id', 'view', 'audio', 'controller', 'stops_deg', 'initial'}
        and b['id'] == 'sunlatch' and b['view'] == 'front' and b['audio'] is False
        and all(type(b[k]) is int and b[k] == v for k, v in fixed.items()),
        'unknown: view, timing or missing declaration')
    require(b['controller'] in ('two-stop', 'midpoint') and b['initial'] == 'closed',
            'unknown: declare the controller and the initial closed rest')
    require(b['stops_deg'] == [-30, 30] and all(type(v) is int for v in b['stops_deg']),
            'unknown: declare both calibrated stops')


def keyframes(b):
    return [0, 19, 26, 68, 92, 287]


class Reading(NamedTuple):
    frame: int
    axis: tuple | None
    needle: float | None
    lower: float | None
    upper: float | None
    latch: bool | None
    opening: int | None
    crown: tuple | None


def key(roi, name, radius, offset):
    cv = backend()
    mask = cv.inRange(roi, *KEYS[name])
    n, ids, stats, centres = cv.connectedComponentsWithStats(mask)
    parts = [j for j in range(1, n) if stats[j, cv.CC_STAT_AREA] > 12]
    if len(parts) != 1:
        return None
    j = parts[0]
    x, y, w, h, area = (int(i) for i in stats[j])
    u, v = centres[j]
    if min(x, y, roi.shape[0]-y-h, roi.shape[1]-x-w) < 4:
        return None
    component = (ids[y:y+h, x:x+w] == j).astype('uint8')
    if name == 'bolt':
        if not (39 <= w <= 44 and 39 <= h <= 44 and 1520 < area < 1830
                and component[4:-4, 4:-4].all()):
            return None
        # A green square by itself is not a latch. The four brass shoulders move with it.
        cx, cy = round(u), round(v)
        samples = [roi[cy+dy, cx+dx] for i in (-1, 1) for d in (-9, 9)
                   for dx, dy in [(30*i, d), (d, 30*i)]]
        if not all(r > 163 and g > 91 and b < 185 for r, g, b in samples):
            return None
    else:
        edges, _ = cv.findContours(component, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_NONE)
        if len(edges) != 1 or len(edges[0]) < 65:
            return None
        (a, b), (w1, h1), _ = cv.fitEllipse(edges[0])
        yy, xx = np.indices(component.shape)
        d = np.hypot(xx-a, yy-b)
        if not (hypot(x+a-u, y+b-v) < .55 and
                max(abs(w1/2-radius), abs(h1/2-radius)) < 1.75 and
                component[d < radius-3].all() and not component[d > radius+2].any()):
            return None
    return float(u+offset[0]+.25), float(v+offset[1]+.25)


def angle(axis, dot, radius):
    if axis is None or dot is None:
        return None
    dx, dy = dot[0]-axis[0], axis[1]-dot[1]
    if dy <= 0 or abs(hypot(dx, dy)-radius) > 1.25:
        return None
    return degrees(atan2(dx, dy))


def shaft(roi, axis, blue):
    """Confirm an unbroken violet inlay, not just a blue floating pointer end."""
    a = angle(axis, blue, 238)
    if a is None:
        return None
    cv = backend()
    mask = cv.inRange(roi, (143, 22, 190), (213, 123, 255))
    # The sun's teeth and the tip collar can cover the two ends. Fit only
    # the exposed straight section, still rejecting a second stroke there.
    cx, cy = round(axis[0]-178.25), round(axis[1]-252.25)
    ring = np.zeros_like(mask)
    cv.circle(ring, (cx, cy), 202, 255, -1)
    cv.circle(ring, (cx, cy), 85, 0, -1)
    n, ids, stats, _ = cv.connectedComponentsWithStats(cv.bitwise_and(mask, ring))
    strokes = [k for k in range(1, n) if stats[k, cv.CC_STAT_AREA] > 15]
    if len(strokes) != 1:
        return None
    y, x = np.nonzero(ids == strokes[0])
    if not 1160 < len(x) < 1790:
        return None
    pts = np.column_stack((x+178.25, y+252.25)).astype('float32')
    vx, vy, x0, y0 = cv.fitLine(pts, cv.DIST_L2, 0, .01, .01).ravel()
    if max(abs((u-x0)*vy-(v-y0)*vx) for u, v in (axis, blue)) > 2.0:
        return None
    d = (np.asarray(blue)-axis)/238
    line = np.asarray(axis)+np.arange(87, 200)[:, None]*d
    core = line[:, None]+np.array([-2, 0, 2])[None, :, None]*np.array([-d[1], d[0]])
    i, j = np.rint(core-[178.25, 252.25]).astype(int).T
    if (i.min() < 0 or i.max() >= mask.shape[1] or j.min() < 0
            or j.max() >= mask.shape[0] or not mask[j, i].all()):
        return None
    return a


def gap(roi):
    """Require two continuous independent sills and real visible air between them."""
    cv = backend()
    rails = []
    for mask in (cv.inRange(roi, (196, 213, 207), (255, 255, 255)),
                 cv.inRange(roi, (108, 9, 66), (181, 77, 138))):
        n, ids, stats, _ = cv.connectedComponentsWithStats(mask)
        parts = [k for k in range(1, n) if stats[k, cv.CC_STAT_AREA] > 12]
        if len(parts) != 1:
            return None
        stripe = ids == parts[0]
        rails.append(stripe)
        length = stripe.sum(axis=0)
        start = stripe.argmax(axis=0)
        end = stripe.shape[0]-stripe[::-1].argmax(axis=0)
        if not (length.min() >= 8 and length.max() <= 12 and (length == end-start).all()
                and np.ptp(start) <= 1 and np.ptp(end) <= 1):
            return None
    top, base = rails
    u = top.shape[0]-top[::-1].argmax(axis=0)
    v = base.argmax(axis=0)
    if np.any(u > v) or np.any(v != 506-344):
        return None
    low, high = int(u.max()), int(v.min())
    if low+2 < high:
        # Chroma is subsampled: the two rows closest to the magenta sill
        # may carry red from that sill. Keep the tighter test in the interior.
        if not cv.inRange(roi[low+1:high-1], (98, 187, 160), (195, 249, 229)).all():
            return None
        if low+4 < high and not cv.inRange(roi[low+2:high-2], (98, 187, 160),
                                          (184, 249, 229)).all():
            return None
    return int(np.median(v-u))


def measure(f, b, rgb):
    validate(b)
    require(type(f) is int and 0 <= f < 288 and isinstance(rgb, np.ndarray)
            and rgb.dtype == np.uint8 and rgb.shape == (1080, 1920, 3), 'unknown: frame or format')
    dial = rgb[252:698, 178:754]
    hub, end, left, right = [key(dial, k, r, (178, 252)) for k, r in
                             [('axis', 25), ('blue', 19), ('lower', 18), ('upper', 18)]]
    bolt = key(rgb[704:836, 263:669], 'bolt', 21, (263, 704))
    state = None
    if bolt is not None and abs(bolt[1]-770) <= .9 and abs(abs(bolt[0]-466)-99) <= .9:
        state = bolt[0] > 466
    air = gap(rgb[344:523, 990:1670])
    cap = key(rgb[84:341, 1170:1490], 'crown', 22, (1170, 84))
    return Reading(f, hub, shaft(dial, hub, end), angle(hub, left, 306),
                   angle(hub, right, 306), state, air, cap)


def advance(controller, prior, pointer, low, high):
    """None means either state. No expected clock, latch or roof enters this recurrence."""
    if any(v is None for v in (pointer, low, high)) or high-low <= 2*GUARD:
        return None
    if controller == 'midpoint':
        low = high = (low+high)/2
    if min(abs(pointer-low), abs(pointer-high)) <= GUARD+1e-9:
        return None
    if pointer > high:
        return True
    if pointer < low:
        return False
    return prior


def history(controller, inputs):
    old = False  # validated closed, fully seated pre-roll
    states, openings = [], []
    memory = [False]*(len(WEIGHTS)-1)
    for pointer, low, high in inputs:
        old = advance(controller, old, pointer, low, high)
        states.append(old)
        memory.append(old)
        openings.append(None if None in memory else sum(w*s for w, s in zip(WEIGHTS, memory)))
        memory.pop(0)
    return states, openings


def spans(bits):
    edges = np.diff(np.r_[0, np.asarray(bits, dtype=int), 0])
    return list(zip(np.flatnonzero(edges == 1).tolist(), (np.flatnonzero(edges == -1)-1).tolist()))


def assess(b, rows):
    validate(b)
    require(len(rows) == b['frames'], 'unknown: incomplete sequence')
    def valid(x):
        return type(x) in (int, float) and isfinite(x)
    for f, r in enumerate(rows):
        require(isinstance(r, Reading) and type(r.frame) is int and r.frame == f
                and all(p is None or (type(p) is tuple and len(p) == 2 and all(map(valid, p)))
                        for p in (r.axis, r.crown))
                and all(x is None or (valid(x) and abs(x) < 90) for x in r[2:5])
                and (r.latch is None or type(r.latch) is bool)
                and (r.opening is None or (type(r.opening) is int and r.opening >= 0)),
                'unknown: invalid or out-of-order observation')
    inputs = [(r.needle, r.lower, r.upper) if r.axis else (None, None, None) for r in rows]
    states, lifts = history(b['controller'], inputs)
    local = history_from_latch(rows)
    unknown = {k: [r.frame for r in rows if getattr(r, k) is None] for k in Reading._fields[1:]}
    unknown['history'] = [i for i, v in enumerate(states) if v is None]
    unknown['travel'] = [i for i, v in enumerate(lifts) if v is None]
    errors = {k: [] for k in [*LIMITS, 'latch', 'local_drive']}
    worst = {k: dict(value=None, frame=None) for k in LIMITS}
    for k in LIMITS:
        unknown[k] = []
    def check(k, f, value):
        lo, hi = LIMITS[k]
        if worst[k]['value'] is None or worst[k]['value'] < value:
            worst[k] = dict(value=value, frame=f)
        if value > hi:
            errors[k].append(f)
        elif value >= lo:
            unknown[k].append(f)
    for f, r in enumerate(rows):
        # The reference checks the dial animation separately; it never fills a gap.
        if r.axis:
            check('axis_px', f, hypot(r.axis[0]-466, r.axis[1]-612))
        if r.needle is not None:
            check('needle_deg', f, abs(r.needle-60*sin(tau*(f-7.5)/b['period_frames'])))
        if r.lower is not None and r.upper is not None:
            check('stops_deg', f, max(abs(r.lower+30), abs(r.upper-30)))
        if states[f] is not None and r.latch is not None and states[f] != r.latch:
            errors['latch'].append(f)
        if r.opening is not None:
            if lifts[f] is not None:
                check('opening_px', f, abs(lifts[f]-r.opening))
            if local[f] is not None and local[f] != r.opening:
                errors['local_drive'].append(f)
            if r.crown:
                check('crown_px', f, hypot(r.crown[0]-1330, r.crown[1]-(281-r.opening)))
    return dict(errors=errors, unknown=unknown, worst=worst,
                expected_latch=spans([s is True for s in states]),
                observed_latch=spans([r.latch is True for r in rows]),
                fully_open=spans([r.opening == 126 for r in rows]),
                open_frames=sum(r.latch is True for r in rows),
                integrated_height_px_frames=sum(r.opening or 0 for r in rows))


def history_from_latch(rows):
    """Secondary local coupling diagnostic only. Never sets the required latch or travel."""
    bits = [False]*11+[r.latch for r in rows]
    windows = [bits[i:i+12] for i in range(len(rows))]
    return [None if None in win else sum(w*s for w, s in zip(WEIGHTS, win))
                       for win in windows]


def summarize(b, rows):
    info = assess(b, rows)
    for field, frames in info['unknown'].items():
        if frames:
            raise ValueError(f'unknown: {field} F{frames[0]} (count: {len(frames)})')
    for field, frames in info['errors'].items():
        if frames:
            raise ValueError(f'{field} F{frames[0]} (count: {len(frames)})')
    return dict(package='opencv-python-headless '+VERSION, opencv=backend().__version__,
                controller=b['controller'], guard_deg=GUARD, limits=LIMITS, frames=len(rows),
                lip_columns=680, response_steps_px=WEIGHTS, **info)


def fault(b):
    # Transfer the closed bolt from the first picture to one fully raised picture.
    vf = ("split[house][start];[start]trim=end_frame=1,crop=312:112:310:714[bolt];"
          "[house][bolt]overlay=310:714:enable='eq(n,52)'")
    return ('return only the bolt to its closed seat at F52', 'latch F52 (count: 1)',
            ['-vf', vf, '-c:v', 'libx264', '-threads', '2', '-preset', 'veryfast', '-qp', '0',
             '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709',
             '-color_trc', 'bt709', '-color_range', 'tv'])
