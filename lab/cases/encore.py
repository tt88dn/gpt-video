"""Read the costume's two visible jewels, separately from the pose author."""
from math import atan2, degrees, hypot

import numpy as np

from lab.core import require
from lab.posture.target import evaluate, validate as validate_phase

EXTRA_INPUTS = ('lab/posture/__init__.py', 'lab/posture/target.py')
FORMAT = (1920,1080,240,False)


def validate(b):
    t = b.get('hold')
    validate_phase(t,b['frames'])
    require((t['first'],t['last']) == (120,149), 'this stage is blocked for F120–149')
    require(-15 <= t['angle_deg'] <= 15 and 1 <= t['tolerance_deg'] <= 5,
            'outside the supported pose or tolerance')


def keyframes(b):
    return [0,36,65,90,120,149,204,239]


def jewel(rgb,x,y,name,f):
    r,g,b = rgb[y-47:y+47,x-110:x+110].transpose(2,0,1)
    mask = ((r<130)&(g>191)&(b>135) if name=='brooch'
            else (r<128)&(g<153)&(b>201))
    yy,xx = np.nonzero(mask)
    require(690 <= len(xx) <= 1040 and np.ptp(xx) <= 37 and np.ptp(yy) <= 37,
            f'unknown {name} at F{f}: absent, clipped or ambiguous')
    return float(x-110+xx.mean()),float(y-47+yy.mean())


def measure(f,b,rgb):
    x,y = jewel(rgb,960,422,'brooch',f)
    u,v = jewel(rgb,960,640,'buckle',f)
    length = hypot(x-u,v-y)
    require(hypot(u-960,v-640) < 2 and abs(length-218)<2, f'costume displaced at F{f}')
    return degrees(atan2(x-u,v-y)),complex(x-u,y-v)/length


def continuity(probes):
    angles,centres = zip(*probes)
    delta = max(abs((y-x+180)%360-180) for x,y in zip(angles,angles[1:]))
    step = max(abs(y-x) for x,y in zip(centres,centres[1:]))
    jump = max(abs(y-(x+z)/2) for x,y,z in zip(centres,centres[1:],centres[2:]))
    require(delta<1 and step<.02 and jump<.012, 'torso discontinuity')
    return dict(peak_angle_step_deg=round(delta,5), peak_unit_step=round(step,6),
                peak_unit_midpoint_error=round(jump,6), intervals=len(angles)-1)


def summarize(b,probes):
    require(len(probes)==b['frames'], 'incomplete body sequence')
    motion = continuity(probes)
    angles = [angle for angle,_ in probes]
    t = b['hold']
    result = evaluate(angles,t)
    if result['status'] != 'MATCH':
        sign = 1 if t['angle_deg'] <= 0 else -1
        alternative = dict(t,angle_deg=t['angle_deg']+sign*15)
        other = evaluate(angles,alternative)
        full = result['missed_frames']==list(range(t['first'],t['last']+1))
        if full and other['status']=='MATCH':
            raise ValueError(f"smooth pose mismatch at F120–149: all 30 miss {t['angle_deg']}°, "
                             f"all 30 match {alternative['angle_deg']}°; "
                             f"peak step {motion['peak_angle_step_deg']}°")
        raise ValueError(f'hold not confirmed: {result}')
    return dict(continuity=motion, hold=result, jewel_pairs=len(angles))


def fault(b):
    # Rotate around the buckle at (960,640) without moving the stage or the legs.
    # Padded crop is centred there. Limit the overlay to an annulus between
    # the belt and the star. The pre-trimmed filter's first frame is F91.
    sign = 1 if b['hold']['angle_deg']<=0 else -1
    rotation = f'{sign}*PI/360*min(30,min(n+1,88-n))'
    mask = ("between(hypot(X-320,Y-496),63,484)*"
            "min(1,lt(Y,394)+lt(Y,487-0.28*abs(X-320)))")
    graph = ("[0:v]split[base][pose];"
             "[pose]trim=start_frame=91:end_frame=179,crop=1240:1060:340:20,pad=1240:1240:0:0,"
             f"rotate=angle='{rotation}',crop=640:484:300:124,format=yuva420p,"
             f"geq=lum='lum(X,Y)':cb='cb(X,Y)':cr='cr(X,Y)':a='255*{mask}'[fault];"
             "[base][fault]overlay=640:144:repeatlast=0:eof_action=pass:enable='between(n,91,178)'")
    args = ['-filter_complex_threads','3','-filter_complex',graph,'-c:v','libx264',
            '-threads','3','-preset','veryfast','-qp','0','-pix_fmt','yuv420p']
    return (f'rotate torso {sign*15:+d}° over 30 frames, hold F120–149, return',
            'smooth pose mismatch at F120–149:',args)
