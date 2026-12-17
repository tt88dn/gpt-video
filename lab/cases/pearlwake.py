"""Measure an oblique collision from two observed, named, circular counters."""
from functools import lru_cache
from importlib import metadata
from math import dist, isfinite, sqrt
from typing import NamedTuple

import numpy as np

from lab.core import require

FORMAT = (1920,1080,240,False)
VERSION = '4.13.0.92'
EXTRA_INPUTS = ('lab/motion/requirements.txt','tools/pearlwake_pair.py')
STUDS = ((112,112),(1808,112),(112,968),(1808,968))
VIOLET = ((158,0,193),(255,137,255))
BANDS = (
    ('coral',((207,0,0),(255,112,126)),((217,181,0),(255,251,94))),
    ('jade',((0,201,155),(112,255,244)),((89,75,192),(170,153,255))),
)
Y,X = np.ogrid[-96:96,-96:96]
R = np.hypot(X+.5,Y+.5)
RIM = (R>=83.6)&(R<=86.4)
LIMIT = .20  # px/frame on each resolved axis, below one integer-grid step


class Disk(NamedTuple):
    x: int
    y: int
    radius: float
    fit_error: float
    stone_error: float


@lru_cache(maxsize=1)
def backend():
    try:
        import cv2
        version = metadata.version('opencv-python-headless')
    except (ImportError, OSError, metadata.PackageNotFoundError) as exc:
        raise ValueError('unknown: install lab/motion/requirements.txt for Pearlwake') from exc
    require(version==VERSION and cv2.__version__=='4.13.0',
            'unknown: Pearlwake needs opencv-python-headless '+VERSION)
    return cv2


def validate(b):
    require(set(b)=={'id','width','height','fps','frames','audio','table','grid','bodies',
                     'mass_units','radius_squared_px','motion','beat','restitution'},
            'unknown: missing or undeclared parameter')
    require(b['table']=='fixed overhead, square pixels, no cuts'
            and b['grid']=='integer centres, linear travel between samples'
            and b['motion']=='free translation, one instantaneous frictionless collision'
            and b['bodies']==['coral-gold','jade-iris'],'unknown: shot or contact model')
    require(b['mass_units']==[1,1] and all(type(x) is int for x in b['mass_units'])
            and type(b['radius_squared_px']) is int and b['radius_squared_px']==8000
            and type(b['beat']) is int and b['beat']==120,'unknown: mass, size or beat')
    require(type(b['restitution']) in (int,float) and b['restitution'] in (.5,1),
            'unknown: choose restitution 1 or 0.5 before rendering')


def keyframes(b):
    return [0,63,105,120,131,154,198,239]


def blobs(image,band,minimum,count,reason):
    cv = backend()
    mask = cv.inRange(image,*band)
    n,labels,stats,pts = cv.connectedComponentsWithStats(mask,connectivity=8)
    indices = [i for i in range(1,n) if stats[i,4]>=minimum]
    require(len(indices)==count,'unknown: '+reason)
    return [(labels==i,int(stats[i,4]),pts[i]+.5) for i in indices]


def registration(rgb,small,tag):
    reason = 'table registration'+tag
    blobs(small,VIOLET,12,4,reason)
    for x,y in STUDS:
        crop = rgb[y-22:y+22,x-22:x+22]
        (mask,area,point), = blobs(crop,VIOLET,64,1,reason)
        require(539<=area<=641 and dist(point,(22,22))<.4 and mask[14:30,14:30].all(),
                'unknown: '+reason)


def disk(rgb,small,band,tag):
    cv = backend()
    name,rim,seal = band
    edge = name+' edge'+tag
    jewel = name+' stone'+tag
    (_,_,rough), = blobs(small,rim,38,1,edge)
    blobs(small,seal,18,1,jewel)
    u,v = np.rint(4*rough).astype(int)
    require(108<u<1812 and 108<v<972,'unknown: cropped '+edge)
    (_,_,point), = blobs(rgb[v-30:v+30,u-30:u+30],seal,80,1,jewel)
    centre = point+[u-30,v-30]
    x,y = map(int,np.rint(centre))
    stone_error = dist(centre,(x,y))
    require(stone_error<.36 and dist((u,v),(x,y))<10,'unknown: '+jewel)
    crop = rgb[y-96:y+96,x-96:x+96]
    (stone,area,_), = blobs(crop,seal,80,1,jewel)
    require(681<=area<=846 and stone[R<12].all() and not stone[R>18].any(),'unknown: '+jewel)
    (mask,area,_), = blobs(crop,rim,80,1,edge)
    require(4070<=area<=4620 and mask[RIM].all() and not mask[(R<78)|(R>92)].any(),
            'unknown: '+edge)
    contours,_ = cv.findContours(mask.astype(np.uint8),cv.RETR_EXTERNAL,cv.CHAIN_APPROX_NONE)
    require(len(contours)==1 and len(contours[0])>450,'unknown: '+edge)
    point,(w,h),_ = cv.fitEllipse(contours[0])
    fit_error = dist(point,(95.5,95.5))
    # Thresholding and inner pixel centres shrink this artwork's fitted radius by ~1 px.
    radius = (w+h)/4+1
    require(abs(radius-sqrt(8000))<.5 and abs(w-h)<.8 and fit_error<.30,'unknown: '+edge)
    return Disk(x,y,radius,fit_error,stone_error)


def measure(f,b,rgb):
    tag = f' F{f}'
    require(isinstance(rgb,np.ndarray) and rgb.shape==(1080,1920,3) and rgb.dtype==np.uint8,
            'unknown: raster'+tag)
    cv = backend()
    small = cv.resize(rgb,(480,270),interpolation=cv.INTER_NEAREST)
    registration(rgb,small,tag)
    return tuple(disk(rgb,small,band,tag) for band in BANDS)


