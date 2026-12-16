"""Read both satin routes, including the visible turns, from decoded pixels."""
from functools import lru_cache
from importlib import metadata
from math import pi

import numpy as np

from lab.core import require

FORMAT = (1920,1080,240,False)
EXTRA_INPUTS = ('lab/motion/requirements.txt','tools/footlights_pair.py')
VERSION = '4.13.0.92'
SIDES = ('copper','jade')
# Independent drawing specification: upper turn radii and total straight lengths.
RIGS = {'house': ((50,1292),(50,1316)), 'tour': ((58,1340),(42,1268))}
TURN_AREAS = {42:1060,50:1254,58:1460,60:1518}
CORES = {'anchor': (16,200), 'guide': (20,308), 'traveller': (24,448), 'weight': (28,616)}


@lru_cache(maxsize=1)
def backend():
    try:
        import cv2
        version = metadata.version('opencv-python-headless')
    except (ImportError,OSError,metadata.PackageNotFoundError) as exc:
        raise ValueError('unknown: install lab/motion/requirements.txt for Footlights') from exc
    require(version==VERSION and cv2.__version__=='4.13.0',
            'unknown: Footlights requires opencv-python-headless '+VERSION)
    return cv2


def validate(b):
    require(b.get('rig') in ('house','tour'),'rig must be house or tour')


def keyframes(b):
    return [0,37,67,95,144,169,189,239]


def hem(rgb,k,where):
    # Observe the satin seam on the actual curtain, not a wheel-derived estimate.
    x = 496 if not k else 1360
    rows = np.flatnonzero((rgb[480:900,x:x+64].mean(axis=2)>200).all(axis=1))
    require(rows.size==6 and rows[-1]-rows[0]==5,'unknown: hem '+where)
    return int(rows[0])+480


