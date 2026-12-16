"""Read projected support from the floor, both soles and three visible centres."""
from functools import lru_cache
from importlib import metadata

import numpy as np

from lab.core import require

FORMAT = (1920,1080,300,False)
EXTRA_INPUTS = ('lab/motion/requirements.txt','tools/highwire_pair.py')
VERSION = '4.13.0.92'
LIMITS = dict(contact_error=0, outside_inset_px=0, foot_px=1.8, axis_px=1.2,
              upright_px=1.5, seat_px=2.0, transfer_px=2.0)
INSET = 12


@lru_cache(maxsize=1)
def backend():
    try:
        import cv2
        version=metadata.version('opencv-python-headless')
    except (ImportError,OSError,metadata.PackageNotFoundError) as exc:
        raise ValueError('unknown: install lab/motion/requirements.txt for Highwire') from exc
    require(version==VERSION and cv2.__version__=='4.13.0',
            'unknown: Highwire requires opencv-python-headless '+VERSION)
    return cv2


def validate(b):
    for key,lo,hi in (('ball_offset_px',212,250),('jump_px',96,120)):
        require(type(b.get(key)) is int and lo<=b[key]<=hi,
                f'{key} must be an integer in {lo}..{hi}')


def keyframes(b):
    return [0,58,102,120,150,180,218,299]


def parts(f,rgb,box,low,high,number,name):
    cv=backend()
    x,y,w,h=box
    mask=cv.inRange(rgb[y:y+h,x:x+w],low,high)
    _,_,stats,centres=cv.connectedComponentsWithStats(mask,connectivity=8)
    ids=np.flatnonzero(stats[1:,cv.CC_STAT_AREA]>55)+1
    require(len(ids)==number,f'unknown: {name} hidden or ambiguous F{f}')
    return [(centres[i]+(x,y),stats[i]) for i in ids],mask


def jewel(f,rgb,box,low,high,size,name):
    found,_=parts(f,rgb,box,low,high,1,name)
    (x,y),(_,_,w,h,area)=found[0]
    require(abs(w-size[0])<=3 and abs(h-size[1])<=3 and .67<=area/(w*h)<=.87,
            f'unknown: incomplete {name} F{f}')
    return (float(x),float(y))


def classify(f,gap):
    if abs(gap)<=2:
        return True
    if gap>=5:
        return False
    raise ValueError(f'unknown: unresolved floor contact F{f}')


def feet(f,rgb):
    cv=backend()
    strip=cv.inRange(rgb[909:934,640:1280],(215,201,20),(255,255,130))
    # Every column needs an uninterrupted stage lip, not a single guessed y.
    count=np.count_nonzero(strip,axis=0)
    rows=909+np.argmax(strip,axis=0)
    require(np.all((count>=7)&(count<=12)) and np.ptp(rows)<=1
            and (933-np.argmax(strip[::-1],axis=0)-rows+1==count).all()
            and abs(np.median(rows)-918)<=1,f'unknown: stage lip F{f}')
    found,mask=parts(f,rgb,(640,706,640,215),(0,186,90),(111,255,207),2,'sole')
    soles=[]
    for (cx,_),(x,y,w,h,area) in sorted(found,key=lambda a:a[0][0]):
        require(119<=w<=125 and 11<=h<=16 and area>=w*h*.91,
                f'unknown: incomplete sole F{f}')
        # Require a dense run immediately at the bottom edge. The contact
        # interval comes from observed mint pixels, not from the shoe centre.
        patch=mask[y:y+h,x:x+w]
        last=h-1-np.argmax(patch[::-1],axis=0)
        bottom=int(np.median(last))
        solid=np.arange(3,w-3)  # exclude the rounded toe and heel lips
        require(len(solid)>=113 and np.all(last[solid]>=bottom-1) and
                np.all(np.count_nonzero(patch[:,solid],axis=0)>=10),
                f'unknown: interrupted sole F{f}')
        start,end=int(640+x+solid[0]),int(640+x+solid[-1])
        edge=int(706+y+bottom)
        gap=int(np.median(rows[x+solid]))-edge-1
        soles.append(dict(x=float(cx),start=start,end=end,bottom=edge,
                          gap=gap,touch=classify(f,gap)))
    require(soles[1]['x']-soles[0]['x']>166,f'unknown: crossed shoes F{f}')
    return soles


