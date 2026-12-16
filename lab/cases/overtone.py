"""Measure a signed wave in a translated instrument, not in screen space."""
from functools import lru_cache
from importlib import metadata

import numpy as np
from lab.core import require

FORMAT=(1920,1080,300,False)
EXTRA_INPUTS=('lab/motion/requirements.txt','tools/overtone_pair.py')
VERSION='4.13.0.92'
LIMITS=dict(bridges_px=.7,span_px=.7,attachment_px=1.55,centre_px=1.0,flat_px=1.0,
            absolute_profile_px=1.5,phase_mismatch=0,signed_profile_px=1.5,
            bridge_step_px=.75,quarter_step_px=1.6)
SIGN_FLOOR=4.


@lru_cache(maxsize=1)
def backend():
    try:
        import cv2
        version=metadata.version('opencv-python-headless')
    except (ImportError,OSError,metadata.PackageNotFoundError) as exc:
        raise ValueError('unknown: install lab/motion/requirements.txt for Overtone') from exc
    require(version==VERSION and cv2.__version__=='4.13.0',
            'unknown: Overtone requires opencv-python-headless '+VERSION)
    return cv2


def validate(b):
    require(type(b.get('mode')) is int and b['mode'] in (1,2),'mode must be 1 or 2')


def keyframes(b):
    return [0,10,30,75,140,150,230,299]


def bridge(rgb,x,f):
    """Read two actual stones. The socket is 40 px toward the other bridge."""
    cv=backend()
    why=f'unknown: bridge {x} F{f}'
    mask=cv.inRange(rgb[404:676,x-105:x+105],(176,0,102),(255,102,222))
    _,labels,stats,centres=cv.connectedComponentsWithStats(mask)
    ids=np.flatnonzero(stats[1:,4]>=45)+1
    require(len(ids)==2,why)
    for i in ids:
        a,b,w,h,area=stats[i]
        j,k=np.rint(centres[i]).astype(int)
        require(24<=w<=31 and 24<=h<=31 and 490<=area<=705 and
                a>0 and b>0 and a+w<210 and b+h<272 and
                (labels[k-8:k+9,j-8:j+9]==i).all(),why)
    pair=centres[ids]
    require(abs(pair[0,0]-pair[1,0])<.55 and abs(pair[1,1]-pair[0,1]-108)<.55,why)
    # Convert pixel indices to boundaries (+.5), then remove the .25 px ink bias.
    return pair.mean(axis=0)+[x-105+(.25+40 if x<960 else .25-40),404.25]


