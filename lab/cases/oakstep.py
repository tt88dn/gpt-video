"""Read a wooden porter's actual supports and payload from delivered pixels."""
from functools import lru_cache
from importlib import metadata
from math import dist, isfinite
from typing import NamedTuple

import numpy as np

from lab.core import require

FORMAT = (1920, 1080, 240, False)
EXTRA_INPUTS = ('lab/motion/requirements.txt', 'tools/oakstep_pair.py')
VERSION = '4.13.0.92'
HOLDS = ((0, 23), (82, 149), (211, 239))
LIMITS = dict(link_px=1.0, grip_px=2.25, drift_px=1.25, edge_guard_px=5,
              contact_gap_px=0, air_gap_px=8, sole_attachment_px=1.8, step_px=5.5)
KEYS = dict(pin=((0, 190, 105), (80, 255, 202)),
            floor=((16, 55, 183), (123, 150, 255)),
            sole=((0, 168, 185), (95, 255, 255)),
            brass=((211, 179, 0), (255, 255, 73)),
            ruby=((195, 0, 75), (255, 71, 154)),
            iris=((125, 33, 190), (218, 128, 255)))


@lru_cache(maxsize=1)
def backend():
    try:
        import cv2
        version = metadata.version('opencv-python-headless')
    except (ImportError, OSError, metadata.PackageNotFoundError) as exc:
        raise ValueError('unknown: install lab/motion/requirements.txt for Oakstep') from exc
    require(version == VERSION and cv2.__version__ == '4.13.0', 'unknown: untested OpenCV')
    return cv2


def validate(b):
    fixed = dict(width=1920, height=1080, frames=240, fps=60)
    names = {'audio', 'id', 'manifest', 'camera', 'units', 'static_holds'}
    require(type(b) is dict and set(b) == set(fixed) | names and b['id'] == 'oakstep'
            and b['camera'] == 'fixed side elevation' and b['audio'] is False
            and type(b['manifest']) is str and b['manifest'] in ('west', 'east')
            and type(b['units']) is dict and b['units'] == {'ruby': 5, 'iris': 1}
            and all(type(n) is int for n in b['units'].values())
            and b['static_holds'] == [list(interval) for interval in HOLDS]
            and all(type(f) is int for interval in b['static_holds'] for f in interval)
            and all(type(b[k]) is int and b[k] == v for k, v in fixed.items()),
            'unknown: unsupported load, schedule or view')


def keyframes(b):
    return [0, 45, 61, 82, 115, 149, 176, 239]


class Read(NamedTuple):
    frame: int
    pins: tuple = ()        # cap, then shoulder through ankle on each side
    cases: tuple = ()       # centres from the two outer bands
    grips: tuple = ()       # left and right handle endpoints on each case
    soles: tuple = ()       # inclusive x endpoints, bottom pixel row
    floor: int = -1
    marks: tuple = ()
    missing: str = ''


def blobs(mask, count, name):
    cv = backend()
    result = []
    for contour in cv.findContours(mask, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE)[0]:
        x, y, w, h = cv.boundingRect(contour)
        if w*h < (200 if name == 'sole' else 48):
            continue
        patch = mask[y:y+h, x:x+w]
        n, _, stats, positions = cv.connectedComponentsWithStats(patch, connectivity=8)
        require(n > 1, name)
        j = 1+int(stats[1:, 4].argmax())
        result.append((x, y, w, h, int(stats[j, 4]),
                       float(x+positions[j, 0]), float(y+positions[j, 1])))
    require(len(result) == count, name)
    return sorted(result)


def inlay(mask, count, name):
    """Test the whole bright stone, not just its bounding box."""
    result = []
    for x, y, w, h, area, a, z in blobs(mask, count, name):
        require(22 <= min(w, h) <= max(w, h) <= 26 and 396 < area < 465, name)
        v, u = np.ogrid[y:y+h, x:x+w]
        core = (u-a)**2+(v-z)**2 < 9.8**2
        require(mask[y:y+h, x:x+w][core].all(), name)
        result.append((a, z))
    return result


def shoes(rgb):
    cv = backend()
    deck = cv.inRange(rgb[925:971], *KEYS['floor'])
    require(deck.any(axis=0).all(), 'floor')
    tops = deck.argmax(axis=0)
    require(tops.min() == tops.max() and deck.sum(axis=0).min() >= 10*255, 'floor')
    floor = 925+int(tops[0])
    require(floor == 950, 'floor')
    mask = cv.inRange(rgb[750:962], *KEYS['sole'])
    soles = []
    for x, y, w, h, area, a, z in blobs(mask, 2, 'sole'):
        require(142 <= w <= 147 and 12 <= h <= 16 and 1640 <= area <= 2170, 'sole')
        patch = mask[y:y+h, x:x+w]
        require(patch[2:-2, 2:-2].all() and patch[:, 2:-2].any(axis=0).all(), 'sole')
        ends = y+749+h-patch[::-1, 2:-2].argmax(axis=0)
        require(int(ends.max()-ends.min()) <= 2, 'sole')
        bottom = int(np.median(ends))
        if bottom == floor-1:
            require((ends == bottom).all(), 'contact')
        soles.append((x, x+w-1, bottom))
    return floor, tuple(soles)


