"""Check the cutaway drawing, including the joint the four endpoints cannot prove."""
from functools import lru_cache
from importlib import metadata
from math import cos, pi, sqrt

import numpy as np

from lab.core import require

FORMAT=(1920,1080,300,False)
VERSION='4.13.0.92'
EXTRA_INPUTS=('lab/motion/requirements.txt','tools/upstage_pair.py')
LIMITS={'deck_px':1.05,'rail_px':1.35,'pin_px':1.25,'shoe_px':1.3,
        'length_px':1.45,'alignment_px':1.5,'button_px':1.45}


@lru_cache(maxsize=1)
def backend():
    try:
        import cv2
        version=metadata.version('opencv-python-headless')
    except (ImportError,OSError,metadata.PackageNotFoundError) as exc:
        raise ValueError('unknown: install lab/motion/requirements.txt for Upstage') from exc
    require(version==VERSION and cv2.__version__=='4.13.0',
            'unknown: Upstage requires opencv-python-headless '+VERSION)
    return cv2


def validate(b):
    require(type(b.get('turn')) is int and b['turn'] in (120,150),'turn must be 120 or 150')


def keyframes(b):
    t=b['turn']
    return [0,40,75,t-10,t,(t+300)//2,260,299]


def deck_target(f,t):
    a=f/t if f<=t else (300-f)/(300-t)
    return 545+139*cos(pi*a)


def accents(rgb,f,label,low,high,count):
    cv=backend()
    mask=cv.inRange(rgb,low,high)
    _,_,stats,centres=cv.connectedComponentsWithStats(mask,connectivity=8)
    ids=np.flatnonzero(stats[1:,cv.CC_STAT_AREA]>85)+1
    why=f'unknown: {label} missing, cropped or ambiguous F{f}'
    require(len(ids)==count,why)
    out=[]
    for i in ids:
        x,y,w,h,n=stats[i]
        require(x>0 and y>0 and x+w<mask.shape[1] and y+h<mask.shape[0],why)
        if label=='shoe':
            require(32<=w<=40 and 26<=h<=34 and 780<=n<=1050,why)
        else:
            require(27<=w<=35 and 27<=h<=35 and 530<=n<=795,why)
        # Require an unbroken ring beyond the decorative centre.
        a=np.arange(48)*2*pi/48
        u,v=np.rint(centres[i][:,None]+11.75*np.array([np.cos(a),np.sin(a)])).astype(int)
        require(mask[v,u].all(),why)
        out.append(centres[i]+[480,320])
    return sorted(out,key=lambda p:p[1])


def strip(rgb,y0,y1,rail,f):
    cv=backend()
    if rail:
        low,high=(133,72,195),(212,150,255)
        cols=np.r_[520:590,875:1025,1388:1412]
    else:
        low,high=(54,201,140),(143,255,210)
        cols=np.arange(490,1430)
    mask=cv.inRange(rgb[y0:y1,cols],low,high)
    # Isolated turquoise compression specks near a shoe are not a mint edge.
    mask=cv.morphologyEx(mask,cv.MORPH_OPEN,np.ones((5,1),np.uint8))
    n=np.count_nonzero(mask,axis=0)
    start=mask.argmax(axis=0)
    end=len(mask)-1-mask[::-1].argmax(axis=0)
    require(np.all((n>=8)&(n<=15)&(end-start+1==n)&(start>0)&(end<len(mask)-1)),
            f'unknown: {"rail" if rail else "edge"} interrupted F{f}')
    # Per-column coverage above, then the two extremes. No cancellation by averaging.
    mid=(start+end)*.5+y0
    return [mid.min(),mid.max()]


def stripe(rgb,top,bottom,blue,f):
    cv=backend()
    x,y=680,int(round(top))+8
    area=rgb[y:round(bottom)-8,x:1380]
    mask=(cv.inRange(area,(0,115,166),(108,190,255)) if blue
          else cv.inRange(area,(220,87,0),(255,142,60)))
    _,labels,stats,_=cv.connectedComponentsWithStats(mask,connectivity=8)
    ids=np.flatnonzero(stats[1:,cv.CC_STAT_AREA]>120)+1
    why=f'unknown: {"blue" if blue else "orange"} strut evidence F{f}'
    require(len(ids)==2 and np.all((stats[ids,4]>=2600)&(stats[ids,4]<=3850)),why)
    points=[cv.findNonZero((labels==i).astype('uint8')).reshape(-1,2) for i in ids]
    # Total least squares on the two visible runs. Neither endpoints nor
    # button enter the fit; line directions are independent observations.
    dx,dy,cx,cy=cv.fitLine(np.concatenate(points),cv.DIST_L2,0,.01,.01).ravel()
    d=np.array([dx,dy],float)
    c=np.array([cx,cy],float)
    require(abs(dx)>.60 and abs(dy)>.23,why)
    for part in points:
        s=(part-c)@d
        require(215<=np.ptp(s)<=255 and (s.min()>44 or s.max()<-44),why)
        # A global fit can hide a bend or a short break on a single arm.
        samples=np.arange(s.min()+9,s.max()-8,3)
        xy=np.rint(c[:,None,None]+samples[None,:,None]*d[:,None,None]+
                   np.array([-dy,dx])[:,None,None]*np.array([-2,0,2])).astype(int)
        u,v=xy
        require(u.min()>=0 and u.max()<mask.shape[1] and v.min()>=0 and
                v.max()<mask.shape[0] and mask[v,u].all(),why)
    return c+[x,y],d


def measure(f,b,rgb):
    require(rgb.shape==(1080,1920,3) and rgb.dtype==np.uint8,'unknown: raster format')
    field=rgb[320:976,480:1440]
    pins=accents(field,f,'pin',(157,211,0),(239,255,108),2)
    shoes=accents(field,f,'shoe',(0,200,205),(105,255,255),2)
    button=accents(field,f,'button',(181,0,113),(255,90,208),1)
    edges=[strip(rgb,328,717,False,f),strip(rgb,918,967,False,f)]
    rails=[strip(rgb,372,724,True,f),strip(rgb,871,928,True,f)]
    bars=[stripe(rgb,*np.mean(rails,axis=1),blue,f) for blue in (False,True)]
    return np.vstack([pins,shoes,button,edges,rails,*bars])


def geometry(p):
    # Axes as normal equations. Tiny angles would amplify a small fit error.
    directions=p[:,[10,12]]
    normals=directions[...,::-1]*[-1,1]
    anchors=p[:,[9,11]]
    require(np.allclose(np.linalg.norm(normals,axis=2),1,atol=1e-5)
            and np.min(np.abs(np.linalg.det(normals)))>.49,'unknown: ambiguous crossing')
    offsets=(normals*anchors).sum(axis=2)
    crossing=np.linalg.solve(normals,offsets[...,None])[...,0]
    ends=p[:,[3,2]]
    lengths=np.linalg.norm(ends-p[:,:2],axis=2)
    alignment=np.maximum(np.abs((normals*p[:,:2]).sum(axis=2)-offsets),
                         np.abs((normals*ends).sum(axis=2)-offsets))
    return crossing,lengths,alignment


def diagnostics(b,probes):
    try:
        p=np.asarray(probes,dtype=float)
    except (ValueError,TypeError) as exc:
        raise ValueError('unknown: incomplete observations') from exc
    n=b['frames']
    require(p.shape==(n,13,2) and np.isfinite(p).all() and (p[:,:9]>=0).all()
            and (p[:,:5]<[1920,1080]).all(),'unknown: incomplete or invalid observations')
    crossing,lengths,alignment=geometry(p)
    y=np.array([deck_target(f,b['turn']) for f in range(n)])
    target=np.column_stack((y-43,np.full(n,945)))-.25
    edges,rails=p[:,5:7],p[:,7:9]
    # Guard against a crooked rail moving the reference for the endpoint test.
    observed=edges.mean(axis=2)+[43,-43]
    require((p[:,2:4,0]>p[:,:2,0]+400).all(),'unknown: wrong shoe branch')
    return dict(deck_px=np.abs(edges-target[:,:,None]).max(axis=(1,2)),
                rail_px=np.abs(rails-edges.mean(axis=2)[:,:,None]-
                               np.array([43,-43])[:,None]).max(axis=(1,2)),
                pin_px=np.hypot(p[:,:2,0]-653.75,p[:,:2,1]-observed).max(axis=1),
                shoe_px=np.maximum(np.abs(p[:,2:4,1]-observed).max(axis=1),
                                   np.abs(p[:,2,0]-p[:,3,0])),
                length_px=np.abs(lengths-720).max(axis=1),
                alignment_px=alignment.max(axis=1),
                button_px=np.linalg.norm(p[:,4]-crossing,axis=1))


def summarize(b,probes):
    errors=diagnostics(b,probes)
    for key,limit in LIMITS.items():
        bad=np.flatnonzero(errors[key]>limit)
        if len(bad):
            f=int(bad[0])
            raise ValueError(f'{key} F{f}: {errors[key][f]:.5f} > {limit:g}')
    p=np.asarray(probes)
    _,lengths,_=geometry(p)
    n=len(p)
    return dict(library='opencv-python-headless '+VERSION,opencv=backend().__version__,
                turn=b['turn'],pins=n*2,shoes=n*2,buttons=n,axes=n*2,rail_columns=n*488,
                deck_columns=n*1880,limits=LIMITS,
                length_range_px=np.round([lengths.min(),lengths.max()],5).tolist(),
                shoe_travel_px=np.round(np.ptp(p[:,2:4,0],axis=0),5).tolist(),
                maxima={k:round(float(v.max()),6) for k,v in errors.items()},
                worst_frames={k:int(v.argmax()) for k,v in errors.items()})


def mutate(b,mode):
    top=deck_target(75,b['turn'])
    shoe=654+sqrt(720**2-(902-top)**2)
    x,y=2*round((654+shoe)/4),2*round((top+902)/4)
    if mode=='button':
        # Translate a small tile on the solid navy face, leaving the gold
        # housing and both painted bars untouched. Stay on the 4:2:0 grid.
        rise=f"(357-139*cos(PI*60*t/{b['turn']}))"
        cx=f"2*round((654+sqrt(720*720-{rise}*{rise})/2)/2)"
        cy=f"2*round((902-{rise}/2)/2)"
        graph=(f"split[a][b];[b]crop=64:40:'{cx}-44':'{cy}-20'[c];"
               f"[a][c]overlay='{cx}-20':'{cy}-20':enable='between(n,73,77)'")
    elif mode=='rail':
        h=2*round(top/2)
        graph=(f'split[a][b];[b]crop=200:18:850:{h-12}[c];'
               f"[a][c]overlay=850:{h-8}:enable='eq(n,75)'")
    else:
        require(mode in ('shoe','axis','centre'),'unknown control')
        u,v={'shoe':(round(shoe),round(top)),'axis':(770,round(top+116*(902-top)/(shoe-654))),
             'centre':(x,y)}[mode]
        graph=f"drawbox={u-26}:{v-26}:52:52:black:fill:enable='eq(n,75)'"
    graph+=',setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709'
    return ['-vf',graph,'-c:v','libx264','-threads','3','-preset','veryfast','-qp','0',
            '-pix_fmt','yuv420p','-r','60','-fps_mode','cfr']


def fault(b):
    return 'slide only the pink button 24 px to the right at F73-77','button_px F73:',mutate(b,'button')
