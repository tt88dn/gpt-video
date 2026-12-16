"""Shot-specific transfer ranges for a side-view 48-frame animation, not human limits."""
import json
from math import atan2, degrees, isfinite
from pathlib import Path
from lab.core import require

# CC0 jog reduction: heave, shoulder turn, arm drive and leg drive.
SOURCE = json.loads(Path(__file__).with_name('jog.json').read_text())
# Separate blocking notes for the thigh. Screen angles from the rightward axis
# increase clockwise. Flexion is allowed to change with the lane and toe roll.
THIGH = ((0,55),(4,59),(7,70),(11,93),(13,96),(18,93),(20,98),
         (23,111),(25,113),(27,106),(30,85),(34,57),(36,46),(39,36),
         (41,35),(44,41),(47,53),(48,55))


def guide(f):
    return SOURCE[f%48]


def angle(v):
    return degrees(atan2(v.imag,v.real))


def thigh_target(f,b):
    t = f%48
    for (a,u),(z,v) in zip(THIGH,THIGH[1:]):
        if a <= t < z:
            nominal = u+(v-u)*(t-a)/(z-a)
            lane = (b['step_px']-384)/24
            lift = (b['roll_deg']-40)/6
            # Larger lanes reach farther back. The correction fades away
            # once the ankle has left this support interval.
            weight = max(0,min(t/13,(23-t)/8,1))
            return nominal+weight*(5*lane-3.5*lift)
    raise ValueError('invalid phase')


def audit_rig(f,b,x,q):
    """Inspect both sides, even where one side will be hidden by the drawing."""
    lift,turn,swing,drive = guide(f)
    def test(value, bound, part):
        require(isfinite(value) and abs(value) < bound, f'rig: {part} at F{f}')
    test(abs(q['hip']-complex(x+42,507-16*lift)),.25,'pelvis')
    test(abs((q['chest']-q['hip'])-complex(b['lean_px']-3*lift,-188)),.25,'trunk')
    test(abs((q['head']-q['chest'])-complex(21+2*drive,-82+1.8*lift)),.25,'head')
    for name,s in [('near',1),('far',-1)]:
        limb = q[name]
        sh,el,wr,hip,knee,ankle = (limb[k] for k in
                                     ('shoulder','elbow','wrist','hip','knee','ankle'))
        test(abs(sh-q['chest']-s*complex(11*turn-4,2.4*turn)),.25,name+' shoulder')
        test(abs(hip-q['hip']-s*complex(5*drive,2*turn)),.25,name+' hip')
        for key,v,length in [('upper arm',el-sh,111),('forearm',wr-el,103),
                             ('thigh',knee-hip,171),('shin',ankle-knee,177)]:
            test(abs(v)-length,.1,name+' '+key)
        test(angle(el-sh)-(103-46*s*swing),.8,name+' elbow drive')
        test(angle(wr-el)-(-3-48*s*swing+5*lift),.8,name+' wrist drive')
        test(angle(knee-hip)-thigh_target(f+(24 if s < 0 else 0),b),5,name+' knee drive')
        # Rule out the reflected IK solution and pathological near-straight flips.
        bend = angle((ankle-knee)/(knee-hip))
        require(10 < bend < 135, f'rig: {name} folded knee at F{f}')
