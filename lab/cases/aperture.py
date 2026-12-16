"""Decoded probes and fault injection for aperture."""
from math import hypot, pi, sin, sqrt
import numpy as np
from lab.core import require

FORMAT = (1920, 1080, 360, False)


def validate(brief):
    keys = ('open_at', 'close_at', 'blades', 'sweep')
    require(all(type(brief[k]) is int for k in keys), 'use integer lens parameters')
    require(8 <= brief['open_at'] <= 95 and brief['open_at']+115 <= brief['close_at'] <= 245
            and 6 <= brief['blades'] <= 12 and 140 <= brief['sweep'] <= 315,
            'invalid aperture timing, iris or sweep')


def _spline(frame, start, end):
    t = min(1.0, max(0.0, (frame-start)/(end-start)))
    return 1-(1-t)**2*(1+2*t)


def measure(frame, b, rgb):
    # Extract the turquoise opening. The gold bezel, shutter and backdrop are not probes.
    screen_x = 1170-b['sweep']*_spline(frame, 0, 375)
    screen_y = 530+26*sin(frame/76)
    x0,y0 = int(screen_x)-247,int(screen_y)-247
    r,g,blue = rgb[y0:y0+495,x0:x0+495].transpose(2,0,1)
    ys, xs = np.nonzero((g>165) & (blue>150) & (r.astype(int)+32<g))
    require(len(xs)>1000, f'iris missing at F{frame}')
    drift = hypot(xs.mean()+x0-screen_x, ys.mean()+y0-screen_y)
    require(drift < 2, f'axis drift at F{frame}: {drift:.3f} px')
    z = .94+.294*_spline(frame,0,176)-.175*_spline(frame,184,375)
    blades = b['blades']
    observed = sqrt(2*len(xs)/(blades*sin(2*pi/blades)))/z
    expected = 47+105*(_spline(frame,b['open_at'],b['open_at']+94)
                       -_spline(frame,b['close_at'],b['close_at']+98))
    error = abs(observed-expected)
    require(error < 4, f'aperture travel error at F{frame}: {error:.2f} px')
    return float(drift), float(error), float(observed)


def keyframes(b):
    return [0, b['open_at']+39, b['open_at']+94, b['close_at'], b['close_at']+48, b['frames']-1]


def summarize(b, probes):
    d,e,r = zip(*probes)
    return dict(max_axis_drift_px=round(max(d),3), max_radius_error_px=round(max(e),3),
                   min_radius_px=round(min(r),3), max_radius_px=round(max(r),3))


def fault(b):
    f = b['open_at'] + 95
    roi = "x=530:y=245:w=943:h=576"
    why, fault = 'iris missing', 'remove aperture for one frame'
    # Decode/filter/re-encode so the checker cannot see authoring state.
    draw = f"drawbox={roi}:color=0x303030:t=fill:enable=eq(n\\,{f})"
    args = ['-vf', draw, '-c:v', 'libx264', '-crf', '15', '-preset', 'veryfast',
            '-threads', '3', '-pix_fmt', 'yuv420p']

    return fault, why, args
