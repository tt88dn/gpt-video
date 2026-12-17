"""Recover the turning rim before asking whether a visible face can rest on it."""
from functools import lru_cache
from importlib import metadata
from math import cos, hypot, radians, sin, sqrt, tau
from typing import NamedTuple

import numpy as np

from lab.core import require

FORMAT=(1920,1080,240,False)
EXTRA_INPUTS=('lab/motion/requirements.txt','tools/wrenlift_pair.py')
VERSION='4.13.0.92'
WIDTH={'flat':272,'probe':24}
STUDS=((605,720),(960,996),(1315,720))


@lru_cache(maxsize=1)
def backend():
    try:
        import cv2
        package=metadata.version('opencv-python-headless')
    except (ImportError,OSError,metadata.PackageNotFoundError) as ex:
        raise ValueError('unknown: install lab/motion/requirements.txt for Wrenlift') from ex
    require(package==VERSION and cv2.__version__=='4.13.0','unknown: untested OpenCV version')
    return cv2


def validate(b):
    require(isinstance(b,dict) and set(b)=={'id','width','height','frames','fps','audio',
            'view','semiaxes','turn','follower'} and b['id']=='wrenlift',
            'unknown: incomplete or additional parameter')
    require((b['width'],b['height'],b['frames'],b['fps'])==(1920,1080,240,60) and
            all(type(b[k]) is int for k in ('width','height','frames','fps')) and
            b['audio'] is False,'unknown: delivery contract')
    require(b['view']=='front' and b['turn']=='clockwise' and b['semiaxes']==[240,132] and
            all(type(k) is int for k in b['semiaxes']),'unknown: unsupported view or cam')
    require(b['follower'] in ('flat','probe'),'unknown: undeclared face')


def keyframes(b):
    return [0,24,30,60,90,120,149,180,216,239]


def jewels(rgb,box,lo,hi,r,count,name):
    cv=backend()
    x,y,w,h=box
    mask=cv.inRange(rgb[y:y+h,x:x+w],lo,hi)
    n,labels,stats,centres=cv.connectedComponentsWithStats(mask)
    hits=[k for k in range(1,n) if stats[k,4]>.55*r*r]
    require(len(hits)==count,'unknown: missing or duplicate '+name)
    out=[]
    for k in hits:
        _,_,dx,dy,area=stats[k]
        u,v=centres[k]
        i,j=round(u),round(v)
        m=r//2
        require(2.4*r*r<area<3.9*r*r and min(dx,dy)>=2*r-3 and max(dx,dy)<=2*r+2
                and r<=i<w-r and r<=j<h-r and
                (labels[j-m:j+m+1,i-m:i+m+1]==k).all(),'unknown: partial '+name)
        out.append((float(x+u+.5),float(y+v+.5)))
    return sorted(out)


class Oval(NamedTuple):
    x: float
    y: float
    a: float
    d: float
    theta: float

    def covariance(self):
        c,s=cos(self.theta),sin(self.theta)
        aa,dd=self.a**2,self.d**2
        return aa*c*c+dd*s*s,(aa-dd)*c*s,aa*s*s+dd*c*c

    def support(self,left,right):
        # The lowest image y on an ellipse is the upward support.
        xx,xy,yy=self.covariance()
        u=min(right-self.x,max(left-self.x,-xy/sqrt(yy)))
        require(abs(u)<sqrt(xx),'unknown: tip outside cam')
        v=(xy*u-self.a*self.d*sqrt(xx-u*u))/xx
        return self.x+u,self.y+v


def rim(rgb):
    """Exclude the upper shoulder from the fit. Do not let the contact patch pull it up."""
    cv=backend()
    mask=cv.inRange(rgb[460:980,700:1220],(0,165,134),(255,255,255))
    contours,tree=cv.findContours(mask,cv.RETR_TREE,cv.CHAIN_APPROX_NONE)
    rings=[(k,p) for k,p in enumerate(contours) if cv.contourArea(p)>75000]
    require(len(rings)==2 and tree[0,rings[1][0],3]==rings[0][0],'unknown: open or obscured rim')
    outer=rings[0][1][:,0,:].astype('f')+[700.5,460.5]
    bottom=outer[outer[:,1]>outer[:,1].min()+65]
    require(len(bottom)>475,'unknown: insufficient visible contour')
    (x,y),(dw,dh),angle=cv.fitEllipse(bottom.astype('f'))
    # Fit uses centres of thresholded edge pixels, about 0.6 px inside the edge.
    e=Oval(x,y,dh/2+.6,dw/2+.6,radians(angle-90))
    require(abs(e.a-240)<1 and abs(e.d-132)<1 and hypot(x-960,y-720)<1,
            'unknown: nonstandard ellipse')
    c,s=cos(e.theta),sin(e.theta)
    u,v=(outer-(x,y)).T
    t=np.hypot((u*c+v*s)/e.a,(v*c-u*s)/e.d)
    err=float((abs(t-1)*np.hypot(u,v)/t).max())
    require(err<2.35,'unknown: unconfirmed upper contour')
    # No extrapolation through an opaque hand, a notch or a missing inscribed line.
    phi=np.linspace(0,tau,1440,endpoint=False)
    scale=1-np.arange(3,9)[:,None]/np.hypot(e.a*np.cos(phi),e.d*np.sin(phi))
    dx=e.a*np.cos(phi)*scale
    dy=e.d*np.sin(phi)*scale
    rr=(y+s*dx+c*dy-460).astype(int)
    cc=(x+c*dx-s*dy-700).astype(int)
    require(mask[rr,cc].all(),'unknown: broken rim ink')
    return e,outer,err


