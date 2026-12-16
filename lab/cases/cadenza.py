"""Cadenza: observe a stitched sleeve, the ferrules and each crossing separately."""
from functools import lru_cache
from importlib import metadata
from math import atan2, cos, degrees, dist, hypot, pi, sin

import numpy as np
from lab.core import require

FORMAT = (1920,1080,240,False)
VERSION = '4.13.0.92'
EXTRA_INPUTS = ('lab/motion/requirements.txt','tools/cadenza_pair.py')
INSCRIPTIONS = np.array([[-100,-115],[-100,130],[100,130]],float)
FIELDS = ('shoulder','elbow','wrist','grip','frog','tip','tilt','origin','front')
LIMITS = {'shoulder':1.1,'upper arm':1.25,'forearm':1.25,
          'endpin':1.7,'lean':.22,'travel':1.5,'bow':2.4,'wrist':1.15,'grip':1.15}


def validate(b):
    require(type(b.get('change')) is int and b['change'] in (60,120,180),
            'change must be a reversal: 60, 120 or 180')


def keyframes(b):
    return [0,30,60,90,120,150,180,239]


@lru_cache(maxsize=1)
def backend():
    try:
        import cv2
        version = metadata.version('opencv-python-headless')
    except (ImportError,OSError,metadata.PackageNotFoundError) as exc:
        raise ValueError('unknown: install lab/motion/requirements.txt for Cadenza') from exc
    require(version==VERSION and cv2.__version__=='4.13.0',
            'unknown: Cadenza requires opencv-python-headless '+VERSION)
    return cv2


def stones(rgb,region,low,high,widths,areas,n,why):
    cv = backend()
    x,y,u,v=region
    mask=cv.inRange(rgb[y:v,x:u],low,high)
    _,labels,stats,centres=cv.connectedComponentsWithStats(mask,connectivity=8)
    hits=[i for i in range(1,len(stats)) if stats[i,4]>24]
    require(len(hits)==n,why)
    for i in hits:
        l,t,w,h,area=stats[i]
        require(widths[0]<=min(w,h)<=max(w,h)<=widths[1] and areas[0]<=area<=areas[1]
                and abs(w-h)<=2 and .68<=area/(w*h)<=.93,why)
        # A single speck at the expected position is not an intact button.
        ix,iy=np.rint(centres[i]).astype(int)
        cy,cx=np.ogrid[-8:9,-8:9]
        require(np.all(labels[iy-8:iy+9,ix-8:ix+9][cx*cx+cy*cy<=56]==i),why)
    return centres[hits]+[x,y]


def frame_of_reference(rgb,tag):
    blue=stones(rgb,(830,366,1280,792),(0,65,207),(102,150,255),
                (21,25),(403,465),3,'unknown: inlay'+tag)
    top,left,right=sorted(blue,key=lambda a:(a[1]>540,a[0]))
    pts=np.array([top,left,right])
    u,v=(pts-pts.mean(0)).T
    x,y=(INSCRIPTIONS-INSCRIPTIONS.mean(0)).T
    theta=atan2(x@v-y@u,x@u+y@v)
    c,s=cos(theta),sin(theta)
    basis=np.array([[c,s],[-s,c]])
    anchors=pts-INSCRIPTIONS@basis
    origin=anchors.mean(0)
    require(np.linalg.norm(anchors-origin,axis=1).max()<=.85,'unknown: registration'+tag)
    return origin,basis


