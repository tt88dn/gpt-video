"""Observe the signed step of a sliding-mass carousel independently of the artist."""
from functools import lru_cache
from importlib import metadata
from math import atan2, cos, degrees, hypot, pi, sin
from typing import NamedTuple

import numpy as np

from lab.core import require

FORMAT=(1920,1080,240,False)
EXTRA_INPUTS=('lab/motion/requirements.txt','tools/lanternwheel_pair.py')
VERSION='4.13.0.92'
# Colour bounds are RGB, in the decoded delivery. They identify the physical caps.
INK={
    'pearl':((220,214,205),(255,255,255)),
    'scarlet':((206,0,61),(255,76,124)),
    'ice':((0,212,214),(116,255,255)),
    'violet':((152,51,198),(242,152,255)),
    'lime':((121,215,0),(221,255,122)),
    'amber':((201,141,0),(255,207,60)),
}


@lru_cache(maxsize=1)
def backend():
    try:
        import cv2
        package=metadata.version('opencv-python-headless')
    except (ImportError,OSError,metadata.PackageNotFoundError) as ex:
        raise ValueError('unknown: install lab/motion/requirements.txt for Lanternwheel') from ex
    require(package==VERSION and cv2.__version__=='4.13.0','unknown: untested OpenCV version')
    return cv2


def validate(b):
    fixed=dict(width=1920,height=1080,frames=240,fps=60,hub_inertia_per_mass_px2=28800,
               mass_ratio=1,step_bound_deg=15)
    require(isinstance(b,dict) and set(b)==set(fixed)|{'id','view','audio','drive','turns_clockwise'}
            and b['id']=='lanternwheel','unknown: missing or additional parameter')
    require(b['view']=='overhead' and b['audio'] is False and
            all(type(b[k]) is int and b[k]==x for k,x in fixed.items()),
            'unknown: delivery, drive calibration, view or sampling bound')
    require(type(b['turns_clockwise']) is int and b['turns_clockwise'] in (-2,2)
            and b['drive'] in ('free','motor'),'unknown: drive or direction')


def keyframes(b):
    return [0,42,68,94,120,159,187,239]


def dots(rgb,name,count=1):
    """Fit the perimeter, but require a solid interior and unique, intact support."""
    cv=backend()
    mask=cv.inRange(rgb[16:1064,436:1484],*INK[name])
    contours,_=cv.findContours(mask,cv.RETR_EXTERNAL,cv.CHAIN_APPROX_NONE)
    cs=[c for c in contours if cv.contourArea(c)>10]
    require(len(cs)==count,'unknown: missing or duplicate '+name)
    hits=[]
    for c in cs:
        (x,y),(w,h),_=cv.fitEllipse(c)
        d=np.hypot(c[:,0,0]-x,c[:,0,1]-y)
        r=(w+h)/4
        require(5.5<r<22 and abs(w-h)<2.5 and abs(d-r).max()<2,
                'unknown: distorted '+name)
        left,top,width,height=cv.boundingRect(c)
        yy,xx=np.ogrid[top:top+height,left:left+width]
        core=np.hypot(xx-x,yy-y)<r-2
        require(mask[top:top+height,left:left+width][core].all(),'unknown: covered '+name)
        hits.append((r,np.array([x+436.5,y+16.5])))
    return sorted(hits,key=lambda hit:hit[0],reverse=True)


def dot(rgb,name,radius):
    r,xy=dots(rgb,name)[0]
    require(abs(r-radius)<2,'unknown: size of '+name)
    return xy


def mount(rgb):
    points=dots(rgb,'pearl',3)
    err=0.
    for (r,xy),(expected,x,y) in zip(points,[(20,960,540),(12,566,225),(8,1292,159)]):
        err=max(err,hypot(*xy-[x,y]))
        require(abs(r-expected)<1.7 and err<.85,'unknown: hub, view or bezel chirality')
    return points[0][1],err


