"""Read emitters, two-sided ripple profiles, reed hearts and petal responses separately."""
from functools import lru_cache
from importlib import metadata
from math import asin, cos, hypot, pi, sin
from typing import NamedTuple

import numpy as np

from lab.core import require

FORMAT=(1920,1080,240,False)
EXTRA_INPUTS=('lab/motion/requirements.txt','tools/reedcall_pair.py')
VERSION='4.13.0.92'
PAINT={
    'lime':((104,218,0),(208,255,86)),
    'violet':((146,0,204),(255,135,255)),
    'blue':((0,64,205),(105,158,255)),
    'rose':((200,0,50),(255,60,128)),
    'gold':((220,186,0),(255,255,74)),
}


@lru_cache(maxsize=1)
def backend():
    try:
        import cv2
        package=metadata.version('opencv-python-headless')
    except (ImportError,OSError,metadata.PackageNotFoundError) as ex:
        raise ValueError('unknown: install lab/motion/requirements.txt for Reedcall') from ex
    require(package==VERSION and cv2.__version__=='4.13.0','unknown: untested OpenCV')
    return cv2


def validate(b):
    fixed=dict(width=1920,height=1080,frames=240,fps=60,front_px_per_frame=5,
               initial_radius_px=30,light_frames=24)
    require(isinstance(b,dict) and set(b)==set(fixed)|{'id','audio','view','east_px_per_frame'}
            and b['id']=='reedcall' and b['view']=='overhead' and b['audio'] is False
            and all(type(b[k]) is int and b[k]==v for k,v in fixed.items()),
            'unknown: view, timing, declaration or profile')
    require(type(b['east_px_per_frame']) is int and b['east_px_per_frame'] in (0,1),
            'unknown: declare still water or the calibrated eastward current')


def keyframes(b):
    return [0,14,57,75,134,177,200,239]


class Ring(NamedTuple):
    x: float
    y: float
    radius: float
    width: float


class Reading(NamedTuple):
    frame: int
    pin: str
    emitter: tuple
    front: Ring | None
    rose: tuple
    gold: tuple
    lights: tuple


def annulus(rgb):
    """Demand both closed edges, not just a best-fitting circle on one arc."""
    cv=backend()
    mask=cv.inRange(cv.cvtColor(rgb,cv.COLOR_RGB2GRAY),232,255)
    contours,hierarchy=cv.findContours(mask,cv.RETR_TREE,cv.CHAIN_APPROX_NONE)
    indices=[k for k,c in enumerate(contours) if cv.contourArea(c)>8]
    if not indices:
        return None
    require(len(indices)==2 and hierarchy[0,indices[1],3]==indices[0],'unknown: broken or competing fronts')
    fits=[]
    for k in indices:
        c=contours[k]
        require(len(c)>100,'unknown: short arc')
        (x,y),(w,h),_=cv.fitEllipse(c)
        r=(w+h)*.25
        d=np.hypot(c[:,0,0]-x,c[:,0,1]-y)
        require(abs(w-h)<1.5 and abs(d-r).max()<3.15,'unknown: front not circular')
        fits.append((x+.25,y+.25,r))
    (u,v,a),(x,y,z)=fits
    require(hypot(u-x,v-y)<.6 and 5.6<a-z<9.5,'unknown: front thickness or eccentricity')
    return Ring((u+x)/2,(v+y)/2,(a+z)/2-.25,a-z)


def clear(x,y,ring):
    if ring is None:
        return np.ones(np.broadcast(x,y).shape,dtype=bool)
    return abs(np.hypot(x-ring.x,y-ring.y)-ring.radius)>7


def gem(roi,name,radius,ring):
    cv=backend()
    mask=cv.inRange(roi,*PAINT[name])
    cs,_=cv.findContours(mask,cv.RETR_EXTERNAL,cv.CHAIN_APPROX_NONE)
    parts=[c for c in cs if cv.contourArea(c)>10]
    if not parts:
        return None
    # The luminous line can split a single heart. Its known footprint is the
    # only exception. Neither part supplies the assumed coordinates of the other.
    pts=np.concatenate(parts)
    (u,v),r=cv.minEnclosingCircle(pts)
    x,y=u+550.25,v+360.25
    require(abs(r-radius)<1.7 and 30<u<roi.shape[1]-30 and 30<v<roi.shape[0]-30,
            'unknown: multiple, cut or displaced '+name)
    visible_edge=pts[clear(pts[:,0,0]+550.25,pts[:,0,1]+360.25,ring)]
    require(len(visible_edge)>=50,'unknown: short gem perimeter')
    (cx,cy),(a,b),_=cv.fitEllipse(visible_edge)
    require(hypot(cx-u,cy-v)<1.4,"unknown: conflicting gem centres")
    u,v=(cx+u)/2,(cy+v)/2
    x,y=u+550.25,v+360.25
    require(max(abs(a/2-radius),abs(b/2-radius))<1.55 and
            abs(np.hypot(visible_edge[:,0,0]-u,visible_edge[:,0,1]-v)-radius).max()<3.1,
            'unknown: distorted '+name)
    yy,xx=np.mgrid[int(v)-24:int(v)+25,int(u)-24:int(u)+25]
    d=np.hypot(xx-u,yy-v)
    visible=clear(xx+550.25,yy+360.25,ring)
    core=(d<radius-3)&visible
    rim=(d>radius+3)&visible
    # Use a separate, less saturated interior test for codec ringing by the line.
    lo,hi={'rose':((170,0,33),(255,75,138)),'gold':((192,166,0),(255,255,96))}.get(name,PAINT[name])
    solid=cv.inRange(roi[yy,xx],lo,hi)
    require(core.sum()>.43*pi*(radius-3)**2 and solid[core].all()
            and not mask[yy,xx][rim].any(),'unknown: incomplete '+name)
    return x,y