def crossings(rgb,origin,basis,ends,tag):
    """Read the wires on both sides of the bow before asking which one is behind it."""
    cv=backend()
    def sample(col,row):
        a,b=np.meshgrid(col,row)
        xy=np.stack((a,b),axis=2)@basis+origin
        return cv.remap(rgb,xy.astype('float32'),None,cv.INTER_LINEAR)
    def wire(a):
        return cv.inRange(a,(22,135,172),(152,224,255))!=0
    def hair(a):
        return cv.inRange(a,(210,206,151),(255,255,250))!=0
    rows=[*range(-54,-42),*range(20,32)]
    strings=wire(sample(np.arange(-30,31),rows))
    runs=[]
    for row in strings:
        changes=np.where(np.diff(np.pad(row.astype(int),1)))[0]-30
        require(len(changes)==4,'unknown: strings'+tag)
        runs.append(changes.reshape(2,2))
    runs=np.array(runs)
    widths=runs[:,:,1]-runs[:,:,0]
    centre=(runs.sum(axis=2)-1)/2
    require(widths.min()>=6 and widths.max()<=11 and np.max(abs(centre-[-16,16]))<=1.5,
            'unknown: string registration'+tag)
    lanes=centre.mean(axis=0)
    xs=np.arange(round(ends[0,0])+25,round(ends[1,0])-25)
    require(len(xs)>500 and xs[0]<-32 and xs[-1]>32,'unknown: hair span'+tag)
    band=sample(xs,np.arange(-7,8))
    cream=hair(band)
    cyan=wire(band)
    states=[]
    for k in lanes:
        centreline=abs(xs-k)<=1.55
        require(centreline.sum()>=3,'unknown: string centre'+tag)
        if cream[5:10,centreline].all():
            states.append(True)
        elif cyan[3:12,centreline].all():
            states.append(False)
        else:
            raise ValueError('unknown: crossing'+tag)
    require(sum(states)==1,'unknown: ambiguous crossing'+tag)
    # Check the actual ribbon from end to end, not two isolated intersection pixels.
    front=states.index(True)
    clear=abs(xs-lanes[1-front])>7
    require(cream[5:10,clear].all(),'unknown: broken hair'+tag)
    return front


def measure(f,b,rgb):
    tag=f' F{f}'
    require(isinstance(rgb,np.ndarray) and rgb.shape==(1080,1920,3)
            and rgb.dtype==np.uint8,'unknown: RGB raster'+tag)
    origin,basis=frame_of_reference(rgb,tag)
    hue=stones(rgb,(440,270,964,606),(190,0,105),(255,102,217),
               (18,23),(275,405),4,'unknown: sleeve or ring'+tag)
    lime=stones(rgb,(400,408,1610,664),(90,180,0),(201,255,119),
                (17,21),(266,327),2,'unknown: ferrule'+tag)
    frog,tip=sorted(lime,key=lambda a:a[0])
    ends=(np.array([frog,tip])-origin)@basis.T
    # Identify by the close pair on the glove and the order of the two sleeve clasps.
    pairs=[(i,j) for i in range(4) for j in range(i) if 62<dist(hue[i],hue[j])<98]
    require(len(pairs)==1,'unknown: glove pairing'+tag)
    wrist,grip=sorted(hue[list(pairs[0])],key=lambda a:a[0])
    elbow,shoulder=sorted(np.delete(hue,pairs[0],axis=0),key=lambda a:a[0])
    require(shoulder[0]-elbow[0]>45 and grip[0]-wrist[0]>44,'unknown: arm identity'+tag)
    # A detached button track alone cannot approve a missing embroidered sleeve.
    for a,z in ((shoulder,elbow),(elbow,wrist)):
        for t in (.30,.45,.59):
            u,v=np.rint(a+t*(z-a)).astype(int)
            patch=rgb[v-5:v+6,u-5:u+6]
            count=backend().countNonZero(backend().inRange(patch,(0,50,48),(145,198,188)))
            require(count>=104,'unknown: sleeve cloth'+tag)
    front=crossings(rgb,origin,basis,ends,tag)
    def point(x):
        return tuple(float(round(q,5)) for q in x)
    return (point(shoulder),point(elbow),point(wrist),point(grip),point(frog),point(tip),
            float(round(degrees(atan2(*basis[0,::-1])),7)),point(origin),front)


