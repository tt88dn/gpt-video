"""Find visible enamel components first. Only then ask where the design put them."""
from functools import lru_cache
from importlib import metadata

import numpy as np

from lab.core import require

FORMAT = (1920, 1080, 300, False)
EXTRA_INPUTS = ('lab/motion/requirements.txt', 'tools/fanlight_pair.py')
VERSION = '4.13.0.92'
LIMITS = dict(pivot_px=.85, leaf_radius_px=1, roll_deg=.35, radius_px=.92,
              edges_deg=.15, opening_deg=.15, mean_deg=.11,
              sector_deg=.14, local_deg=.38, pivot_step_px=1.15,
              roll_step_deg=.44, radius_step_px=1.28, tip_step_px=1.25,
              local_step_deg=.46, sector_step_deg=.18)


@lru_cache(maxsize=1)
def backend():
    try:
        import cv2
        pin = metadata.version('opencv-python-headless')
    except (ImportError, OSError, metadata.PackageNotFoundError) as exc:
        raise ValueError('unknown: install lab/motion/requirements.txt for Fanlight') from exc
    require(pin == VERSION and cv2.__version__ == '4.13.0',
            'unknown: Fanlight requires opencv-python-headless ' + VERSION)
    return cv2


def validate(b):
    require(b.get('spacing') in ('even', 'paired'), 'spacing must be even or paired')


def keyframes(b):
    return [0, 49, 88, 130, 150, 171, 225, 299]


def enamel(rgb, low, high, count, radius, why):
    cv = backend()
    mask = cv.inRange(rgb, low, high)
    # Use contour boxes to limit the component passes to the small enamel islands.
    contours = cv.findContours(mask, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE)[0]
    boxes = [cv.boundingRect(c) for c in contours if cv.contourArea(c) >= 8]
    require(len(boxes) == count, why)
    centres = []
    for x, y, w, h in boxes:
        d = 2*radius
        require(d-3 <= w <= d+3 and d-3 <= h <= d+3 and x > 0 and y > 0
                and x+w < rgb.shape[1] and y+h < rgb.shape[0], why)
        _, labels, stats, xy = cv.connectedComponentsWithStats(mask[y:y+h, x:x+w], connectivity=8)
        ideal = np.pi*radius**2
        active = np.flatnonzero(stats[1:, 4] >= 8)+1
        require(len(active) == 1 and .77*ideal <= stats[active[0], 4] <= 1.16*ideal, why)
        u, v = xy[active[0]]
        # Protect the whole core against split or hollow impostors.
        yy, xx = np.ogrid[:h, :w]
        core = (xx-u)**2+(yy-v)**2 <= (radius-2.5)**2
        require((labels[core] == active[0]).all(), why)
        centres.append((x+u+.25, y+v+.25))
    return np.array(centres)


def bearing(v):
    return np.rad2deg(np.arctan2(v[..., 0], -v[..., 1]))


def measure(f, b, rgb):
    require(rgb.shape == (1080, 1920, 3) and rgb.dtype == np.uint8, 'unknown: RGB input')
    pin = enamel(rgb, (190, 0, 155), (255, 104, 255), 1, 17, f'unknown: pivot F{f}')
    leaf = enamel(rgb, (63, 190, 0), (192, 255, 120), 1, 13, f'unknown: leaf F{f}')
    tips = enamel(rgb, (0, 186, 185), (121, 255, 255), 12, 10, f'unknown: tips F{f}')
    angles = bearing(tips-pin)
    require(np.max(np.abs(angles)) < 95 and np.min(np.diff(np.sort(angles))) > 2.6,
            f'unknown: order F{f}')
    return np.vstack((pin, leaf, tips[np.argsort(angles)]))


def reference(b):
    """Analytic screen-space targets. Never consulted to find a stone or fill a hole."""
    validate(b)
    phase = np.arange(300) * (np.pi/150)
    pivot = np.column_stack((960+106*np.sin(phase), 836+30*np.cos(phase)))
    roll = 9.5*np.sin(phase)
    opening = 44+121*np.sin(phase/2)**2
    units = np.arange(12)-5.5
    if b['spacing'] == 'paired':
        units[[2, 4]] -= .2
        units[[7, 9]] += .2
    angles = np.deg2rad(roll[:, None]+opening[:, None]*np.r_[0, units/11])
    length = np.r_[164, np.full(12, 640)]
    offsets = np.stack([np.sin(angles), -np.cos(angles)], axis=2)*length[None, :, None]
    return np.concatenate([pivot[:, None], pivot[:, None]+offsets], axis=1)


