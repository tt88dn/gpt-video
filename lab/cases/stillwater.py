"""Screen reflection timing from visible shore lights, eyes and flight feathers."""
from functools import lru_cache
from importlib import metadata

import numpy as np

from lab.core import require

FORMAT = (1920,1080,300,False)
EXTRA_INPUTS = ('lab/motion/requirements.txt','tools/stillwater_pair.py')
OPENCV = '4.13.0.92'
LIMITS = {'camera_px': .75, 'flight_px': 1.25, 'mirror_px': .95,
          'fan_loss': .028, 'silhouette_loss': .028}


@lru_cache(maxsize=1)
def backend():
    try:
        import cv2
        version = metadata.version('opencv-python-headless')
    except (ImportError, OSError, metadata.PackageNotFoundError) as exc:
        raise ValueError('unknown: install lab/motion/requirements.txt for Stillwater') from exc
    require(version == OPENCV and cv2.__version__ == '4.13.0',
            f'unknown: Stillwater requires opencv-python-headless {OPENCV}')
    return cv2


def validate(b):
    for key,lo,hi in (('rise_px',62,100), ('second_launch',152,182)):
        require(type(b.get(key)) is int and lo <= b[key] <= hi,
                f'{key} must be an integer in {lo}..{hi}')


def keyframes(b):
    t = b['second_launch']
    return [0,41,74,124,136,t,t+51,299]


def components(mask, why, minimum, maximum, diameter):
    """Do not pick the closest candidate if identity is ambiguous."""
    cv = backend()
    n,_,stats,centres = cv.connectedComponentsWithStats(mask,connectivity=8)
    ids = np.flatnonzero(stats[1:,cv.CC_STAT_AREA] > 55)+1
    require(n >= 3 and len(ids) == 2,why)
    for i in ids:
        _,_,w,h,area = stats[i]
        require(minimum <= area <= maximum and
                max(abs(w-diameter),abs(h-diameter)) <= 3,why)
    return centres[ids]


def shore(f,rgb):
    cv = backend()
    lamps = cv.inRange(rgb[460:620],(164,30,199),(255,116,255))
    a,c = sorted(components(lamps,f'unknown: shore jewels F{f}',700,920,33),
                 key=lambda v:v[0])
    require(abs(c[0]-a[0]-1500)<.65 and abs(c[1]-a[1])<.65,
            f'unknown: inconsistent lamp pair F{f}')
    band = cv.inRange(rgb[460:620,480:1440],(0,149,190),(125,231,255))
    # Each of twelve independent patches must show a single, thin,
    # uninterrupted line at the height of both lamp bases.
    rows = np.flatnonzero(np.count_nonzero(band,axis=1) > 10)
    why = f'unknown: broken or conflicting waterline F{f}'
    require(len(rows) == 4 and rows[-1]-rows[0] == len(rows)-1,why)
    sections = band[rows].reshape(len(rows),12,80).mean(axis=2)
    require(np.min(sections) >= .91*255,why)
    line = 460 + int(rows[0]+rows[-1]+1)//2
    require(max(abs(p[1]+460-line) for p in (a,c)) < .75,why)
    return (a[0]+c[0])/2-960, line


def feather_mask(crop, reflected, f):
    cv = backend()
    red,_,blue = cv.split(crop)
    # The moon and stars are blue. Warm feathers remain redder than the
    # background on both sides, with less contrast in the painted water.
    mask = cv.inRange(cv.subtract(red,blue),32 if reflected else 55,255)
    require(17000 <= cv.countNonZero(mask) <= 48000,
            f'unknown: incomplete bird silhouette F{f}')
    return mask


def measure(f,b,rgb):
    require(rgb.shape == (1080,1920,3) and rgb.dtype == np.uint8,
            'unknown: invalid lake raster')
    cv = backend()
    dx,line = shore(f,rgb)
    eyes = cv.inRange(rgb,(0,164,118),(108,255,205))
    top,low = sorted(components(eyes,f'unknown: eye absent or ambiguous F{f}',
                                180,450,26),key=lambda p:p[1])
    require(410 < top[0] < 1530 and 410 < low[0] < 1530 and
            180 < line-top[1] < 330 and 180 < low[1]-line < 330,
            f'unknown: birds outside calibrated field F{f}')
    mirror = np.array([low[0],2*line-1-low[1]])
    # Reflect the decoded water at the measured shoreline. Do not recenter
    # on the lower eye: a free registration would erase the timing fault.
    x,y = np.rint(top).astype(int)
    box = slice(x-320,x+126)
    a = feather_mask(rgb[y-178:y+178,box],False,f)
    z = feather_mask(cv.flip(rgb[2*line-y-178:2*line-y+178,box],0),True,f)
    def mismatch(region):
        u,v = a[:,region],z[:,region]
        union = cv.countNonZero(cv.bitwise_or(u,v))
        require(union > 12000,f'unknown: insufficient feather detail F{f}')
        return cv.countNonZero(cv.bitwise_xor(u,v))/union

    fan = slice(46,276)  # Flight feathers; exclude face, bill and outer tail.
    return dict(camera=[dx,line-540], source=[top[0]-dx,line-top[1]],
                reflected=[mirror[0]-dx,line-mirror[1]],
                fan_loss=mismatch(fan),silhouette_loss=mismatch(slice(None)))


