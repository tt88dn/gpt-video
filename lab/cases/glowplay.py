"""Name each puppet ear by an actual cutout, then project its outer cap."""
from functools import lru_cache
from importlib import metadata
from math import dist, sin, tau

import numpy as np
from lab.core import require

FORMAT = (1920, 1080, 240, False)
VERSION = '4.13.0.92'
EXTRA_INPUTS = ('lab/motion/requirements.txt','tools/glowplay_pair.py')
STUDS = [(x,y) for x in (88,652) for y in (203,847)] + [
    (x,y) for x in (788,1804) for y in (111,881)]
MASK = (370,465)
PAPER = (1296,664)
BOARDS = ((158,237,582,649),(831,112,1761,850))
PARTS = ('moon','star','wrist')
LIMITS = dict(moon=2.0,star=2.0,wrist=1.6)
# Eight pose checks independent of the projection. Relative left, right, cuff.
POSES = (
    ((-85,-105),(85,-79),(0,128)), ((-20,-71),(110,-97),(26,122)),
    ((-82,-105),(82,-79),(0,137)), ((-110,-87),(20,-113),(-26,122)),
    ((-76,-92),(76,-92),(0,128)), ((-42,-71),(132,-97),(26,134)),
    ((-52,-105),(52,-79),(0,119)), ((-132,-87),(42,-113),(-26,134)),
)
# Normalised support, measured on the artwork, not a universal shape classifier.
RANGES = dict(moon=(21,27,39,44,350,430),star=(38,46,36,44,595,705),
              wrist=(22,26,22,26,414,478))


@lru_cache(maxsize=1)
def backend():
    try:
        import cv2
        version = metadata.version('opencv-python-headless')
    except (ImportError, OSError, metadata.PackageNotFoundError) as exc:
        raise ValueError('unknown: install lab/motion/requirements.txt for Glowplay') from exc
    require(version==VERSION and cv2.__version__=='4.13.0',
            'unknown: Glowplay needs opencv-python-headless '+VERSION)
    return cv2


def validate(b):
    require(set(b)=={'id','width','height','fps','frames','audio','setup','source',
                     'mask_to_paper','lamp_to_mask','moon_ear'}
            and b.get('setup')=='two registered front elevations' and b.get('source')=='one point',
            'unknown: uncalibrated theatre or unsupported source')
    require(type(b['mask_to_paper']) is int and b['mask_to_paper']==180
            and type(b['lamp_to_mask']) is int and b['lamp_to_mask'] in (180,360),
            'unknown: plane distances')
    require(b['moon_ear'] in ('left','right'), 'unknown: glove layout')


def keyframes(b):
    return [0,35,60,96,120,151,180,239]


def islands(mask,size):
    cv=backend()
    _,labels,stats,centres=cv.connectedComponentsWithStats(mask,connectivity=8)
    indices=np.nonzero(stats[1:,cv.CC_STAT_AREA]>=size)[0]+1
    return labels,stats,centres,indices


def theatre(rgb,tag):
    """Both front elevations are fixed, as are their scale and registration."""
    cv=backend()
    small=cv.resize(rgb,(480,270),interpolation=cv.INTER_NEAREST)
    purple=((80,0,195),(187,135,255))
    mint=((0,185,144),(96,255,255))
    for colours,n,what in ((purple,8,'registration'),(mint,1,'lamp count')):
        *_,ii=islands(cv.inRange(small,*colours),8)
        require(len(ii)==n,'unknown: '+what+tag)
    for x,y in STUDS:
        tile=rgb[y-16:y+17,x-16:x+17]
        labels,s,c,ii=islands(cv.inRange(tile,*purple),24)
        require(len(ii)==1 and dist(c[ii[0]],(16,16))<.58 and 300<=s[ii[0],4]<=426
                and np.all(labels[10:23,10:23]==ii[0]),'unknown: registration'+tag)
    labels,s,c,ii=islands(cv.inRange(rgb[661:724,110:630],*mint),24)
    require(len(ii)==1 and 540<=s[ii[0],4]<=699, 'unknown: lamp'+tag)
    centre=c[ii[0]]
    x,y=np.rint(centre).astype(int)
    require(dist(centre,(x,y))<=.58 and np.all(labels[y-8:y+9,x-8:x+9]==ii[0]),
            'unknown: lamp core'+tag)
    return (int(x+110),int(y+661))


