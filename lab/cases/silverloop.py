"""Track the shuttle through two cuts without reading a route from the renderer."""
from functools import lru_cache
from importlib import metadata
from math import isfinite
from typing import NamedTuple

import numpy as np

from lab.core import require

FORMAT = (1920, 1080, 293, False)
EXTRA_INPUTS = ('lab/motion/requirements.txt', 'tools/silverloop_pair.py')
VERSION = '4.13.0.92'
ROUTES = {'interleave': 'ABab', 'undo': 'AaBb'}
TARGET = {'interleave': 'ABab', 'undo': ''}
KEYS = (
    ((182, 0, 80), (255, 68, 171)),    # rose
    ((0, 196, 80), (91, 255, 169)),    # jade
    ((193, 190, 0), (255, 255, 72)),   # shuttle tip
)
LIMITS = dict(pin_px=.8, pin_clearance_px=205, ray_guard_px=4,
              step_px=46, phase_px=[1.5, 2.5], crossing_offset_frames=.10)


@lru_cache(maxsize=1)
def backend():
    try:
        import cv2
        version = metadata.version('opencv-python-headless')
    except (ImportError, OSError, metadata.PackageNotFoundError) as exc:
        raise ValueError('unknown: install lab/motion/requirements.txt for Silverloop') from exc
    require(version == VERSION and cv2.__version__ == '4.13.0', 'unknown: untested OpenCV')
    return cv2


def validate(b):
    fixed = dict(fps=60, width=1920, height=1080, frames=293, steps_per_visit=73,
                 path_bound_px_per_second=2880)
    require(type(b) is dict and set(b) == set(fixed) | {'audio', 'id', 'route', 'camera'}
            and b['id'] == 'silverloop' and b['camera'] == 'fixed overhead'
            and b['audio'] is False and type(b['route']) is str and b['route'] in TARGET
            and all(type(b[k]) is int and b[k] == v for k, v in fixed.items()),
            'unknown: unsupported route, framing or sampling assumptions')


def keyframes(b):
    return [0, 19, 37, 55, 93, 110, 129, 166, 183, 202, 256, 292]


class Read(NamedTuple):
    frame: int
    rose: tuple | None
    jade: tuple | None
    tip: tuple | None


def centre(rgb, j):
    """Key the entire picture. Reject duplicate components, broken rims and dark holes."""
    cv = backend()
    mask = cv.inRange(rgb, *KEYS[j])
    # The opening is only a locator. Test the unmodified component below.
    box = cv.morphologyEx(mask, cv.MORPH_OPEN, np.ones((3, 3), 'uint8'))
    x, y, w, h = cv.boundingRect(box)
    lo, hi = (35, 40) if j == 2 else (42, 46)
    if not (lo <= min(w, h) <= max(w, h) <= hi and 3 <= x <= 1917-w and 3 <= y <= 1077-h):
        return None
    patch = mask[y-3:y+h+3, x-3:x+w+3]
    _, labels, stats, _ = cv.connectedComponentsWithStats(patch, connectivity=8)
    idx = 1+int(stats[1:, 4].argmax())
    area = int(stats[idx, 4])
    a, z = (1010, 1110) if j == 2 else (1470, 1545)
    if not a < area < z:
        return None
    m = (labels == idx).astype('uint8')
    points = cv.findContours(m, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_NONE)[0][0]
    if len(points) < 72:
        return None
    (cx, cy), axes, _ = cv.fitEllipse(points)
    r = np.linalg.norm(points[:, 0]-[cx, cy], axis=1)
    ideal = 18 if j == 2 else 21.5
    if not (ideal-2 < r.min() <= r.max() < ideal+1.5
            and all(abs(axis/2-ideal) < .75 for axis in axes)):
        return None
    v, u = np.ogrid[:m.shape[0], :m.shape[1]]
    if not m[(u-cx)**2+(v-cy)**2 < (ideal-2)**2].all():
        return None
    return x-3+cx, y-3+cy


def measure(frame, b, rgb):
    require(isinstance(rgb, np.ndarray) and rgb.dtype == np.uint8 and rgb.shape == (1080, 1920, 3),
            'unknown: unsupported raster')
    return Read(frame, *(centre(rgb, j) for j in range(3)))


def reduce_word(word):
    """Free reduction, not cyclic reduction or cancellation across another letter."""
    stack = []
    for token in word:
        require(token in 'ABab' and len(token) == 1, 'unknown: bad crossing')
        if stack and stack[-1] == token.swapcase():
            stack.pop()
        else:
            stack.append(token)
    return ''.join(stack)


def clear(condition, reason):
    where = np.flatnonzero(~condition)
    if where.size:
        raise ValueError(f'unknown: {reason} F{where[0]} (count: {len(where)})')


def crossings(tip, pins):
    """Intersections of observed chords with horizontal rays pointing outwards."""
    events = []
    for j, token in enumerate('AB'):
        direction = 2*j-1
        x = (tip[:, 0]-pins[j, 0])*direction
        y = tip[:, 1]-pins[j, 1]
        clear((x < 0) | (abs(y) > LIMITS['ray_guard_px']), 'uncertain ray '+token)
        for i in np.flatnonzero(np.signbit(y[1:]) != np.signbit(y[:-1])):
            alpha = y[i]/(y[i]-y[i+1])
            if x[i]+alpha*(x[i+1]-x[i]) > 0:
                # Screen y grows down. Clockwise moves up at A and down at B.
                letter = token if (y[i+1]-y[i])*direction > 0 else token.lower()
                events.append((int(i), float(i+alpha), letter))
    events.sort()
    return events


