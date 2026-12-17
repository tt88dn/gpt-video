"""Read five independent strips of ink. Test two bends, not just parallelism."""
from functools import lru_cache
from importlib import metadata
from math import atan2, cos, degrees, hypot, radians, sin, sqrt, tau
from typing import NamedTuple

import numpy as np

from lab.core import require

FORMAT=(1920,1080,240,False)
EXTRA_INPUTS=('lab/motion/requirements.txt','tools/mothglass_pair.py')
VERSION='4.13.0.92'
INKS={
    'face':((0,196,155),(143,255,255)),
    'incident':((214,173,0),(255,255,98)),
    'middle':((210,219,198),(255,255,255)),
    'emergent':((195,0,98),(255,124,166)),
}


@lru_cache(maxsize=1)
def backend():
    try:
        import cv2
        package=metadata.version('opencv-python-headless')
    except (ImportError,OSError,metadata.PackageNotFoundError) as ex:
        raise ValueError('unknown: install lab/motion/requirements.txt for Mothglass') from ex
    require(package==VERSION and cv2.__version__=='4.13.0','unknown: untested OpenCV version')
    return cv2


def validate(b):
    require(isinstance(b,dict) and set(b)=={'id','width','height','frames','fps','audio',
            'view','swing_deg','thickness_px','index_ratio'} and b['id']=='mothglass',
            'unknown: incomplete or additional parameter')
    keys=('width','height','frames','fps','swing_deg','thickness_px')
    require(tuple(b[k] for k in keys)==(1920,1080,240,60,36,352)
            and all(type(b[k]) is int for k in keys) and b['audio'] is False
            and b['view']=='bench','unknown: delivery, tilt or tile')
    require(type(b['index_ratio']) is float and b['index_ratio'] in (1.5,1.25),
            'unknown: declare a supported inside/outside ratio')


def keyframes(b):
    return [0,30,60,90,120,150,180,239]


def islands(mask,count,name,least=45):
    cv=backend()
    n,labels,stats,centres=cv.connectedComponentsWithStats(mask)
    hits=[k for k in range(1,n) if stats[k,4]>=least]
    require(len(hits)==count,'unknown: missing or duplicate '+name)
    return labels,[(k,stats[k],centres[k]) for k in hits]


def register(rgb):
    cv=backend()
    mask=cv.inRange(rgb[54:1026,880:1040],(156,0,209),(235,164,255))
    labels,hits=islands(mask,2,'dial')
    err=0.
    for (k,(_,_,w,h,area),(x,y)),cy in zip(hits,(98,982)):
        err=max(err,hypot(x+880.5-960,y+54.5-cy))
        require(460<=area<=590 and 24<=min(w,h)<=max(w,h)<=28 and
                (labels[cy-60:cy-48,74:86]==k).all(),'unknown: covered dial')
    require(err<=1,'unknown: moving bench')
    mask=cv.inRange(rgb[388:692,1518:1567],(213,215,86),(255,255,195))
    labels,hits=islands(mask,1,'spark')
    k,(_,_,w,h,area),(x,y)=hits[0]
    j=round(y)
    require(410<area<660 and 29<w<46 and 54<h<72 and abs(x+1518.5-1542)<1
            and (labels[j-4:j+5,20:29]==k).all(),'unknown: covered spark')
    return err,float(388.5+y)


class Strip(NamedTuple):
    point: np.ndarray
    axis: np.ndarray
    lo: float
    hi: float
    mask: np.ndarray
    origin: np.ndarray
    name: str

    def paint(self,start,end,first,last):
        """Inspect the finite centre band, including the sloping cuts at the faces.

        first,last are (inward-facing plane normal, inset) pairs. Inset allows
        exactly half the width of a turquoise stroke, never an arbitrary gap.
        """
        perp=np.array([-self.axis[1],self.axis[0]])
        u=np.arange(-2.,3.)[:,None]
        def stop(hit,edge):
            n,inset=edge
            require(abs(n@self.axis)>.62,'unknown: grazing '+self.name)
            return (hit-self.point)@self.axis+(inset-u*(n@perp))/(n@self.axis)
        a,z=stop(start,first),stop(end,last)
        require((z-a).min()>235,'unknown: short '+self.name)
        t=a+4.5+(z-a-9.)*np.linspace(0,1,int((z-a).max()*1.45))
        def sampling(v):
            xy=self.point-self.origin+v[...,None]*self.axis+u[...,None]*perp
            x,y=np.floor(xy).astype(int).transpose(2,0,1)
            require(x.min()>=0 and y.min()>=0 and x.max()<self.mask.shape[1]
                    and y.max()<self.mask.shape[0],'unknown: clipped '+self.name)
            return self.mask[y,x]
        require(sampling(t).all(),
                'unknown: interrupted '+self.name)
        require(not sampling(a-3).any() and not sampling(z+3).any(),'unknown: excess '+self.name)
        # A disconnected centre alone is not the only possible erasure.
        require(self.lo>float(a.min())-5 and self.hi<float(z.max())+5
                and self.lo<float(a.max())+2.5 and self.hi>float(z.min())-2.5,
                'unknown: incomplete ends on '+self.name)