def response(rgb,xy,ring):
    """The collar and ten petals must give the same answer, outside the silver line."""
    x,y=xy
    def sample(count,radii):
        a=np.arange(count)*2*pi/count
        i=np.rint(x+np.cos(a[:,None])*radii-.25).astype(int)
        j=np.rint(y+np.sin(a[:,None])*radii-.25).astype(int)
        ok=clear(i+.25,j+.25,ring)
        require(ok.mean()>.7,'unknown: not enough petal samples')
        return rgb[j[ok],i[ok]].T
    red,green,blue=sample(100,[35,41,47])
    on=(red>191)&(green>113)&(green<190)&(blue<129)
    off=(red<105)&(green<72)&(blue<106)&(red.astype(int)+green+blue>45)
    require(on.all() or off.all(),'unknown: bell collar')
    red,green,blue=sample(10,[62,65,68])
    lit=(red>213)&(green>83)&(blue<157)
    dim=(red<204)&(red>84)&(green<119)&(blue<134)
    require((lit.all() and on.all()) or (dim.all() and off.all()),'unknown: petals and collar disagree')
    return bool(on.all())


def measure(f,b,rgb):
    validate(b)
    require(type(f) is int and 0<=f<240 and isinstance(rgb,np.ndarray)
            and rgb.dtype==np.uint8 and rgb.shape==(1080,1920,3),'unknown: frame or format')
    ring=annulus(rgb)
    roi=rgb[360:720,550:1370]
    emitters={k:p for k in ('lime','violet','blue') if (p:=gem(roi,k,17,ring)) is not None}
    require(len(emitters)==1,'unknown: tap identity')
    name,xy=next(iter(emitters.items()))
    tips=[gem(roi,k,20,ring) for k in ('rose','gold')]
    require(all(tips),'unknown: lost reed heart')
    lights=tuple(response(rgb,p,ring) for p in tips)
    return Reading(f,name,xy,ring,*tips,lights)


def coordinate(p):
    return (type(p) is tuple and len(p)==2 and all(type(x) in (float,int) for x in p)
            and 550<p[0]<1370 and 360<p[1]<720)


def runs(bits):
    edges=np.diff(np.r_[0,np.asarray(bits,dtype=int),0])
    return list(zip(np.flatnonzero(edges==1).tolist(),(np.flatnonzero(edges==-1)-1).tolist()))


def crossing(gaps,start):
    """Return the first inside exposure only if both sides of the crossing are seen."""
    require(len(gaps)>1 and np.isfinite(gaps).all() and min(abs(gaps))>.60,
            'unknown: unbracketed or borderline contact')
    spans=runs(gaps<0)
    require(len(spans)==1 and spans[0][0]>0 and spans[0][1]==len(gaps)-1,
            'unknown: no unique outward crossing')
    k=spans[0][0]
    return dict(frame=start+k,before=float(gaps[k-1]),after=float(gaps[k]))


LIMITS={'skater_px':(.75,1.25),'tip_px':(.75,1.25),'origin_px':(.75,1.25),
        'radius_px':(.40,.75),'growth_px':(.35,.70)}
NAMES=('rose','gold')


