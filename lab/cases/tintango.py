"""Measure a colour stack from the picture, never using its drawing commands."""
from functools import lru_cache
from importlib import metadata

import numpy as np

from lab.core import require

FORMAT = (1920,1080,300,False)
EXTRA_INPUTS = ('lab/motion/requirements.txt','tools/tintango_pair.py')
VERSION = '4.13.0.92'
CHIPS = np.array([(248,73,63),(31,180,207),(50,54,81),(243,229,188)])
MIN_GROUP = 120
TOL = 15
MIX_TOL = 10
GROUPS = ['board','coral','lagoon','overlap']
# A fixed lattice spanning the unobstructed part of the set.
Y,X = np.mgrid[288:792:5,338:1584:5].reshape(2,-1)


@lru_cache(maxsize=1)
def backend():
    try:
        import cv2
        version = metadata.version('opencv-python-headless')
    except (ImportError, OSError, metadata.PackageNotFoundError) as exc:
        raise ValueError('unknown: install lab/motion/requirements.txt for Tintango') from exc
    require(version==VERSION and cv2.__version__=='4.13.0',
            'unknown: Tintango requires opencv-python-headless '+VERSION)
    return cv2


def validate(b):
    require(b.get('front') in ('coral','lagoon'),'front must be coral or lagoon')


def keyframes(b):
    return [0,43,75,103,150,193,225,299]


def palette(f,rgb):
    chips = []
    for x,y in ((178,390),(1741,390),(178,690),(1741,690)):
        patch = rgb[y-25:y+25,x-25:x+25]
        mean,dev = backend().meanStdDev(patch)
        require(dev.max()<3 and np.max(abs(patch-mean.ravel()))<=10,
                f'unknown: covered reference F{f}')
        chips.append(mean.ravel())
    chips = np.array(chips)
    separation = .36*np.max(abs(chips[0]-chips[1]))
    require(separation>2*MIX_TOL+30 and np.max(abs(chips[2]-chips[3]))*.16>2*MIX_TOL+6,
            f'unknown: insufficient separation F{f}')
    require(np.max(abs(chips-CHIPS))<=7,f'unknown: uncalibrated chips F{f}')
    return chips,separation


def outline(f,rgb,i):
    """Both exposed side strokes and two transverse chords, not an expected box."""
    cv = backend()
    y = (316,694)[i]
    lo,hi = (((225,180,92),(255,242,161)),((95,219,198),(165,255,255)))[i]
    mask = cv.inRange(rgb[y:y+72,340:1580],lo,hi)
    stats = cv.connectedComponentsWithStats(mask,connectivity=8)[2][1:]
    stats = stats[stats[:,4]>32]
    require(len(stats)==2 and all(h==72 and 3<=w<=8 and area>=220 for x,y,w,h,area in stats),
            f'unknown: missing or ambiguous rim F{f}')
    left,right = sorted(int(round(340+x+w/2)) for x,y,w,h,area in stats)
    require(right-left==624,f'unknown: inconsistent rim span F{f}')
    heights = []
    for y in ((254,622),(420,788))[i]:
        band = cv.inRange(rgb[y:y+36,left+16:right-16],lo,hi)
        rows = np.flatnonzero(np.count_nonzero(band,axis=1)>.84*band.shape[1])
        require(3<=len(rows)<=8 and np.all(np.diff(rows)==1),
                f'unknown: unreadable horizontal rail F{f}')
        heights.append(int(round(y+.5+rows.mean())))
    top,bottom = heights
    require(bottom-top==368,f'unknown: inconsistent rail spacing F{f}')
    return left,top,right,bottom