def strips(rgb,name):
    cv=backend()
    faces=name=='face'
    x,y,w,h=(545,133,830,814) if faces else (400,375,1120,330)
    region=rgb[y:y+h,x:x+w]
    mask=cv.inRange(region,*INKS[name])
    if name=='emergent':
        mask[cv.subtract(region[:,:,0],region[:,:,1])<126]=0
        mask[cv.subtract(region[:,:,2],region[:,:,1])<21]=0
    labels,hits=islands(mask,2 if faces else 1,name)
    origin=np.array([x,y])
    lines=[]
    for k,(u,v,dx,dy,area),_ in hits:
        require(3000<area<10500,'unknown: partial '+name)
        j,i=np.nonzero(labels[v:v+dy,u:u+dx]==k)
        xy=np.column_stack((i+u+x+.5,j+v+y+.5))

        def fit(points):
            a,b,c,d=cv.fitLine(points.astype('f'),cv.DIST_L2,0,.01,.01).ravel()
            axis=np.array([a,b],float)
            axis/=np.linalg.norm(axis)
            if axis[int(faces)]<0:
                axis=-axis
            require(axis[int(faces)]>.75,'unknown: orientation of '+name)
            return axis,np.array([c,d],float)

        axis,point=fit(xy)
        t=(xy-point)@axis
        core=xy[(t>t.min()+24)&(t<t.max()-24)]
        require(len(core)>2400,'unknown: insufficient ink on '+name)
        axis,point=fit(core)
        if name in ('incident','emergent'):
            # A half-resolution chroma edge can move a binary fit by a row.
            # Integrate the brighter channel above the local field on each
            # side. Keep the two plane crossings completely out of the fit.
            cols=np.arange(int(xy[:,0].min())+36,int(xy[:,0].max())-36)
            centre=point[1]+(cols+.5-point[0])*axis[1]/axis[0]
            j=np.floor(centre).astype(int)
            require(len(cols)>130 and j.min()>16 and j.max()<1063,'unknown: short ray')
            scan=rgb[j+np.arange(-13,14)[:,None],cols,1 if name=='incident' else 0].astype(float)
            baseline=np.where(np.arange(-13,14)[:,None]<0,scan[:3].mean(axis=0),
                              scan[-3:].mean(axis=0))
            strength=scan[11:16].mean(axis=0)-baseline
            require(np.quantile(strength,.1)>60,'unknown: low ray contrast')
            light=np.clip((scan-baseline)/np.maximum(1,strength),0,1)
            centres=j+.5+np.arange(-13,14)@light/light.sum(axis=0)
            require(np.isfinite(centres).all() and np.max(abs(centres-centre))<2.5,
                    'unknown: unstable ray centre')
            axis,point=fit(np.column_stack((cols+.5,centres)))
        rel=xy-point
        t=rel@axis
        lo,hi=float(t.min()),float(t.max())
        radius=abs(rel@np.array([-axis[1],axis[0]]))
        require(radius.max()<9.9 and 11.9<area/(hi-lo)<16.5,'unknown: damaged '+name)
        lines.append(Strip(point,axis,lo,hi,mask,origin,name))
    return sorted(lines,key=lambda line:line.point[0])


def normal(face):
    return np.array([face.axis[1],-face.axis[0]])


def hit(ray,face):
    n=normal(face)
    projection=ray.axis@n
    require(projection>.62,'unknown: grazing intersection')
    return ray.point+ray.axis*(((face.point-ray.point)@n)/projection)


