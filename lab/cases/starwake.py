"""Identify the clock inside each afterimage using only observed positions."""
from functools import lru_cache
from importlib import metadata
from math import hypot

import numpy as np

from lab.core import require

FORMAT = (1920,1080,240,False)
EXTRA_INPUTS = ('lab/motion/requirements.txt','tools/starwake_pair.py')
VERSION = '4.13.0.92'
SIDES = ('sun','moon')
DELAYS = {'short': (12,24,36),'long': (16,32,48)}
TONES = (208,154,100)
# Row widths of one hourglass. Tone does not enter the geometry test.
U = np.arange(28)
HALF = np.maximum(4,14-np.minimum(U,27-U))[:,None]
GLASS = (U>=14-HALF)&(U<14+HALF)


@lru_cache(maxsize=1)
def backend():
    try:
        import cv2
        version = metadata.version('opencv-python-headless')
    except (ImportError,OSError,metadata.PackageNotFoundError) as exc:
        raise ValueError('unknown: install lab/motion/requirements.txt for Starwake') from exc
    require(version==VERSION and cv2.__version__=='4.13.0',
            'unknown: Starwake requires opencv-python-headless '+VERSION)
    return cv2


def validate(b):
    require(b.get('afterglow') in ('short','long'),'afterglow must be short or long')


def keyframes(b):
    first,middle,last = DELAYS[b['afterglow']]
    return [0,first,middle,last,76,120,167,239]


def components(im,low,high):
    cv = backend()
    mask = cv.inRange(im,low,high)
    stats = cv.connectedComponentsWithStats(mask,connectivity=8)[2][1:]
    return mask,stats[stats[:,4]>=240].tolist()


def read_head(im,offset,where):
    mask,parts = components(im,(229,102,102),(255,154,154))
    require(len(parts)==1,'unknown: head count '+where)
    x,y,w,h,area = parts[0]
    require(w==h==36 and 1000<=area<=1020 and mask[y+6:y+30,x+6:x+30].all(),
            'unknown: head visibility '+where)
    x,y = x+18,y+18
    require(30<=x<930 and 30<=y<1050,'unknown: clipped head '+where)
    # The gold and blue collars distinguish the two heads independently of the trail.
    band = im[[y,y,y-28,y+27],[x-28,x+27,x,x],1].astype(int)-128
    require(np.all(band>10 if offset==0 else band<-10),'unknown: collar '+where)
    return (x+offset,y)


def read_glasses(im,offset,where):
    mask,parts = components(im,(70,107,107),(228,149,149))
    stamps = []
    for x,y,w,h,area in parts:
        # Thin decorative borders are not hourglass candidates.
        if w>48 or h>48:
            continue
        require(w==h==28 and area==444 and np.array_equal(mask[y:y+h,x:x+w]>0,GLASS),
                'unknown: echo visibility '+where)
        pixels = im[y:y+h,x:x+w,0][GLASS]
        require(pixels.std()<=6,'unknown: mottled echo '+where)
        stamps.append((x+14+offset,y+14,round(float(pixels.mean()),4)))
    return tuple(stamps)


def measure(f,b,rgb):
    require(isinstance(rgb,np.ndarray) and rgb.shape==(1080,1920,3) and rgb.dtype==np.uint8,
            f'unknown: RGB raster F{f}')
    cv = backend()
    im = cv.cvtColor(rgb,cv.COLOR_RGB2YCrCb)
    pair = []
    for i,name in enumerate(SIDES):
        start = 960*i
        lane = im[:,start:start+960]
        where = f'{name} F{f}'
        pair.append((read_head(lane,start,where),read_glasses(lane,start,where)))
    return tuple(pair)


def resolve(heads,stamps,delays,where):
    """Observe the lag first, WITHOUT using intensity or selecting a preferred lag."""
    frame = len(heads)-1
    due = tuple(t for t in delays if t<=frame)
    require(len(stamps)==len(due),'unknown: echo count '+where)
    if not due:
        return []
    if len(due)==3:
        # A measured turn, not just three points in a row, is part of this study.
        (x,y),(u,v),(r,s) = (heads[frame-t] for t in due)
        require(abs((u-x)*(s-y)-(v-y)*(r-x))>=800,'unknown: unresolved arc '+where)
    rows = []
    for x,y,luma in stamps:
        hits = [(age,hypot(px-x,py-y)) for age,(px,py) in enumerate(heads[-49:][::-1])
                if hypot(px-x,py-y)<=1]
        require(hits,'unknown: no observed site '+where)
        require(len(hits)==1,'unknown: nonunique history '+where)
        age,err = hits[0]
        ranks = [j for j,val in enumerate(TONES) if abs(val-luma)<=9]
        require(len(ranks)==1,'unknown: brightness '+where)
        rows.append((age,ranks[0],x,y,luma,err))
    require(len({r[0] for r in rows})==len(rows),'unknown: repeated site '+where)
    require(len({r[1] for r in rows})==len(rows),'unknown: repeated brightness '+where)
    return sorted(rows)