def cap(im,hole,kind,m,tag):
    """Fit the upper arc separately from the aperture that identifies it."""
    cv=backend()
    cx,cy=hole
    if kind=='moon':
        cx+=11.75*m
    grid=np.arange(round(cx-33*m),round(cx+33*m)+1)
    y0,y1=max(0,round(cy-52*m)),round(cy-22*m)
    why='unknown: '+kind+' cap'+tag
    require(0<=grid[0]<grid[-1]<im.shape[1] and 0<=y0<y1<=im.shape[0],why)
    dark=im[y0:y1,grid,0]<143
    require(np.all(np.any(dark,axis=0)) and not np.any(dark[0]),why)
    # Fit (x-u)^2 + (y-v)^2 = R^2 to subpixel edge samples in a local origin.
    u=grid-cx
    v=dark.argmax(axis=0)+y0-.5-cy
    # Side arcs stabilize the fit: the crown alone is a short, noisy arc.
    rows=np.arange(round(cy-31*m),round(cy)+1)
    for direction in (-1,1):
        cols=round(cx)+direction*np.arange(round(51*m),round(18*m),-1)
        require(min(cols)>=0 and max(cols)<im.shape[1] and max(rows)<im.shape[0],why)
        side=im[rows[:,None],cols,0]<143
        require(np.all(side.any(axis=1)) and not side[:,0].any(),why)
        u=np.r_[u,cols[side.argmax(axis=1)]+direction*.5-cx]
        v=np.r_[v,rows-cy]
    mat=np.column_stack((2*u,2*v,np.ones_like(u)))
    ok,fit=cv.solve(mat,u*u+v*v,flags=cv.DECOMP_SVD)
    require(ok,why)
    a,b,_=fit.ravel()
    radius=np.hypot(u-a,v-b)
    require(abs(radius.mean()-45*m)<1.35 and np.max(abs(radius-radius.mean()))<1.05
            and np.hypot(a,b)<1.8,why)
    return (cx+a,cy+b)