def shoe(rgb,cursor):
    """Derive the two ends and the underside rather than assuming the declared width."""
    cy=round(cursor[1])
    part=rgb[cy+40:cy+84,790:1130,0]
    # The upper and lower edges touch different colours in a bad overlap.
    red=part>160
    core=red[16:26]
    cols=np.where(core.mean(axis=0)>.7)[0]
    require(len(cols) in WIDTH.values() and np.all(np.diff(cols)==1) and
            cols[0]+cols[-1]==339,'unknown: obscured or foreshortened shoe')
    left,right=int(790+cols[0]),int(791+cols[-1])
    require((part[16:26,cols[1:-1]]>135).all() and not core[:,:cols[0]-2].any() and
            not core[:,cols[-1]+3:].any(),'unknown: inconsistent face')
    inside=red[:,cols[1:-1]]
    runs=inside[:-1]&inside[1:]
    t=int(np.median(runs.argmax(axis=0)))
    z=int(np.median(1+len(runs)-runs[::-1].argmax(axis=0)))
    require(8<=t<=14 and 26<=z<=33 and abs(z-t-18)<=3,'unknown: shoe thickness')
    # Integrate six red samples across each transition. Chroma subsampling can
    # otherwise move a threshold by a row in either direction on a bright seam.
    ink=part[:,cols[2:-2]].astype(float)
    high=ink[t-6:t-3].mean(axis=0)
    # A rotating ornament can sit right behind the outer three samples.
    # Bound the local background by the first low-red trough and integrate
    # only physical coverage, never negative light from a darker line.
    low=np.minimum(ink[z+3:z+6].mean(axis=0),ink[z+1:z+4].min(axis=0))
    fg=ink[t+4:z-4].mean(axis=0)
    require(ink[t+3:z-3].min()>135 and (fg-high).min()>70 and (fg-low).min()>85,
            'unknown: obscured shoe edge')
    top=t+3-(ink[t-3:t+3]-high).sum(axis=0)/(fg-high)
    bottom=z-3+np.clip((ink[z-3:z+3]-low)/(fg-low),0,1).sum(axis=0)
    y0,y1=float(np.median(top)),float(np.median(bottom))
    require(np.max(np.abs(top-y0))<1.3 and np.max(np.abs(bottom-y1))<1.8 and
            abs(y1-y0-18)<1.25,'unknown: tilted or damaged shoe')
    return left,right,cy+40+y1


class Reading(NamedTuple):
    frame: int
    width: int
    floor: float
    rim_y: float
    contact_x: float
    pointer_x: float
    stage: float
    phase: float
    contour: float
    crest: float
    axis: float
    tie: float

    @property
    def depth(self):
        return self.floor-self.rim_y


def read(f,rgb):
    studs=jewels(rgb,(520,620,880,420),(176,0,192),(255,136,255),12,3,'rail')
    stage=max(hypot(x-a,y-b) for (x,y),(a,b) in zip(studs,STUDS))
    require(stage<=1 and abs(studs[0][1]-studs[2][1])<.7,'unknown: stage registration')
    pin,=jewels(rgb,(702,596,516,366),(212,133,0),(255,210,72),17,1,'pivot')
    dot,=jewels(rgb,(705,586,510,333),(177,0,100),(255,87,189),15,1,'rose')
    cursor,=jewels(rgb,(720,350,480,222),(0,38,194),(141,160,255),11,1,'index')
    eye,=jewels(rgb,(1015,126,150,225),(219,231,194),(255,255,255),8,1,'eye')
    e,outer,err=rim(rgb)
    require(hypot(pin[0]-e.x,pin[1]-e.y)<1.25,'unknown: off-centre pivot')
    dx,dy=dot[0]-pin[0],dot[1]-pin[1]
    axis=abs(dx*sin(e.theta)-dy*cos(e.theta))
    require(abs(hypot(dx,dy)-96)<1 and axis<1.15,'unknown: rim and rose disagree')
    phase=hypot(dx-96*cos(f*tau/240),dy-96*sin(f*tau/240))
    left,right,floor=shoe(rgb,cursor)
    tie=max(abs(eye[0]-1089),abs(eye[1]+304-floor),abs(cursor[1]+70-floor))
    require(tie<1.2,'unknown: disconnected bird or index')
    k=round(floor)
    stem=rgb[k-39:k-21,953:967]
    require(((stem[:,:,0]>85)&(stem[:,:,1]>47)&(stem[:,:,2]<115)).all(),
            'unknown: missing stem')
    for i in (906,1001):
        foot=rgb[k-118:k-115,i-11:i+11]
        require(((foot[:,:,0]>193)&(foot[:,:,1]>156)).mean()>.95,
                'unknown: missing foot')
    x,y=e.support(left,right)
    # Read the highest exposed contour pixel UNDER this face, not the global crown.
    local=outer[(outer[:,0]>=left)&(outer[:,0]<right)]
    require(len(local)>30,'unknown: no contact view')
    crest=float(local[:,1].min()-.5)
    require(abs(crest-y)<1.65 and np.any((abs(local[:,0]-x)<1.6)&(abs(local[:,1]-y)<2)),
            'unknown: unseen contact')
    if abs(floor-y)<1:
        # A fitted tangent does not make a black slit at the actual tip disappear.
        u=min(right-1,max(left,int(x)))
        seam=rgb[round(y)-3:round(y)+4,u]@[.2126,.7152,.0722]
        require(seam.min()>(84 if right-left==272 else 60),'unknown: hidden seam')
    return Reading(f,right-left,floor,y,x-960,cursor[0]-960,stage,phase,err,crest,axis,tie)


