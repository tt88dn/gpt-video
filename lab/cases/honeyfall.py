"""Measure the two visible inventories and each travelling contribution separately."""
from functools import lru_cache
from importlib import metadata
from math import hypot, isfinite, pi, sin, sqrt
from typing import NamedTuple

import numpy as np

from lab.core import require

FORMAT = (1080, 1920, 288, False)
EXTRA_INPUTS = ('lab/motion/requirements.txt', 'tools/honeyfall_pair.py')
VERSION = '4.13.0.92'
SIZES = (14, 26, 38)
# A value in the closed interval is unresolved. Outside it: accept below, fail above.
LIMITS = dict(inventory_px2=(155, 255), donor_px2=(24, 60), receiver_px2=(24, 60),
              release_px2=(80, 140), landing_px2=(80, 140), path_px=(1.10, 1.80))


@lru_cache(maxsize=1)
def backend():
    try:
        import cv2
        version = metadata.version('opencv-python-headless')
    except (ImportError, OSError, metadata.PackageNotFoundError) as exc:
        raise ValueError('unknown: install lab/motion/requirements.txt for Honeyfall') from exc
    require(version == VERSION and cv2.__version__ == '4.13.0', 'unknown: untested OpenCV')
    return cv2


def validate(b):
    fixed = dict(width=1080, height=1920, frames=288, fps=60)
    require(isinstance(b, dict) and set(b) == set(fixed) | {
        'id', 'audio', 'view', 'flight_frames', 'drop_rows', 'initial_rows', 'release_frames'}
        and b['id'] == 'honeyfall' and b['view'] == 'front' and b['audio'] is False
        and all(type(b[k]) is int and b[k] == v for k, v in fixed.items()),
        'unknown: view, dimensions or declaration')
    require(type(b['flight_frames']) is int and b['flight_frames'] in (32, 48),
            'unknown: declare a calibrated flight duration')
    for k, v in [('release_frames', [20, 41, 63, 94, 118, 141, 170, 193, 216]),
                 ('drop_rows', [26, 14, 38, 14, 38, 26, 38, 26, 14]),
                 ('initial_rows', [276, 44])]:
        require(type(b[k]) is list and all(type(i) is int for i in b[k]) and b[k] == v,
                'unknown: unsupported '+k)


def keyframes(b):
    return sorted([0, 20, 65, 20+b["flight_frames"], 116, 177, 215, 216+b["flight_frames"], 287])


class Drop(NamedTuple):
    size: int  # class in 400-pixel rows, not a substitute for the actual measured area
    area: int
    x: float
    y: float


class Read(NamedTuple):
    frame: int
    donor: int | None
    receiver: int | None
    flight: tuple | None
    lips: bool


def chamber(roi):
    """Read all 400 columns. No single level line and no inferred missing side."""
    cv = backend()
    mask = cv.inRange(roi, (118, 84, 0), (255, 255, 200))
    n, _, stats, _ = cv.connectedComponentsWithStats(mask)
    if n != 2:
        return None
    x, y, w, h, area = map(int, stats[1])
    if x != 0 or w != 400 or y+h != 320:
        return None
    depths = np.count_nonzero(mask, axis=0)
    if not (np.array_equal(depths, 320-mask.argmax(axis=0)) and depths.min() > 25
            and depths.max() < 297 and np.abs(np.diff(depths)).max() <= 2
            and np.ptp(depths) <= 18):
        return None
    # Re-encoding can contaminate the two rows just above a moving boundary.
    dark = cv.inRange(roi, (4, 12, 32), (132, 152, 214))
    exposed = np.arange(320)[:, None] < 318-depths
    if np.count_nonzero((dark == 0) & exposed) > 6:
        return None
    return area