def apertures(rgb,m,board,tag):
    cv=backend()
    x,y,r,b=BOARDS[board]
    im=rgb[y:b,x:r]
    # The background is much larger than a punch. Small facial details are smaller.
    mask=cv.inRange(im,(200,164,48),(255,255,255))
    labels,stats,centres,ii=islands(mask,285*m*m)
    found={}
    why='unknown: '+('paper' if board else 'glove')+' apertures'+tag
    for i in ii:
        x0,y0,w,h,n=stats[i]
        area=n/(m*m)
        if area>1100:
            continue
        require(x0>0 and y0>0 and x0+w<im.shape[1] and y0+h<im.shape[0],why)
        roles=[k for k,(a,z,c,d,g,j) in RANGES.items()
               if a<=w/m<=z and c<=h/m<=d and g<=area<=j]
        require(len(roles)==1 and roles[0] not in found,why)
        kind=roles[0]
        p,q=centres[i]
        # Distinguish a crescent from a rectangle and a star from a disk.
        local=labels[y0:y0+h,x0:x0+w]==i
        frac=n/(w*h)
        if kind=='moon':
            require(.31<frac<.47 and p<x0+.45*w and local[h//2,:w//2].any()
                    and not local[h//2,2*w//3:].any(),why)
        elif kind=='star':
            require(.35<frac<.46 and local[h//2,w//2]
                    and .43<(p-x0)/w<.56 and local[:h//4,w//2].any(),why)
        else:
            require(.73<frac<.85 and local[h//4:3*h//4,w//4:3*w//4].all(),why)
        cx,cy=(p,q) if kind=='wrist' else cap(im,(p,q),kind,m,tag)
        # Observed pixel centres use the first sample as zero. The two
        # elevations were rasterised on 3x and 2x grids respectively.
        # Bring them to the shared physical origin before projecting.
        step = 2 if board else 3
        phase = (step-1)/(2*step)
        found[kind]=(round(float(cx+x+phase),5),round(float(cy+y+phase),5))
    require(set(found)==set(PARTS),why)
    return tuple(found[k] for k in PARTS)


def measure(f,b,rgb):
    tag=f' F{f}'
    require(isinstance(rgb,np.ndarray) and rgb.shape==(1080,1920,3)
            and rgb.dtype==np.uint8,'unknown: raster'+tag)
    lamp=theatre(rgb,tag)
    m=1+180/b['lamp_to_mask']
    source=apertures(rgb,1,0,tag)
    shadow=apertures(rgb,m,1,tag)
    x,y,r,bottom=BOARDS[1]
    ink=backend().countNonZero(backend().inRange(rgb[y:bottom,x:r,0],0,143))
    return (lamp,source,shadow,ink)


def project(lamp,point,depth):
    # Intersect a ray through the observed glove point with the paper.
    return tuple(o+(p-a)+180*(p-light)/depth for o,p,a,light in zip(PAPER,point,MASK,lamp))


def inspect(f,b,row):
    require(isinstance(row,(list,tuple)) and len(row)==4 and
            all(isinstance(v,(list,tuple)) for v in row[:3]),f'unknown: reading F{f}')
    lamp,glove,shadow,ink=row
    require(len(glove)==len(shadow)==3 and
            all(isinstance(c,(list,tuple)) and len(c)==2 and all(type(v) in (int,float) and np.isfinite(v) for v in c)
                for c in (lamp,*glove,*shadow)) and type(ink) is int and ink>0,
            f'unknown: reading F{f}')
    expected=[project(lamp,pt,b['lamp_to_mask']) for pt in glove]
    errors={k:dist(p,q) for k,p,q in zip(PARTS,expected,shadow)}
    other=max(dist(expected[0],shadow[1]),dist(expected[1],shadow[0]))
    unordered=min(other,max(errors['moon'],errors['star']))
    if f%30==0:
        roles=(*sorted(glove[:2]),glove[2])
        errors['pose']=max(dist((x-MASK[0],y-MASK[1]),r)
                           for (x,y),r in zip(roles,POSES[f//30]))
    return dict(errors=errors, unordered=unordered,area=ink,
                wrong_ear=(glove[0][0]<glove[1][0])!=(b['moon_ear']=='left'),
                lamp_error=dist(lamp,(370+round(113*sin((f-120)*tau/240)),695)))


def assess(b,rows):
    validate(b)
    require(len(rows)==240,'unknown: incomplete observations')
    report=dict(missing=[],failures={k:[] for k in (*PARTS,'pose','lamp','ear order')},
                peaks={k:0. for k in (*PARTS,'pose','lamp','unordered')})
    for f,row in enumerate(rows):
        if row is None:
            report['missing'].append(f)
            continue
        obs=inspect(f,b,row)
        if obs['wrong_ear']:
            report['failures']['ear order'].append(f)
        for k,e in dict(obs['errors'],lamp=obs['lamp_error'],unordered=obs['unordered']).items():
            report['peaks'][k]=max(report['peaks'][k],round(e,6))
            if k!='unordered' and e>LIMITS.get(k,1.5 if k=='pose' else 0.):
                report['failures'][k].append(f)
    return report


def summarize(b,probes):
    report=assess(b,probes)
    for k,frames in report['failures'].items():
        if frames:
            raise ValueError(f'{k} projection F{frames[0]}')
    require(not report['missing'],'unknown: missing observations')
    return dict(library='opencv-python-headless '+VERSION, opencv=backend().__version__,
                magnification=1+180/b['lamp_to_mask'], lamps=240, registration_studs=1920,
                cap_arcs=960, cuff_holes=480, pose_checks=8, limits_px=dict(LIMITS,pose=1.5,lamp=0.), peaks_px=report['peaks'])


def fault(b):
    # Exchange the two punched patches in the same frame. Keep the supporting
    # disks, the wrist, the entire source view and the lamp untouched.
    w,x,y,span=(112,1088,194,304) if b['lamp_to_mask']==180 else (88,1138,366,228)
    vf=(f"split=3[paper][l][r];[l]crop={w}:{w}:{x}:{y}[a];"
        f"[r]crop={w}:{w}:{x+span}:{y}[b];"
        f"[paper][a]overlay={x+span}:{y}:enable='between(n,118,122)'[half];"
        f"[half][b]overlay={x}:{y}:enable='between(n,118,122)',"
        "setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709")
    return ('exchange the projected moon and star punches at F118-122',
            'moon projection F118',
            ['-vf',vf,'-c:v','libx264','-threads','2','-preset','veryfast','-qp','0',
             '-pix_fmt','yuv420p','-r','60','-fps_mode','cfr'])
