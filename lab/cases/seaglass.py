"""Read the horizon, flask and two halves of its window independently."""
from functools import lru_cache
from importlib import metadata

import numpy as np
from lab.core import require

FORMAT=(1920,1080,300,False)
EXTRA_INPUTS=('lab/motion/requirements.txt','tools/seaglass_pair.py')
VERSION='4.13.0.92'
LIMITS=dict(centre_px=.8,rim_px=1.45,neck_length_px=.95,roll_deg=.08,horizon_px=.9,
            horizon_residual_px=1.1,rock_deg=.21,fill_pp=.34,offset_px=.85,
            surface_residual_px=.65,level_deg=.25,centre_step_px=.85,
            neck_step_deg=.30,level_step_deg=.30)


@lru_cache(maxsize=1)
def backend():
    try:
        import cv2
        version=metadata.version('opencv-python-headless')
    except (ImportError,OSError,metadata.PackageNotFoundError) as exc:
        raise ValueError('unknown: install lab/motion/requirements.txt for Seaglass') from exc
    require(version==VERSION and cv2.__version__=='4.13.0',
            'unknown: Seaglass requires opencv-python-headless '+VERSION)
    return cv2


def validate(b):
    require(type(b.get('bank_deg')) is int and b['bank_deg'] in (-4,4),'bank_deg must be -4 or 4')


def keyframes(b):
    return [0,38,75,112,150,188,225,299]


def fit(x,y,why):
    cv=backend()
    pts=np.column_stack([x,y]).astype('float32')
    vx,vy,u,v=cv.fitLine(pts,cv.DIST_L2,0,.01,.01).ravel()
    require(abs(vx)>.85,why)
    m=vy/vx
    intercept=v-u*m
    return np.degrees(np.arctan(m)),intercept,np.max(np.abs(y-intercept-m*x))


def horizon(rgb,f):
    cv=backend()
    why=f'unknown: horizon F{f}'
    x=np.r_[52:252,1668:1868]
    strip=rgb[270:740,x]
    gold=cv.inRange(strip,(216,155,0),(255,229,99))
    a=gold.argmax(axis=0)
    z=len(gold)-1-gold[::-1].argmax(axis=0)
    require((a>0).all() and (z<len(gold)-6).all() and
            (z-a>=7).all() and (z-a<=16).all() and
            (np.count_nonzero(gold,axis=0)>=z-a).all(),why)
    # The gold seam must actually border the blue ocean.
    below=strip[z+5,np.arange(len(x))]
    require((below[:,0]<100).all() and (below[:,2]>110).all(),why)
    return fit(x-959.75,270+(a+z)*.5,why)


def bottle(rgb,f):
    cv=backend()
    why=f'unknown: bottle F{f}'
    mask=cv.inRange(rgb[240:730,620:1300],(15,53,166),(109,149,255))
    contours,_=cv.findContours(mask,cv.RETR_EXTERNAL,cv.CHAIN_APPROX_NONE)
    rims=[c for c in contours if cv.contourArea(c)>5000]
    require(len(rims)==1,why)
    (x,y),(a,z),_=cv.fitEllipse(rims[0])
    require(389<a<428 and 389<z<428,why)
    # Do not extrapolate a missing arc from the rest of the circle.
    phi=np.linspace(0,2*np.pi,1440,endpoint=False)
    radius=(a+z)/4
    i=np.rint(x+(radius-4)*np.cos(phi)).astype(int)
    j=np.rint(y+(radius-4)*np.sin(phi)).astype(int)
    require(i.min()>=0 and j.min()>=0 and i.max()<680 and j.max()<490 and mask[j,i].all(),why)
    x,y=x+620,y+240
    why=f'unknown: neck F{f}'
    seal=cv.inRange(rgb[135:295,710:1210],(159,0,122),(255,104,231))
    _,labels,stats,centres=cv.connectedComponentsWithStats(seal)
    ids=np.flatnonzero(stats[1:,4]>45)+1
    require(len(ids)==1,why)
    k=ids[0]
    i,j=np.rint(centres[k]).astype(int)
    require(810<stats[k,4]<1160 and (labels[j-9:j+10,i-9:i+10]==k).all(),why)
    dx,dy=centres[k]+[710-x,135-y]
    return x,y,a/2,z/2,np.hypot(dx,dy),np.degrees(np.arctan2(dx,-dy))