def support(rgb,hub,axis,lamp,red):
    """The centre alone cannot stand in for a missing paper globe or detached rail."""
    normal=np.array([-axis[1],axis[0]])
    d=lamp-hub
    radius=hypot(*d)
    offset=float(d@normal)
    require(153<radius<350 and d@axis>0 and abs(offset)<3,'unknown: lantern side or rail')
    # Probe the lit shell independently of its jewel. Every sector must survive.
    a=np.linspace(0,2*pi,300,endpoint=False)
    coords=lamp[:,None,None]+np.array([np.cos(a),np.sin(a)])[:,:,None]*np.arange(41,64)
    xx,yy=coords.astype(int)
    r,g,b=np.moveaxis(rgb[yy,xx],2,0)
    glow=(r>192)&(g>75)&(b<195) if red else (r<203)&(g>144)&(b>124)
    require(glow.all(),'unknown: torn lantern shell')
    x=np.arange(99,395)
    x=x[abs(x-radius)>79]
    points=hub[:,None,None]+axis[:,None,None]*x+normal[:,None,None]*np.array([[-18.6],[18.6]])
    xx,yy=points.astype(int)
    r,g,b=np.moveaxis(rgb[yy,xx],2,0)
    require(((r>151)&(g>97)&(b<222)).all(),'unknown: interrupted brass rail')
    return radius,offset


class Reading(NamedTuple):
    frame: int
    hub_x: float
    hub_y: float
    registration: float
    scarlet: float
    ice: float
    scarlet_offset: float
    ice_offset: float
    violet: float
    lime: float
    arm: float
    tip_error: float
    key_error: float


def bearing(v):
    return degrees(atan2(v[1],v[0]))


def measure(f,b,rgb):
    validate(b)
    require(type(f) is int and 0<=f<240 and isinstance(rgb,np.ndarray)
            and rgb.shape==(1080,1920,3) and rgb.dtype==np.uint8,'unknown: frame or raster')
    hub,err=mount(rgb)
    p=dot(rgb,'violet',16)-hub
    q=hub-dot(rgb,'lime',16)
    tip=max(abs(hypot(*p)-432),abs(hypot(*q)-432),hypot(*(p-q))/2)
    require(tip<1,'unknown: broken or eccentric arm')
    axis=(p+q)/hypot(*(p+q))
    key=dot(rgb,'amber',10)-hub
    key_error=hypot(*(key-421*axis-42*np.array([-axis[1],axis[0]])))
    require(key_error<1,'unknown: mirrored or missing key')
    a,da=support(rgb,hub,axis,dot(rgb,'scarlet',19),True)
    z,dz=support(rgb,hub,-axis,dot(rgb,'ice',19),False)
    return Reading(f,float(hub[0]),float(hub[1]),err,a,z,da,dz,
                   bearing(p),bearing(q),bearing(axis),tip,key_error)


LIMITS={'position_px':(.75,1.2),'lateral_px':(.65,1.1),'step_deg':(.085,.145),
        'phase_deg':(.12,.22),'turn_error_deg':(.10,.18)}


