"""Observe the glass lip, ink and glint in the decoded image before checking time."""
from functools import lru_cache
from importlib import metadata

import numpy as np

from lab.core import require

FORMAT = (1920, 1080, 300, False)
EXTRA_INPUTS = ('lab/motion/requirements.txt', 'tools/inkfall_pair.py')
VERSION = '4.13.0.92'
LIMITS = dict(bodies=0, gap_px=1.5, lip_px=.95, glint_px=.85, lower_edge_px=1.4,
              bounds_px=1.55, area_px2=230, neck_px=1.6, lip_step_px=1.25, glint_step_px=1.15)
FLOOR = 4
LEFT = 785


@lru_cache(maxsize=1)
def backend():
    try:
        import cv2
        version = metadata.version('opencv-python-headless')
    except (ImportError, OSError, metadata.PackageNotFoundError) as exc:
        raise ValueError('unknown: install lab/motion/requirements.txt for Inkfall') from exc
    require(version == VERSION and cv2.__version__ == '4.13.0',
            'unknown: Inkfall requires opencv-python-headless ' + VERSION)
    return cv2


def validate(b):
    require(type(b.get('release')) is int and b['release'] in (150, 166),
            'release must be 150 or 166')


def keyframes(b):
    r = b['release']
    return [0, 63, r-18, r-1, r, r+19, 256, 299]


def locate(mask, why, dims, areas):
    _, labels, stats, centres = backend().connectedComponentsWithStats(mask)
    ids = np.flatnonzero(stats[1:, 4] >= 16) + 1
    require(len(ids) == 1, why)
    i = ids[0]
    x, y, w, h, area = stats[i]
    u, v = np.rint(centres[i]).astype(int)
    require(x > 0 and y > 0 and x+w < mask.shape[1] and y+h < mask.shape[0] and
            dims[0] <= w <= dims[1] and dims[2] <= h <= dims[3] and
            areas[0] <= area <= areas[1] and
            (labels[v-4:v+5, u-4:u+5] == i).all(), why)
    return centres[i]


def read(f, rgb):
    """No brief or predicted coordinates. Return both the readings and liquid mask."""
    cv = backend()
    require(rgb.shape == (1080, 1920, 3) and rgb.dtype == np.uint8, 'unknown: RGB input')
    crest = cv.inRange(rgb[150:382, LEFT:1135], (195, 0, 0), (255, 116, 111))
    lx, ly = locate(crest, f'unknown: lip F{f}', (106, 114, 11, 16), (1190, 1620)) + [.25, 150.5]
    top = round(ly) + 19
    roi = rgb[top:918, LEFT:1135]
    light = cv.inRange(roi, (0, 202, 220), (130, 255, 255))
    gx, gy = locate(light, f'unknown: glint F{f}', (17, 23, 17, 23), (248, 368)) + .25
    a, z = int(round(lx)), int(round(gy))
    b = int(round(gx))
    why = f'unknown: bodies F{f}'
    mask = cv.inRange(roi, (0, 0, 0), (124, 255, 255))
    n, lab, stats, _ = cv.connectedComponentsWithStats(mask, connectivity=4)
    head, bulb = lab[0, a], lab[z, b]
    require(head and bulb and n-1 == len({head, bulb}) and
            (lab[:5, a-22:a+23] == head).all() and (lab[z-4:z+5, b-4:b+5] == bulb).all()
            and not mask[:, [0, -1]].any() and not mask[-1].any(), why)
    # Query the same two bodies under a stricter support requirement and a
    # looser colour threshold. A tenuous strand cannot certify either state.
    joined = head == bulb
    weak = f'unknown: neck F{f}'
    for image, links in [(cv.erode(mask, np.ones((3, FLOOR), np.uint8)), 4),
                         (cv.inRange(roi, (0, 0, 0), (171, 255, 255)), 8)]:
        _, alt = cv.connectedComponents(image, connectivity=links)
        require(alt[0, a] and alt[z, b] and (alt[0, a] == alt[z, b]) == joined, weak)
    width, gap = 0, 0
    if joined:
        rows = np.count_nonzero(mask[:z], axis=1)
        width = int(rows.min())
        require(width >= FLOOR, weak)
    else:
        start = int(stats[head, 3])
        end = int(stats[bulb, 1])
        gap = end - start
        require(gap >= FLOOR, weak)
        # Require observed paper, not just the absence of the selected ink.
        sky = roi[start+1:end-1, min(a, b)-16:max(a, b)+17]
        require((sky >= [218, 214, 166]).all(), f'unknown: paper F{f}')
    x, y, w, h = cv.boundingRect(mask)
    return np.array([lx+LEFT, ly, gx+LEFT, gy+top, n-1, gap, cv.countNonZero(mask), width,
                     x+LEFT, y+top, x+w+LEFT, y+h+top]), mask


def measure(f, b, rgb):
    return read(f, rgb)[0]


