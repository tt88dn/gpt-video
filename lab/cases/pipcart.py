"""Keep a chronological wheel ledger; read the carriage, not the cut sound."""
from functools import lru_cache
from importlib import metadata
from math import isfinite
from typing import NamedTuple

import numpy as np
from lab.core import require

FORMAT=(1920,1080,288,True)
EXTRA_INPUTS=('lab/motion/requirements.txt','tools/pipcart_pair.py')
CUTS=(0,48,96,144,192,224)
VERSION='4.13.0.92'
MODES=('inspect','insert','remove')
PINS=np.float32([[-191,-176],[191,-176],[-191,24],[191,24],[0,-215],[-277,10]])
VIOLET=((160,0,144),(255,128,255))
PATCH=(636,282,672,664)


class Reading(NamedTuple):
    frame: int
    mark: str
    seated: bool
    capped: bool
    tray: str
    registration: float
    holdout: float


@lru_cache(maxsize=1)
def backend():
    try:
        import cv2
        installed=metadata.version('opencv-python-headless')
    except (ImportError,OSError,metadata.PackageNotFoundError) as ex:
        raise ValueError('unknown: install lab/motion/requirements.txt for Pipcart') from ex
    require(installed==VERSION and cv2.__version__=='4.13.0','unknown: untested OpenCV version')
    return cv2


def validate(b):
    require(set(b)=={'id','width','height','frames','fps','audio','cuts','chassis','fourth_shot',
                     'scope'},'unknown: incomplete or additional parameter')
    require(b['chassis']=='1001' and b['scope']=='front wheel and brass button','unknown: scope')
    require(b['cuts']==list(CUTS) and all(type(f) is int for f in b['cuts']),'unknown: cut list')
    require(b['fourth_shot'] in MODES,'unknown: shot role')


def keyframes(b):
    return [0,48,95,96,114,144,192,223,224,287]


def camera(f):
    """The approved lens/slider plan constrains, but never supplies, the transform."""
    i=int(np.searchsorted(CUTS,f,side='right'))-1
    t=f-CUTS[i]
    x,y,s,v=[(1010,614,2,-2),(1110,638,1.72,2),(1010,614,2,-2),
             (710,626,1.42,-2),(1430,788,1.34,-3),(1040,740,1,0)][i]
    x+=v*t if i!=5 else 480*t*t*(189-2*t)/63**3
    return np.array([x,y]),s


def locate(rgb,f):
    cv=backend()
    origin,s=camera(f)
    planned=PINS*s+origin
    why=f'unknown: chassis rivets F{f}'
    _,_,stats,means=cv.connectedComponentsWithStats(cv.inRange(rgb[::4,::4],*VIOLET))
    ids=np.flatnonzero(stats[1:,4]>=8)+1
    require(len(ids)==6,why)
    rough=means[ids]*4
    nearby=np.argmin(np.linalg.norm(planned[:,None]-rough,axis=2),axis=1)
    require(len(set(nearby))==6,why)
    pins=[]
    for x,y in np.rint(rough[nearby]).astype(int):
        require(35<=x<1885 and 35<=y<1045,why)
        mask=cv.inRange(rgb[y-35:y+36,x-35:x+36],*VIOLET)
        _,_,stats,means=cv.connectedComponentsWithStats(mask)
        ids=np.flatnonzero(stats[1:,4]>24)+1
        require(len(ids)==1,why)
        k=ids[0]
        _,_,w,h,n=stats[k]
        u,v=means[k]
        yy,xx=np.ogrid[:71,:71]
        require(19*s<=w<=29*s and 19*s<=h<=29*s and .65*w*h<n<.91*w*h and
                mask[(xx-u)**2+(yy-v)**2<=(8*s)**2].all(),why)
        pins.append(means[k]+[x-35,y-35])
    graph=np.float32(pins)
    transform=cv.getAffineTransform(PINS[:3],graph[:3])
    require(np.linalg.det(transform[:,:2])>.85 and np.linalg.cond(transform[:,:2])<1.03,
            f'unknown: camera fit F{f}')
    hold=float(np.linalg.norm(cv.transform(PINS[None,3:],transform)[0]-graph[3:],axis=1).max())
    drift=float(np.linalg.norm(graph-planned,axis=1).max())
    require(hold<1.6,f'unknown: independent holdout F{f}')
    require(drift<1.5,f'unknown: unregistered camera F{f}')
    return transform,round(drift,5),round(hold,5)


