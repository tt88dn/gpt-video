"""Observe two full-turn markers, both tooth rings and their shared mesh."""
from functools import lru_cache
from importlib import metadata
from math import atan2, degrees, hypot

import numpy as np

from lab.core import require

FORMAT = (1920, 1080, 360, False)
EXTRA_INPUTS = ('lab/motion/requirements.txt', 'tools/bloomwork_pair.py')
OPENCV = '4.13.0.92'
# Coordinates are pixel centres, using +y down and clockwise angles.
# centre x, pitch radius, tooth count, ruby orbit
WHEELS = ((671.5,384,24,205.91),(1343.5,288,18,144.71))
CY = 539.5
ROWS = np.arange(468,612)
SAMPLES = 96
RUBY_DEG = .25
STEP_DEG = .35
MESH_PITCH = .008
CONTACT_PX = 8.0


@lru_cache(maxsize=1)
def backend():
    try:
        import cv2
        version = metadata.version('opencv-python-headless')
    except (ImportError, OSError, metadata.PackageNotFoundError) as exc:
        raise ValueError('unknown: install lab/motion/requirements.txt for Bloomwork') from exc
    require(version==OPENCV and cv2.__version__=='4.13.0',
            f'unknown: Bloomwork requires opencv-python-headless {OPENCV}')
    return cv2


def validate(b):
    require(type(b.get('turn_frame')) is int and 200<=b['turn_frame']<=280,
            'turn_frame must be an integer in 200..280')
    require(b.get('first_direction') in ('clockwise','counterclockwise'),
            'declare the first direction of the turquoise wheel')


def keyframes(b):
    t=b['turn_frame']
    return [0,48,94,151,t-25,t,t+25,359]


def wrap(x,period=1.):
    return (x+period/2)%period-period/2


def design(b):
    t=b['turn_frame']
    travel=450*np.cos((np.arange(b['frames'])-t)*np.pi/(2*t))
    if b['first_direction']=='counterclockwise':
        travel *= -1
    return np.column_stack((travel-90,90-travel*24/18))


def ruby(f, rgb, wheel):
    """Find the whole cabochon, not a pixel predicted from the brief."""
    cv=backend()
    cx,_,_,orbit=WHEELS[wheel]
    x0,y0=int(cx)-236,303
    area=rgb[y0:y0+474,x0:x0+474]
    mask=cv.inRange(area,(198,0,45),(255,83,133))
    _,labels,stats,_=cv.connectedComponentsWithStats(mask,connectivity=8)
    ids=np.flatnonzero(stats[1:,cv.CC_STAT_AREA]>60)+1
    why=f'unknown: ruby {wheel+1} absent, split or ambiguous at F{f}'
    require(len(ids)==1,why)
    _,_,w,h,n=stats[ids[0]]
    require(620<=n<=900 and 28<=w<=35 and 28<=h<=35,why)
    contours,_=cv.findContours((labels==ids[0]).astype('uint8'),cv.RETR_EXTERNAL,cv.CHAIN_APPROX_NONE)
    require(len(contours)==1 and len(contours[0])>=68,why)
    (x,y),(minor,major),_=cv.fitEllipse(contours[0])
    require(27<minor<=major<35 and major-minor<3,why)
    dx,dy=x+x0-cx,y+y0-CY
    return degrees(atan2(dy,dx)),abs(hypot(dx,dy)-orbit)


def enamel(samples,wheel):
    red,green,blue=np.moveaxis(samples.astype(np.int16),-1,0)
    if wheel==0:
        return (green>85)&(blue>74)&(blue>red+28)&(green>red+38)
    return (red>145)&(green>70)&(red>blue+52)


@lru_cache(maxsize=2)
def polar(wheel):
    cx,r,n,_=WHEELS[wheel]
    t=np.arange(n*SAMPLES)*(2*np.pi/(n*SAMPLES))
    radii=r+np.array([-9,-4,0,4,9])[:,None]
    return ((cx+np.cos(t)*radii).astype('float32'),
            (CY+np.sin(t)*radii).astype('float32'),np.exp(1j*t*n))