def visible_rails(f,rgb,boxes):
    """A surviving fragment is not enough. Check all exposed straight cores."""
    for i,(l,t,r,d) in enumerate(boxes):
        sx,sy = np.arange(l+16,r-16),np.arange(t+16,d-16)
        u,v,w,z = boxes[1-i]
        target = np.array(((255,213,125),(131,250,236))[i])
        for across,axis in ((True,t),(True,d),(False,l),(False,r)):
            x,y = (sx,np.full_like(sx,axis)) if across else (np.full_like(sy,axis),sy)
            # Allow only the junction itself to be hidden by the other frame.
            exclude = (((abs(x-u)<=14)|(abs(x-w)<=14))&(y>=v-14)&(y<=z+14)) | (
                       ((abs(y-v)<=14)|(abs(y-z)<=14))&(x>=u-14)&(x<=w+14))
            x,y = x[~exclude],y[~exclude]
            require(len(x)>=110 and abs(rgb[y,x]-target).max()<=40,
                    f'unknown: occluded rim core F{f}')


def checker(f,rgb):
    """Separate exposed strips; the checker's dark-to-light edge repeats at 200 px."""
    phases = []
    for y in (216,866):
        stripe = rgb[y-5:y+5,330:670,1].mean(axis=0)
        runs = np.flatnonzero(np.diff((stripe>140).astype(int))!=0)+331
        require(len(runs)>=3 and np.all(np.diff(runs)==100),f'unknown: checker pitch F{f}')
        edge = runs[0]
        phases.append(int((edge-(100 if stripe[0]<140 else 0))%200))
        require(np.all(np.minimum(abs(stripe-54),abs(stripe-229))<=18),
                f'unknown: checker strip obscured F{f}')
    require(phases[0]==phases[1],f'unknown: conflicting checker edges F{f}')
    return phases[0]