def read(rgb,T,x,y,r):
    # Pull only the marked patch back into chassis units.
    cv=backend()
    a=T.copy()
    a[:,2]+=a[:,:2]@np.array([x-r,y-r])
    return cv.warpAffine(rgb,a,(2*r+1,)*2,flags=cv.INTER_LINEAR|cv.WARP_INVERSE_MAP)


@lru_cache(maxsize=8)
def radius(r):
    y,x=np.ogrid[-r:r+1,-r:r+1]
    return x*x+y*y


def colour(p,mask,lo,hi):
    return bool(backend().inRange(p,lo,hi)[mask].all())


def code(rgb,T,centres,f):
    symbols=''
    for x,y in centres:
        p=read(rgb,T,x,y,16)
        core=radius(16)<10**2
        if colour(p,core,(177,23,15),(255,153,139)):
            symbols+='1'
        elif colour(p,core,(31,155,111),(173,255,254)):
            symbols+='0'
        else:
            raise ValueError(f'unknown: incomplete enamel mark F{f}')
    return symbols


def cap(p,f):
    # A missing star isn't enough: also demand its dark, slotted counterpart.
    r=radius(32)
    ann=(r>=28**2)&(r<=30**2)
    if colour(p,ann,(187,108,6),(255,223,165)):
        require(colour(p,r<=2**2,(192,162,114),(255,255,255)) and
                colour(p,np.s_[17:20,31:34],(81,8,10),(251,137,164)) and
                colour(p,r<30**2,(85,5,0),(255,255,245)),
                f'unknown: cap face F{f}')
        return True
    require(colour(p,ann,(7,4,20),(104,91,117)) and
            colour(p,r<30**2,(9,4,20),(176,134,161)) and
            colour(p,r<=2**2,(37,11,24),(105,79,106)),f'unknown: axle end F{f}')
    return False


def rim(p,f):
    r=radius(160)
    ann=(r>=117**2)&(r<=127**2)
    if colour(p,ann,(0,78,80),(79,184,183)):
        # The band alone can survive the loss of a spoke. Require 12 petals.
        cv=backend()
        marks=cv.inRange(p,(41,160,129),(178,255,253))
        marks[(r<64**2)|(r>102**2)]=0
        _,_,stats,means=cv.connectedComponentsWithStats(marks)
        ids=np.flatnonzero(stats[1:,4]>40)+1
        v=means[ids]-160
        rotation=np.sort(np.arctan2(v[:,1],v[:,0]))
        why=f'unknown: spokes F{f}'
        require(len(ids)==12 and (abs(np.linalg.norm(v,axis=1)-82)<3.).all() and
                ((stats[ids,4]>375)&(stats[ids,4]<655)).all(),why)
        require(np.max(np.abs(np.diff(np.r_[rotation,rotation[0]+2*np.pi])-np.pi/6))<.046,why)
        return True
    # Two strips of the exposed mounting plate, its stop and the clear lower gap.
    why=f'unknown: wheel seat F{f}'
    for a in (24,296):
        require(colour(p,np.s_[59:111,a-2:a+3],(170,128,65),(255,252,202)),why)
    require(colour(p,np.s_[87:93,126:194],(34,9,22),(165,102,135)) and
            colour(p,np.s_[267:296,128:192],(9,9,16),(205,152,126)) and
            np.count_nonzero(backend().inRange(p,(0,78,80),(79,184,183))[ann])<80,why)
    return False


def bench(rgb,T,f):
    lights=code(rgb,T,[(466+62*i,-226) for i in range(3)],f)
    require(lights in ('011','101','110'),f'unknown: ambiguous tray F{f}')
    mode=MODES[lights.index('0')]
    a,b=(562,353) if mode=='remove' else (454,666)
    if mode=='inspect':
        for x,r in [(a,141),(b,45)]:
            patch=read(rgb,T,x,0,r)
            require(colour(patch,radius(r)<r**2,(7,43,65),(80,135,155)),
                    f'unknown: obstructed tray F{f}')
    else:
        require(rim(read(rgb,T,a,0,160),f) and not cap(read(rgb,T,a,0,32),f)
                and cap(read(rgb,T,b,0,32),f),f'unknown: incomplete parts tray F{f}')
    return mode


