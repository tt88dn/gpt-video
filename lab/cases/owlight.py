"""Check two independently measured, painted sight lines on the exported frames."""
from functools import lru_cache
from importlib import metadata
from math import cos, sin, pi, isfinite
from typing import NamedTuple

import numpy as np

from lab.core import require

FORMAT=(1920,1080,240,False)
VERSION='4.13.0.92'
EXTRA_INPUTS=('lab/motion/requirements.txt','tools/owlight_pair.py')
AMETHYST=((169,24,179),(255,134,255))
GOLD=((198,179,0),(255,255,80))
JADE=((0,188,130),(77,255,242))
FACE=np.array([[-306.,-134.],[306.,-134.],[306.,134.],[-306.,134.],[0.,-196.],[0.,192.]])
CENTRES=np.array([[-155.,0.],[155.,0.]])
PASS,FAIL=2.,3.
PATCHES=[(730,452,96,118,24),(1028,548,96,118,-24)]


class Reading(NamedTuple):
    # Coordinates in the registered face plane, except the camera check and pendant.
    frame: int
    sockets: tuple
    pupils: tuple
    lanterns: tuple
    seam: int
    pose_px: float
    holdout: float
    target_px: float


@lru_cache(maxsize=1)
def backend():
    try:
        import cv2
        installed=metadata.version('opencv-python-headless')
    except (ImportError,OSError,metadata.PackageNotFoundError) as exc:
        raise ValueError('unknown: install lab/motion/requirements.txt for Owlight') from exc
    require(installed==VERSION and cv2.__version__=='4.13.0',
            'unknown: Owlight needs opencv-python-headless '+VERSION)
    return cv2


def validate(b):
    require(set(b)=={'id','width','height','frames','fps','audio','targets','turn',
                     'blend_frames','view','sight'},'unknown: missing or additional parameter')
    require(b['targets']==['honey','mint'] and b['view']=='painted face, fixed forest' and
            b['sight']=='42 units from each socket; blend the two displacements',
            'unknown: sight convention')
    require(type(b['turn']) is int and b['turn'] in (108,156)
            and type(b['blend_frames']) is int and b['blend_frames']==24,'unknown: timing')


def keyframes(b):
    t=b['turn']
    return [0,34,60,t,t+12,t+24,202,239]


def blend(f,b):
    u=min(24,max(f-b['turn'],0))
    return u*u*(36-u)/6912


def plan(f):
    """Independent nominal trajectories for checking registration, not replacing readings."""
    v=pi*f/120
    a=.21*sin(v)
    pitch=.24*cos(v)
    rot=np.array([[cos(a),sin(a)],[-sin(a),cos(a)]])
    uv=FACE*[1,cos(pitch)]
    xy=uv@rot/(1+FACE[:,1:]*sin(pitch)/1500)+[960+20*sin(2*v),584+18*cos(v)]
    targets=np.array([[308+137*sin(v),490-300*sin(v+.22)],
                      [1610+128*cos(v+1.1),465+271*cos(2*v-.35)]])
    return xy,targets


def spots(rgb,band,pins,tag):
    cv=backend()
    why='unknown: missing, duplicate or damaged '+('rivet' if pins else 'lantern')+tag
    _,_,stats,coarse=cv.connectedComponentsWithStats(cv.inRange(rgb[::4,::4],*band))
    indices=np.flatnonzero(stats[1:,4]>=(6 if pins else 20))+1
    require(len(indices)==(6 if pins else 1),why)
    result=[]
    for i in indices:
        x,y=np.rint(coarse[i]*4).astype(int)
        r=23 if pins else 35
        require(r<=x<rgb.shape[1]-r and r<=y<rgb.shape[0]-r,why)
        patch=rgb[y-r:y+r+1,x-r:x+r+1]
        mask=cv.inRange(patch,*band)
        _,_,stat,cent=cv.connectedComponentsWithStats(mask)
        hits=np.flatnonzero(stat[1:,4]>18)+1
        require(len(hits)==1,why)
        j=hits[0]
        _,_,w,h,n=stat[j]
        a,b=cent[j]
        lo,hi,core=(18,30,8) if pins else (47,57,22)
        row,col=np.ogrid[:2*r+1,:2*r+1]
        require(lo<=w<=hi and lo<=h<=hi and .65*w*h<n<.91*w*h
                and mask[(col-a)**2+(row-b)**2<=core**2].all(),why)
        result.append(cent[j]+[x-r,y-r])
    return np.array(result)


