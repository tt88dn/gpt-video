"""Observe a real wax seal in decoded RGB; project it onto the chart, not its clock."""
from functools import lru_cache

import numpy as np

from lab.core import require

FORMAT = (1920, 1080, 360, False)
EXTRA_INPUTS = ('tools/gullpost_pair.py',)


def validate(b):
    require(b.get('timing') in ('distance', 'bells'), 'choose distance or bells timing')
    xs = b.get('buoys_x')
    require(type(xs) is list and len(xs) == 7 and all(type(x) is int for x in xs)
            and xs[0] == 210 and xs[-1] == 1710
            and min(y-x for x, y in zip(xs, xs[1:])) >= 92,
            'need seven ordered buoys from 210 to 1710, at least 92 px apart')


def keyframes(b):
    return [0, 60, 119, 180, 220, 280, 331, 359]


def wax(rgb):
    r, g, b = rgb.transpose(2, 0, 1)
    return (r > 215) & (g < 93) & (b < 124)


def measure(f, b, rgb):
    # Coarse search of the whole picture, not a crop around a predicted centre.
    ys, xs = np.nonzero(wax(rgb[::4, ::4]))
    require(150 <= len(xs) <= 245 and np.ptp(xs) <= 21 and np.ptp(ys) <= 21,
            f'missing or multiple postal seals at F{f}')
    x0, y0 = int(xs.min())*4-10, int(ys.min())*4-10
    require(0 <= x0 <= 1820 and 0 <= y0 <= 980, f'seal cropped at F{f}')
    tile = rgb[y0:y0+100, x0:x0+100]
    mask = wax(tile)
    require(2860 <= mask.sum() <= 3500, f'broken wax rim at F{f}')

    def centre(rows):
        left = rows.argmax(axis=1)
        right = 99-rows[:, ::-1].argmax(axis=1)
        chords = (right-left > 30) & rows.any(axis=1)
        require(66 <= chords.sum() <= 77 and 72 <= (right-left)[chords].max() <= 80,
                f'postal seal shape mismatch at F{f}')
        return float(((left+right)[chords]/2).mean())

    x, y = centre(mask), centre(mask.T)
    # The light paper inside the wax must remain visible as well.
    r, g, blue = tile[round(y)-16:round(y)+17, round(x)-24:round(x)+25].transpose(2, 0, 1)
    require(((r > 217) & (g > 192) & (blue > 135)).sum() >= 1000,
            f'missing envelope at F{f}')
    return x0+x, y0+y


@lru_cache(maxsize=1)
def reference():
    # Independent one-pixel chords of the chart equation. No artist positions,
    # renderer lookup table, waypoint index or frame time enters projection.
    x = np.arange(210, 1711)
    theta = (x-210)*np.pi/750
    y = 740-(x-210)*77/300-200*np.sin(theta)+53*np.sin(2*theta)
    polyline = np.column_stack([x, y])
    along = np.diff(polyline, axis=0)
    lengths = np.hypot(*along.T)
    return polyline[:-1], along/lengths[:, None], lengths, np.r_[0., np.cumsum(lengths)]


def project(point):
    starts, unit, lengths, accumulated = reference()
    delta = point-starts
    offset = np.clip((delta*unit).sum(axis=1), 0, lengths)
    error = np.hypot(*(delta-offset[:, None]*unit).T)
    i = error.argmin()
    return float(accumulated[i]+offset[i]), float(error[i])


def inspect_path(b, probes):
    require(len(probes) == b['frames'], 'incomplete crossing')
    observed, lateral = np.array([project(point) for point in probes]).T
    require(lateral.max() < 1.2, f'off route at F{lateral.argmax()}: {lateral.max():.2f} px')
    lengths = reference()[-1]
    buoys = lengths[np.array(b['buoys_x'])-210]
    time = np.linspace(0, 1, len(probes))
    target = (time*lengths[-1] if b['timing'] == 'distance'
              else np.interp(time, np.linspace(0, 1, 7), buoys))
    return observed, lateral, target, buoys


def summarize(b, probes):
    observed, lateral, target, buoys = inspect_path(b, probes)
    error = abs(observed-target)
    peak = int(error.argmax())
    require(error.max() < 1.2, f'route phase mismatch at F{peak}: '
            f'{observed[peak]:.2f} vs {target[peak]:.2f} px along the chart')
    require(np.all(np.diff(observed) > 0), 'postal seal reversed or stalled')
    speed = (observed[12:]-observed[:-12])/12
    intended = (target[12:]-target[:-12])/12
    speed_error = abs(speed-intended)
    require(speed_error.max() < .14, f'12-frame pace mismatch at F{speed_error.argmax()+12}')
    crossings = np.interp(buoys, observed, np.arange(len(probes)))
    # Inverting sampled targets would move fractional arrivals at changes
    # in speed. Use the exact authored schedule, including half frames.
    ideal = ((len(probes)-1)*buoys/buoys[-1] if b['timing'] == 'distance'
             else np.linspace(0, len(probes)-1, 7))
    require(abs(crossings-ideal).max() < .70, 'buoy crossing late or early')
    return dict(timing=b['timing'], observed_frames=len(probes), route_px=round(float(buoys[-1]), 4),
                leg_lengths_px=np.diff(buoys).round(3).tolist(),
                buoy_frames=crossings.round(3).tolist(), intended_buoy_frames=ideal.round(3).tolist(),
                max_cross_track_px=round(float(lateral.max()), 4),
                max_phase_error_px=round(float(error.max()), 4), phase_limit_px=1.2,
                pace_windows=len(speed), window_frames=12,
                max_pace_error_px_per_frame=round(float(speed_error.max()), 5),
                pace_limit_px_per_frame=.14,
                observed_pace_px_per_frame=[round(float(x), 4) for x in (speed.min(), speed.max())])


def fault(b):
    # Normal timestamps, no adjacent duplicates, but one pair reversed per second.
    order = list(range(60))
    order[29], order[30] = 30, 29
    return ('swap samples 29 and 30 of each second', 'route phase mismatch at F',
            ['-vf', 'shuffleframes='+' '.join(map(str, order)), '-c:v', 'libx264',
             '-preset', 'veryfast', '-threads', '3', '-qp', '0', '-pix_fmt', 'yuv420p'])