def measure(f,b,rgb):
    validate(b)
    require(type(f) is int and 0<=f<240,'unknown: frame index')
    require(isinstance(rgb,np.ndarray) and rgb.dtype==np.uint8 and rgb.shape==(1080,1920,3),
            'unknown: raster')
    try:
        return read(f,rgb)
    except ValueError as ex:
        raise ValueError(f'{ex} F{f}') from ex


def assess(b,rows):
    validate(b)
    require(len(rows)==240,'unknown: incomplete ledger')
    out={k:[] for k in ('width','phase','index','overlap','separation','boundary','missing')}
    for f,r in enumerate(rows):
        if r is None:
            out['missing'].append(f)
            continue
        require(isinstance(r,Reading) and type(r.frame) is int and r.frame==f and
                all(type(x) in (int,float) for x in r) and np.isfinite(r).all() and
                type(r.width) is int and r.width in WIDTH.values() and 0<=r.stage<=1 and 0<=r.contour<2.35 and
                0<=r.axis<1.15 and 0<=r.tie<1.2 and r.phase>=0 and abs(r.crest-r.rim_y)<1.65
                and abs(r.contact_x)<=r.width/2 and 477<r.rim_y<591,
                'unknown: invalid observation')
        if r.width!=WIDTH[b['follower']]:
            out['width'].append(f)
        if r.phase>1:
            out['phase'].append(f)
        if abs(r.pointer_x-r.contact_x)>1:
            out['index'].append(f)
        if abs(r.depth)>1.25:
            out['overlap' if r.depth>0 else 'separation'].append(f)
        elif abs(r.depth)>=.6-1e-9:
            out['boundary'].append(f)
    return out


def summarize(b,rows):
    faults=assess(b,rows)
    for key,fs in faults.items():
        if fs:
            label='unknown: '+key if key in ('boundary','missing') else key
            raise ValueError(f'{label} F{fs[0]} ({len(fs)} frames)')
    return dict(opencv=backend().__version__,package='opencv-python-headless '+VERSION,
                width_px=rows[0].width,observations=len(rows),
                max_stage_px=max(r.stage for r in rows),max_phase_px=max(r.phase for r in rows),
                max_axis_px=max(r.axis for r in rows),max_registration_px=max(r.tie for r in rows),
                max_radial_error_px=max(r.contour for r in rows),
                max_crest_error_px=max(abs(r.crest-r.rim_y) for r in rows),
                max_support_error_px=max(abs(r.depth) for r in rows),
                max_index_error_px=max(abs(r.contact_x-r.pointer_x) for r in rows),
                max_contact_offset_px=max(abs(r.contact_x) for r in rows),
                support_pass_below_px=.6,support_fail_above_px=1.25,index_limit_px=1,
                phase_limit_px=1,observed_rim_samples_per_frame=1440*6,
                contacts=[dict(frame=r.frame,offset_px=r.contact_x,rim_y=r.rim_y,
                               face_y=r.floor,depth_px=r.depth) for r in rows if r.frame in keyframes(b)])


def fault(b):
    # Raise just the bird assembly on a single upright frame. The rim begins at y=480.
    vf=("split[base][copy];[copy]crop=540:402:690:78,pad=540:410:0:0:color=0x0e2730[raised];"
        "[base][raised]overlay=690:70:enable='eq(n,60)'")
    return ('lift the follower 8 px at the first crest','separation F60 (1 frames)',
            ['-vf',vf,'-c:v','libx264','-threads','2','-preset','veryfast','-qp','0',
             '-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709',
             '-color_trc','bt709','-color_range','tv'])
