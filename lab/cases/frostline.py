"""Frostline: the nearest displayed sample need not be the closest approach."""
from functools import lru_cache
from importlib import metadata
from math import dist, hypot

import numpy as np

from lab.core import require

FORMAT = (1920, 1080, 240, False)
VERSION = '4.13.0.92'
EXTRA_INPUTS = ('lab/motion/requirements.txt', 'tools/frostline_pair.py')
ANCHORS = ((244,166), (1676,166), (244,914), (1676,914))
BANDS = (
    ('coral', (201,0,0), (255,109,123), (170,116,0), (255,233,96)),
    ('mint', (0,200,127), (112,255,245), (0,0,162), (155,137,255)),
)
# An integer centre is halfway between four pixels. The hat and ring are separate readings.
_Y, _X = np.ogrid[-42:42, -42:42]
R = np.hypot(_Y+.5, _X+.5)
CORE = (R >= 30.8) & (R <= 32.2)
# Fixed disk radius in the blocking contract, not an estimate of a human's reach.
DIAMETER = 70
MARGIN = 1


@lru_cache(maxsize=1)
def backend():
    try:
        import cv2
        version = metadata.version('opencv-python-headless')
    except (ImportError, OSError, metadata.PackageNotFoundError) as exc:
        raise ValueError('unknown: install lab/motion/requirements.txt for Frostline') from exc
    require(version == VERSION and cv2.__version__ == '4.13.0',
            'unknown: Frostline requires opencv-python-headless '+VERSION)
    return cv2


def validate(b):
    require(b.get('plane') == 'one fixed overhead rink' and b.get('cuts') == []
            and b.get('interpolation') == 'linear in each displayed interval'
            and b.get('identity') == ['coral-gold', 'mint-iris']
            and type(b.get('radius_px')) is int and b['radius_px'] == DIAMETER//2,
            'unknown: plane, cuts, interpolation, identity or radius')
    require(type(b.get('stagger_px')) is int and b['stagger_px'] in (88,112),
            'stagger must be 88 or 112')
    require(set(b) == {'plane','cuts','interpolation','identity','radius_px','stagger_px',
                       'id','width','height','frames','fps','audio'},
            'unknown: undeclared shot parameter')


def keyframes(b):
    return [0, 58, 100, 119, 120, 142, 189, 239]


def components(rgb, low, high, area, count, why):
    cv = backend()
    mask = cv.inRange(rgb, low, high)
    _, labels, stats, pts = cv.connectedComponentsWithStats(mask, connectivity=8)
    hits = [i for i in range(1,len(stats)) if stats[i,4] >= area]
    require(len(hits) == count, 'unknown: '+why)
    return labels, stats, pts, hits


def registration(rgb, small, tag):
    why = 'rink'+tag
    components(small,(135,0,188),(255,138,255),12,4,why)
    for x,y in ANCHORS:
        region = rgb[y-24:y+24,x-24:x+24]
        labels, stats, pts, (i,) = components(region,(135,0,188),(255,138,255),24,1,why)
        u,v = np.ogrid[-24:24,-24:24]
        require(dist(pts[i],(24,24)) < .55 and 425 <= stats[i,4] <= 490 and
                np.all(labels[abs(u)+abs(v)<=11] == i), 'unknown: '+why)


def disk(rgb, small, band, tag):
    name, low, high, hat_low, hat_high = band
    why = name+' ring'+tag
    _,_,pts,(i,) = components(small,low,high,15,1,why)
    x,y = np.rint(4*pts[i]).astype(int)
    require(110<x<1810 and 90<y<990, 'unknown: '+why)
    crop = rgb[y-44:y+44,x-44:x+44]
    _,_,hats,(j,) = components(crop,hat_low,hat_high,32,1,name+' hat'+tag)
    centre = hats[j]+.5
    offset = np.rint(centre).astype(int)
    require(dist(centre,offset) < .38 and np.max(abs(offset-44)) <= 6, 'unknown: '+name+' hat'+tag)
    x,y = [int(v) for v in offset+[x-44,y-44]]
    patch = rgb[y-42:y+42,x-42:x+42]
    labels,stats,pts,(i,) = components(patch,low,high,20,1,why)
    mask = labels == i
    _,_,w,h,area = stats[i]
    require(68<=min(w,h)<=max(w,h)<=72 and 1080<=area<=1400
            and dist(pts[i],(41.5,41.5))<.78 and np.all(mask[CORE])
            and not np.any(mask[R<27]) and mask[R>38].sum()<=5, 'unknown: '+why)
    # Measure the visible outer edge in each octant, not just a correct centre.
    yy,xx = np.nonzero(mask)
    sector = ((np.arctan2(yy-41.5,xx-41.5)+np.pi)*4/np.pi).astype(int)
    radius = R[mask]
    edge = [float(np.percentile(radius[sector==k],95)) for k in range(8)]
    require(min(edge)>=33.3 and max(edge)<=36.5, 'unknown: '+why)
    hat,stats,_,(j,) = components(patch,hat_low,hat_high,32,1,name+' hat'+tag)
    require(260<=stats[j,4]<=335 and np.all(hat[R<6] == j), 'unknown: '+name+' hat'+tag)
    return x,y


