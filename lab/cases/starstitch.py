"""Read the shoulder and cuff buttons in delivered footage, not the drawing rig."""
from math import atan2, degrees, sin, tau
import numpy as np

from lab.core import require

FORMAT = (1080, 1920, 360, False)
LIMIT = 2.4       # Table pixels at the cuff, after camera registration.
THRESHOLD = 3.0   # Below a two-degree step at radius 196, above centroid noise.


def validate(b):
    require(all(type(b.get(k)) is int for k in ('hold','sweep_px','push_percent')),
            'use integer exposure and camera parameters')
    require(b['hold'] in (3,4) and 110 <= b['sweep_px'] <= 146 and
            10 <= b['push_percent'] <= 16, 'outside the supported shot')
    a = b['angles_deg']
    require(isinstance(a,list) and len(a)==30 and
            all(type(v) is int and -16<=v<=65 for v in a),
            'expect 30 bounded integer sleeve angles')
    require(min(abs(i-j) for i,j in zip(a,a[1:]+a[:1])) >= 2,
            'pose changes must clear two degrees, including the wrap')
    require(8 <= a[10]-a[9] <= 13 and a[15]==max(a) and a[15]>=62,
            'preserve the test lift and star release')


def _button(region, pos, colour, f):
    red,green,blue = region.transpose(2,0,1)
    if colour=='cuff':
        mask = (red<131)&(green>154)&(blue>224)
    else:
        mask = (red<115)&(green>190)&(blue>147)&(blue<216)
    y,x = np.nonzero(mask)
    require(690 <= len(x) <= 2030, f'{colour} button lost at F{f}')
    return complex(pos[0]+x.mean(),pos[1]+y.mean())


def measure(f,b,rgb):
    # A level, front-facing table; the two visible shoulder pins define
    # translation and magnification. Track a third pin independently.
    t = f/(b['frames']-1)
    z = 1+b['push_percent']*(t-.5)/100
    offset = complex(540+b['sweep_px']*(.5-t),1170+26*sin(t*tau))
    left,right = [offset+complex(x,20)*z for x in (-297,13)]
    pins = []
    for target in (left,right):
        i,j = round(target.real)-38, round(target.imag)-38
        pins.append(_button(rgb[j:j+77,i:i+77],(i,j),'shoulder',f))
    p,q = pins
    drift = max(abs(p-left),abs(q-right))
    require(drift<1.65, f'camera mark displaced at F{f}: {drift:.2f} px')
    w = _button(rgb[906:1340,532:937],(532,906),'cuff',f)
    local = 310*(w-q)/(q-p)
    raw = -degrees(atan2(local.imag,local.real))
    return dict(axis=(p.real+q.real)*.5, span=abs(q-p), drift=drift,
                local=local, angle=raw, radius=abs(local))


def summarize(b,probes):
    n,h = b['frames'],b['hold']
    require(len(probes)==n,'incomplete exposure sequence')
    # An independently changing backdrop is not evidence of a moving lens.
    travel = [probes[i]['axis']-probes[i+4]['axis'] for i in range(n-4)]
    require(min(travel)>.48,'camera stalled or reversed during a four-frame interval')
    angles = b['angles_deg']
    errors = [abs(m['angle']-angles[(i//h)%30]) for i,m in enumerate(probes)]
    off = [i for i,e in enumerate(errors) if e>.85]
    jumps = {i:abs(probes[i]['local']-probes[i-1]['local']) for i in range(1,n)}
    missing = [i for i,v in jumps.items() if i%h==0 and v<=THRESHOLD]
    extra = [i for i,v in jumps.items() if i%h!=0 and v>THRESHOLD]
    if off or missing or extra:
        f = 40*h
        expected = (off==list(range(f,f+h)) and missing==[f] and not extra and
                    all(abs(probes[i]['angle']-angles[9])<.85 for i in off))
        why = 'one skipped exposure' if expected else 'off-sheet movement'
        raise ValueError(f'{why}: wrong frames={off}, missing={missing}, early={extra}; '
                         f'{n-4} camera intervals still moving; '
                         f'max angle error={max(errors):.2f} degrees')
    radial = max(abs(m['radius']-196) for m in probes)
    require(radial<LIMIT,f'cuff radius changed by {radial:.2f} px')
    return dict(exposure_frames=h, distinct_exposures=n//h, shot_frames=n,
                measured_pose_boundaries=n//h-1, intentional_hold_pairs=n-n//h,
                max_hold_motion_px=round(max(v for i,v in jumps.items() if i%h),3),
                min_pose_motion_px=round(min(v for i,v in jumps.items() if not i%h),3),
                pose_threshold_px=THRESHOLD, worst_radius_error_px=round(radial,3),
                radius_limit_px=LIMIT, max_angle_error_deg=round(max(errors),3),
                angular_limit_deg=.85, camera_intervals=len(travel),
                min_four_frame_camera_travel_px=round(min(travel),3),
                pin_span_px=[round(probes[i]['span'],3) for i in (0,-1)],
                max_pin_drift_px=round(max(m['drift'] for m in probes),3))


def keyframes(b):
    h = b['hold']
    return [0,10*h,16*h,25*h,39*h,40*h,53*h,68*h,b['frames']-1]


def fault(b):
    # Freeze only the puppet's outer arm for one additional exposure. The
    # shoulder pins, moving camera and full stream clock keep advancing.
    h = b['hold']
    start = 40*h
    stop = start+h-1
    graph = ('[0:v]split[main][sleeve];[sleeve]crop=464:548:616:808,'
             f'tpad=start={h}:start_mode=clone[late];'
             f"[main][late]overlay=616:808:shortest=1:enable='between(n,{start},{stop})'")
    args = ['-filter_complex',graph,'-c:v','libx264','-threads','3','-preset','veryfast',
            '-crf','15','-pix_fmt','yuv420p']
    return f'hold previous outer sleeve for F{start}–{stop}', 'one skipped exposure', args