def masks(f,boxes,phase):
    """Remove checker seams, border strokes, studs and their chroma fringes."""
    safe = (abs((X-phase)%100-50)<=39)&(abs(Y%100-50)<=39)
    kind = np.zeros_like(X)
    for k,(l,t,r,d) in enumerate(boxes):
        inside = (X>=l+16)&(X<r-16)&(Y>=t+16)&(Y<d-16)
        outside = (X<l-16)|(X>=r+16)|(Y<t-16)|(Y>=d+16)
        safe &= inside|outside
        kind += (1<<k)*inside
    group = 2*kind[safe]+((X[safe]-phase)//100+Y[safe]//100)%2
    counts = np.bincount(group,minlength=8)
    require(counts.min()>=MIN_GROUP,f'unknown: insufficient clean interior F{f}')
    return safe,group,counts


def prediction(chips,front):
    """Back-to-front Porter-Duff on opaque, encoded R'G'B' artwork."""
    board = chips[2:]
    single = .60*chips[:2,None,:]+.40*board
    mix = .60*chips[:2,None,:]+.40*single[::-1]
    i = int(front=='lagoon')
    return np.vstack((board,single[0],single[1],mix[i])),mix[1-i]


def measure(f,b,rgb):
    require(isinstance(rgb,np.ndarray) and rgb.shape==(1080,1920,3) and rgb.dtype==np.uint8,
            f'unknown: RGB raster F{f}')
    chips,separation = palette(f,rgb)
    boxes = [outline(f,rgb,i) for i in range(2)]
    visible_rails(f,rgb,boxes)
    phase = checker(f,rgb)
    safe,group,counts = masks(f,boxes,phase)
    observed = rgb[Y[safe],X[safe]]
    target,other = prediction(chips,b['front'])
    double = group>=6
    delta = observed-target[group]
    err = np.max(abs(delta),axis=1)
    require(err[~double].max()<=TOL,f'unknown: board or single gel F{f}')
    opposite = np.max(abs(observed[double]-other[group[double]-6]),axis=1)
    distance = np.minimum(err[double],opposite)
    require(distance.max()<=MIX_TOL,f'unknown: unresolved overlap F{f}')
    reverse = int(np.sum(opposite<=MIX_TOL))
    average = abs(delta[double].mean(axis=0)).max()
    return (*boxes[0],*boxes[1],phase,*counts,reverse,separation,
            err[~double].max(),distance.max(),average)


def summarize(b,probes):
    try:
        p = np.asarray(probes,dtype=float)
    except (TypeError,ValueError) as exc:
        raise ValueError('unknown: malformed observations') from exc
    require(p.shape==(300,22) and np.isfinite(p).all() and np.all(p[:,:18]==np.rint(p[:,:18]))
            and np.all(p[:,9:17]>=MIN_GROUP) and np.all(p[:,9:17].sum(axis=1)<=len(X))
            and np.all((p[:,17]>=0)&(p[:,17]<=p[:,15:17].sum(axis=1)))
            and np.all((p[:,18]>2*MIX_TOL+30)&(p[:,18]<92))
            and np.all((p[:,19:21]>=0)&(p[:,19:21]<=(TOL,MIX_TOL))) and np.all((p[:,21]>=0)&(p[:,21]<=255)),
            'unknown: incomplete or invalid observations')
    t = np.arange(300)*(2*np.pi/300)
    drift = 28*np.sin(2*t)
    swing = 222*np.cos(t)
    l,r = np.rint(648+drift-swing),np.rint(648+drift+swing)
    wanted = np.column_stack((l,l*0+272,l+624,l*0+640,r,r*0+438,r+624,r*0+806))
    for label,error in [('rim_px',np.max(abs(p[:,:8]-wanted),axis=1)),
                        ('checker_px',abs(p[:,8]-2*np.arange(300)%200)),
                        ('wrong_order',p[:,17])]:
        bad = np.flatnonzero(error)
        if len(bad):
            j = int(bad[0])
            raise ValueError(f'{label} F{j}: {int(error[j])}')
    return dict(library='opencv-python-headless '+VERSION,opencv=backend().__version__,
                front=b['front'],frames=300,observed_rims=600,checker_strips=600,
                sampled_chips=1200,sample_stride_px=5,group_order=GROUPS,
                minimum_per_frame_per_tile_colour=MIN_GROUP,rgb_channel_tolerance=TOL,overlap_tolerance=MIX_TOL,
                samples_dark_light=p[:,9:17].sum(axis=0).astype(int).reshape(4,2).tolist(),
                minimum_dark_light=p[:,9:17].min(axis=0).astype(int).reshape(4,2).tolist(),
                min_order_separation=round(float(p[:,18].min()),4),
                max_board_or_single_error=round(float(p[:,19].max()),4),
                max_overlap_error=round(float(p[:,20].max()),4),
                max_mean_overlap_error=round(float(p[:,21].max()),4),
                reversed_samples=0,max_rim_px=0,max_phase_px=0)


def patch_xy(f):
    return 970+6*(f-75),522


def mutate(b,mode):
    if mode in ('swap','blink','haze'):
        # Order reversal adds a constant colour vector, independent of backing.
        # Convert that vector (not an absolute colour) to limited-range BT.709.
        dr,dg,db = .36*(CHIPS[1]-CHIPS[0])*(1 if b['front']=='coral' else -1)
        if mode=='haze':
            dr,dg,db = dr/2,dg/2,db/2
        dy = .2126*dr+.7152*dg+.0722*db
        y = round(219/255*dy)
        u = round(224/255*(db-dy)/1.8556)
        v = round(224/255*(dr-dy)/1.5748)
        x0,y0 = patch_xy(0)
        x1,x2,enable = (f'{x0}+6*n',f'{x0-6}+6*n','between(n,73,77)')
        if mode=='haze':
            enable = 'eq(n,75)'
        if mode=='blink':
            x1,x2,enable = '970','970','eq(n,225)'
        filt = (f'split[base][src];[src]crop=48:48:{x1}:{y0},'
                f'lutyuv=y=val{y:+d}:u=val{u:+d}:v=val{v:+d}[spot];'
                f"[base][spot]overlay={x2}:{y0}:enable='{enable}':format=yuv420")
    else:
        filt = {'rim': 'drawbox=634:310:28:90:black:fill',
                'chip': 'drawbox=160:376:36:28:black:fill'}[mode]+":enable='eq(n,75)'"
    filt += ',setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709'
    return ['-vf',filt,'-c:v','libx264','-threads','3','-preset','veryfast','-qp','0',
            '-pix_fmt','yuv420p','-r','60','-fps_mode','cfr']


def fault(b):
    return ('reverse only a moving 48 x 48 px interior patch on F73 to F77',
            'wrong_order F73:',mutate(b,'swap'))