def registration(rgb,f,tag):
    cv=backend()
    pts=spots(rgb,AMETHYST,True,tag)
    left,mid,right=np.split(pts[np.argsort(pts[:,0])],3)
    (tl,bl),(top,down),(tr,br)=[q[np.argsort(q[:,1])] for q in (left,mid,right)]
    pins=np.array([tl,tr,br,bl,top,down])
    q=np.float32(pins[:4])
    why='unknown: poorly conditioned face'+tag
    require(cv.isContourConvex(q) and 143000<cv.contourArea(q,oriented=True)<180000,why)
    origin=pins[:4].mean(axis=0)
    z=(pins-origin)/300
    h=cv.getPerspectiveTransform(np.float32(z[:4]),np.float32(FACE[:4]/300))
    require(np.isfinite(h).all() and np.linalg.cond(h)<1.5,why)
    H=np.diag([300.,300.,1.])@h@np.array([[1/300,0,-origin[0]/300],[0,1/300,-origin[1]/300],[0,0,1]])
    check=cv.perspectiveTransform(pins[None,4:],H)[0]
    hold=np.linalg.norm(check-FACE[4:],axis=1).max()
    require(hold<=1.5,'unknown: crown or chin holdout'+tag)
    expected,flies=plan(f)
    pose=np.linalg.norm(pins-expected,axis=1).max()
    require(pose<=1.25,'unknown: uncalibrated pose'+tag)
    observed=np.array([spots(rgb[:883],b,False,tag)[0] for b in (GOLD,JADE)])
    require(np.linalg.norm(observed[0]-observed[1])>132,'unknown: overlapping targets'+tag)
    drift=np.linalg.norm(observed-flies,axis=1).max()
    require(drift<=1.4,'unknown: uncalibrated lantern path'+tag)
    require((observed@H[2,:2]+H[2,2]>.75).all(),why)
    return H,cv.perspectiveTransform(observed[None,:,:],H)[0],pose,hold,drift


def selector(rgb,tag):
    cv=backend()
    patch=rgb[918:1031,904:1017]
    y,x=np.ogrid[-56:57,-56:57]
    inside=x*x+y*y<=51**2
    mint,gold=[cv.inRange(patch,*band)>0 for band in (JADE,GOLD)]
    why='unknown: missing or mixed pendant'+tag
    require(np.count_nonzero(inside & ~(mint|gold))<=210,why)
    # Find the last full column of mint using five rows through the diameter.
    trace=np.sum(mint[54:59],axis=0)>=4
    seam=int(np.where(trace)[0][-1]) if trace.any() else 0
    for mask,side in ((mint,x+56<seam-3),(gold,x+56>seam+3)):
        require(mask[inside & side].all(),why)
    return seam


def read_eye(patch,index,tag):
    cv=backend()
    label=('left','right')[index]
    white=cv.inRange(patch,(224,213,168),(255,255,255))
    dark=cv.inRange(patch,(0,0,0),(98,78,147))
    y,x=np.ogrid[-140:141,-140:141]
    dark[x*x+y*y>112**2]=0
    def disk(mask,r,why):
        contours,_=cv.findContours(mask,cv.RETR_EXTERNAL,cv.CHAIN_APPROX_NONE)
        blobs=[c for c in contours if cv.contourArea(c)>100]
        require(len(blobs)==1 and len(blobs[0])>=100,why)
        contour=blobs[0]
        (u,v),axes,_=cv.fitEllipse(contour)
        distances=np.linalg.norm(contour[:,0,:]-[u,v],axis=1)
        require(max(abs(np.array(axes)/2-r))<1.6 and
                np.max(abs(distances-r))<=3.,why)
        return np.array([u-140,v-140])
    why='unknown: '+label+' socket'+tag
    centre=disk(white,132,why)
    require(np.linalg.norm(centre)<=1.4,why)
    why='unknown: '+label+' pupil'+tag
    pupil=disk(dark,39.5,why)
    r2=(x-pupil[0])**2+(y-pupil[1])**2
    require(np.linalg.norm(pupil-centre)<66,why)
    # Enforce the entire visible sclera core outside the resampled rim.
    field=(x-centre[0])**2+(y-centre[1])**2<128**2
    require(white[field & (r2>43**2)].all(),why)
    glints=((x-pupil[0]+12)**2+(y-pupil[1]+14)**2<11**2)|(
            (x-pupil[0]-12)**2+(y-pupil[1]+3)**2<7**2)
    # Do not confuse a black occluder with the dark blue pigment. Each pupil
    # also needs its two small, separately visible reflected lights.
    paint=cv.inRange(patch,(7,9,31),(98,78,147))
    require(paint[(r2<36**2)&~glints].all(),why)
    for i,j,r,low in [(-12,-14,5,(175,181,146)),(12,-3,1.8,(82,118,135))]:
        core=(x-pupil[0]-i)**2+(y-pupil[1]-j)**2<=r*r
        require(cv.inRange(patch,low,(255,255,255))[core].all(),why)
    return centre+CENTRES[index],pupil+CENTRES[index]