def hardware(rgb):
    cv = backend()
    mask = cv.inRange(rgb, *KEYS['brass'])
    plates, handles = [], []
    for x, y, w, h, area, a, z in blobs(mask, 6, 'grip or rim'):
        m = mask[y:y+h, x:x+w]
        if w < 30:
            require(11 <= w <= 20 and 38 <= h <= 45 and 290 <= area <= 510
                    and m[6:-2].sum(axis=1).min() >= 5*255
                    and m[:8].sum(axis=0).astype(bool).sum() >= 10, 'grip')
            # Measure both vertical spurs, where the glove leaves them exposed.
            _, xx = np.nonzero(m[11:-3])
            handles.append((x+float(xx.mean()), float(y)))
        else:
            require(204 <= w <= 209 and 166 <= h <= 171 and 4640 <= area <= 6200, 'rim')
            for side in (m, m[::-1], m.T, m.T[::-1]):
                require((side[:12, 15:-15] != 0).sum(axis=0).min() >= 5, 'rim')
            plates.append((x+(w-1)/2, y+(h-1)/2))
    require(len(plates) == 2 and len(handles) == 4, 'grip or rim')
    return tuple(plates), tuple(handles)


def badge(rgb, key):
    mask = backend().inRange(rgb, *KEYS[key])
    x, y, w, h, area, a, z = blobs(mask, 1, key)[0]
    ruby = key == 'ruby'
    lo, hi, small, large = (62, 68, 2650, 3050) if ruby else (71, 78, 2420, 2790)
    require(lo <= min(w, h) <= max(w, h) <= hi and small <= area <= large, key)
    cy, cx = round(z), round(a)
    require(40 < cx < 1880 and 40 < cy < 1040, key)
    patch = rgb[cy-38:cy+39, cx-38:cx+39]
    cream = backend().inRange(patch, (213, 198, 132), (255, 255, 238))
    spots = [(0, 0)]
    if ruby:
        spots += [(-13, -13), (-13, 13), (13, -13), (13, 13)]
    # Reject extra dots too: colour alone does not give the mass.
    v, u = np.ogrid[-38:39, -38:39]
    cream[u*u+v*v > 29**2] = 0
    n, _, stats, _ = backend().connectedComponentsWithStats(cream, connectivity=8)
    require(n >= 2 and int((stats[1:, 4] >= 12).sum()) == len(spots), key)
    for dx, dy in spots:
        require(cream[36+dy:41+dy, 36+dx:41+dx].all(), key)
    return a, z


def articulate(pins, soles):
    hat = [pt for pt in pins if pt[1] < 250]
    upper = sorted(pt for pt in pins if 385 < pt[1] < 557)
    lower = [pt for pt in pins if 600 < pt[1] < 925]
    require(len(hat) == 1 and len(upper) == len(lower) == 6, 'joint assignment')
    ankles = []
    for left, right, y in soles:
        near = [p for p in lower if dist(p, ((left+right)/2, y-53)) < 25]
        require(len(near) == 1, 'ankle')
        ankles.append(near[0])
        lower.remove(near[0])
    wl, el, sl, sr, er, wr = upper
    hips = []
    for junction, offset in ((sl, 27), (sr, -27)):
        near = [p for p in lower if dist(p, (junction[0]+offset, junction[1]+214)) < 24]
        require(len(near) == 1, 'hip')
        hips.append(near[0])
        lower.remove(near[0])
    hl, hr = hips
    kl, kr = sorted(lower)
    return (hat[0], sl, el, wl, hl, kl, ankles[0], sr, er, wr, hr, kr, ankles[1])


def shafts(rgb, points):
    """Look between the pins as well. Stay clear of the cuffs and handle crossings."""
    pins = np.asarray(points)
    starts = np.array([1, 2, 4, 5, 7, 8, 10, 11])
    along = np.linspace(.40, .56, 9)[None, :, None]
    xy = np.rint(pins[starts, None]*(1-along)+pins[starts+1, None]*along).astype(int)
    sample = rgb[xy[:, :, 1], xy[:, :, 0]]
    mask = backend().inRange(sample, (153, 72, 16), (255, 180, 135))
    require(mask.all(), 'wooden link')