def assess(b,rows):
    validate(b)
    require(len(rows)==240,'unknown: timeline length')
    for f,r in enumerate(rows):
        require(isinstance(r,Reading) and type(r.frame) is int and r.frame==f
                and r.pin in ('lime','violet','blue') and all(map(coordinate,(r.emitter,r.rose,r.gold)))
                and type(r.lights) is tuple and len(r.lights)==2
                and all(type(x) is bool for x in r.lights),'unknown: missing or invalid reading')
        h=r.front
        require(h is None or (isinstance(h,Ring) and all(type(v) in (int,float) for v in h)
                and coordinate(h[:2]) and 20<h.radius<490 and 5.6<h.width<9.5),
                'unknown: front data')
    # Discover the pulses from the measured colours and annulus tracks. No
    # nearest-time join, and no continuation through a missing or extra view.
    flashes=[runs([r.pin==name for r in rows]) for name in ('violet','blue')]
    tracks=runs([r.front is not None for r in rows])
    require(flashes==[[(14,17)],[(134,137)]] and tracks==[(14,102),(134,222)],
            'unknown: missing, overlapping or unassigned pulse')
    data={key:{} for key in LIMITS}
    events=[]
    for f,r in enumerate(rows):
        t=(f-14)*pi/120
        data['skater_px'][f]=hypot(r.emitter[0]-960-102*sin(t-asin(35/102)),
                                    r.emitter[1]-540+36*cos(t))
        data['tip_px'][f]=max(hypot(r.rose[0]-684,r.rose[1]-540),
                              hypot(r.gold[0]-1236,r.gold[1]-540))
    lights=np.array([r.lights for r in rows])
    expected_lights=np.zeros_like(lights)
    local_lights=np.zeros_like(lights)
    for j,(start,end) in enumerate(tracks):
        x,y=rows[start].emitter
        phase=rows[start].pin
        seen={name:[] for name in NAMES}
        required={name:[] for name in NAMES}
        for f in range(start,end+1):
            h=rows[f].front
            age=f-start
            u=x+b['east_px_per_frame']*age
            radius=b['initial_radius_px']+age*b['front_px_per_frame']
            data['origin_px'][f]=hypot(h.x-u,h.y-y)
            data['radius_px'][f]=abs(h.radius-radius)
            if f>start:
                data['growth_px'][f]=abs(h.radius-rows[f-1].front.radius-b['front_px_per_frame'])
            for name in NAMES:
                tx,ty=getattr(rows[f],name)
                seen[name].append(hypot(tx-h.x,ty-h.y)-h.radius)
                required[name].append(hypot(tx-u,ty-y)-radius)
        contacts={name:crossing(np.asarray(seen[name]),start) for name in NAMES}
        targets={name:crossing(np.asarray(required[name]),start) for name in NAMES}
        event=dict(pin=phase,tap=start,xy=[x,y],contacts=contacts,targets=targets,lights={})
        for k,name in enumerate(NAMES):
            for record,bits in [(contacts,local_lights),(targets,expected_lights)]:
                first=record[name]['frame']
                require(first+b['light_frames']<=min(240,start+120),'unknown: truncated response')
                bits[first:first+b['light_frames'],k]=True
            event['lights'][name]=[(a+120*j,z+120*j) for a,z in runs(lights[120*j:120*j+120,k])]
        for label,table in [('observed_order',contacts),('required_order',targets)]:
            require(table['rose']['frame']!=table['gold']['frame'],'unknown: simultaneous arrivals')
            event[label]=sorted(NAMES,key=lambda name:table[name]['frame'])
        events.append(event)
    errors,guards,worst={},{},{}
    for k,col in data.items():
        low,high=LIMITS[k]
        errors[k]=[f for f,v in col.items() if v>high]
        guards[k]=[f for f,v in col.items() if low<=v<=high]
        worst[k]=dict(value=max(col.values()),frame=max(col,key=col.get))
    errors['order']=[e['tap'] for e in events if e['observed_order']!=e['required_order']]
    for k,name in enumerate(NAMES):
        errors[name+'_contact']=[e['contacts'][name]['frame'] for e in events
                                 if e['contacts'][name]['frame']!=e['targets'][name]['frame']]
        errors[name+'_response']=np.flatnonzero(lights[:,k]!=local_lights[:,k]).tolist()
        errors[name+'_brief']=np.flatnonzero(lights[:,k]!=expected_lights[:,k]).tolist()
    return dict(events=events,errors=errors,boundary=guards,worst=worst,limits=LIMITS)


def summarize(b,rows):
    info=assess(b,rows)
    for key,indices in info['errors'].items():
        if indices:
            raise ValueError(f'{key} F{indices[0]} ({len(indices)} samples)')
    for key,indices in info['boundary'].items():
        if indices:
            raise ValueError(f'unknown: {key} near limit F{indices[0]}')
    widths=[r.front.width for r in rows if r.front]
    return dict(package='opencv-python-headless '+VERSION,opencv=backend().__version__,
                frames=len(rows),ring_frames=len(widths),growth_steps=len(widths)-2,
                light_checks=2*len(rows),east_px_per_frame=b['east_px_per_frame'],
                width_range_px=[min(widths),max(widths)],minimum_crossing_margin_px=.60,
                limits=LIMITS,worst=info['worst'],events=info['events'])


def fault(b):
    f,r=(91,89) if b['east_px_per_frame'] else (79,105)
    vf=("split[pond][src];[src]trim=end_frame=1,crop=216:216:576:432,format=yuva420p,"
        "geq=lum='lum(X,Y)':cb='cb(X,Y)':cr='cr(X,Y)':"
        f"a='if(lte(hypot(X-108,Y-108),{r}),255,0)'[bud];"
        f"[pond][bud]overlay=576:432:enable='eq(n,{f})'")
    return ('interrupt only the rose response for one frame after contact',
            f'rose_response F{f} (1 samples)',
            ['-vf',vf,'-c:v','libx264','-threads','2','-preset','veryfast','-qp','0',
             '-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709',
             '-color_trc','bt709','-color_range','tv'])