def assess(b,rows):
    """Test every transition. Never guess a winding number across a missing view."""
    validate(b)
    require(len(rows)==240,'unknown: timeline length')
    for i,r in enumerate(rows):
        require(isinstance(r,Reading) and type(r.frame) is int and r.frame==i
                and all(type(v) in (float,int) for v in r) and np.isfinite(r).all()
                and 0<=r.registration<.85 and hypot(r.hub_x-960,r.hub_y-540)<.85
                and 0<=r.key_error<1 and 0<=r.tip_error<1
                and all(-180<=v<=180 for v in (r.violet,r.lime,r.arm))
                and all(153<v<350 for v in (r.scarlet,r.ice))
                and max(abs(r.scarlet_offset),abs(r.ice_offset))<3,
                f'unknown: missing or invalid observation F{i}')
    radii=np.array([[r.scarlet,r.ice] for r in rows])
    frames=np.arange(240)
    t=np.clip((np.minimum(frames,239-frames)-24)/70,0,1)
    target=250+66*np.cos(pi*t)
    require(np.min(np.ptp(radii,axis=0))>120,'unknown: non-identifying radial excursion')
    # Unwrap the two independent hub-to-end readings AND the end-to-end bearing.
    raw=np.array([[r.violet,r.lime,r.arm] for r in rows])
    require(np.max(np.abs((raw-raw[:,2:3]+180)%360-180))<.15,'unknown: arm disagreement')
    phase=np.unwrap(raw,axis=0,period=360)
    phase+=360*np.round((-30-phase[0])/360)
    delta=np.diff(phase,axis=0)
    require(np.abs(delta).max()<b['step_bound_deg'],'unknown: angular alias or step bound')
    # Average the two *inertias*, not the radii. Both masses are measured separately.
    inertia=b['hub_inertia_per_mass_px2']+np.sum(radii**2,axis=1)
    mid=(inertia[1:]+inertia[:-1])/2
    factors=1/mid if b['drive']=='free' else np.ones(239)
    total_deg=360*b['turns_clockwise']
    expected=total_deg*factors/factors.sum()
    desired=-30+np.r_[0.,expected.cumsum()]
    residual={
        'position_px':np.max(abs(radii-target[:,None]),axis=1),
        'lateral_px':np.max(np.abs([[r.scarlet_offset,r.ice_offset] for r in rows]),axis=1),
        'step_deg':np.max(abs(delta-expected[:,None]),axis=1),
        'phase_deg':np.max(abs(phase-desired[:,None]),axis=1),
        'turn_error_deg':np.array([np.max(abs(phase[-1]-phase[0]-total_deg))])
    }
    errors,guards,worst={},{},{}
    for k,data in residual.items():
        low,high=LIMITS[k]
        start=240-len(data)
        errors[k]=(np.flatnonzero(data>high)+start).tolist()
        guards[k]=(np.flatnonzero((data>=low)&(data<=high))+start).tolist()
        worst[k]=dict(value=float(data.max()),frame=int(data.argmax())+start)
    return dict(errors=errors,boundary=guards,worst=worst,limits=LIMITS,
                total_turn_deg=(phase[-1]-phase[0]).tolist(),
                phase_deg=phase[:,2].tolist(),signed_steps_deg=delta[:,2].tolist(),
                required_steps_deg=expected.tolist(),inertia_px2=inertia.tolist(),
                relative_angular_momentum=(mid*delta[:,2]/(total_deg/(1/mid).sum())).tolist())


def summarize(b,rows):
    info=assess(b,rows)
    for name,indices in info['errors'].items():
        if indices:
            raise ValueError(f'{name} F{indices[0]} ({len(indices)} samples)')
    for name,indices in info['boundary'].items():
        if indices:
            raise ValueError(f'unknown: {name} near limit F{indices[0]}')
    return dict(package='opencv-python-headless '+VERSION,opencv=backend().__version__,
                frames=240,steps=239,drive=b['drive'],turns_clockwise=b['turns_clockwise'],
                limits=LIMITS,worst=info['worst'],total_turn_deg=info['total_turn_deg'],
                max_tip_error_px=max(r.tip_error for r in rows),
                max_key_error_px=max(r.key_error for r in rows),
                max_registration_px=max(r.registration for r in rows),
                relative_momentum_range=[min(info['relative_angular_momentum']),
                                         max(info['relative_angular_momentum'])],
                samples=[dict(frame=f,red_px=rows[f].scarlet,blue_px=rows[f].ice,
                              unwrapped_deg=info['phase_deg'][f],
                              step_deg=info['signed_steps_deg'][f-1] if f else None,
                              expected_deg=info['required_steps_deg'][f-1] if f else None)
                         for f in keyframes(b)])


def fault(b):
    vf=("split[base][edit];[edit]shuffleframes=0 2 1 3[swapped];"
        "[base][swapped]overlay=enable='between(n,121,122)'")
    return ('exchange two tucked frames without changing either radius or the total turn',
            'step_deg F121 (3 samples)',
            ['-vf',vf,'-c:v','libx264','-threads','2','-preset','veryfast','-qp','0',
             '-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709',
             '-color_trc','bt709','-color_range','tv'])