def measure(frame, b, rgb):
    require(isinstance(rgb, np.ndarray) and rgb.dtype == np.uint8 and rgb.shape == (1080, 1920, 3),
            'unknown: unsupported raster')
    cv = backend()
    try:
        floor, soles = shoes(rgb)
        pins = articulate(inlay(cv.inRange(rgb, *KEYS['pin']), 13, 'pivot'), soles)
        shafts(rgb, pins)
        cases, grips = hardware(rgb)
        badges = sorted((badge(rgb, name), name) for name in ('ruby', 'iris'))
        require(all(dist(pt, ctr) < 2 for (pt, _), ctr in zip(badges, cases)), 'badge registration')
        return Read(frame, pins, cases, grips, soles, floor, tuple(k for _, k in badges))
    except ValueError as exc:
        return Read(frame, missing=str(exc))


def swap(b, start, end, flat=False):
    points = ((604, 614), (1316, 614)) if flat else (
        ((558, 650), (1270, 578)) if b['manifest'] == 'west' else ((650, 578), (1362, 650)))
    (x, y), (a, z) = points
    return (f"swaprect=w=96:h=96:x1={x-48}:y1={y-48}:x2={a-48}:y2={z-48}:"
            f"enable='between(n,{start},{end})'")


def encode(vf):
    return ['-vf', vf, '-c:v', 'libx264', '-threads', '2', '-preset', 'veryfast',
            '-qp', '0', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries',
            'bt709', '-color_trc', 'bt709', '-color_range', 'tv']


def fault(b):
    return 'exchange only the two seals', 'outside support F113 (count: 5)', encode(swap(b, 113, 117))


def centre(row, b):
    """A 14-unit toy plus two parcels. No target side, shoe or pose enters the sum."""
    p = row.pins
    total = 2*p[0][0]
    for n, (left, right, _) in zip((1, 7), row.soles):
        shoulder, elbow, wrist, hip, knee, ankle = [pt[0] for pt in p[n:n+6]]
        total += shoulder+hip  # four torso corners, one unit each
        total += (shoulder+2*elbow+wrist)/4  # two half-unit links
        total += (hip+2*knee+ankle)/2        # two unit links
        total += (left+right)/2              # the raised shoe has mass, too
    return (total+sum(b['units'][k]*p[0] for k, p in zip(row.marks, row.cases)))/20


def projection(row, b):
    edges = []
    for left, right, bottom in row.soles:
        gap = row.floor-bottom-1
        if gap == LIMITS['contact_gap_px']:
            edges.extend([left, right])
        elif gap < LIMITS['air_gap_px']:
            raise ValueError(f'unknown: contact F{row.frame}')
    require(edges, f'unknown: no support F{row.frame}')
    x = centre(row, b)
    low, high = min(edges), max(edges)
    return x, low, high, min(x-low, high-x)


def margin_class(margin):
    require(isfinite(margin), 'unknown: non-finite margin')
    if abs(margin) <= LIMITS['edge_guard_px']:
        return 'unknown'
    return 'outside' if margin < 0 else 'inside'


def geometry(row):
    p = row.pins
    spans = [abs(dist(p[1], p[7])-152), abs(dist(p[4], p[10])-98)]
    mid = (p[1][0]+p[7][0])/2
    spans.extend([abs(p[1][1]-p[7][1]), abs(p[4][1]-p[10][1]),
                  abs(p[1][1]-p[0][1]-242), max(0, abs(mid-p[0][0])-21)])
    joints, handles, shoes = [], [], []
    for j, n in enumerate((1, 7)):
        sh, el, wr, hip, kn, an = p[n:n+6]
        spans.append(dist(hip, (sh[0]+(27 if j == 0 else -27), sh[1]+214)))
        joints.extend([abs(dist(sh, el)-150), abs(dist(el, wr)-150),
                       abs(dist(hip, kn)-134), abs(dist(kn, an)-134)])
        x, y = row.cases[j]
        handles.append(dist((x, y), (wr[0], wr[1]+142)))
        for s, point in zip((-1, 1), row.grips[j*2:j*2+2]):
            handles.append(dist(point, (wr[0]+s*43, wr[1]+10)))
        left, right, bottom = row.soles[j]
        shoes.append(dist(an, ((left+right)/2, bottom-53)))
    return max(spans), max(joints), max(handles), max(shoes)