def airborne(roi):
    """Find the amber bodies, not the detached stars or the lit facets inside them."""
    cv = backend()
    mask = cv.inRange(roi, (177, 65, 0), (255, 255, 162))
    mask[cv.subtract(roi[:, :, 0], roi[:, :, 2]) < 101] = 0
    count, ids, stats, _ = cv.connectedComponentsWithStats(mask)
    seen = {}
    for i in range(1, count):
        x, y, w, h, raw = map(int, stats[i])
        if raw <= 16:  # sub-pitch flecks at the gold dial
            continue
        if min(x, y, 292-x-w, 640-y-h) < 4 or not (4900 < raw < 15400):
            return None
        solid = (ids[y:y+h, x:x+w] == i).astype('uint8')
        edges, _ = cv.findContours(solid, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_NONE)
        if len(edges) != 1 or len(edges[0]) < 180:
            return None
        (u, v), (minor, major), _ = cv.fitEllipse(edges[0])
        # Count the raster inside the observed boundary, not pi times a fitted radius.
        fill = cv.drawContours(solid.copy(), edges, -1, 1, -1)
        area = cv.countNonZero(fill)
        classes = [s for s in SIZES if abs(area-s*400) < 75]
        if len(classes) != 1 or classes[0] in seen or not .035 < (area-raw)/area < .09:
            return None
        s = classes[0]
        r = sqrt(400*s/pi)
        edge = edges[0][:, 0]
        if (max(abs(major-2*r), abs(minor-2*r)) > 2.5
                or np.max(abs(np.hypot(edge[:, 0]-u, edge[:, 1]-v)-r)) > 2.5):
            return None
        # Only bright, warm holes are highlights. A covered centre is not an ellipse.
        patch = roi[y:y+h, x:x+w]
        inside = cv.erode(fill, np.ones((7, 7), np.uint8), borderType=cv.BORDER_CONSTANT,
                          borderValue=0)
        if np.any((inside == 1) & (cv.inRange(patch, (145, 65, 0), (255, 255, 255)) == 0)):
            return None
        seen[s] = Drop(s, area, float(394+x+u), float(640+y+v))
    return tuple(sorted(seen.values(), key=lambda p: p.y))


def measure(f, b, rgb):
    validate(b)
    require(type(f) is int and 0 <= f < 288 and isinstance(rgb, np.ndarray)
            and rgb.shape == (1920, 1080, 3) and rgb.dtype == np.uint8, 'unknown: frame or format')
    cv = backend()
    lips = all(cv.inRange(rgb[y+1:y+9, 448:632], (20, 201, 165), (137, 255, 255)).all()
               for y in (630, 1280))
    donor, receiver = [chamber(rgb[y:y+320, 340:740]) for y in (228, 1372)]
    return Read(f, donor, receiver, airborne(rgb[640:1280, 394:686]), lips)


def legible(r, f):
    if not (isinstance(r, Read) and type(r.frame) is int and r.frame == f
            and all(v is None or (type(v) is int and 0 < v < 128000) for v in r[1:3])
            and type(r.lips) is bool):
        return False
    if r.flight is None:
        return True
    return (type(r.flight) is tuple and all(isinstance(p, Drop)
            and type(p.size) is int and p.size in SIZES and type(p.area) is int
            and abs(p.area-p.size*400) < 75 and all(type(v) in (int, float) and isfinite(v)
            for v in p[2:]) and 394 < p.x < 686 and 640 < p.y < 1280 for p in r.flight)
            and len({p.size for p in r.flight}) == len(r.flight)
            and all(p.y < q.y for p, q in zip(r.flight, r.flight[1:])))


def spans(indices):
    out = []
    for i in sorted(set(indices)):
        if out and i == out[-1][1]+1:
            out[-1][1] = i
        else:
            out.append([i, i])
    return out