def liquid(rgb,x,y,f):
    cv=backend()
    why=f'unknown: surface F{f}'
    # Count the whole inset window, not just the two endpoints of a diameter.
    u,v=int(round(x)),int(round(y))
    delta=np.arange(-181,182)
    # Snap x to the nearest column boundary for a horizontally symmetric aperture.
    inside=(delta[None,:]+u-np.floor(x)-.5)**2+(delta[:,None]+v-y)**2<=181**2
    window=rgb[v-181:v+182,u-181:u+182]
    gray=cv.cvtColor(window,cv.COLOR_RGB2GRAY)
    water=gray<144

    area=100*np.count_nonzero(water & inside)/np.count_nonzero(inside)
    cols=np.arange(-167,168)
    scan=gray[128:235,181+cols]
    low=scan<144
    j=low.argmax(axis=0)
    require((j>7).all() and (j<99).all() and
            (np.count_nonzero(np.diff(low,axis=0),axis=0)==1).all(),why)
    above=window[128+j-5,181+cols]
    below=window[128+j+5,181+cols]
    require((above[:,0]>175).all() and (above[:,1]>208).all() and
            (below[:,0]<65).all() and (below[:,2]>115).all(),why)
    # Interpolate the intensity threshold instead of snapping to a row.
    a=scan[j-1,np.arange(len(j))].astype(float)
    z=scan[j,np.arange(len(j))].astype(float)
    angle,offset,res=fit(cols+u-x,j+v-y-54+(a-144)/(a-z),why)
    require((scan[j[:,None]+np.arange(-3,4),np.arange(len(j))[:,None]]>3).all(),why)
    require((gray[inside]>3).all(),f'unknown: fill F{f}')
    return area,offset,res,angle


def measure(f,b,rgb):
    require(rgb.shape==(1080,1920,3) and rgb.dtype==np.uint8,'unknown: raster format')
    rim=bottle(rgb,f)
    return np.array([*rim,*horizon(rgb,f),*liquid(rgb,*rim[:2],f)])


def planned(b):
    t=np.arange(300)*np.pi/150
    centre=np.column_stack([959.75+72*np.sin(t)**3,474.75+15*np.cos(t)])
    rock=-16*np.cos(2*t)
    roll=8*np.cos(2*t)+b['bank_deg']*np.sin(t)**4
    return centre,rock,roll


def errors(b,observations):
    try:
        p=np.array(observations,dtype=float)
    except (ValueError,TypeError) as exc:
        raise ValueError('unknown: incomplete observations') from exc
    require(p.shape==(300,13) and np.isfinite(p).all(),'unknown: incomplete observations')
    require((p[:,2:5]>0).all() and (p[:,[8,11]]>=0).all() and (p[:,9]>=0).all() and (p[:,9]<=100).all(),
            'unknown: malformed observations')
    centre,rock,roll=planned(b)
    xy=p[:,:2]-centre
    neck,sky,surface=p[:,5],p[:,6],p[:,12]
    def step(q):
        return np.abs(np.diff(q,axis=0,prepend=q[:1]))
    return dict(centre_px=np.linalg.norm(xy,axis=1),rim_px=np.max(np.abs(p[:,2:4]-206),axis=1),
                neck_length_px=np.abs(p[:,4]-252),roll_deg=np.abs(sky-roll),
                horizon_px=np.abs(p[:,7]-505.75),horizon_residual_px=p[:,8],
                rock_deg=np.abs(neck-sky-rock),fill_pp=np.abs(p[:,9]-50),offset_px=np.abs(p[:,10]),
                surface_residual_px=p[:,11],level_deg=np.abs(surface-sky),
                centre_step_px=np.linalg.norm(step(xy),axis=1),
                neck_step_deg=step(neck-roll-rock),level_step_deg=step(surface-sky))


def summarize(b,probes):
    err=errors(b,probes)
    for key,limit in LIMITS.items():
        bad=np.flatnonzero(err[key]>limit)
        if len(bad):
            f=int(bad[0])
            raise ValueError(f'{key} F{f}: {err[key][f]:.5f} > {limit:g}')
    p=np.array(probes)
    def span(series):
        return [round(float(x),6) for x in (series.min(),series.max())]
    return dict(library='opencv-python-headless '+VERSION,opencv=backend().__version__,
                limits=LIMITS,observed_bottles=len(p),surface_columns_per_frame=335,
                horizon_columns_per_frame=400,fill_radius_px=181,rim_sites_per_frame=1440,
                fill_percent=span(p[:,9]),horizon_deg=span(p[:,6]),waterline_deg=span(p[:,12]),
                flask_relative_deg=span(p[:,5]-p[:,6]),
                maxima={k:round(float(v.max()),6) for k,v in err.items()},
                worst_frames={k:int(v.argmax()) for k,v in err.items()})


def mutate(mode):
    if mode=='lock':
        # At this beat the two angles are opposites. Mirror the diameter
        # inside the glass without moving the whale, cork or sea outside.
        graph=("split[a][b];[b]crop=376:72:772:424,hflip[c];"
               "[a][c]overlay=772:424:enable='between(n,148,152)'")
    elif mode=='surface':
        graph="drawbox=948:446:24:28:black:fill:enable='eq(n,150)'"
    elif mode=='horizon':
        graph="drawbox=100:350:30:100:black:fill:enable='eq(n,150)'"
    else:
        raise ValueError('unknown control')
    graph+=',setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709'
    return ['-vf',graph,'-c:v','libx264','-threads','3','-preset','veryfast',
            '-qp','0','-pix_fmt','yuv420p','-r','60','-fps_mode','cfr']


def fault(b):
    return 'hold the water parallel to the cork on F148-152','level_deg F148:',mutate('lock')