def teeth(f,rgb,wheel):
    cv=backend()
    x,y,wave=polar(wheel)
    colours=cv.remap(rgb,x,y,cv.INTER_LINEAR)
    band=enamel(colours,wheel).mean(axis=0)
    # Exclude four whole pitches around the mesh. Their local silhouette
    # has a separate test, so it cannot bias either free-arc phase.
    z=band*wave
    free=z[2*SAMPLES:-2*SAMPLES] if wheel==0 else np.r_[z[:7*SAMPLES],z[11*SAMPLES:]]
    signal=np.mean(free)
    require(abs(signal)>.215,f'unknown: tooth ring {wheel+1} obscured at F{f}')
    phase=float(np.angle(signal)/(2*np.pi))
    # Folding the whole ring detects relative timing. A bad single tooth can
    # hide in that average, so check every pitch independently too.
    aligned=np.roll(band,round(SAMPLES*(.5-phase))).reshape(-1,SAMPLES)
    strongest=np.abs((aligned*wave[:SAMPLES]).mean(axis=1))
    individual=np.angle(-(aligned*wave[:SAMPLES]).mean(axis=1))/(2*np.pi)
    return phase, float(strongest.min()), float(np.max(np.abs(individual)))


def contact(f,rgb,angles):
    # In the central 144 rows inspect both actual leading edges. Use a
    # piecewise silhouette envelope, independent of the artist's polygon.
    strip=rgb[ROWS,1014:1098]
    cv=backend()
    kernel=np.ones((1,3),np.uint8)
    left,right=(cv.morphologyEx(enamel(strip,i).astype('uint8'),cv.MORPH_OPEN,kernel)
                for i in range(2))
    require(left.any(axis=1).all() and right.any(axis=1).all(),
            f'unknown: mesh edge hidden at F{f}')
    west=1097-np.argmax(left[:,::-1],axis=1)
    east=1014+np.argmax(right,axis=1)
    gap=east-west-1
    errors=[]
    for (cx,r,n,_),angle,edge in zip(WHEELS,angles,(west,east)):
        theta=np.arctan2(ROWS-CY,edge-cx)
        u=np.abs(wrap((theta-np.deg2rad(angle))*n/(2*np.pi)))
        envelope=np.interp(u,[0,.13,.165,.282,.318,.5],[16.5,16,12,-18,-21,-21])
        errors.append(np.abs(np.hypot(ROWS-CY,edge-cx)-r-envelope))
    return float(np.max(errors)),int(gap.min()),int(gap.max())


def measure(f,b,rgb):
    require(rgb.shape==(1080,1920,3) and rgb.dtype==np.uint8,'unknown: invalid gear raster')
    centres=[ruby(f,rgb,i) for i in range(2)]
    rings=[teeth(f,rgb,i) for i in range(2)]
    angles=[c[0] for c in centres]
    return dict(angles=angles,orbit=max(c[1] for c in centres),
                phases=[r[0] for r in rings],weakest=min(r[1] for r in rings),
                individual=max(r[2] for r in rings),contact=contact(f,rgb,angles))


def diagnostics(b,probes):
    """Keep the values per frame: neither averaging nor interpolation can clear a miss."""
    expected=design(b)
    got=np.array([p['angles'] for p in probes])
    phases=np.array([p['phases'] for p in probes])
    require(got.shape==phases.shape==expected.shape and np.isfinite(got).all()
            and np.isfinite(phases).all(),'unknown: incomplete wheel tracks')
    error=wrap(got-expected,360.)
    contact_px,min_gap,max_gap=np.array([p['contact'] for p in probes]).T
    data=dict(
        angle_deg=np.max(np.abs(error),axis=1),
        step_deg=np.r_[0,np.abs(wrap(np.diff(error,axis=0),360.)).max(axis=1)],
        orbit_px=np.array([p['orbit'] for p in probes]),
        shaft_pitch=np.abs(wrap((got*[24,18]).sum(axis=1)/360-.5)),
        mesh_pitch=np.abs(wrap(phases.sum(axis=1)-.5)),
        registration_pitch=np.abs(wrap(phases-got*[24,18]/360)).max(axis=1),
        weakest_tooth=np.array([p['weakest'] for p in probes]),
        tooth_pitch=np.array([p['individual'] for p in probes]),
        contact_px=contact_px,min_gap_px=min_gap,max_gap_px=max_gap)
    require(all(np.isfinite(x).all() for x in data.values()),'unknown: non-finite mesh data')
    return data