def assess(b, rows):
    validate(b)
    require(len(rows) == 288 and all(legible(r, f) for f, r in enumerate(rows)),
            'unknown: incomplete, invalid or unordered observations')
    errors = {k: [] for k in (*LIMITS, 'order', 'duration')}
    unknown = {k: [] for k in ('donor', 'receiver', 'lips', 'air', 'track', *LIMITS)}
    worst = {k: dict(value=None, frame=None) for k in LIMITS}
    def check(key, f, residual):
        lo, hi = LIMITS[key]
        e = abs(residual)
        if worst[key]['value'] is None or e > worst[key]['value']:
            worst[key] = dict(value=e, frame=f)
        if e > hi:
            errors[key].append(f)
        elif e >= lo:
            unknown[key].append(f)

    # The inputs below are observations, never a list of expected airborne drops.
    tracks = [{d.size: d for d in r.flight} if r.lips and r.flight is not None else None
              for r in rows]
    events = []
    for s in SIZES:
        runs = spans([f for f, row in enumerate(tracks) if row is not None and s in row])
        for start, last in runs:
            # A true arrival goes out through the lower mouth. A missed middle
            # sample does not manufacture a landing and a second release.
            p, q = tracks[start][s], tracks[last][s]
            radius = sqrt(s*400/pi)
            missing_start = (not start or tracks[start-1] is None or
                             max(abs(p.x-540), abs(p.y-radius-648)) > 1.5)
            missing_end = (last == 287 or tracks[last+1] is None or
                           max(abs(q.x-540), abs(q.y+radius-1272)) > 1.5)
            if missing_start:
                unknown['track'].append(max(0, start-1))
            if missing_end:
                unknown['track'].append(min(287, last+1))
            if missing_start or missing_end:
                continue
            events.append([start, last+1, s])
    events.sort()
    schedule = list(zip(b['release_frames'], b['drop_rows']))
    if len(events) != len(schedule) and not unknown['track']:
        unknown['track'].extend(sorted(set(b['release_frames']) ^ {a for a, _, _ in events}) or [0])
    elif not unknown['track']:
        for j, (a, z, s) in enumerate(events):
            if (a, s) != schedule[j]:
                errors['order'].append(a)
            if z-a != b['flight_frames']:
                errors['duration'].append(a)
            # Test the path on its own observed clock; duration is a separate property.
            r = sqrt(s*400/pi)
            for f in range(a, z):
                t = (f-a)/(z-a-1)
                p = tracks[f][s]
                x = 540+(48 if j % 2 == 0 else -48)*sin(pi*t)
                y = (648+r)*(1-t)+(1272-r)*t-.24*t*(1-t)*(624-2*r)
                check('path_px', f, hypot(p.x-x, p.y-y))

    initial = [x*400 for x in b['initial_rows']]
    for f, r in enumerate(rows):
        for k in ('donor', 'receiver'):
            if getattr(r, k) is None:
                unknown[k].append(f)
        if not r.lips:
            unknown['lips'].append(f)
        if r.flight is None:
            unknown['air'].append(f)
        if tracks[f] is None or unknown['track']:
            continue
        if r.donor is not None and r.receiver is not None:
            airborne_area = sum(p.area for p in r.flight)
            check('inventory_px2', f, r.donor+r.receiver+airborne_area-sum(initial))
        if f and tracks[f-1] is not None:
            old, new = tracks[f-1], tracks[f]
            before = rows[f-1]
            if before.donor is not None and r.donor is not None:
                loss = sum(new[s].area for s in new.keys()-old.keys())
                check('release_px2', f, before.donor-r.donor-loss)
            if before.receiver is not None and r.receiver is not None:
                gain = sum(old[s].area for s in old.keys()-new.keys())
                check('landing_px2', f, r.receiver-before.receiver-gain)
        # Check accumulated totals too: two equally wrong tanks can balance perfectly.
        if r.donor is not None:
            check('donor_px2', f, r.donor-initial[0]+400*sum(s for a, _, s in events if a <= f))
        if r.receiver is not None:
            check('receiver_px2', f, r.receiver-initial[1]-400*sum(s for _, z, s in events if z <= f))

    for groups in (errors, unknown):
        for key in groups:
            groups[key] = sorted(set(groups[key]))
    return dict(errors=errors, unknown=unknown, worst=worst, releases_landings_rows=events,
                observed_drop_frames=sum(len(v) for v in tracks if v is not None))


def summarize(b, rows):
    report = assess(b, rows)
    for kind in ('unknown', 'errors'):
        for key, bad in report[kind].items():
            if bad:
                prefix = 'unknown: ' if kind == 'unknown' else ''
                raise ValueError(f'{prefix}{key} F{bad[0]} (count: {len(bad)})')
    return dict(package='opencv-python-headless '+VERSION, opencv=backend().__version__,
                frames=len(rows), flight_frames=b['flight_frames'], limits=LIMITS,
                initial_area_px2=sum(b['initial_rows'])*400, **report)


def fault(b):
    d = b['flight_frames']
    end = 216+d-1
    vf = (f"split[base][later];[later]trim=start_frame={d},setpts=PTS-STARTPTS,"
          "crop=400:320:340:1372[tank];[base][tank]overlay=340:1372:"
          f"enable='between(n,20,{end})'")
    return ('credit the bottom lamp at release instead of arrival',
            f'inventory_px2 F20 (count: {end-19})',
            ['-vf', vf, '-c:v', 'libx264', '-threads', '2', '-preset', 'veryfast', '-qp', '0',
             '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709',
             '-color_trc', 'bt709', '-color_range', 'tv'])