def measure(f,b,rgb):
    require(rgb.shape==(1080,1920,3) and rgb.dtype==np.uint8,'unknown: raster format')
    left,right=bridge(rgb,320,f),bridge(rgb,1600,f)
    why=f'unknown: strand F{f}'
    require(abs(left[1]-right[1])<.55 and abs(right[0]-left[0]-1200)<.55,why)
    # Rest level to half a pixel. Keep the crossing even if the strand appears flat.
    rest=round(left[1]+right[1])*.5
    y=int(rest)-164
    x=round(left[0])-8
    band=rgb[y:y+328,x:x+1216]
    mask=backend().inRange(band,(0,210,0),(255,255,255))
    live=np.flatnonzero(np.count_nonzero(mask,axis=0)>=4)
    require(len(live)==1200 and live[-1]-live[0]==1199 and live[0]>0 and live[-1]<1215,why)
    strand=mask[:,live[0]:live[-1]+1]
    a=strand.argmax(axis=0)
    z=len(strand)-1-strand[::-1].argmax(axis=0)
    require((a>0).all() and (z<327).all() and (z-a>=3).all()
            and ((z-a)[2:-2]>=6).all() and (z-a<=11).all()
            and (np.count_nonzero(strand,axis=0)>=z-a).all(),why)
    core=band[(a+z)//2,live]
    require((core[:,1]>215).all() and (core[:,2]>163).all(),why)
    return np.r_[left,right,x+live[0],y+(a+z+1)/2-rest]


def read(probes):
    try:
        p=np.asarray(probes,dtype=float)
    except (TypeError,ValueError) as exc:
        raise ValueError('unknown: incomplete observations') from exc
    require(p.shape==(300,1205) and np.isfinite(p).all(),'unknown: incomplete observations')
    return p[:,:4],p[:,4],p[:,5:]


def references(b):
    t=np.arange(300)*np.pi/150
    x=70*np.sin(t)**3
    y=540+44*np.sin(2*t)**3
    banks=np.column_stack([360+x,y,1560+x,y])
    period=80//b['mode']
    phase=np.arange(300)%period
    a=136*np.sin(phase*2*np.pi/period)
    a[phase%(period//2)==0]=0
    wave=a[:,None]*np.sin(b['mode']*np.pi*(np.arange(1200)+.5)/1200)
    return banks,wave


def sites(wave):
    return (wave[:,[299,599,899]]+wave[:,[300,600,900]])*.5


def unresolved(b,marks):
    live=np.arange(300)%(40//b['mode'])!=0
    weak=np.min(np.abs(marks[:,::2]),axis=1)<SIGN_FLOOR
    if b['mode']==1:
        weak|=np.abs(marks[:,1])<SIGN_FLOOR
    return np.flatnonzero(live & weak)


def errors(b,probes):
    banks,x,wave=read(probes)
    ref,model=references(b)
    delta=(banks-ref).reshape(-1,2,2)
    marks=sites(wave)
    quarters=marks[:,::2]
    required=sites(model)
    live=required[:,0]!=0
    unknown=unresolved(b,marks)
    if len(unknown):
        raise ValueError(f'unknown: sign F{unknown[0]}')
    opposite=quarters[:,0]*quarters[:,1]<0
    def worst(a):
        return np.max(np.abs(a),axis=1)
    def step(a):
        return np.diff(a,axis=0,prepend=a[:1])
    return dict(bridges_px=np.linalg.norm(delta,axis=2).max(axis=1),
                span_px=worst(banks[:,::2]-np.column_stack([x,x+1200])),
                attachment_px=worst(wave[:,[0,-1]]),
                centre_px=np.abs(marks[:,1]-required[:,1]),
                flat_px=np.where(live,0,worst(wave)),
                absolute_profile_px=worst(np.abs(wave)-np.abs(model)),
                phase_mismatch=(live & (opposite!=(b['mode']==2))).astype(int),
                signed_profile_px=worst(wave-model),
                bridge_step_px=np.linalg.norm(step(delta),axis=2).max(axis=1),
                quarter_step_px=worst(step(quarters-required[:,::2])))


def summarize(b,probes):
    err=errors(b,probes)
    for key,limit in LIMITS.items():
        bad=np.flatnonzero(err[key]>limit)
        if len(bad):
            f=int(bad[0])
            raise ValueError(f'{key} F{f}: {err[key][f]:.5f} > {limit:g}')
    banks,x,wave=read(probes)
    marks=sites(wave)
    zeros=sites(references(b)[1])[:,0]==0
    return dict(library='opencv-python-headless '+VERSION,opencv=backend().__version__,
                limits=LIMITS,mode=b['mode'],observed_bridges=2*len(banks),
                columns_per_frame=wave.shape[1],display_samples_per_cycle=80//b['mode'],
                calibrated_flat_frames=np.flatnonzero(zeros).tolist(),
                worst_flat_px=float(np.max(np.abs(wave[zeros]))),
                sign_floor_px=SIGN_FLOOR,sign_pairs=int((~zeros).sum()),
                smallest_live_quarter_px=float(np.min(np.abs(marks[~zeros,::2]))),
                quarter_and_centre_px={f'F{f}':marks[f].tolist() for f in keyframes(b)},
                maxima={k:round(float(v.max()),6) for k,v in err.items()},
                worst_frames={k:int(v.argmax()) for k,v in err.items()})


def mutate(mode):
    if mode=='mirror':
        # At this beat the instrument comes to rest at an even pixel boundary.
        # Keep two columns clear at the node and socket. YUV planes all fold on it.
        graph=("split[a][b];[b]crop=596:320:962:380,vflip[c];"
               "[a][c]overlay=962:380:enable='between(n,148,152)'")
    elif mode=='centre':
        graph="drawbox=948:380:24:320:black:fill:enable='eq(n,150)'"
    elif mode=='flat':
        # Insert the real first flat crossing at the wrong beat.
        graph=("split[a][b];[b]trim=end_frame=1,setpts=PTS-STARTPTS[c];"
               "[a][c]overlay=0:0:enable='eq(n,150)'")
    elif mode=='bridge':
        graph="drawbox=298:464:42:42:black:fill:enable='eq(n,150)'"
    else:
        raise ValueError('unknown control')
    graph+=',setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709'
    return ['-vf',graph,'-c:v','libx264','-threads','3','-preset','veryfast',
            '-qp','0','-pix_fmt','yuv420p','-r','60','-fps_mode','cfr']


def fault(b):
    return 'reflect the right lobe on F148-152','phase_mismatch F148:',mutate('mirror')