def expected(incident,front,back,ratio):
    """Snell in tangent components; intersect the second observed plane."""
    t=(incident.axis@front.axis)/ratio
    require(abs(t)<.9,'unknown: no well-conditioned transmission')
    transmitted=front.axis*t+normal(front)*sqrt(1-t*t)
    return hit(incident._replace(point=hit(incident,front),axis=transmitted),back)


class Reading(NamedTuple):
    frame: int
    registration: float
    centre: float
    skew: float
    thickness: float
    length_error: float
    front: float
    back: float
    incident: float
    middle: float
    emergent: float
    origin: float
    spark: float
    entry: float
    exit: float
    offset: float
    predicted: float
    ratio: float


def seam(rgb,contact,direction):
    # Chroma subsampling mixes the two bright inks. The seam must still be lit.
    t=np.arange(0,18,.5)[:,None]
    perpendicular=np.array([-direction[1],direction[0]])
    for u in (-2,0,2):
        x,y=np.floor(contact+t*direction+u*perpendicular).astype(int).T
        pixels=rgb[y,x].astype(int)
        require(pixels.sum(axis=1).min()>276 and pixels[:,:2].sum(axis=1).min()>152,
                'unknown: dark seam')


def read(f,b,rgb):
    registration,spark=register(rgb)
    front,back=strips(rgb,'face')
    incident,=strips(rgb,'incident')
    middle,=strips(rgb,'middle')
    emergent,=strips(rgb,'emergent')
    centres=[]
    length_error=0.
    for face in (front,back):
        p=face.point+face.axis*face.lo
        q=face.point+face.axis*face.hi
        centres.append((p+q)/2)
        length_error=max(length_error,abs(face.hi-face.lo+1-640))
        face.paint(p,q,(face.axis,0),(face.axis,0))
    centre=float(np.linalg.norm((centres[0]+centres[1])/2-[960,540]))
    delta=centres[1]-centres[0]
    skew=max(abs(float(delta@face.axis)) for face in (front,back))
    thickness=float(delta@normal(front))
    require(centre<1.5 and skew<1.7 and abs(thickness-352)<1.5
            and length_error<2.6 and abs(front.axis@normal(back))<.002,
            'unknown: incomplete or nonparallel tile')
    a,z=hit(incident,front),hit(emergent,back)
    i,j=hit(middle,front),hit(middle,back)
    x=np.array([1.,0.])
    def end(ray,target):
        return ray.point+ray.axis*((target-ray.point[0])/ray.axis[0])
    lamp=end(incident,408)
    tail=end(emergent,1512)
    incident.paint(lamp,a,(x,0),(normal(front),-7))
    middle.paint(i,j,(normal(front),7),(normal(back),-7))
    emergent.paint(z,tail,(normal(back),7),(x,0))
    for point,direction in ((a,-incident.axis),(i,middle.axis),(j,-middle.axis),(z,emergent.axis)):
        seam(rgb,point,direction)
    transverse=np.array([-incident.axis[1],incident.axis[0]])
    def angle(vector):
        return degrees(atan2(vector[1],vector[0]))
    return Reading(f,registration,centre,skew,thickness,length_error,
                   angle(normal(front)),angle(normal(back)),angle(incident.axis),
                   angle(middle.axis),angle(emergent.axis),float(lamp[1]-540),
                   float(tail[1]-spark),float((i-a)@front.axis),float((z-j)@back.axis),
                   float((z-a)@transverse),
                   float((expected(incident,front,back,b['index_ratio'])-a)@transverse),
                   b['index_ratio'])


def measure(f,b,rgb):
    validate(b)
    require(type(f) is int and 0<=f<240,'unknown: invalid frame')
    require(isinstance(rgb,np.ndarray) and rgb.dtype==np.uint8 and rgb.shape==(1080,1920,3),
            'unknown: invalid raster')
    try:
        return read(f,b,rgb)
    except ValueError as ex:
        raise ValueError(f'{ex} F{f}') from ex


def residuals(r):
    """Tangential continuity must hold at each face with its own fitted normal."""
    def tangent(theta,face):
        return sin(radians(theta-face))
    return (tangent(r.incident,r.front)-r.ratio*tangent(r.middle,r.front),
            tangent(r.emergent,r.back)-r.ratio*tangent(r.middle,r.back))


