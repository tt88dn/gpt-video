"""Run independent decoded contact and projected body checks."""
from math import atan2, degrees

import numpy as np

from lab.core import require
from lab.posture.drawn import check_pose, landmarks

EXTRA_INPUTS = ('lab/posture/__init__.py','lab/posture/jog.json','lab/posture/guide.py',
                'lab/posture/drawn.py','lab/posture/slide.py','tools/reduce_jog.py')

FORMAT = (1920, 1080, 360, False)
LIMIT = 1.6
FIRST, LAST = 146, 154


def validate(b):
    require(all(type(b.get(k)) is int for k in ('step_px','framing_px','roll_deg','lean_px')),
            'use integer lane, framing, roll and lean values')
    require(360 <= b['step_px'] <= 408 and 180 <= b['framing_px'] <= 280 and
            34 <= b['roll_deg'] <= 44 and 24 <= b['lean_px'] <= 36, 'outside the supported shot')


def _point(rgb, box, kind, f):
    left,top,right,bottom = box
    r,g,b = rgb[top:bottom,left:right].transpose(2,0,1)
    if kind == 'diamond':
        mask = (r<120)&(g>195)&(b>155)
        low,high = 700,950
    else:
        mask = ((r<105)&(g>175)&(b>190) if kind=='heel' else
                (r>110)&(g>211)&(b<100))
        low,high = 130,238
    y,x = np.nonzero(mask)
    require(low <= len(x) <= high, f'{kind} lost at F{f}: {len(x)} pixels')
    return complex(left+x.mean(), top+y.mean())


def _sole(rgb, box, f):
    toe, heel = [_point(rgb,box,k,f) for k in ('toe','heel')]
    axis = toe-heel
    require(abs(abs(axis)-81)<1.5, f'pad span changed at F{f}')
    # The lime centre is above the contact, not the contact itself.
    pivot = toe+13j*axis/abs(axis)
    return pivot, toe, degrees(atan2(axis.imag,axis.real))


def measure_contact(f,b,rgb):
    phase = f%24
    body_x = 902+b['framing_px']*(f/(b['frames']-1)-.5)
    expect = body_x+180-b['step_px']*phase/24
    x = round(expect)
    pin = _point(rgb,(x-48,871,x+49,920),'diamond',f)
    require(abs(pin-complex(expect,895))<1.4, f'lane displaced at F{f}')
    surface = pin.imag-33
    if phase>16:
        # Both shoes must clear the line; neither is meant to track a pin.
        cx = round(body_x)
        shoes = [_sole(rgb,(cx+a,590,cx+z,865),f)[0] for a,z in ((-272,-18),(36,275))]
        return dict(pin=pin.real, clearance=min(surface-u.imag for u in shoes))
    pivot, toe, angle = _sole(rgb,(x-117,776,x+49,865),f)
    return dict(pin=pin.real, surface=surface, pivot=pivot, toe=toe.real, angle=angle)


