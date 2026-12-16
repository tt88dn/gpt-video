"""Decoded costume landmarks for Sunstride. No renderer, timecode overlay or sidecar."""
from collections import defaultdict
from math import isfinite

import numpy as np

from lab.core import require
from lab.posture.guide import angle, guide, thigh_target

# RGB centres, per-channel tolerances and vertical search strips in final pixels.
SWATCHES = {
    'ear': (0x95ffbb, 32, 182, 285),
    'visor': (0x73ecfc, 36, 180, 280),
    'shoulder': (0xfff68a, 17, 250, 372),
    'elbow': (0x47d8ff, 32, 335, 480),
    'wrist': (0xffb313, 21, 297, 490),
    'pelvis': (0xff3976, 33, 455, 553),
    'knee': (0xc2a2ff, 27, 540, 735),
    'far_elbow': (0x6688fa, 28, 335, 480),
    'far_knee': (0x9563ec, 22, 540, 735),
}


def locate(rgb, cx, spec):
    packed,tol,top,bottom = spec
    left = round(cx)-205
    area = rgb[top:bottom,left:left+520]
    match = None
    for plane,k in zip(area.transpose(2,0,1),(16,8,0)):
        c = (packed>>k)&255
        layer = (plane >= max(c-tol,0)) & (plane <= min(c+tol,255))
        match = layer if match is None else match&layer
    # Remove isolated compression specks before measuring support and spread.
    core = match[1:-1,1:-1]
    neighbours = (match[:-2,1:-1].astype('uint8') + match[2:,1:-1] +
                  match[1:-1,:-2] + match[1:-1,2:])
    y,x = np.nonzero(core & (neighbours >= 3))
    x,y = x+1,y+1
    if len(x):
        # Keep dust from biasing the centroid; reject a second substantial patch.
        local = (abs(x-np.median(x)) < 21) & (abs(y-np.median(y)) < 21)
        if local.sum() >= .90*len(x):
            x,y = x[local],y[local]
        return complex(left+x.mean(),top+y.mean()), len(x), int(np.ptp(x)),int(np.ptp(y))
    return 0j,0,0,0


def expected(f,key):
    # Deliberately unobserved crossings. Never impute a far-side observation.
    u = f%48
    if key == 'far_elbow':
        return u <= 2 or 10 <= u <= 27 or u >= 35
    if key == 'far_knee':
        return u <= 5 or 10 <= u <= 29 or u >= 38
    return True


# Coarse independent search windows: phase, lime pad, aqua pad. These are
# search boxes only. Ankle projection and knee flexion use the decoded centres.
SHOES = ((0,180+849j,99+849j),(10,20+849j,-61+849j),(13,-25+849j,-103+829j),
         (16,-68+852j,-130+800j),(18,-107+826j,-155+760j),(21,-177+745j,-203+668j),
         (24,-213+708j,-229+628j),(27,-181+698j,-199+619j),(30,-109+713j,-138+637j),
         (33,-30+740j,-79+676j),(36,54+755j,-15+713j),(40,155+771j,75+760j),
         (43,200+795j,119+796j),(46,203+833j,122+836j),(48,180+849j,99+849j))


def near_ankle(f,b,rgb,x):
    t = f%48
    shift = -(b['step_px']-384)/24*min(t, max(0,2*(24-t)))
    for (a,toe,heel),(z,end,back) in zip(SHOES,SHOES[1:]):
        if a <= t < z:
            u = (t-a)/(z-a)
            break
    pts = []
    for i,c in enumerate((toe+u*(end-toe),heel+u*(back-heel))):
        left,top = round(x+c.real+shift)-28,round(c.imag)-27
        r,g,blue = rgb[top:top+55,left:left+57].transpose(2,0,1)
        mask = ((r>110)&(g>211)&(blue<100) if not i else (r<105)&(g>175)&(blue>190))
        v,h = np.nonzero(mask)
        require(125 <= len(h) <= 238, f'posture unobservable: shoe pad {i} at F{f}')
        pts.append(complex(left+h.mean()-x,top+v.mean()))
    axis = pts[0]-pts[1]
    require(abs(abs(axis)-81)<1.5, f'near pad span changed at F{f}')
    return pts[0]-(71+25j)*axis/abs(axis)


def flexion(f,b):
    """Independent key poses, including the recovery fold and wrap into touchdown."""
    t = f%48
    ref = np.interp(t,[0,2,4,6,8,11,12,16,17,20,22,24,27,30,32,34,38,41,46,47,48],
                      [133,124,120,122,130,150,151,138,132,105,101,101,85,67,65,67,80,97,132,135,133])
    sensitivity = np.interp(t,[0,6,10,12,14,16,19,22,24,48],[0,0,.24,.7,1,1,.5,.1,0,0])
    return float(ref+sensitivity*((b['step_px']-384)/4-(b['roll_deg']-40)))