def measure(f,b,rgb):
    require(rgb.shape==(1080,1920,3) and rgb.dtype==np.uint8,'unknown: raster format')
    cv=backend()
    nose=jewel(f,rgb,(665,303,580,260),(211,0,99),(255,73,195),(32,24),'nose')
    clasp=jewel(f,rgb,(665,451,580,279),(127,55,204),(213,151,255),(30,30),'buckle')
    ball=jewel(f,rgb,(450,36,1020,300),(0,164,209),(66,245,255),(26,26),'rosette')
    # Test that a full red-and-white outer ring surrounds the blue rosette.
    xs,ys=np.rint(ball).astype(int)
    region=rgb[ys-66:ys+67,xs-66:xs+67]
    require(region.shape==(133,133,3),f'unknown: ball outside calibration F{f}')
    ring=cv.inRange(region,(165,17,10),(255,255,242))
    a=np.arange(180)*np.pi/90
    sample=ring[66+np.rint(56*np.sin(a)).astype(int),66+np.rint(56*np.cos(a)).astype(int)]
    require(np.count_nonzero(sample)>=178,f'unknown: ball ring interrupted F{f}')
    nx,ny=np.rint(nose).astype(int)
    # Local scan anchored on the cat, not the specified motion curve.
    top=ny-166
    rail=cv.inRange(rgb[top:top+30,nx-320:nx+320],(174,114,9),(255,250,201))
    width=np.count_nonzero(rail,axis=0)
    require(np.all((width>=9)&(width<=17)) and np.ptp(np.argmax(rail,axis=0))<=2,
            f'unknown: balancing rail F{f}')
    rail_y=float(top+np.median(np.argmax(rail,axis=0)))
    require(abs(ball[0]-nose[0])<298 and abs(nose[1]-clasp[1]+155)<3,
            f'unknown: inconsistent landmarks F{f}')
    return dict(nose=nose,clasp=clasp,ball=ball,rail=rail_y,soles=feet(f,rgb))


def project(f,p):
    # These are specified art-direction weights, NOT a biomechanics model.
    x=(p['nose'][0]+2*p['clasp'][0]+2*p['ball'][0])/5
    support=[shoe for shoe in p['soles'] if shoe['touch']]
    require(len(support)<=1,f'unknown: ambiguous support F{f}')
    if not support:
        return x,None
    s=support[0]
    return x,min(x-s['start'],s['end']-x)