def measure(f,b,rgb):
    tag = f' F{f}'
    require(isinstance(rgb,np.ndarray) and rgb.shape==(1080,1920,3)
            and rgb.dtype==np.uint8, 'unknown: raster'+tag)
    cv = backend()
    small = cv.resize(rgb,(480,270),interpolation=cv.INTER_NEAREST)
    registration(rgb,small,tag)
    return tuple(disk(rgb,small,band,tag) for band in BANDS)


def relative(row):
    (x,y),(u,v) = row
    return x-u,y-v


def closest(r0,r1):
    """Minimise |r0 + t*(r1-r0)| on the *same* time interval for both disks."""
    a,b = r0
    u,v = r1[0]-a,r1[1]-b
    speed2 = u*u+v*v
    t = max(0., min(1., -(a*u+b*v)/speed2)) if speed2 else 0.
    return t, hypot(a+t*u,b+t*v)


def verdict(distance):
    if distance < DIAMETER-MARGIN:
        return 'overlap'
    if distance > DIAMETER+MARGIN:
        return 'clear'
    return 'unknown'


def assess(b,rows):
    """Keep unreadable intervals distinct from any observed violation elsewhere."""
    validate(b)
    require(isinstance(rows,(list,tuple)) and len(rows)==240, 'unknown: incomplete sequence')
    samples, intervals, missing, errors, marks = [],[],[],[],[]
    for f,row in enumerate(rows):
        if row is None:
            continue
        require(isinstance(row,(list,tuple)) and len(row)==2 and
                all(isinstance(p,(list,tuple)) and len(p)==2 and
                    all(type(z) is int and 0<=z<cap for z,cap in zip(p,(1920,1080))) for p in row),
                f'unknown: malformed reading F{f}')
        dx,dy = relative(row)
        samples.append((hypot(dx,dy), f))
        # F120 is an open passing beat. The crossing direction, not the gap, is scored there.
        if (f<=119 and dx>=0) or (f>=120 and dx<=0):
            marks.append(f)
        if f==119 and -dy!=b['stagger_px']:
            marks.append(f)
    for f,(prev,curr) in enumerate(zip(rows,rows[1:])):
        if prev is None or curr is None:
            missing.append(f)
            continue
        t,d = closest(relative(prev),relative(curr))
        intervals.append((d,f,t))
        state = verdict(d)
        if state=='unknown':
            missing.append(f)
        if state=='overlap':
            errors.append(f)
    result = dict(observed_frames=len(samples), measured_intervals=len(intervals),
                  unknown_intervals=missing, overlapping_intervals=errors, score_errors=sorted(set(marks)))
    if samples:
        d,i = min(samples)
        result.update(nearest_sample_px=round(d,6), nearest_sample_frame=i,
                      every_sample_clear=len(samples)==240 and verdict(d)=='clear')
    if intervals:
        d,i,t = min(intervals)
        result.update(minimum_px=round(d,6), gap_px=round(d-DIAMETER,6),
                      interval=[i,i+1], fraction=round(t,9), seconds=round((i+t)/60,9))
    return result


def summarize(b,probes):
    data = assess(b,probes)
    for i in data['overlapping_intervals']:
        raise ValueError(f'swept overlap F{i} to F{i+1}')
    for i in data['unknown_intervals']:
        raise ValueError(f'unknown: interval F{i} to F{i+1}')
    require(not data['score_errors'], 'crossing order or approach stagger')
    return dict(library='opencv-python-headless '+VERSION, opencv=backend().__version__,
                diamonds=960, rings=480, hats=480, radius_px=35,
                uncertainty_band_px=[69,71], interpolation=b['interpolation'], **data)


def fault(b):
    # Mirror a single even-aligned ice medallion about y=550, the pair's F120 midpoint.
    vf = ("split[ice][cut];[cut]crop=200:220:860:440,vflip[wrong];"
          "[ice][wrong]overlay=860:440:enable='eq(n,120)':format=yuv420,"
          "setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709")
    return ('flip the crossing vertically at F120, preserving every sampled distance',
            'swept overlap F119 to F120',
            ['-vf',vf,'-c:v','libx264','-threads','2','-preset','veryfast','-qp','0',
             '-pix_fmt','yuv420p','-r','60','-fps_mode','cfr'])