def validate_rows(rows):
    require(len(rows) == 240, 'unknown: incomplete timeline')
    for i, r in enumerate(rows):
        require(type(r) is Read and type(r.frame) is int and r.frame == i, f'unknown: sample F{i}')
        require(not r.missing, f'unknown: {r.missing} F{i}')
        for group, count, limits in ((r.pins, 13, (1920, 1080)), (r.cases, 2, (1920, 1080)),
                                     (r.grips, 4, (1920, 1080)), (r.soles, 2, (1920, 1920, 1080))):
            require(type(group) is tuple and len(group) == count and
                    all(type(pt) is tuple and len(pt) == len(limits) and
                        all(type(x) in (float, int) and 0 < x < m and isfinite(x)
                            for x, m in zip(pt, limits)) for pt in group),
                    f'unknown: coordinates F{i}')
        require(type(r.floor) is int and r.floor == 950 and
                all(141 <= right-left <= 146 for left, right, _ in r.soles) and
                r.marks in (('ruby', 'iris'), ('iris', 'ruby')), f'unknown: identity or contact F{i}')


def assess(b, rows):
    validate(b)
    validate_rows(rows)
    errors = np.array([geometry(r) for r in rows])
    values = {}
    for i, (key, limit) in enumerate([('body', 'link_px'), ('limb', 'link_px'),
                                      ('grip', 'grip_px'), ('foot', 'sole_attachment_px')]):
        series = errors[:, i]
        bad = np.flatnonzero(series > LIMITS[limit])
        values[key] = dict(peak_px=round(float(series.max()), 5), at=int(series.argmax()))
        if len(bad):
            raise ValueError(f'{key} geometry F{bad[0]} (count: {len(bad)})')
    required = ('ruby', 'iris') if b['manifest'] == 'west' else ('iris', 'ruby')
    wrong_seal = [r.frame for r in rows if r.marks != required]
    holds, unsteady, outside, uncertain, wrong_foot = [], [], [], [], []
    included = set()
    for j, (lo, hi) in enumerate(HOLDS):
        span = rows[lo:hi+1]
        included.update(range(lo, hi+1))
        samples = [projection(r, b) for r in span]
        # A held picture must not translate, even by a series of tiny steps.
        coords = np.array([[v for pt in r.pins+r.cases+r.grips+r.soles for v in pt] for r in span])
        spread = float(np.ptp(coords, axis=0).max())
        if spread > LIMITS['drift_px']:
            unsteady.append(lo)
        for r, (_, _, _, margin) in zip(span, samples):
            decision = margin_class(margin)
            if decision == 'unknown':
                uncertain.append(r.frame)
            elif decision == 'outside':
                outside.append(r.frame)
            contact = tuple(r.floor == shoe[2]+1 for shoe in r.soles)
            wanted = (True, True) if j != 1 else (b['manifest'] == 'west', b['manifest'] == 'east')
            if contact != wanted:
                wrong_foot.append(r.frame)
        xs, lefts, rights, margins = zip(*samples)
        holds.append(dict(interval=[lo, hi], count=len(samples), spread_px=round(spread, 5),
                          centre_range_px=[round(min(xs), 5), round(max(xs), 5)],
                          margin_range_px=[round(min(margins), 5), round(max(margins), 5)],
                          support_range_px=[[min(lefts), max(lefts)], [min(rights), max(rights)]],
                          sole_gap_px_at_start=[span[0].floor-p[2]-1 for p in span[0].soles]))
    require(not unsteady, f'unknown: unsteady hold starts {unsteady}')
    if uncertain:
        raise ValueError(f'unknown: support boundary F{uncertain[0]} (count: {len(uncertain)})')
    tracks = np.array([r.pins+r.cases for r in rows])
    steps = np.linalg.norm(np.diff(tracks, axis=0), axis=2)
    sudden = np.flatnonzero(steps.max(axis=1) > LIMITS['step_px'])
    if len(sudden):
        raise ValueError(f'unknown: abrupt motion F{sudden[0]+1}')
    moves = [r for r in rows if r.frame not in included]
    return dict(geometry=values, max_step_px=round(float(steps.max()), 5),
                static_frames=len(included), holds=holds,
                transition_frames_excluded=len(moves), excluded_intervals=[[24, 81], [150, 210]],
                transition_small_gaps=[r.frame for r in moves
                                       if any(0 < r.floor-p[2]-1 < LIMITS['air_gap_px'] for p in r.soles)],
                outside=outside, wrong_foot=wrong_foot, wrong_seal=wrong_seal)


def summarize(b, rows):
    info = assess(b, rows)
    for key, what in [('outside', 'outside support'), ('wrong_foot', 'wrong stance'),
                      ('wrong_seal', 'wrong load')]:
        bad = info[key]
        if bad:
            raise ValueError(f'{what} F{bad[0]} (count: {len(bad)})')
    return dict(package='opencv-python-headless '+VERSION, opencv=backend().__version__,
                manifest=b['manifest'], pivots=13*len(rows), parcels=2*len(rows),
                wood_samples=72*len(rows), soles=2*len(rows), grip_spurs=4*len(rows), limits=LIMITS, **info)