def diagnostics(b,probes):
    n=b['frames']
    require(len(probes)==n,'unknown: incomplete history')
    for i,p in enumerate(probes):
        require(len(p['soles'])==2 and all(type(s['touch']) is bool and
                classify(i,s['gap'])==s['touch'] and 112<=s['end']-s['start']<=119
                and abs(s['bottom']+s['gap']-917)<=1
                and abs(s['x']-.5*(s['start']+s['end']))<=2 for s in p['soles']),
                f'unknown: contradictory footprint F{i}')
    f=np.arange(n)
    t=np.clip((f-120)/60,0.,1.)
    u=3*t*t-2*t**3
    height=4*b['jump_px']*t*(1-t)
    def blend(a):
        z=np.clip(a,0.,1.)
        return z*z*(3-2*z)
    sway=49+10*np.sin(f*.09)
    lift=np.column_stack((36*u+sway*blend((f-180)/40),
                          36*(1-u)+sway*(1-blend((f-80)/40))))
    x=np.array([[s['x'] for s in p['soles']] for p in probes])
    y=np.array([[s['gap'] for s in p['soles']] for p in probes])
    state=np.array([[s['touch'] for s in p['soles']] for p in probes])
    expected=np.column_stack((f<=120,f>=180))
    foot_error=np.maximum(abs(x-[788,1000]-132*u[:,None]),abs(y-lift-height[:,None]))
    nose,clasp,ball=[np.asarray([p[k] for p in probes]) for k in ('nose','clasp','ball')]
    rail=np.asarray([p['rail'] for p in probes])
    projection=[project(i,p) for i,p in enumerate(probes)]
    # Require a visible support during both holds, but never invent a shoe
    # under the performer in flight. The transfer still has a timed arc.
    held=(f<84)|(f>=216)
    margin=np.asarray([m if m is not None else np.nan for _,m in projection])
    shift=ball[:,0]-nose[:,0]
    target=b['ball_offset_px']*(2*u-1)+21*np.sin(f*2*np.pi/97)
    error=dict(contact_error=np.any(state!=expected,axis=1).astype(int),
               outside_inset_px=np.where(held&np.isfinite(margin),np.maximum(INSET-margin,0),0),
               foot_px=foot_error.max(axis=1),
               axis_px=abs(nose[:,0]-(884+152*u)),
               upright_px=abs(nose[:,0]-clasp[:,0]),
               seat_px=abs(rail-ball[:,1]-74),
               transfer_px=np.where(held,0.,abs(shift-target)))
    require(all(np.isfinite(v).all() for v in error.values()) and
            np.isfinite(nose).all() and np.isfinite(clasp).all() and np.isfinite(ball).all(),
            'unknown: invalid observation')
    return error,margin


def summarize(b,probes):
    errors,margins=diagnostics(b,probes)
    for name,limit in LIMITS.items():
        misses=np.flatnonzero(errors[name]>limit)
        if len(misses):
            f=int(misses[0])
            raise ValueError(f'{name} F{f}: {errors[name][f]:.3f} > {limit:g}')
    held=np.r_[0:84,216:300]
    return dict(library='opencv-python-headless '+VERSION,opencv=backend().__version__,
                held_frames=len(held),inset_px=INSET,held_intervals_inclusive=[[0,83],[216,299]],
                minimum_held_margin_px=round(float(margins[held].min()),3),
                left_contacts=sum(p['soles'][0]['touch'] for p in probes),
                right_contacts=sum(p['soles'][1]['touch'] for p in probes),
                airborne_frames=int(np.isnan(margins).sum()),sole_observations=2*len(probes),
                jewel_observations=3*len(probes),limits=LIMITS,
                maxima={k:round(float(v.max()),5) for k,v in errors.items()},
                worst_frames={k:int(v.argmax()) for k,v in errors.items()})


def mutate(mode):
    if mode=='wrong':
        # Mirror only the ball lane in a narrow clear patch. No change to
        # the face, hands, torso or shoes, even in the affected interval.
        graph=("[0:v]split[base][copy];[copy]crop=680:164:544:144,hflip[flip];"
               "[base][flip]overlay=544:144:enable='between(n,54,62)',")
    elif mode=='late':
        graph=("[0:v]split[base][copy];[copy]crop=140:86:1062:832,"
               "pad=140:98:0:0:color=0x225e69[boot];"
               "[base][boot]overlay=1062:820:enable='eq(n,180)',")
    else:
        require(mode in ('nose','sole'),'invalid control')
        box={'nose':'x=1008:y=440:w=56:h=60','sole':'x=1122:y=898:w=24:h=20'}[mode]
        graph=f"[0:v]drawbox={box}:color=black:t=fill:enable='eq(n,237)',"
    graph+='setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709'
    return ['-filter_complex_threads','2','-filter_complex',graph,'-c:v','libx264',
            '-threads','3','-preset','veryfast','-qp','0','-pix_fmt','yuv420p',
            '-r','60','-fps_mode','cfr']


def fault(b):
    return ('roll the ball to the wrong end at F54-62',
            'outside_inset_px F54:',mutate('wrong'))