def pack(a):
    return tuple(tuple(round(float(x),5) for x in p) for p in a)


def measure(f,b,rgb):
    tag=f' F{f}'
    require(isinstance(rgb,np.ndarray) and rgb.shape==(1080,1920,3)
            and rgb.dtype==np.uint8,'unknown: raster'+tag)
    cv=backend()
    H,flies,pose,hold,drift=registration(rgb,f,tag)
    obs=[]
    for j,x in enumerate((-155,155)):
        T=np.array([[1,0,140-x],[0,1,140],[0,0,1.]])@H
        patch=cv.warpPerspective(rgb,T,(281,281),flags=cv.INTER_LINEAR)
        obs.append(read_eye(patch,j,tag))
    c,p=zip(*obs)
    return Reading(f,pack(c),pack(p),pack(flies),selector(rgb,tag),
                   *[round(float(v),5) for v in (pose,hold,drift)])


def residuals(b,f,p):
    why=f'unknown: incomplete or uncalibrated observation F{f}'
    require(isinstance(p,Reading) and type(p.frame) is int and p.frame==f and
            type(p.seam) is int and 0<=p.seam<=112 and
            all(type(v) in (int,float) and isfinite(v) and 0<=v<=limit
                for v,limit in zip(p[5:],(1.25,1.5,1.4))),why)
    for a in p[1:4]:
        require(isinstance(a,tuple) and len(a)==2 and
                all(isinstance(pt,tuple) and len(pt)==2 and
                    all(type(v) in (float,int) and isfinite(v) and abs(v)<1300 for v in pt)
                    for pt in a),why)
    c,q,t=map(np.asarray,p[1:4])
    require(np.linalg.norm(c-CENTRES,axis=1).max()<=1.4 and
            np.linalg.norm(q-c,axis=1).max()<66 and np.linalg.norm(t[0]-t[1])>132,why)
    d=t[None,:,:]-c[:,None,:]
    n=np.linalg.norm(d,axis=2)
    require(n.min()>210 and n.max()<1350,why)
    rays=d/n[:,:,None]
    require((np.sum(rays[:,0]*rays[:,1],axis=1)<.6).all(),why)
    w=blend(f,b)
    return q-c-42*((1-w)*rays[:,0]+w*rays[:,1])


def assess(b,rows):
    validate(b)
    require(isinstance(rows,(tuple,list)) and len(rows)==240,'unknown: incomplete strip')
    faults=dict(left=[],right=[],pendant=[])
    err=[]
    for f,p in enumerate(rows):
        diff=residuals(b,f,p)
        err.append(diff)
        for name,e in zip(('left','right'),np.linalg.norm(diff,axis=1)):
            require(e<PASS or e>FAIL,f'unknown: borderline {name} gaze F{f}')
            if e>FAIL:
                faults[name].append(f)
        if abs(p.seam-round(112*blend(f,b)))>3:
            faults['pendant'].append(f)
    return faults,np.array(err)


def summarize(b,rows):
    faults,errors=assess(b,rows)
    for k,frames in faults.items():
        if frames:
            raise ValueError(f'{k} mismatch F{frames[0]} ({len(frames)} frames)')
    return dict(opencv=backend().__version__,package='opencv-python-headless '+VERSION,
                frames=240,eyes=480,targets=480,corners=960,holdouts=480,
                transition=[b['turn'],b['turn']+24],pass_below=PASS,reject_above=FAIL,
                worst_eye=np.linalg.norm(errors,axis=2).max(axis=0).round(5).tolist(),
                worst_mean=round(float(np.linalg.norm(errors.mean(axis=1),axis=1).max()),5),
                worst_pose_px=max(p.pose_px for p in rows),worst_holdout=max(p.holdout for p in rows),
                worst_lantern_px=max(p.target_px for p in rows),
                worst_seam_px=max(abs(p.seam-round(112*blend(f,b))) for f,p in enumerate(rows)))


def fault(b):
    graph='split=3[body][a][b];'
    for i,(x,y,w,h,dy) in enumerate(PATCHES):
        graph+=(f"[{'ab'[i]}]crop={w}:{h}:{x}:{y}[patch{i}];"
                f"[{'body' if i==0 else 'one'}][patch{i}]overlay={x}:{y+dy}:"
                "enable='between(n,58,62)':format=yuv420")
        graph+='[one];' if i==0 else ','
    graph+='setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709'
    return ('opposite pupil shifts F58-62','left mismatch F58 (5 frames)',
            ['-vf',graph,'-c:v','libx264','-threads','2','-preset','veryfast','-qp','0',
             '-pix_fmt','yuv420p','-r','60','-fps_mode','cfr'])