def summarize(b,probes):
    d=diagnostics(b,probes)
    checks=[('mesh_pitch',MESH_PITCH,'tooth phase'),
            ('angle_deg',RUBY_DEG,'ruby angle'),
            ('step_deg',STEP_DEG,'ruby velocity'),
            ('orbit_px',.85,'ruby orbit'),
            ('shaft_pitch',.018,'shaft phase'),
            ('registration_pitch',.018,'rim registration'),
            ('contact_px',CONTACT_PX,'contact profile'),
            ('tooth_pitch',.026,'individual tooth phase'),
            ('max_gap_px',50,'mesh separation')]
    for key,limit,label in checks:
        failures=np.flatnonzero(d[key]>limit)
        if len(failures):
            j=failures[0]
            raise ValueError(f'{label} F{j}: {d[key][j]:.4f} > {limit:g} ({key})')
    require(d['min_gap_px'].min()>=3,f'mesh overlap F{d["min_gap_px"].argmin()}')
    require(d['weakest_tooth'].min()>.20,
            f'unknown: incomplete tooth F{d["weakest_tooth"].argmin()}')
    frames=len(probes)
    turn=b['turn_frame']
    positions=np.rad2deg(np.unwrap(np.deg2rad([p['angles'] for p in probes]),axis=0))
    return dict(library='opencv-python-headless '+OPENCV,opencv=backend().__version__,
                observed_rubies=2*frames,ring_observations=2*frames,
                individual_tooth_checks=42*frames,paired_contact_rows=len(ROWS)*frames,
                angular_steps=2*(frames-1),first_direction=b['first_direction'],turn_frame=turn,
                winding_deg=np.round(positions[turn]-positions[0],3).tolist(),
                unwinding_deg=np.round(positions[-1]-positions[turn],3).tolist(),
                maxima={k:round(float(d[k].max()),6) for k,_,_ in checks},
                upper_limits={k:limit for k,limit,_ in checks},
                minimum_gap_px=int(d['min_gap_px'].min()),minimum_gap_required_px=3,
                minimum_tooth_contrast=round(float(d['weakest_tooth'].min()),6),
                minimum_tooth_contrast_exclusive=.20)


def mutate(mode):
    # Keep the compressed YUV samples everywhere outside the selected region.
    # Advance ONLY the free rim in the first challenge; both rubies and the
    # entire shared contact window retain their original frames.
    tail='setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709'
    if mode=='cover':
        graph="[0:v]drawbox=x=1144:y=340:w=400:h=400:color=black:t=fill:enable='eq(n,94)',"+tail
    else:
        require(mode in ('rim','mesh','shaft'),'invalid wheel control')
        x,y,w,h={'rim':(1024,220,640,640),'mesh':(1014,468,84,144),
                 'shaft':(1164,360,360,360)}[mode]
        alpha=''
        if mode=='rim':
            alpha=(",format=yuva420p,geq=lum='lum(X,Y)':cb='cb(X,Y)':cr='cr(X,Y)'"
                   ":a='if(gt(X,74)*between(hypot(X-319.5,Y-319.5),248,308),255,0)'")
        graph=(f"[0:v]split[base][copy];[copy]trim=start_frame=95:end_frame=100,"
               f"crop={w}:{h}:{x}:{y}{alpha},setpts=PTS-STARTPTS+92/60/TB[lead];"
               f"[base][lead]overlay={x}:{y}:enable='between(n,92,96)':eof_action=pass,"
               +tail)
    return ['-filter_complex_threads','2','-filter_complex',graph,
            '-c:v','libx264','-threads','3','-preset','veryfast','-qp','0',
            '-pix_fmt','yuv420p','-r','60','-fps_mode','cfr']


def fault(b):
    return ('advance the exposed gold rim by three frames at F92-96, keeping both rubies',
            'tooth phase ',mutate('rim'))