def geometry(p):
    v = p[:, 1:] - p[:, :1]
    angle = bearing(v)
    radius = np.linalg.norm(v, axis=2)
    tips = angle[:, 1:]
    return dict(roll=angle[:, :1], leaf_radius=radius[:, :1], radius=radius[:, 1:],
                edges=tips[:, [0, -1]], opening=tips[:, -1:]-tips[:, :1],
                mean=tips.mean(axis=1, keepdims=True), sector=np.diff(tips, axis=1),
                local=tips-angle[:, :1])


def errors(b, probes):
    try:
        p = np.asarray(probes, dtype=float)
    except (TypeError, ValueError) as exc:
        raise ValueError('unknown: missing observations') from exc
    require(p.shape == (300, 14, 2) and np.isfinite(p).all(), 'unknown: missing observations')
    target = reference(b)
    got, wanted = geometry(p), geometry(target)
    require(np.all(got['sector'] > 2.6) and np.max(abs(got['edges'])) < 95
            and np.min(got['leaf_radius']) > 10 and np.min(got['radius']) > 10,
            'unknown: unreliable order or axis')
    delta = {key: value-wanted[key] for key, value in got.items()}

    def peak(v):
        return np.max(np.abs(v), axis=1)

    def step(v):
        return v-np.roll(v, 1, axis=0)  # Include the loop join at F0.

    dp = p-target
    out = dict(pivot_px=np.linalg.norm(dp[:, 0], axis=1),
               pivot_step_px=np.linalg.norm(step(dp[:, 0]), axis=1),
               tip_step_px=peak(np.linalg.norm(step(dp[:, 2:]), axis=2)))
    for key, diff in delta.items():
        unit = '_px' if 'radius' in key else '_deg'
        out[key+unit] = peak(diff)
        if key+'_step'+unit in LIMITS:
            out[key+'_step'+unit] = peak(step(diff))
    return out


def summarize(b, probes):
    err = errors(b, probes)
    for key, limit in LIMITS.items():
        bad = np.flatnonzero(err[key] > limit)
        if len(bad):
            f = int(bad[0])
            raise ValueError(f'{key} F{f}: {err[key][f]:.5f} > {limit:g}')
    g = geometry(np.asarray(probes))
    return dict(library='opencv-python-headless '+VERSION, opencv=backend().__version__,
                spacing=b['spacing'], limits=LIMITS, pivots=300, leaves=300,
                tips=3600, sectors=3300, wrap_step_tested=True,
                opening_deg={str(f): round(float(g['opening'][f, 0]), 6)
                             for f in (0, 75, 140, 150, 160, 225, 299)},
                sector_range_deg=[round(float(fn(g['sector'])), 6) for fn in (np.min, np.max)],
                maxima={k: round(float(v.max()), 6) for k, v in err.items()},
                worst_frames={k: int(v.argmax()) for k, v in err.items()})


def mutate(mode):
    if mode == 'pinch':
        # Follow the moving band. A static crop would leave parts of the gold
        # bezels on the rim at the first and last affected frames.
        swaps = []
        for f in range(148, 153):
            dx = 4*(150-f)
            for src, dst in [(858, 898), (1024, 984)]:
                swaps.append(f"swaprect=38:38:{src+dx}:152:{dst+dx}:148:enable='eq(n,{f})'")
        graph = ','.join(swaps)
    elif mode == 'cover':
        graph = "drawbox=858:152:38:38:0x30214a:fill:enable='eq(n,150)'"
    elif mode == 'join':
        graph = "drawbox=938:222:44:10:0x20f5ff:fill:enable='eq(n,0)'"
    else:
        raise ValueError('unknown control')
    graph += ',setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709'
    return ['-vf', graph, '-c:v', 'libx264', '-threads', '3', '-preset', 'veryfast',
            '-qp', '0', '-pix_fmt', 'yuv420p', '-r', '60', '-fps_mode', 'cfr']


def fault(b):
    return ('pinch only the middle pair of tips F148-152', 'sector_deg F148:', mutate('pinch'))