def targets(b):
    frames = np.arange(b['frames'])
    def phase(start,length):
        return np.clip((frames-start)/length,0,1)
    def travel(t):
        return 3*t**2-2*t**3
    pan = 150-frames
    tilt = 72*travel(phase(115,95))-36
    a = phase(24,100)
    z = phase(b['second_launch'],102)
    x = 620+430*travel(a)+400*travel(z)
    height = 210+b['rise_px']*np.sin(np.pi*a)+65*np.sin(np.pi*z)
    return np.column_stack((pan,tilt)),np.column_stack((x,height))


def diagnostics(b,probes):
    camera,flight = targets(b)
    def track(key):
        coords = np.asarray([p[key] for p in probes],dtype=float)
        require(coords.shape == camera.shape and np.isfinite(coords).all(),
                f'unknown: incomplete {key} track')
        return coords
    def delta(a,b):
        return np.linalg.norm(a-b,axis=1)
    source = track('source')
    def loss(key):
        values = np.asarray([p[key] for p in probes],dtype=float)
        require(values.shape == (len(camera),) and np.all((values >= 0) & (values <= 1)),
                'unknown: bad silhouette overlap')
        return values
    return dict(camera_px=delta(track('camera'),camera),flight_px=delta(source,flight),
                mirror_px=delta(track('reflected'),source),fan_loss=loss('fan_loss'),
                silhouette_loss=loss('silhouette_loss'))


def summarize(b,probes):
    values = diagnostics(b,probes)
    for key,limit in LIMITS.items():
        misses = np.flatnonzero(values[key] > limit)
        if len(misses):
            i = misses[0]
            raise ValueError(f'{key} F{i}: {values[key][i]:.5f} > {limit:g}')
    n = len(probes)
    t = b['second_launch']
    hover = probes[124:t+1]
    drift = np.ptp(np.array([p['source'] for p in hover]),axis=0)
    return dict(library='opencv-python-headless '+OPENCV,opencv=backend().__version__,
                lamp_observations=2*n,waterline_sections=12*n,eyes=2*n,
                mirrored_eye_pairs=n,folded_fan_pairs=n,folded_silhouettes=n,
                hover_frames_inclusive=[124,t],hover_observations=len(hover),
                hover_world_range_xy_px=np.round(drift,5).tolist(),
                camera_pan_tilt_px=np.round(np.subtract(probes[-1]['camera'],
                                                        probes[0]['camera']),5).tolist(),
                maxima={k:round(float(v.max()),6) for k,v in values.items()},
                worst_frames={k:int(v.argmax()) for k,v in values.items()},limits=LIMITS)


def mutate(mode):
    """Reproject a prior reflection with exactly the current camera translation."""
    if mode in ('late','feathers'):
        # destination interval, x/y/width/height, camera delta over two frames
        lo,hi,x,y,w,h,dy = {'late':(64,87,420,542,884,470,0),
                             'feathers':(136,136,748,552,268,360,2)}[mode]
        graph = (f"[0:v]split[base][delay];[delay]trim=start_frame={lo-2}:end_frame={hi-1},"
                 f"crop={w}:{h}:{x+2}:{y-dy},setpts=PTS-STARTPTS+{lo}/60/TB[old];"
                 f"[base][old]overlay={x}:{y}:enable='between(n,{lo},{hi})':eof_action=pass,")
    else:
        require(mode in ('eye','shore'),'unrecognized control')
        box = {'eye':'x=860:y=742:w=100:h=120','shore':'x=720:y=490:w=112:h=30'}[mode]
        graph = f"[0:v]drawbox={box}:color=black:t=fill:enable='eq(n,74)',"
    graph += 'setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709'
    return ['-filter_complex_threads','2','-filter_complex',graph,'-c:v','libx264',
            '-threads','3','-preset','veryfast','-qp','0','-pix_fmt','yuv420p',
            '-r','60','-fps_mode','cfr']


def fault(b):
    return ('hold back the reflection by two frames at F64-87 in current camera coordinates',
            'mirror_px F64:',mutate('late'))
