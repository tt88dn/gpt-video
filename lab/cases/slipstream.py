"""Measure a light panel's row trend against its own carrier's lamp velocity."""
from functools import lru_cache
from importlib import metadata
import numpy as np

from lab.core import require

FORMAT = (1920,1080,300,False)
EXTRA_INPUTS = ('lab/motion/requirements.txt','tools/slipstream_pair.py')
VERSION = '4.13.0.92'
LANES = ('upper','lower')
HEIGHTS = (388,756)
ROWS = np.arange(128,dtype=np.float32)-63.5
# x, y of the upper and lower panels' 96 x 128 intervention windows.
PATCH = {'reverse': (912,324),'blink': (772,692)}


@lru_cache(maxsize=1)
def backend():
    try:
        import cv2
        version = metadata.version('opencv-python-headless')
    except (ImportError,OSError,metadata.PackageNotFoundError) as exc:
        raise ValueError('unknown: install lab/motion/requirements.txt for Slipstream') from exc
    require(version==VERSION and cv2.__version__=='4.13.0',
            'unknown: Slipstream requires opencv-python-headless '+VERSION)
    return cv2


def validate(b):
    require(b.get('readout') in ('top-first','bottom-first'),'readout must be top-first or bottom-first')


def keyframes(b):
    return [0,56,104,148,150,185,240,299]


def lights(rgb):
    cv = backend()
    white = cv.inRange(rgb,(210,210,210),(255,255,255))
    stats = cv.connectedComponentsWithStats(white,connectivity=8)[2][1:]
    return stats[stats[:,4]>=32].tolist()


def train(f,rgb,lane,y):
    cv = backend()
    where = f'{lane} F{f}'
    # Two 12-pixel coach lights define translation. Never use the stripe to track it.
    parts = lights(rgb[y-70:y+70])
    bulbs = sorted(x+6 for x,v,w,h,a in parts if (v,w,h,a)==(64,12,12,144))
    require(len(bulbs)==2 and bulbs[1]-bulbs[0]==212,'unknown: lamp pair '+where)
    cx = (bulbs[0]+bulbs[1])//2
    require(340<=cx<=1580,'unknown: clipped coach '+where)
    require(len(parts)==3 and sum(4000<=q[4]<=4096 for q in parts)==1,
            'unknown: stripe visibility '+where)
    # The white core identifies the panel, not its exact edges. Re-read against the
    # dark surround, including two guard rows above and below the printed area.
    plate = cv.cvtColor(rgb[y-66:y+66,cx-52:cx+52],cv.COLOR_RGB2GRAY)>155
    ink = plate[2:-2]
    start = ink.argmax(axis=1)
    end = ink.shape[1]-ink[:,::-1].argmax(axis=1)
    require(not plate[[0,1,-2,-1]].any() and np.all(ink.sum(axis=1)==32)
            and np.all(end-start==32),'unknown: incomplete stripe rows '+where)
    offsets = (start+end)/2-52
    require(offsets[63]==offsets[64]==0 and offsets.sum()==0,'unknown: panel alignment '+where)
    points = np.column_stack((offsets,ROWS)).astype(np.float32)
    vx,vy,x0,y0 = cv.fitLine(points,cv.DIST_L2,0,.01,.01).ravel().tolist()
    require(abs(vy)>.8,'unknown: stripe axis '+where)
    slope = vx/vy
    error = float(np.max(abs(offsets-(x0+slope*(ROWS.astype(float)-y0)))))
    require(error<=.50,'unknown: nonlinear stripe '+where)
    return (cx,float(offsets[0]),float(offsets[63]),float(offsets[-1]),slope,error,
            int(ink.sum()),int((end-start).min()),int((end-start).max()))


def measure(f,b,rgb):
    require(isinstance(rgb,np.ndarray) and rgb.shape==(1080,1920,3) and rgb.dtype==np.uint8,
            f'unknown: RGB raster F{f}')
    for y in (556,924):
        fixed = sorted(lights(rgb[y-16:y+16]))
        require(fixed==[[56,8,16,16,256],[1848,8,16,16,256]],f'unknown: fixed station F{f}')
    return tuple(train(f,rgb,lane,y) for lane,y in zip(LANES,HEIGHTS))