def inspect(b,probes):
    validate(b)
    delays = DELAYS[b['afterglow']]
    require(isinstance(probes,(list,tuple)) and len(probes)==240,'unknown: incomplete history')
    heads = [[],[]]
    observations = []
    try:
        for f,pair in enumerate(probes):
            require(len(pair)==2,'unknown: missing dial')
            samples = []
            for k,(head,stamps) in enumerate(pair):
                where = f'{SIDES[k]} F{f}'
                x,y = head
                cx = (500,1420)[k]
                require(314<=hypot(x-cx,y-540)<=318,'unknown: head radius '+where)
                if f:
                    u,v = heads[k][-1]
                    cross = (u-cx)*(y-540)-(v-540)*(x-cx)
                    require(4<=hypot(x-u,y-v)<=11 and cross*(1 if k==0 else -1)>0,
                            'unknown: head motion '+where)
                heads[k].append((x,y))
                samples.append(resolve(heads[k],stamps,delays,where))
            observations.append(samples)
    except (TypeError,IndexError,OverflowError,KeyError,ValueError) as exc:
        if isinstance(exc,ValueError) and str(exc).startswith('unknown:'):
            raise
        raise ValueError('unknown: malformed observations') from exc
    return observations


def faults(b,observations):
    delays = DELAYS[b['afterglow']]
    return [(f,k,age,delays[rank]) for f,pair in enumerate(observations) for k,dial in enumerate(pair)
            for age,rank,*_ in dial if age!=delays[rank]]


def summarize(b,probes):
    ob = inspect(b,probes)
    bad = faults(b,ob)
    if bad:
        f,k,age,wanted = bad[0]
        raise ValueError(f'{SIDES[k]}_age F{f}: observed {age} frames, brightness calls for {wanted}')
    delays = DELAYS[b['afterglow']]
    records = [row for pair in ob for dial in pair for row in dial]
    levels = [[row[4] for row in records if row[1]==rank] for rank in range(3)]
    return dict(library='opencv-python-headless '+VERSION,opencv=backend().__version__,
                afterglow=b['afterglow'],frames=240,heads=480,checked_echoes=len(records),
                unavailable_pre_start_slots=1440-len(records),unknown_after_start=0,
                lag_frames=list(delays),sites_per_dial=[len(group)//2 for group in levels],
                unavailable_inclusive_per_dial=[[0,t-1] for t in delays],
                tone_ranges=[[min(group),max(group)] for group in levels],
                max_distance_px=max(row[-1] for row in records),tolerance_px=1,
                search_age_inclusive=[0,48],tones=list(TONES),tone_tolerance=9)


# Constant edit windows only. Neither reader nor the assignment procedure uses these.
SWAPS = {
    'short': [(386,244,234,368),(394,242,240,362),(402,240,244,354),
              (410,238,250,348),(418,234,254,342)],
    'long': [(356,258,194,458),(364,254,198,450),(372,252,200,442),
             (380,248,202,434),(386,244,204,426)]}


def windows(b,mode):
    if mode=='swap':
        return dict(enumerate(SWAPS[b['afterglow']],118))
    if mode=='blink':
        return {167:(1194,320,1342,234)}
    raise ValueError('unknown swap')


def mutate(b,mode):
    if mode in ('swap','blink'):
        filt = ','.join(f"swaprect=32:32:{x-16}:{y-16}:{u-16}:{v-16}:enable='eq(n,{f})'"
                        for f,(x,y,u,v) in windows(b,mode).items())
    elif mode in ('cover','head','scar','gap'):
        x,y,w,h,f = {'cover':(298,268,32,32,120),'head':(480,204,40,40,120),
                     'scar':(312,276,4,16,120),'gap':(1526,810,40,40,0)}[mode]
        filt = f"drawbox={x}:{y}:{w}:{h}:black:fill:enable='eq(n,{f})'"
    elif mode in ('duplicate','early'):
        # Insert an extra visible hourglass at F120, or a premature one at F11.
        f = 120 if mode=='duplicate' else 11
        x,y = (386,224) if f==120 else (484,840)
        lead = '' if f==120 else ',trim=start_frame=1,setpts=PTS-STARTPTS'
        filt = (f'split[a][b];[b]crop=32:32:{x}:{y}{lead}[c];'
                f"[a][c]overlay=582:224:enable='eq(n,{f})':format=yuv420")
    else:
        raise ValueError('unknown control')
    filt += ',setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709'
    return ['-vf',filt,'-c:v','libx264','-threads','3','-preset','veryfast','-qp','0',
            '-pix_fmt','yuv420p','-r','60','-fps_mode','cfr']


def fault(b):
    return ('exchange the first and third sun hourglasses on F118 to F122',
            'sun_age F118:',mutate(b,'swap'))