def landmarks(f,b,rgb):
    x = 902+b['framing_px']*(f/(b['frames']-1)-.5)
    hits = {}
    for k,spec in SWATCHES.items():
        if not expected(f,k):
            continue
        c,n,w,h = locate(rgb,x,spec)
        lo,hi = {'ear':(19,105),'visor':(15,105),'wrist':(50,180),
                 'pelvis':(60,280),'far_elbow':(75,240)}.get(k,(80,440))
        require(lo <= n <= hi and max(w,h) <= 39,
                f'posture unobservable: {k} at F{f} ({n} px, span {w}x{h})')
        hits[k] = c-x
    hits["ankle"] = near_ankle(f,b,rgb,x)
    return hits


def residuals(f,b,m):
    # Subtract camera position exactly once. Then compare relative, observed vectors;
    # a correct speed, intact shoe or whole-body translation cannot cancel a bad arm.
    lift,turn,swing,drive = guide(f)
    hip,sh,el,wr = (m[k] for k in ('pelvis','shoulder','elbow','wrist'))
    chest = sh-complex(11*turn-4,2.4*turn)
    target = complex(b['lean_px']-3*lift,-188)
    d = {'pelvis_px':abs(hip-complex(42,507-16*lift)),
         'torso_px':abs((chest-hip)-target),
         'lean_deg':abs(angle(chest-hip)-angle(target)),
         'head_px':abs((m['ear']-chest)-complex(21+2*drive,-82+1.8*lift)),
         'visor_px':abs(m['visor']-m['ear']-(31-7j)),
         'arm_px':abs(abs(el-sh)-111),'forearm_px':abs(abs(wr-el)-103),
         'elbow_drive_deg':abs(angle(el-sh)-(103-46*swing)),
         'wrist_drive_deg':abs(angle(wr-el)-(-3-48*swing+5*lift))}
    for k,s in [('knee',1),('far_knee',-1)]:
        if k in m:
            v = m[k]-hip-s*complex(5*drive,2*turn)
            d[k+'_radius_px'] = abs(abs(v)-171)
            d[k+'_drive_deg'] = abs(angle(v)-thigh_target(f+(24 if s < 0 else 0),b))
    shin = m['ankle']-m['knee']
    require(abs(shin)>1,f'collapsed shin at F{f}')
    d['shin_px'] = abs(abs(shin)-177)
    d['knee_bend_deg'] = abs(angle((hip+complex(5*drive,2*turn)-m['knee'])/shin)-flexion(f,b))
    if 'far_elbow' in m:
        z = m['far_elbow']-chest+complex(11*turn-4,2.4*turn)
        d['far_arm_px'] = abs(abs(z)-111)
        d['far_elbow_drive_deg'] = abs(angle(z)-(103+46*swing))
    return d


LIMITS = dict(pelvis_px=3.2, torso_px=3.5, lean_deg=1.25, head_px=3, visor_px=3.2,
              arm_px=3.5, forearm_px=3.5, elbow_drive_deg=2, wrist_drive_deg=2,
              knee_radius_px=3.5, knee_drive_deg=6, shin_px=3.5, knee_bend_deg=7, far_knee_radius_px=4.5,
              far_knee_drive_deg=6, far_arm_px=4.5, far_elbow_drive_deg=2.5)


def check_pose(b,sequence,contact):
    require(len(sequence)==b['frames'],'incomplete posture sequence')
    hits,errors,bad = defaultdict(int),defaultdict(list),defaultdict(list)
    for f,m in enumerate(sequence):
        require(m.keys() == ({k for k in SWATCHES if expected(f,k)} | {'ankle'}),
                f'incomplete posture anchors at F{f}')
        for k in m:
            hits[k] += 1
        for k,v in residuals(f,b,m).items():
            require(isfinite(v),f'invalid {k} at F{f}')
            errors[k].append((v,f))
            if v >= LIMITS[k]:
                bad[f].append(k)
    if bad:
        lean,fi = max(errors['lean_deg'])
        head = max(errors['head_px'])[0]
        hip = max(errors['pelvis_px'])[0]
        zones = sorted(set().union(*bad.values()))
        targeted = (list(bad) == list(range(146,155)) and 148 <= fi <= 152 and
                    {'head_px','torso_px','elbow_drive_deg','pelvis_px','knee_drive_deg'}
                    <= set(zones) and 6 < lean < 21 and head > 24 and hip > 17)
        label = 'isolated posture shear' if targeted else 'posture deviation'
        raise ValueError(f'{label}: frames={list(bad)}; peak lean error={lean:.2f} deg at F{fi}; '
                         f'head={head:.2f} px; pelvis={hip:.2f} px; '
                         f"stance={contact['support_frames']} intact, "
                         f"max slide={contact['max_support_slide_px']} px; flags={zones}")
    return dict(profile='CC0 jog timing + authored 2D blocking, side view only',
                frames=len(sequence), observed_frames=dict(hits),
                withheld_at_crossings={k:len(sequence)-n for k,n in hits.items() if n<len(sequence)},
                max_error={k:round(max(v)[0],3) for k,v in errors.items()}, limits=LIMITS)
