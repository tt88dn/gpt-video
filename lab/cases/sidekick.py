"""Infer contact intervals before testing either local angular lock."""
from functools import lru_cache
from importlib import metadata

import numpy as np

from lab.core import require

FORMAT = (1920,1080,300,False)
EXTRA_INPUTS = ('lab/motion/requirements.txt','tools/sidekick_pair.py')
OPENCV = '4.13.0.92'
ROWS = np.arange(500,548)
LIMITS = dict(state_error=0, pivot_px=.95, edge_px=3.25, orbit_px=.9,
              lock_deg=.42, registration_deg=.50, label_deg=.40, step_deg=.48)


@lru_cache(maxsize=1)
def backend():
    try:
        import cv2
        version=metadata.version('opencv-python-headless')
    except (ImportError,OSError,metadata.PackageNotFoundError) as exc:
        raise ValueError('unknown: install lab/motion/requirements.txt for Sidekick') from exc
    require(version==OPENCV and cv2.__version__=='4.13.0',
            f'unknown: Sidekick requires opencv-python-headless {OPENCV}')
    return cv2


def validate(b):
    require(type(b.get('solo_deg')) is int and 150<=b['solo_deg']<=210,
            'solo_deg must be an integer in 150..210')
    require(type(b.get('travel_px')) is int and 200<=b['travel_px']<=240
            and b['travel_px']%2==0,'travel_px must be an even integer in 200..240')


def keyframes(b):
    return [0,72,89,150,217,228,245,299]


def markers(mask,number,size,f,name):
    cv=backend()
    _,_,stats,centres=cv.connectedComponentsWithStats(mask,connectivity=8)
    ids=np.flatnonzero(stats[1:,cv.CC_STAT_AREA]>50)+1
    why=f'unknown: {name} hidden or ambiguous F{f}'
    require(len(ids)==number,why)
    for i in ids:
        x,y,w,h,area=stats[i]
        require(size[0]<=min(w,h)<=max(w,h)<=size[1] and abs(w-h)<=3
                and .70<=area/(w*h)<=.86,why)
    return centres[ids]+[200,184]


def angle_pair(f,o,points):
    delta=points-o
    radii=np.linalg.norm(delta,axis=1)
    ids=np.flatnonzero(radii<278)
    why=f'unknown: cannot assign both indices F{f}'
    require(len(ids)==2,why)
    ordered=ids[np.argsort(radii[ids])]
    err=np.abs(radii[ordered]-[123,244])
    require(max(err)<5,why)
    x,y=delta[ordered].T
    return np.rad2deg(np.arctan2(y,x)),float(max(err))


def edges(f,rgb,pivots):
    """Read both traction bands in the same 48 decoded rows; do not just infer from centres."""
    cv=backend()
    patch=rgb[500:548,864:1164]
    left=cv.inRange(patch,(193,28,0),(255,128,96))
    right=cv.inRange(patch,(37,121,203),(137,198,255))
    # Reject unrelated colour inside the spindle or between the two rims.
    cols=np.arange(864,1164)
    left[:,abs(cols-pivots[0,0]-311)>19]=0
    right[:,abs(cols-pivots[1,0]+311)>19]=0
    for m in (left,right):
        # Each row needs a substantial, contiguous piece of its band.
        core=cv.erode(m,np.ones((1,9),np.uint8),borderType=cv.BORDER_CONSTANT,borderValue=0)
        extent=np.count_nonzero(m,axis=1)
        require(np.all((extent>=12)&(extent<=24)) and core.any(axis=1).all(),
                f'unknown: incomplete running edge F{f}')
    west=1163-np.argmax(left[:,::-1],axis=1)
    east=864+np.argmax(right,axis=1)
    widths=np.sqrt(320**2-(ROWS-pivots[:,1,None])**2)
    expected=pivots[:,0,None]+widths*np.array([[1],[-1]])
    # Convert each last/first pixel centre into the facing pixel boundary.
    loss=np.abs(np.array([west+.5,east-.5])-expected)
    gap=float(np.median(east-west-1+widths.sum(axis=0)-640))
    return gap,float(loss.max())


def contact(f,gap,spacing):
    # Never bridge an uncertain observation using neighbouring frames.
    if abs(gap)<=3 and abs(spacing)<=1.5:
        return True
    if gap>=5 and spacing>=5 and abs(gap-spacing)<=3.25:
        return False
    raise ValueError(f'unknown: conflicting or unresolved contact F{f}')


def measure(f,b,rgb):
    require(rgb.shape==(1080,1920,3) and rgb.dtype==np.uint8,'unknown: invalid deck raster')
    cv=backend()
    roi=rgb[184:868,200:1810]
    pivots=markers(cv.inRange(roi,(187,0,123),(255,71,221)),2,(41,49),f,'spindle')
    pivots=pivots[np.argsort(pivots[:,0])]
    require(np.all(abs(pivots[:,1]-524)<12) and 548<pivots[0,0]<596
            and 1188<pivots[1,0]<1478,f'unknown: deck outside calibration F{f}')
    dots=markers(cv.inRange(roi,(0,184,109),(93,255,212)),4,(28,40),f,'index')
    angles,orbits=zip(*(angle_pair(f,o,dots) for o in pivots))
    gap,edge=edges(f,rgb,pivots)
    return dict(centres=pivots.tolist(),angles=np.array(angles).tolist(),
                orbit=max(orbits),gap=gap,edge=edge,
                touch=contact(f,gap,pivots[1,0]-pivots[0,0]-640))