def grade(f,b,obs):
    require(isinstance(obs,(tuple,list)) and len(obs)==len(FIELDS)
            and type(obs[8]) is int and obs[8] in (0,1)
            and type(obs[6]) in (int,float) and abs(obs[6])<15
            and all(isinstance(a,(tuple,list)) and len(a)==2
                    and all(type(q) in (float,int) and 0<=q<d for q,d in zip(a,(1920,1080)))
                    for a in (*obs[:6],obs[7])),f'unknown: observation F{f}')
    shoulder,elbow,wrist,grip,frog,tip,tilt,origin,front=obs
    th=tilt*pi/180
    c,s=cos(th),sin(th)
    def local(z,base):
        x,y=z[0]-base[0],z[1]-base[1]
        return x*c+y*s,y*c-x*s
    t=f*pi/120
    q,h=local(frog,origin)
    u,v=local(tip,origin)
    residuals={'shoulder':dist(shoulder,(757-18*sin(t),351+5*sin(2*t))),
               'upper arm':abs(dist(shoulder,elbow)-181),
               'forearm':abs(dist(elbow,wrist)-152),
               'endpin':dist((origin[0]-410*s,origin[1]+410*c),(1060,980)),
               'lean':abs(tilt+5.6*sin(t)),
               'travel':abs(q+370+106*cos(2*t)),
               'bow':max(abs(h+9),abs(v+9),abs(u-q-684)),
               'wrist':dist(local(wrist,frog),(-12,-63)),
               'grip':dist(local(grip,frog),(58,-27))}
    errors=[k for k in residuals if residuals[k]>LIMITS[k]]
    ax,ay=elbow[0]-shoulder[0],elbow[1]-shoulder[1]
    bx,by=wrist[0]-elbow[0],wrist[1]-elbow[1]
    angle=degrees(atan2(ay*bx-ax*by,ax*bx+ay*by))
    if not 77<angle<153:
        errors.append('bend')
    if front!=int(f>=b['change']):
        errors.append('string')
    return errors,residuals,q,angle


def summarize(b,probes):
    validate(b)
    require(isinstance(probes,(tuple,list)) and len(probes)==240,'unknown: partial sequence')
    peak={k:0 for k in LIMITS}
    travel,bends=[],[]
    for f,row in enumerate(probes):
        errors,residuals,q,bend=grade(f,b,row)
        if errors:
            raise ValueError(f'{errors[0]} F{f}')
        for k,x in residuals.items():
            peak[k]=max(peak[k],round(x,6))
        travel.append(q)
        bends.append(bend)
    turns=[]
    for f,sign in ((60,1),(120,-1),(180,1)):
        approach=travel[f]-travel[f-6]
        release=travel[f+6]-travel[f]
        require(min(sign*approach,-sign*release)>3.5,f'reversal F{f}')
        turns.append([f,round(approach,4),round(release,4)])
    return dict(library='opencv-python-headless '+VERSION,opencv=backend().__version__,
                arm_joints=720,grip_rings=240,ferrules=480,inlays=720,
                string_rows=240*24*2,crossings=480,unknown_frames=0,
                left_visible_hair=b['change'],right_visible_hair=240-b['change'],
                peak_errors=peak,limits=LIMITS,bend_degrees=[round(min(bends),3),round(max(bends),3)],
                six_frame_displacements_px=turns)


def exchange():
    """At the upright reversal only, trade the two 24 by 24 decoded crossings."""
    return ['-vf',("split=3[base][l][r];[l]crop=24:24:1032:558[left];"
                   "[r]crop=24:24:1064:558[right];"
                   "[base][right]overlay=1032:558:enable='eq(n,120)':format=yuv420[one];"
                   "[one][left]overlay=1064:558:enable='eq(n,120)':format=yuv420,"
                   "setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709"),
            '-c:v','libx264','-threads','3','-preset','veryfast','-qp','0',
            '-pix_fmt','yuv420p','-r','60','-fps_mode','cfr']


def fault(b):
    return ('exchange the two crossing patches on the upright reversal','string F120',exchange())