def samples(rows):
    require(len(rows) == 293, 'unknown: sample count')
    for f, r in enumerate(rows):
        require(type(r) is Read and type(r.frame) is int and r.frame == f,
                f'unknown: sample index F{f}')
        for key in ('rose', 'jade', 'tip'):
            pos = getattr(r, key)
            require(type(pos) is tuple and len(pos) == 2 and
                    all(type(u) in (float, int) and 0 < u < m and isfinite(u)
                        for u, m in zip(pos, (1920, 1080))), f'unknown: {key} F{f}')
    return np.array([r[1:] for r in rows], dtype=float)


def assess(b, rows):
    validate(b)
    xy = samples(rows)
    anchors, tip = xy[:, :2], xy[:, 2]
    drift = np.linalg.norm(anchors-[[620, 540], [1300, 540]], axis=2)
    clear(drift.max(axis=1) < LIMITS['pin_px'], 'fixed buttons')
    pins = anchors.mean(axis=0)
    distance = np.linalg.norm(tip[:, None]-pins, axis=2)
    clear(distance.min(axis=1) > LIMITS['pin_clearance_px'], 'near button')
    events = crossings(tip, pins)
    steps = np.linalg.norm(np.diff(tip, axis=0, prepend=tip[:1]), axis=1)
    clear(steps < LIMITS['step_px'], 'sampling bound')
    # Require a closed start and finish at the central notch before counting turns.
    home = pins.mean(axis=0)
    end_error = np.linalg.norm(tip[[0, -1]]-home, axis=1)
    require(end_error.max() < 1.5, 'unknown: open path')
    word = ''.join(letter for _, _, letter in events)
    reduced = reduce_word(word)
    totals = [word.count(k)-word.count(k.lower()) for k in 'AB']
    result = dict(letters=word, reduced=reduced, target=TARGET[b['route']], net_turns=totals,
                  crossings=[[f, f+1, round(t, 5), token] for f, t, token in events],
                  max_pin_error_px=round(float(drift.max()), 5),
                  max_step_px=round(float(steps.max()), 5),
                  min_clearance_px=round(float(distance.min()), 5),
                  max_endpoint_error_px=round(float(end_error.max()), 5),
                  wrong_pattern=reduced != TARGET[b['route']])
    # The clock is separate. An extra backtrack can reduce away but still miss a cue.
    n = b['steps_per_visit']
    if len(events) != 4 or any(f//n != i for i, (f, _, _) in enumerate(events)):
        return dict(result, visit_count_error=True)
    cues = [f+1 for i, (f, t, _) in enumerate(events)
            if abs(t-(i+.5)*n) > LIMITS['crossing_offset_frames']]
    # Use the observed letter, not the requested route, to grade each visit's phase.
    # Start and end at the measured midpoint. Each angular clock is a smooth cubic.
    err = np.zeros(293)
    u = np.arange(n+1)/n
    timing = 2*np.pi*(3*u*u-2*u**3)
    for i, (_, _, token) in enumerate(events):
        centre = pins['AB'.index(token.upper())]
        angle = timing if token.isupper() else -timing
        dx, dy = home-centre
        c, s = np.cos(angle), np.sin(angle)
        expected = centre+np.column_stack((c*dx-s*dy, s*dx+c*dy))
        part = slice(i*n, i*n+n+1)
        err[part] = np.maximum(err[part], np.linalg.norm(tip[part]-expected, axis=1))
    lo, hi = LIMITS['phase_px']
    clear((err < lo) | (err > hi), 'phase boundary')
    return dict(result, visit_count_error=False, cue_errors=cues,
                phase_errors=np.flatnonzero(err > hi).tolist(),
                worst_phase=dict(frame=int(err.argmax()), px=round(float(err.max()), 5)))


def summarize(b, rows):
    info = assess(b, rows)
    if info['wrong_pattern']:
        raise ValueError('pattern '+(info['reduced'] or 'empty')+' not '+(info['target'] or 'empty'))
    require(not info['visit_count_error'], 'expected one outward-ray crossing per visit')
    wanted = ROUTES[b['route']]
    require(info['letters'] == wanted, 'visits '+info['letters']+' not '+wanted)
    for issue in ('cue_errors', 'phase_errors'):
        bad = info[issue]
        if bad:
            raise ValueError(f'{issue} F{bad[0]} (count: {len(bad)})')
    return dict(package='opencv-python-headless '+VERSION, opencv=backend().__version__,
                observations=3*len(rows), frames=len(rows), limits=LIMITS, **info)


def permute(parts):
    """Reorder complete intervals without interpolation, then encode losslessly."""
    pieces = ''.join(f'[p{i}]' for i in range(len(parts)))
    vf = [f'split={len(parts)}'+pieces]
    for i, (start, stop) in enumerate(parts):
        vf.append(f'[p{i}]trim=start_frame={start}:end_frame={stop},setpts=PTS-STARTPTS[v{i}]')
    out = ''.join(f'[v{i}]' for i in range(len(parts)))
    vf.append(out+f'concat=n={len(parts)}:v=1:a=0,settb=1/60000,setpts=1000*N')
    return ['-vf', ';'.join(vf), '-r', '60', '-c:v', 'libx264', '-threads', '2', '-preset', 'veryfast',
            '-qp', '0', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries',
            'bt709', '-color_trc', 'bt709', '-color_range', 'tv']


def fault(b):
    why = 'pattern empty not ABab' if b['route'] == 'interleave' else 'pattern ABab not empty'
    return 'exchange the two middle visits', why, permute(
        [(0, 73), (146, 219), (73, 146), (219, 293)])