def rounded(a):
    return np.round(np.asarray(a,dtype=float),6).tolist()


def assess(b,rows):
    """No artist paths as input. Find a contact first, then resolve the observed tracks."""
    validate(b)
    require(isinstance(rows,(tuple,list)) and len(rows)==240,'unknown: incomplete sequence')
    for i,row in enumerate(rows):
        require(isinstance(row,(tuple,list)) and len(row)==2 and
                all(isinstance(d,Disk) and type(d.x) is int and type(d.y) is int
                    and 96<=d.x<=1824 and 96<=d.y<=984 and
                    all(type(x) in (int,float) and isfinite(x) for x in d[2:]) and
                    abs(d.radius-sqrt(8000))<.5 and 0<=d.fit_error<.30 and 0<=d.stone_error<.36
                    for d in row),f'unknown: reading F{i}')
    pos = np.array([[d[:2] for d in row] for row in rows])
    r = pos[:,1]-pos[:,0]
    d2 = (r*r).sum(axis=1)
    gap = np.sqrt(d2)-2*sqrt(b['radius_squared_px'])
    observed_gap = np.sqrt(d2)-np.array([a.radius+z.radius for a,z in rows])
    near = np.flatnonzero(gap<=2)
    require(len(near)==1,'unknown: need a single isolated contact')
    f = int(near[0])
    require(9<=f<=230 and d2[f]==4*b['radius_squared_px'] and abs(observed_gap[f])<.6,
            'unknown: no firm on-grid contact')
    n = r[f]/sqrt(d2[f])
    axes = np.array([n,(-n[1],n[0])])
    steps = np.diff(pos,axis=0)
    # Robust phase velocities cannot excuse even one damaged step below.
    before = np.median(steps[:f],axis=0)
    after = np.median(steps[f:],axis=0)
    pre,post = before@axes.T,after@axes.T
    closing = pre[0,0]-pre[1,0]
    opening = post[1,0]-post[0,0]
    require(closing>2 and opening>2 and abs(pre[0,1]-pre[1,1])>1,
            'unknown: approach, separation or obliquity unresolved')
    impulse = (1+b['restitution'])*closing/2
    expected = pre.copy()
    expected[:,0] += [-impulse,impulse]
    change = post-pre
    error = post-expected
    residual = steps@axes.T-pre
    residual[f:] = steps[f:]@axes.T-post
    # Frame locations use the measured phase velocities, not the requested rebound.
    dt = (np.arange(240)-f)[:,None,None]
    track = pos-pos[f]-dt*np.where(dt<0,before,after)
    normal = [int(i+1) for i in np.flatnonzero(np.abs(residual[:,:,0]).max(axis=1)>LIMIT)]
    side = [int(i+1) for i in np.flatnonzero(np.abs(residual[:,:,1]).max(axis=1)>LIMIT)]
    off = np.flatnonzero(np.any(track!=0,axis=(1,2))).tolist()
    return dict(contact_frame=f, contact_seconds=rounded(f/60), normal_xy=rounded(n),
                contact_centres=pos[f].tolist(), measured_gap_px=rounded(observed_gap[f]),
                nearest_other_fitted_gap_px=rounded(np.delete(observed_gap,f).min()),
                pre_xy=rounded(before), post_xy=rounded(after),
                pre_nt=rounded(pre), post_nt=rounded(post), required_post_nt=rounded(expected),
                measured_impulse_nt=rounded(change), error_nt=rounded(error),
                total_momentum_xy=rounded([before.sum(axis=0),after.sum(axis=0)]),
                total_kinetic_energy=rounded([(before**2).sum()/2,(after**2).sum()/2]),
                restitution=rounded(opening/closing), normal_step_ends=normal,
                tangential_step_ends=side, displaced_frames=off,
                max_local_step_error_nt=rounded(np.abs(residual).max(axis=(0,1))),
                worst_offset_px=rounded(np.linalg.norm(track,axis=2).max()),
                worst_edge_centre_px=rounded(max(d.fit_error for row in rows for d in row)),
                worst_stone_centre_px=rounded(max(d.stone_error for row in rows for d in row)))


def summarize(b,probes):
    m = assess(b,probes)
    require(m['contact_frame']==b['beat'],'contact off beat')
    err = np.abs(m['error_nt']).max(axis=0)
    require(err[1]<=LIMIT,'sideways impulse at contact')
    require(err[0]<=LIMIT,'wrong normal impulse at contact')
    for key,reason in (('tangential_step_ends','sideways step'),('normal_step_ends','normal step'),
                       ('displaced_frames','track displacement')):
        if m[key]:
            raise ValueError(f"{reason} F{m[key][0]}")
    return dict(library='opencv-python-headless '+VERSION,opencv=backend().__version__,
                bodies=b['bodies'],coordinates='right, down; n from coral to jade, t=(-ny,nx)',
                units='pixels, frames, unit masses',studs=960,pucks=480,velocity_intervals=239,
                component_limit=LIMIT,**m)


def fault(b):
    # Translate the visible coral token parallel to the common tangent for five frames.
    vf = ("split[a][b];[b]crop=280:248:674:286[token];"
          "[a][token]overlay=676:282:enable='between(n,152,156)':format=yuv420,"
          "setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709")
    return ('nudge coral (+2,-4) at F152-156, keeping the normal component',
            'sideways step F152',
            ['-vf',vf,'-c:v','libx264','-threads','2','-preset','veryfast','-qp','0',
             '-pix_fmt','yuv420p','-r','60','-fps_mode','cfr'])