def turn(mask,x,y,r,top,where):
    # Test the entire semi-annulus. No circle is inferred through a hidden turn.
    cv = backend()
    x0 = x-r-4
    y0 = y-r-4 if top else y
    region = mask[y0:y0+r+4,x0:x+r+4]
    v,u = np.nonzero(region)
    require(u.size==TURN_AREAS[r],'unknown: turn coverage '+where)
    radii,angles = cv.cartToPolar((u+x0+.5-x).astype('float32'),
                                  (v+y0+.5-y).astype('float32'),angleInDegrees=True)
    require(np.all(np.abs(radii-r)<4) and len(np.unique((angles//2).astype(int)))==90,
            'unknown: turn geometry '+where)
    region[:] = 0


@lru_cache(maxsize=4)
def sector(r):
    v,u = np.mgrid[-r:r,-r:r]+.5
    annulus = (np.hypot(u,v)>=max(r-27,20)) & (np.hypot(u,v)<r-10)
    return annulus,np.exp(8j*np.arctan2(v[annulus],u[annulus]))


def spokes(im,x,y,r,angle,where):
    """Eight-fold printed phase, in the normalized outside-to-inside view."""
    cv = backend()
    selected,basis = sector(r)
    face = cv.cvtColor(im[y-r:y+r,x-r:x+r],cv.COLOR_RGB2GRAY)
    samples = face[selected].astype(float)
    harmonic = np.mean((samples-samples.mean())*basis)
    require(abs(harmonic)>=5,'unknown: spoke contrast '+where)
    error = abs(np.angle(harmonic*np.exp(-8j*angle)))*180/pi/8
    require(error<=2,'spoke phase '+where)
    return float(error)


def observe(im,k,where):
    cv = backend()
    mask = cv.threshold(cv.cvtColor(im,cv.COLOR_RGB2GRAY),179,255,cv.THRESH_BINARY)[1]
    mask &= cv.inRange(im,(148,148,148),(255,255,255))
    mask[:72] = 0  # The ornamental frame above the wing is outside the measurement.
    _,labels,stats,_ = cv.connectedComponentsWithStats(mask,connectivity=8)
    parts = stats.tolist()
    centres = {}
    for name,(size,n) in CORES.items():
        hits = [p for p in parts[1:] if p[2:]==[size,size,n]]
        require(len(hits)==1,'unknown: '+name+' '+where)
        x,y = hits[0][:2]
        x,y = x+size//2,y+size//2
        require(36<=x<=336 and 100<=y<=960,'unknown: clipped '+name+' '+where)
        # Both coloured sides of each mount must identify the same wing.
        d = {'anchor':18,'guide':22,'traveller':30,'weight':26}[name]
        samples = im[y,[x-d,x+d-1]].astype(int)
        contrast = samples[:,0]-samples[:,2]
        require(np.all(contrast>48 if not k else contrast<-48),'unknown: setting '+name+' '+where)
        centres[name] = x,y
    cords = [i for i,p in enumerate(parts) if i and p[4]>3000]
    # Ignore only isolated chroma speckle. Any attached branch is checked below.
    require(sum(p[4]>=4 for p in parts[1:])==5 and len(cords)==1,'unknown: route count '+where)
    path = (labels==cords[0]).astype('uint8')
    # Read the three straight bands in order from the outside of this wing.
    edges = np.flatnonzero(np.diff(np.r_[0,path[205],0]))
    require(len(edges)==6 and np.all(edges[1::2]-edges[::2]==8),'unknown: routing '+where)
    a,m,c = (edges[::2]+4).tolist()
    gx,g = centres['guide']
    tx,t = centres['traveller']
    ax,ay = centres['anchor']
    wx,wy = centres['weight']
    require((ax,ay,g,tx,m,c)==(300,166,168,240,180,300) and 460<=t<=800
            and a==wx and 2*gx==a+m and gx-a in (42,50,58) and tx-m==c-tx==60,
            'unknown: tangencies '+where)
    # Read both exposed ends; independently require contact with the mounts.
    end = int(np.flatnonzero(path[:,a])[-1])+1
    start = int(np.flatnonzero(path[:,c])[0])
    require(end==wy-38 and start==ay+18,'unknown: disconnected end '+where)
    spans = []
    for x,p,q in [(c,start,t),(m,g,t),(a,g,end)]:
        band = path[p:q,x-4:x+4]
        require(q>p and band.size==8*(q-p) and band.all(),'unknown: straight band '+where)
        spans.append(q-p)
        band[:] = 0
    turn(path,gx,g,gx-a,True,where)
    turn(path,tx,t,c-tx,False,where)
    require(not path.any(),'unknown: extra branch '+where)
    # Check the printed wheel pattern separately. A turn with no observable
    # spoke contrast is not a phase measurement, even if its outline is intact.
    spokes(im,gx,g,gx-a,2*(t-780)/(gx-a),'guide '+where)
    spokes(im,tx,t,c-tx,(780-t)/(c-tx),'traveller '+where)
    return (gx-a,t,wy,*spans)


def measure(f,b,rgb):
    require(isinstance(rgb,np.ndarray) and rgb.shape==(1080,1920,3) and rgb.dtype==np.uint8,
            f'unknown: RGB raster F{f}')
    pair = []
    for k,name in enumerate(SIDES):
        wing = rgb[:1000,32:416] if not k else rgb[:1000,1887:1503:-1]
        where = f'{name} F{f}'
        pair.append((*observe(wing,k,where),hem(rgb,k,where)))
    return tuple(pair)


def inspect(b,probes):
    validate(b)
    require(isinstance(probes,(list,tuple)) and len(probes)==240,'unknown: incomplete sequence')
    errors = []
    for f,pair in enumerate(probes):
        require(isinstance(pair,(list,tuple)) and len(pair)==2,'unknown: two wings required')
        for k,row in enumerate(pair):
            where = f'{SIDES[k]} F{f}'
            require(isinstance(row,(tuple,list)) and len(row)==7 and all(type(v) is int for v in row),
                    'unknown: malformed observation '+where)
            radius,t,w,inner,middle,outer,seam = row
            expected,target = RIGS[b['rig']][k]
            require(radius==expected,'unknown: rig '+where)
            require((inner,middle,outer)==(t-184,t-168,w-206) and min(inner,middle,outer)>0,
                    'unknown: inconsistent spans '+where)
            require(seam==t+60,'hem registration '+where)
            delta = inner+middle+outer-target
            if delta:
                errors.append((f,k,delta))
        t = pair[0][1]
        require(t==pair[1][1],f'curtain symmetry F{f}')
        require(476<=t<=780 and (f not in (0,239) or t==780) and (not 95<=f<=144 or t==476),
                f'travel limits F{f}')
        if f:
            step = t-probes[f-1][0][1]
            require(0<=step*(1 if f>144 else -1)<=6,f'curtain motion F{f}')
    return errors


def summarize(b,probes):
    bad = inspect(b,probes)
    if bad:
        f,k,delta = bad[0]
        raise ValueError(f'{SIDES[k]}_route F{f}: {delta:+d} px')
    stats = {}
    for k,(r,length) in enumerate(RIGS[b['rig']]):
        cols = list(zip(*(pair[k] for pair in probes)))
        stats[SIDES[k]] = dict(upper_radius_px=r,lower_radius_px=60,
                               free_spans_min_max_px=[[min(v),max(v)] for v in cols[3:6]],
                               straight_px=length,routed_px=round(length+pi*(r+60),5),
                               max_abs_error_px=max(abs(sum(pair[k][3:6])-length) for pair in probes))
    return dict(library='opencv-python-headless '+VERSION,opencv=backend().__version__,rig=b['rig'],
                frames=240,observed_cords=480,observed_mounts=1920,observed_hems=480,
                straight_bands=1440,visible_half_turns=960,required_pause_inclusive=[95,144],
                spoke_phases=960,spoke_tolerance_degrees=2,minimum_spoke_contrast=5,
                travel_px=304,tolerance_px=0,unknown_frames=0,routes=stats)


def mutate(b,mode):
    if mode in ('balance','reversal'):
        # Move the two pendants in opposite directions, extending only the return bands.
        dy,when = (32,'between(n,65,69)') if mode=='balance' else (-24,'eq(n,189)')
        filt = ('split=3[v][l][r];[l]crop=128:560:48:340[a];[r]crop=128:560:1744:340[b];'
                f"[v][a]overlay=48:{340+dy}:enable='{when}':format=yuv420[c];"
                f"[c][b]overlay=1744:{340-dy}:enable='{when}':format=yuv420")
    elif mode=='mirror':
        filt = ('split[a][b];[b]crop=72:72:126:132,hflip[c];'
                "[a][c]overlay=126:132:enable='eq(n,67)':format=yuv420")
    else:
        x,y,w,h,c = {
            'guide':(146,152,32,32,'black'),'anchor':(1576,154,24,24,'black'),
            'traveller':(256,460,32,32,'black'),'weight':(1792,906,32,32,'black'),
            'gap':(204,308,16,16,'black'),'branch':(1668,352,44,8,'white'),
            'turn':(262,538,20,6,'black'),'seam':(492,532,72,12,'black')
        }[mode]
        filt = f"drawbox={x}:{y}:{w}:{h}:{c}:fill:enable='eq(n,120)'"
    filt += ',setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709'
    return ['-vf',filt,'-c:v','libx264','-threads','3','-preset','veryfast','-qp','0',
            '-pix_fmt','yuv420p','-r','60','-fps_mode','cfr']


def fault(b):
    return ('opposite 32 px counterweight offsets on F65 through F69',
            'copper_route F65: +32 px',mutate(b,'balance'))