def measure(f,b,rgb):
    require(type(f) is int and 0<=f<288 and isinstance(rgb,np.ndarray)
            and rgb.shape==(1080,1920,3) and rgb.dtype==np.uint8,'unknown: image or frame')
    T,drift,hold=locate(rgb,f)
    mark=code(rgb,T,[(-397+j*48,-118) for j in range(4)],f)
    seat=rim(read(rgb,T,0,0,160),f)
    lock=cap(read(rgb,T,0,0,32),f)
    # Both wheel centres are in the wide shots. A dropped fender used to
    # swallow the copper track under the rear tyre. Require the strip itself.
    if f>=192:
        for x in (-640,0):
            track=read(rgb,T,x,166,10)
            require(colour(track,np.s_[8:13,1:20],(138,65,19),(245,166,131)),
                    f'unknown: rail obstructed F{f}')
    tray=bench(rgb,T,f) if 144<=f<192 else 'none'
    return Reading(f,mark,seat,lock,tray,drift,hold)


def ledger(b):
    """An insert borrows screen time, never rewinds the chronological part history."""
    validate(b)
    state=[False,False]
    role=b['fourth_shot']
    for f in range(288):
        if f==48 or (f==192 and role=='remove'):
            state[0]=True
        if f==96 or (f==224 and role=='remove'):
            state[1]=True
        if f==144 and role=='remove':
            state=[False,False]
        on_tray=144<=f<192
        expected=(False,False) if on_tray and role=='insert' else tuple(state)
        yield expected,role if on_tray else 'none',tuple(state)


def assess(b,rows):
    require(isinstance(rows,(tuple,list)) and len(rows)==288,'unknown: incomplete cut')
    faults=dict(prerequisite=[],wheel=[],button=[])
    for f,(p,(state,role,_)) in enumerate(zip(rows,ledger(b))):
        why=f'unknown: incomplete observation F{f}'
        require(isinstance(p,Reading) and type(p.frame) is int and p.frame==f and
                type(p.seated) is bool and type(p.capped) is bool and
                all(type(v) in (int,float) and isfinite(v) and 0<=v<limit
                    for v,limit in zip(p[-2:],(1.5,1.6))),why)
        require(p.mark==b['chassis'],f'unknown: chassis identity F{f}')
        require(p.tray==role,f'unknown: shot role F{f}')
        if p.capped and not p.seated:
            faults['prerequisite'].append(f)
        if p.seated!=state[0]:
            faults['wheel'].append(f)
        if p.capped!=state[1]:
            faults['button'].append(f)
    return faults


def summarize(b,rows):
    faults=assess(b,rows)
    for key,fs in faults.items():
        if fs:
            raise ValueError(f'{key} mismatch F{fs[0]} ({len(fs)} frames)')
    return dict(opencv=backend().__version__,package='opencv-python-headless '+VERSION,
                observations=len(rows),unit=b['chassis'],cuts=list(CUTS),fourth_shot=b['fourth_shot'],
                wheel_frames=sum(q.seated for q in rows),button_frames=sum(q.capped for q in rows),
                tray_frames=sum(q.tray!='none' for q in rows),anchors=864,holdouts=864,
                registration_limit_px=1.5,holdout_limit_px=1.6,
                peak_registration_px=max(q.registration for q in rows),
                peak_holdout_px=max(q.holdout for q in rows))


def fault(b):
    x,y,w,h=PATCH
    # The opening and the third take share a slider path. Delay only the hub crop.
    graph=(f"split[base][piece];[piece]crop={w}:{h}:{x}:{y},tpad=start=96:start_mode=clone[p];"
           f"[base][p]overlay={x}:{y}:enable='between(n,112,116)':format=yuv420:shortest=1,"
           "setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709")
    return ('bare hub returns F112-116','wheel mismatch F112 (5 frames)',
            ['-vf',graph,'-c:v','libx264','-threads','2','-preset','veryfast','-qp','0',
             '-pix_fmt','yuv420p','-r','60','-fps_mode','cfr','-c:a','copy'])