def assess(b,rows):
    validate(b)
    require(len(rows)==240,'unknown: incomplete ledger')
    errors={k:[] for k in ('entry','exit','phase','lamp','parallel','bend_in','bend_out',
                            'offset','spark','boundary','missing')}
    for f,r in enumerate(rows):
        if r is None:
            errors['missing'].append(f)
            continue
        require(isinstance(r,Reading) and all(type(v) in (int,float) for v in r)
                and type(r.frame) is int and r.frame==f and np.isfinite(r).all()
                and r.ratio==b['index_ratio'] and 0<=r.registration<=1 and 0<=r.centre<1.5
                and 0<=r.skew<1.7 and 0<=r.length_error<2.6 and abs(r.thickness-352)<1.5
                and abs(r.front-r.back)<.115 and max(abs(v) for v in r[6:11])<42,
                'unknown: malformed or mismatched reading')
        a,z=residuals(r)
        for name,value,limit,outer in (
            ('entry',r.entry,.85,1.5),('exit',r.exit,.85,1.5),
            ('phase',r.front-b['swing_deg']*sin(tau*f/240),.13,.22),
            ('lamp',r.origin,1.1,1.6),('lamp',r.incident,.10,.20),
            ('parallel',r.incident-r.emergent,.12,.22),
            ('bend_in',a,.004,.007),('bend_out',z,.004,.007),
            ('offset',r.offset-r.predicted,.85,1.5),('spark',r.spark,.9,1.6)):
            label=name if abs(value)>outer else ('boundary' if abs(value)>=limit else None)
            if label and (not errors[label] or errors[label][-1]!=f):
                errors[label].append(f)
    return errors


def summarize(b,rows):
    errors=assess(b,rows)
    require(not errors['missing'],'unknown: missing observations')
    # A straight ray at normal incidence cannot discriminate between ratios.
    counts=[sum(sign*(r.front-r.incident)>=25 for r in rows) for sign in (1,-1)]
    require(min(counts)>=52,'unknown: insufficient views of both tilts')
    for name,fs in errors.items():
        if fs:
            why='unknown: ambiguous limit' if name=='boundary' else name
            raise ValueError(f'{why} F{fs[0]} ({len(fs)} frames)')
    estimates=[sin(radians(r.incident-r.front))/sin(radians(r.middle-r.front))
               for r in rows if abs(r.front-r.incident)>=25]
    require(max(abs(k-b['index_ratio']) for k in estimates)<.024,'unknown: inconsistent index')
    return dict(package='opencv-python-headless '+VERSION,opencv=backend().__version__,
                frames=len(rows),strips=5*len(rows),index_ratio=b['index_ratio'],
                tilts_at_least_25_deg_positive_negative=counts,
                off_axis_ratio_range=[min(estimates),max(estimates)],
                max_registration_px=max(r.registration for r in rows),
                max_tile_centre_px=max(r.centre for r in rows),
                max_skew_px=max(r.skew for r in rows),
                max_face_length_px_error=max(r.length_error for r in rows),
                max_thickness_px_error=max(abs(r.thickness-352) for r in rows),
                max_normal_difference_deg=max(abs(r.front-r.back) for r in rows),
                max_phase_error_deg=max(abs(r.front-36*sin(tau*r.frame/240)) for r in rows),
                max_entry_error_px=max(abs(r.entry) for r in rows),
                max_exit_error_px=max(abs(r.exit) for r in rows),
                max_parallel_error_deg=max(abs(r.incident-r.emergent) for r in rows),
                max_spark_error_px=max(abs(r.spark) for r in rows),
                max_bend_in_error=max(abs(residuals(r)[0]) for r in rows),
                max_bend_out_error=max(abs(residuals(r)[1]) for r in rows),
                max_offset_error_px=max(abs(r.offset-r.predicted) for r in rows),
                limits=dict(contacts_px=[.85,1.5],offset_px=[.85,1.5],
                            tangent_residual=[.004,.007],parallel_deg=[.12,.22]),
                samples=[dict(frame=r.frame,front_deg=r.front,middle_deg=r.middle,
                              predicted_px=r.predicted,observed_px=r.offset)
                         for r in rows if r.frame in keyframes(b)])


def fault(b):
    vf=("split[a][b];[b]crop=376:48:1136:516[out];"
        "[a][out]overlay=1136:526:enable='eq(n,120)'")
    return ('drop only the emergent stripe by 10 px at the second straight view',
            'exit F120 (1 frames)',
            ['-vf',vf,'-c:v','libx264','-threads','2','-preset','veryfast','-qp','0',
             '-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709',
             '-color_trc','bt709','-color_range','tv'])