def reference(b):
    """Screen-space contract: a fixed bead axis after the pen starts to lift."""
    k = np.arange(300) - b['release']

    def ramp(t):
        s = np.clip(t, 0., 1.)
        return s*s*(3-2*s)

    size = ramp(1+k/168)
    lift = ramp((k-4)/159)
    age = np.maximum(k-4, 0)
    attached = k < 0
    x, y = 888+72*size+59*lift, 206+112*size-118*lift
    glint = np.where(attached, y+121+49*size, 488+328*(age/145)**2)
    length = (1-lift)*.044*np.sin(age*np.pi/30)
    rx, ry = (37+49*size)*(1-length), (41+49*size)*(1+length)
    neck = np.where(attached, 8+24*ramp(-k/56), 0)
    air = np.where(attached, 0, glint-ry-y-64)
    # Analytic area approximation in square screen pixels. Never infer a join from it.
    area = np.pi*(rx+.18)*(ry+.18) + 2390 + 16*neck
    return np.column_stack([x, y, np.minimum(960, x), glint, np.where(attached, 1, 2),
                            air, area, neck, np.minimum(960, x)-rx, y+19,
                            np.maximum(np.minimum(960, x)+rx, x+35.5), glint+ry])


def errors(b, probes):
    try:
        p = np.asarray(probes, dtype=float)
    except (TypeError, ValueError) as exc:
        raise ValueError('unknown: incomplete observations') from exc
    require(p.shape == (300, 12) and np.isfinite(p).all(), 'unknown: incomplete observations')
    require(np.all(((p[:, 4] == 1) & (p[:, 5] == 0) & (p[:, 7] >= FLOOR)) |
                   ((p[:, 4] == 2) & (p[:, 5] >= FLOOR) & (p[:, 7] == 0))),
            'unknown: unresolved state')
    delta = p-reference(b)

    def norm(d):
        return np.linalg.norm(d, axis=1)

    def step(d):
        return norm(np.diff(d, axis=0, prepend=d[:1]))

    return dict(bodies=np.abs(delta[:, 4]), gap_px=np.abs(delta[:, 5]),
                lip_px=norm(delta[:, :2]), glint_px=norm(delta[:, 2:4]),
                lower_edge_px=np.abs(delta[:, 11]),
                bounds_px=np.abs(delta[:, 8:11]).max(axis=1), area_px2=np.abs(delta[:, 6]),
                neck_px=np.where(p[:, 4] == 1, np.abs(delta[:, 7]), 0.),
                lip_step_px=step(delta[:, :2]), glint_step_px=step(delta[:, 2:4]))


def summarize(b, probes):
    err = errors(b, probes)
    for key, limit in LIMITS.items():
        bad = np.flatnonzero(err[key] > limit)
        if len(bad):
            f = int(bad[0])
            raise ValueError(f'{key} F{f}: {err[key][f]:.5f} > {limit:g}')
    p = np.asarray(probes)
    free = p[:, 4] == 2
    return dict(library='opencv-python-headless ' + VERSION, opencv=backend().__version__,
                connection_floor_px=FLOOR, limits=LIMITS, lip_glint_pairs=len(p),
                first_detached=int(np.flatnonzero(free)[0]), joined_frames=int((~free).sum()),
                free_frames=int(free.sum()), min_neck_px=int(p[~free, 7].min()),
                gap_range_px=[int(p[free, 5].min()), int(p[free, 5].max())],
                area_range_px2=[int(p[:, 6].min()), int(p[:, 6].max())],
                maxima={k: round(float(v.max()), 6) for k, v in err.items()},
                worst_frames={k: int(v.argmax()) for k, v in err.items()})


def mutate(b, mode):
    r = b['release']
    beat = f"enable='eq(n,{r+2})'"
    if mode == 'thread':
        span = f"enable='between(n,{r},{r+4})'"
        graph = (f'drawbox=956:382:8:16:0x132646:fill:{span},'
                 f'drawbox=928:458:8:16:0xfff8d9:fill:{span}')
    elif mode == 'sliver':
        graph = f'drawbox=958:382:2:16:0x132646:fill:{beat}'
    elif mode == 'veil':
        graph = f'drawbox=940:384:40:12:0xd78db8:fill:{beat}'
    elif mode == 'glint':
        graph = f'drawbox=946:474:28:28:0x132646:fill:{beat}'
    elif mode == 'longtip':
        graph = f'drawbox=956:382:8:6:0x132646:fill:{beat}'
    else:
        raise ValueError('unknown control')
    graph += ',setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709'
    return ['-vf', graph, '-c:v', 'libx264', '-threads', '3', '-preset', 'veryfast',
            '-qp', '0', '-pix_fmt', 'yuv420p', '-r', '60', '-fps_mode', 'cfr']


def fault(b):
    r = b['release']
    return (f'add and compensate an 8 px thread F{r}-{r+4}', f'bodies F{r}:', mutate(b, 'thread'))