def velocity(x):
    """Centred difference at 60 Hz; one-sided at each end. Check both intervals."""
    delta = np.diff(x,axis=0)
    left = np.vstack((delta[:1],delta))
    right = np.vstack((delta,delta[-1:]))
    valid = (abs(left)==4)&(left==right)
    return np.where(valid,(left+right)/2,np.nan)


def inspect(b,probes):
    try:
        p = np.asarray(probes,dtype=float)
    except (TypeError,ValueError) as exc:
        raise ValueError('unknown: malformed observations') from exc
    require(p.shape==(300,2,9) and np.isfinite(p).all(),'unknown: incomplete observations')
    x = p[:,:,0]
    require(np.all((x>=340)&(x<=1580)&(x==np.rint(x))) and np.all(p[:,:,2]==0)
            and np.all((p[:,:,5]>=0)&(p[:,:,5]<=.50)) and np.all(p[:,:,6:]==(4096,32,32)),
            'unknown: invalid observations')
    speed = velocity(x)
    gaps = np.argwhere(~np.isfinite(speed))
    if len(gaps):
        f,k = gaps[0]
        raise ValueError(f'unknown: motion {LANES[k]} F{f}')
    require(np.all(x.sum(axis=1)==1920) and np.all(x[150]==960)
            and np.all(speed[:,0]==-speed[:,1]),'unknown: opposing passage')
    # y increases downwards. A 128-row panel spans eight *graphic* frame
    # intervals: dx/dy = (px/frame) x (1/16 frame/row), with signed readout.
    expected = speed*(1 if b['readout']=='top-first' else -1)/16
    err = abs(p[:,:,4]-expected)
    bad = (err>.001)|(p[:,:,1]!=-64*expected)|(p[:,:,3]!=64*expected)
    return p,speed,err,bad


def summarize(b,probes):
    p,speed,err,bad = inspect(b,probes)
    if bad.any():
        f,k = np.argwhere(bad)[0]
        raise ValueError(f'{LANES[k]}_readout F{f}: {p[f,k,4]:+.6f} px/row at {speed[f,k]:+g} px/frame')
    tracks = {}
    for i,key in enumerate(LANES):
        tracks[key] = dict(velocity_px_per_frame=float(speed[0,i]),velocity_px_per_second=float(speed[0,i]*60),
                           first_cross_last_x_px=p[[0,150,299],i,0].tolist(),
                           top_mid_bottom_relative_px=p[0,i,1:4].tolist(),
                           slope_px_per_row=round(float(p[0,i,4]),9),
                           worst_slope_error=round(float(err[:,i].max()),9),
                           worst_row_error_px=round(float(p[:,i,5].max()),9))
    return dict(library='opencv-python-headless '+VERSION,opencv=backend().__version__,
                readout=b['readout'],scope='fixed station, graphic light panels only',
                checked_frames=300,station_lights=1200,carriage_lights=1200,panels=600,
                rows=76800,rows_per_panel=128,width_px=32,ink_per_panel_px=4096,
                max_slope_error=.001,max_row_error_px=.50,tracks=tracks)


def mutate(b,mode):
    if mode in PATCH:
        x,y = PATCH[mode]
        when = 'between(n,148,152)' if mode=='reverse' else 'eq(n,185)'
        filt = (f'split[a][b];[b]crop=96:128:{x}:{y},vflip[c];'
                f"[a][c]overlay={x}:{y}:enable='{when}':format=yuv420")
    elif mode=='stop':
        filt = ('split[a][b];[b]crop=1920:240:0:268,split[c][d];'
                '[c][d]freezeframes=first=133:last=136:replace=132[e];'
                '[a][e]overlay=0:268:format=yuv420')
    elif mode in ('cover','lamp','station'):
        box = {'cover':'910:350:100:32','lamp':'842:376:24:24','station':'52:544:24:24'}[mode]
        filt = f"drawbox={box}:black:fill:enable='eq(n,150)'"
    else:
        raise ValueError('unknown control')
    filt += ',setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709'
    return ['-vf',filt,'-c:v','libx264','-threads','3','-preset','veryfast','-qp','0',
            '-pix_fmt','yuv420p','-r','60','-fps_mode','cfr']


def fault(b):
    return ('reverse only the upper panel rows on F148 to F152',
            'upper_readout F148:',mutate(b,'reverse'))
