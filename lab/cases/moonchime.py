"""Read a ruby from compressed pictures; a loop is more than two endpoints."""
import numpy as np
from lab.core import require

FORMAT = (1920, 1080, 300, False)
EXTRA_INPUTS = ('tools/moonchime_pair.py',)
SPLIT = 310
DISTANCE_PX = 1.0
VELOCITY_PX = 0.95


def validate(b):
    require(b.get('join') in ('crossing','turn'), 'declare a crossing or a turn at the join')


def keyframes(b):
    return [0,37,75,112,150,188,262,299]


def measure(f,b,rgb):
    # Inspect the entire swing envelope, not a window centred on the target.
    # The outer red edge remains visible despite irregular facets and glints.
    red,green,blue = rgb[580:985,350:1570].transpose(2,0,1)
    ruby = (red>198) & (green<116) & (blue<135)
    yy,xx = np.nonzero(ruby)
    require(8350 <= len(xx) <= 9750 and 103<=np.ptp(xx)<=111 and 103<=np.ptp(yy)<=111,
            f'ruby absent, split or obscured at F{f}')

    def centre(mask):
        lo = np.argmax(mask,axis=1)
        hi = mask.shape[1]-1-np.argmax(mask[:,::-1],axis=1)
        rows = mask.any(axis=1) & (hi-lo>50)
        require(rows.sum()>=90,f'ruby rim incomplete at F{f}')
        return float(np.mean((lo+hi)[rows])*.5)
    return (350+centre(ruby),580+centre(ruby.T))


def target(b):
    # Design contract: hinge (960, 222), radius 674, +/-0.85 radians;
    # two 150-sample oscillations. Rightmost turn is a quarter-cycle advance.
    indices = np.arange(b['frames'],dtype=float)
    if b['join']=='turn':
        indices += 37.5
    a = .85*np.sin(indices*np.pi/75)
    return np.column_stack((960+674*np.sin(a),222+674*np.cos(a)))


def steps(points):
    """Step i runs from frame i to i+1, including the wrap."""
    return np.roll(points,-1,axis=0)-points


def window(points):
    v = steps(np.asarray(points))
    return np.round(v[[-3,-2,-1,0,1]],4).tolist()


def summarize(b,probes):
    pos = np.asarray(probes,dtype=float)
    n = b['frames']
    require(pos.shape==(n,2) and np.isfinite(pos).all(),'incomplete ruby track')
    design = target(b)
    got,want = steps(pos),steps(design)
    dv = np.linalg.norm(got-want,axis=1)
    error = np.linalg.norm(pos-design,axis=1)
    # Check the three steps bracketing the join first. The wrap itself
    # can be exactly right even when both its neighbours point backwards.
    for i in [n-1,n-2,0,*range(1,n-2)]:
        region = 'seam' if i < 5 or i >= n-6 else 'swing'
        require(dv[i] <= VELOCITY_PX,
                f'{region} velocity F{i}->F{(i+1)%n}: '
                f'({got[i,0]:+.2f}, {got[i,1]:+.2f}) instead of '
                f'({want[i,0]:+.2f}, {want[i,1]:+.2f}) px/frame')
    require(error.max()<=DISTANCE_PX,f'ruby misplaced at F{error.argmax()}')
    approach = pos[0,0]-pos[-3,0]
    departure = pos[3,0]-pos[0,0]
    require(approach>0 and (departure>0 if b['join']=='crossing' else departure<0),
            'wrong direction through the join')
    return dict(join=b['join'],centres=len(pos),cyclic_velocity_checks=n,
                incoming_3frame_dx_px=round(float(approach),4),
                outgoing_3frame_dx_px=round(float(departure),4),
                seam_steps=11,seam_interval='F294 through F5 of the next cycle',
                central_steps='F297->298, F298->299, F299->0, F0->1, F1->2',
                measured_xy_px_per_frame=window(pos),target_xy_px_per_frame=window(design),
                max_position_error_px=round(float(error.max()),4),position_limit_px=DISTANCE_PX,
                max_vector_error_px_per_frame=round(float(dv.max()),4),vector_limit_px_per_frame=VELOCITY_PX,
                max_seam_vector_error_px_per_frame=round(float(max(dv[-6:].max(),dv[:5].max())),4))


def permute(b,order):
    # Shuffle only the lower plate. At the edited phases the rod is hidden
    # behind the static dial at this row; the upper planet keeps its timing.
    require(len(order)==b['frames'] and all(type(i) is int and 0<=i<len(order) for i in order),
            'invalid lower-plate order')
    seq = ' '.join(map(str,order))
    graph = (f"[0:v]split[top][low];[top]crop=iw:{SPLIT}:0:0[head];"
             f"[low]crop=iw:ih-{SPLIT}:0:{SPLIT},shuffleframes=mapping='{seq}'[tail];"
             "[head][tail]vstack,settb=1/60,setpts=N,"
             "setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709")
    return ['-filter_complex_threads','2','-filter_complex',graph,
            '-c:v','libx264','-threads','3','-preset','veryfast','-qp','0',
            '-pix_fmt','yuv420p','-r','60','-fps_mode','cfr']


def fault(b):
    order = list(range(b['frames']))
    other = 298 if b['join']=='crossing' else 295
    order[1],order[other] = order[other],order[1]
    return (f'swap the lower plates of F1 and F{other}, keeping both endpoints',
            'seam velocity ',permute(b,order))