def targets(b):
    f=np.arange(b['frames'])
    ramp=np.clip((np.abs(f-150)-42)/36,0,1)
    travel=np.rint(b['travel_px']*np.cos(ramp*np.pi/2))
    centres=np.zeros((len(f),2,2))
    centres[:]=[[571.5,523.5],[1211.5,523.5]]
    centres[:,1,0]+=travel
    u=np.clip((f-108)/84,0,1)
    return centres,np.column_stack((2*f-40,220-2*f+b['solo_deg']*(3*u*u-2*u*u*u)))


def wrap(x):
    return (x+180)%360-180


def diagnostics(b,probes):
    n=b['frames']
    require(len(probes)==n and all(type(p['touch']) is bool for p in probes),
            'unknown: incomplete contact history')
    def series(field,*shape):
        a=np.asarray([p[field] for p in probes],dtype=float)
        require(a.shape==(n,*shape) and np.isfinite(a).all(),f'unknown: invalid {field}')
        return a
    centres,expected=targets(b)
    measured=series('centres',2,2)
    touching=np.array([p['touch'] for p in probes])
    gap=series('gap')
    for f in range(n):
        spacing=measured[f,1,0]-measured[f,0,0]-640
        require(contact(f,gap[f],spacing)==touching[f],f'unknown: contradictory state F{f}')
    labels,rims=np.moveaxis(series('angles',2,2),2,0)
    # No equality constraint in the free interval. Require the new index on
    # the very first frame back, not a fresh fit to a potentially slipped rim.
    idx=np.arange(n)
    touched=(idx<=72)|(idx>=228)
    lock=180+np.where(idx>=228,b['solo_deg'],0)
    label_error=wrap(labels-expected)
    return dict(state_error=(touching!=touched).astype(int),
                pivot_px=np.linalg.norm(measured-centres,axis=2).max(axis=1),
                edge_px=series('edge'),orbit_px=series('orbit'),
                lock_deg=np.where(touching,abs(wrap(rims.sum(axis=1)-lock)),0.),
                registration_deg=np.abs(wrap(rims-labels)).max(axis=1),
                label_deg=np.abs(label_error).max(axis=1),
                step_deg=np.r_[0,np.abs(wrap(np.diff(label_error,axis=0))).max(axis=1)])


def summarize(b,probes):
    d=diagnostics(b,probes)
    for name,limit in LIMITS.items():
        misses=np.flatnonzero(d[name]>limit)
        if len(misses):
            f=int(misses[0])
            raise ValueError(f'{name} F{f}: {d[name][f]:.4f} > {limit:g}')
    state=np.array([p['touch'] for p in probes])
    gap=np.array([p['gap'] for p in probes])
    post=np.array([p['angles'] for p in probes])[228:,:,1].sum(axis=1)
    return dict(library='opencv-python-headless '+OPENCV,opencv=backend().__version__,
                spindle_observations=2*len(probes),index_observations=4*len(probes),
                paired_rows=len(ROWS)*len(probes),touch_frames=int(state.sum()),
                independent_frames=int((~state).sum()),lock_intervals_inclusive=[[0,72],[228,299]],
                max_abs_contact_gap_px=round(float(abs(gap[state]).max()),4),
                min_free_gap_px=round(float(gap[~state].min()),4),
                old_lock_false_alarms=int((abs(wrap(post-180))>LIMITS['lock_deg']).sum()),
                limits=LIMITS,maxima={k:round(float(v.max()),6) for k,v in d.items()},
                worst_frames={k:int(v.argmax()) for k,v in d.items()})


def mutate(mode):
    """Re-encode unchanged YUV samples outside the control with lossless H.264."""
    # Keep spare donor frames: EOF must not pre-empt the last enabled overlay.
    if mode=='slip':
        graph=("[0:v]split[base][copy];[copy]trim=start_frame=233:end_frame=241,"
               "crop=600:600:912:224,format=yuva420p,"
               "geq=lum='lum(X,Y)':cb='cb(X,Y)':cr='cr(X,Y)':"
               "a='if(between(hypot(X-299.5,Y-299.5),184,284),255,0)',"
               "setpts=PTS-STARTPTS+245/60/TB[lag];"
               "[base][lag]overlay=912:224:enable='between(n,245,250)':eof_action=pass,")
    elif mode=='open':
        # Insert a dark 12-pixel slot; shift the whole moon, with its original
        # orientation, outwards for the first expected re-contact frame.
        graph=("[0:v]split[base][copy];[copy]trim=start_frame=228:end_frame=231,"
               "crop=644:648:892:200,pad=656:648:12:0:color=0x291f50,"
               "setpts=PTS-STARTPTS+228/60/TB[lag];"
               "[base][lag]overlay=892:200:enable='eq(n,228)':eof_action=pass,")
    else:
        require(mode in ('hub','edge'),'unknown control')
        box={'hub':'x=1178:y=490:w=70:h=70','edge':'x=884:y=496:w=44:h=56'}[mode]
        graph=f"[0:v]drawbox={box}:color=black:t=fill:enable='eq(n,245)',"
    graph+='setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709'
    return ['-filter_complex_threads','2','-filter_complex',graph,'-c:v','libx264',
            '-threads','3','-preset','veryfast','-qp','0','-pix_fmt','yuv420p',
            '-r','60','-fps_mode','cfr']


def fault(b):
    return ('delay only the outer moon print by 12 frames at F245-250',
            'lock_deg F245:',mutate('slip'))