def summarize_contact(b,probes):
    n,step = b['frames'],b['step_px']
    require(len(probes)==n, 'incomplete lane sequence')
    # Switch to the next diamond every step. Remove its world spacing before
    # inspecting all the intervals, including those at the switch.
    lane = [m['pin']-step*(i//24) for i,m in enumerate(probes)]
    travel = [a-z for a,z in zip(lane,lane[1:])]
    speed = step/24-b['framing_px']/(n-1)
    require(max(abs(v-speed) for v in travel)<1.1, 'lane speed changed')
    slip,raw,angle_error,height,air = {},[],[],[],[]
    for i,m in enumerate(probes):
        phase = i%24
        if phase>16:
            require(m['clearance']>1.1, f'no airborne clearance at F{i}')
            air.append(m['clearance'])
            continue
        u = max(0,(phase-10)/6)
        roll = u*u*((3-2*u)*b['roll_deg']+42*(u-1))
        angle_error.append(abs(m['angle']-roll))
        require(angle_error[-1]<1, f'wrong shoe roll at F{i}')
        height.append(abs(m['pivot'].imag-m['surface']))
        require(height[-1]<LIMIT, f'sole off the line at F{i}')
        raw.append(abs(m['toe']-m['pin']))
        slip[i] = m['pivot'].real-m['pin']
    off = [i for i,v in slip.items() if abs(v)>=LIMIT]
    peak = max(slip,key=lambda i: abs(slip[i]))
    if off:
        targeted = (off==list(range(FIRST,LAST+1)) and
                    all(abs(slip[i]-(20-4*abs(i-150)))<LIMIT for i in off))
        why = 'isolated stance slide' if targeted else 'shoe misregistered'
        raise ValueError(f'{why}: frames={off}; peak={slip[peak]:.2f} px at F{peak}; '
                         f'{len(travel)} lane intervals intact')
    return dict(steps=n//24, lane_intervals=len(travel),
                lane_speed_range_px_per_frame=[round(min(travel),3),round(max(travel),3)],
                support_frames=len(slip), rolling_frames=sum(i%24>10 for i in slip),
                flight_frames=len(air), flight_shoes_checked=2*len(air),
                min_air_gap_px=round(min(air),3), max_angle_error_deg=round(max(angle_error),3),
                max_uncorrected_toe_offset_px=round(max(raw),3),
                max_support_slide_px=round(abs(slip[peak]),3),
                max_line_error_px=round(max(height),3), contact_limit_px=LIMIT)


def keyframes(b):
    return [0,8,16,20,32,150,160,b['frames']-1]


def shoe_fault(b):
    # Displace just the low shoe strip. Ease in from the ankle to leave
    # the upper leg and the ground line in their original positions.
    def shift(px):
        return f"p(X-({px}*(5-abs(N-4)))*clip(3*Y/H,0,1),Y)"
    graph = ('[0:v]split[main][foot];'
             f'[foot]trim=start_frame={FIRST}:end_frame={LAST+1},crop=416:66:734:796,'
             f"geq=lum='{shift(4)}':cb='{shift(2)}':cr='{shift(2)}'[slide];"
             f"[main][slide]overlay=734:796:repeatlast=0:eof_action=pass:enable='between(n,{FIRST},{LAST})'")
    args = ['-filter_complex_threads','2','-filter_complex',graph,'-c:v','libx264',
            '-threads','3','-preset','veryfast','-qp','0','-pix_fmt','yuv420p']
    return f'slide planted shoe out and back at F{FIRST}–{LAST}', 'isolated stance slide', args


def measure(f,b,rgb):
    return measure_contact(f,b,rgb), landmarks(f,b,rgb)


def summarize(b,probes):
    contact = summarize_contact(b,[a for a,p in probes])
    posture = check_pose(b,[p for a,p in probes],contact)
    return {**contact, 'posture':posture}


def fault(b):
    # Bend the upper silhouette, leaving the lane, both shoes and knee patches
    # untouched. Manipulate decoded YUV, never the guide or the renderer.
    def warp(scale):
        y = f'({scale}*Y+100)'
        slide = (f'(62-0.45*clip({y}-232,0,198))*clip(({y}-125)/80,0,1)'
                 f'*clip((570-{y})/55,0,1)*clip(({scale}*X-10)/80,0,1)'
                 f'*clip((610-{scale}*X)/70,0,1)')
        return f'p(X-({slide})*(5-abs(N-4))/{5*scale},Y)'
    graph = ('[0:v]split[base][body];'
             '[body]trim=start_frame=146:end_frame=155,crop=640:480:580:100,'
             f"geq=lum='{warp(1)}':cb='{warp(2)}':cr='{warp(2)}'[warp];"
             "[base][warp]overlay=580:100:repeatlast=0:eof_action=pass:enable='between(n,146,154)'")
    args = ['-filter_complex_threads','2','-filter_complex',graph,'-c:v','libx264',
            '-threads','3','-preset','veryfast','-qp','0','-pix_fmt','yuv420p']
    return 'shear posture above both shoes at F146–154','isolated posture shear',args
