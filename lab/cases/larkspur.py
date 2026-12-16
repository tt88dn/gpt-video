"""Read the visible nib, piston and page; compare first exposures, not a union of frames."""
from functools import lru_cache
from importlib import metadata
from math import hypot

import numpy as np

from lab.core import require

FORMAT = (1920,1080,300,False)
EXTRA_INPUTS = ('lab/motion/requirements.txt','tools/larkspur_pair.py')
VERSION = '4.13.0.92'
BARS = {'high':(226,560),'low':(222,604)}
SHAPE = (740,1280)
# Centre witness marks for the two loops. Between these, follow the actual nib.
KNOTS = {0:(352,702),16:(456,650),62:(1120,318),102:(936,520),
         138:(628,784),162:(748,677),206:(1390,656),299:(396,452)}


def validate(b):
    require(b.get('bar') in ('high','low'),'bar must be high or low')


def keyframes(b):
    return [0,62,102,174,216,BARS[b['bar']][0]+21,BARS[b['bar']][0]+28,299]


@lru_cache(maxsize=1)
def backend():
    try:
        import cv2
        version = metadata.version('opencv-python-headless')
    except (ImportError,OSError,metadata.PackageNotFoundError) as exc:
        raise ValueError('unknown: install lab/motion/requirements.txt for Larkspur') from exc
    require(version==VERSION and cv2.__version__=='4.13.0',
            'unknown: Larkspur requires opencv-python-headless '+VERSION)
    return cv2


@lru_cache(maxsize=1)
def outline():
    # The graded occluder is a calibrated rigid profile, pin to cap. Derive its
    # support from cross-sections, independently of the pen's painted colours.
    y,x = np.mgrid[-134:12,-12:190]
    a,t = 3*x-2*y,np.abs(2*x+3*y)
    mask = x*x+y*y<=121
    bounds = [(0,24),(10,68),(16,60),(19,40),(23,40),(27,66),
              (30,66),(55,56),(60,45),(63,0)]
    for (u,r),(v,s) in zip(bounds,bounds[1:]):
        mask |= (a>=13*u)&(a<=13*v)&(10*t*(v-u)<=r*(13*v-a)+s*(a-13*u))
    return mask


@lru_cache(maxsize=1)
def brush():
    y,x = np.mgrid[-12:13,-26:27]
    return (x*x+2*x*y+4*y*y<=484).astype('uint8')


def measure(f,b,rgb):
    cv = backend()
    here = f' F{f}'
    require(isinstance(rgb,np.ndarray) and rgb.shape==(1080,1920,3)
            and rgb.dtype==np.uint8,'unknown: RGB raster'+here)
    plane = cv.transform(rgb[100:840,320:1600],np.array([[.2126,.7152,.0722]],'float32'))
    plane[:124,:160] = 255
    plane[:124,1120:] = 255
    dark = cv.inRange(plane,0,90)
    require(cv.countNonZero(dark)==cv.countNonZero(cv.inRange(plane,0,100)),
            'unknown: threshold conflict'+here)
    _,labels,stats,_ = cv.connectedComponentsWithStats(dark,connectivity=8)

    def find(name,r,area):
        hits = [i for i,row in enumerate(stats.tolist()) if i and row[2:]==[2*r+1,2*r+1,area]]
        require(len(hits)==1,'unknown: '+name+here)
        i = hits[0]
        x,y = stats[i,:2].tolist()
        v,u = np.ogrid[-r:r+1,-r:r+1]
        require(np.array_equal(labels[y:y+2*r+1,x:x+2*r+1]==i,u*u+v*v<=r*r),
                'unknown: damaged '+name+here)
        dark[y:y+2*r+1,x:x+2*r+1][u*u+v*v<=r*r] = 0
        return x+r+320,y+r+100

    x,y = find('tip',7,149)
    u,v = find('piston',10,317)
    require(347<=x<=1405 and 234<=y<=818 and (y>=358 or 492<=x<=1250),'unknown: clipped pen'+here)
    offset = (u-x,v-y)
    require(offset in ((42,-28),(60,-40)),'unknown: piston spacing'+here)
    down = offset==(42,-28)
    def rgb_core(a,b):
        return rgb[b-3:b+4,a-3:a+4].astype('int16')
    tip,pin = rgb_core(x,y),rgb_core(u,v)
    require((tip[:,:,2]-tip[:,:,1]>22).all(),'unknown: tip colour'+here)
    contrast = pin[:,:,0]-pin[:,:,1]
    require((contrast>30).all() if down else (contrast< -9).all(),'unknown: contact conflict'+here)
    # Check the working surface and barrel, not just the two centres.
    face = plane[y-234:y-88,x-332:x-130]
    mask = outline()
    guard = mask & (face>100) & (face<205)
    require(int(guard.sum())>=8550 and not dark[y-234:y-88,x-332:x-130][mask].any(),
            'unknown: barrel coverage'+here)
    unsure = cv.inRange(plane,101,168)
    unsure[y-234:y-88,x-332:x-130][mask] = 0
    require(not cv.countNonZero(unsure),'unknown: obscured page'+here)
    return x,y,down,np.packbits(dark,axis=1).tobytes()


def sweep(dst,start,end):
    """Rasterise the observed segment; integer nearest pixels, ties toward +infinity."""
    cv = backend()
    x,y = start
    u,v = end
    n = max(1,abs(u-x),abs(v-y))
    k = np.arange(1,n+1)
    left,top = min(u,x)-26,min(v,y)-12
    centers = np.zeros((abs(y-v)+25,abs(x-u)+53),'uint8')
    centers[(y-top)+(2*k*(v-y)+n)//(2*n),(x-left)+(2*k*(u-x)+n)//(2*n)] = 255
    patch = cv.dilate(centers,brush())
    row,col = top-100,left-320
    dst[row:row+patch.shape[0],col:col+patch.shape[1]] |= patch


def inspect(b,probes):
    validate(b)
    cv = backend()
    require(isinstance(probes,(list,tuple)) and len(probes)==300,'unknown: incomplete sequence')
    start,bar = BARS[b['bar']]
    seen = np.zeros(SHAPE,'uint8')
    first = np.full(SHAPE,-1,'int16')
    observed = first.copy()
    story = np.zeros_like(seen)
    bar_sweep = np.zeros_like(seen)
    crossed = []
    errors,trace = [],[]
    visible = np.empty_like(seen)
    prior = np.zeros_like(seen)
    pressed = False
    for f,row in enumerate(probes):
        require(isinstance(row,(tuple,list)) and len(row)==4 and type(row[0]) is type(row[1]) is int
                and type(row[2]) is bool and type(row[3]) is bytes and len(row[3])==740*160,
                f'unknown: malformed reading F{f}')
        x,y,down,bits = row
        require(347<=x<=1405 and 234<=y<=818,f'unknown: position F{f}')
        require(down==(16<=f<=206 or start<=f<=start+54),f'contact F{f}')
        if f in KNOTS:
            require((x,y)==KNOTS[f],f'loop guide F{f}')
        if start<=f<=start+54:
            require((x,y)==(1336-14*(f-start),bar),f'bar position F{f}')
        if f:
            step = (x-px,y-py)
            require(0<hypot(*step)<=24,f'tip speed F{f}')
            if f>1:
                require(hypot(step[0]-previous[0],step[1]-previous[1])<=4,f'tip acceleration F{f}')
            previous = step
        if f==start:
            base = story.copy()
            require(np.array_equal(seen,base),f'unknown: unresolved first stroke F{f}')
        if down:
            origin = (px,py) if pressed else (x,y)
            if f<start:
                sweep(story,origin,(x,y))
            else:
                sweep(bar_sweep,origin,(x,y))
                cv.bitwise_or(base,bar_sweep,dst=story)
                if base[y-100,x-320]:
                    crossed.append(f)
        px,py,pressed = x,y,down
        np.copyto(visible,story)
        visible[y-234:y-88,x-332:x-130][outline()] = 0
        actual = np.unpackbits(np.frombuffer(bits,np.uint8)).reshape(SHAPE)*255
        # Track first *observable* exposure. A hidden tip cannot justify a guess.
        exposed = cv.subtract(visible,prior)
        new = cv.subtract(visible,seen)
        for field,mask in ((first,new),(observed,cv.bitwise_and(actual,cv.compare(observed,0,cv.CMP_LT)))):
            hits = cv.findNonZero(mask)
            if hits is not None:
                uv = hits.reshape(-1,2)
                field[uv[:,1],uv[:,0]] = f
        missing = cv.subtract(visible,actual)
        early = cv.countNonZero(cv.subtract(actual,visible))
        late = cv.countNonZero(cv.bitwise_and(missing,new))
        erased = cv.countNonZero(missing)-late
        if early or late or erased:
            errors.append((f,early,late,erased))
        count = cv.countNonZero(new)
        trace.append((x,y,down,cv.countNonZero(actual),count,cv.countNonZero(exposed)-count))
        cv.bitwise_or(seen,visible,dst=seen)
        np.copyto(prior,visible)
    require(crossed and cv.countNonZero(story)==cv.countNonZero(seen),'unknown: incomplete reveal')
    if not errors:
        require(np.array_equal(observed,first),'unknown: inconsistent first-exposure map')
    return errors,trace,observed,dict(old_ink_under_bar_px=cv.countNonZero(cv.bitwise_and(base,bar_sweep)),
                                   tip_across_existing_ink=crossed)


def summarize(b,probes):
    errors,trace,first,crossing = inspect(b,probes)
    if errors:
        f,e,l,r = errors[0]
        raise ValueError(f'ink F{f}: {e} ahead, {l} late, {r} erased')
    start,y = BARS[b['bar']]
    return dict(library='opencv-python-headless '+VERSION,opencv=backend().__version__,
                bar=b['bar'],bar_y=y,bar_contact_frames=[start,start+54],first_contact_frames=[16,206],
                tip_reads=300,piston_reads=300,lifted_frames=sum(not r[2] for r in trace),
                fresh_pixels=int((first>=0).sum()),redisplayed_pixels=sum(r[5] for r in trace),
                stroke_one_pixels=trace[start-1][3],last_new_frame=int(first.max()),
                visible_pixel_tolerance=0,thresholds=[90,100],unknown_frames=0,**crossing)


def swaps(b,mode):
    if mode=='old':
        return [(254,918,556,866,556,8,10)]
    start,y = BARS[b['bar']]
    return [(start+i,x+a,y+j,x+c,y+j,w,h) for i in range(19,24) for x in [1336-14*i]
            for a,c,j,w,h in [(-20,-48,0,8,12),(58,-48,-12,10,4)]]


def mutate(b,mode):
    if mode in ('swap','old'):
        # Duplicate the input, not the ink. Exchange two same-sized YUV blocks.
        filters = []
        for i,(f,x,y,u,v,w,h) in enumerate(swaps(b,mode)):
            filters.extend([f'split=3[a{i}][b{i}][c{i}]',
                            f'[b{i}]crop={w}:{h}:{x}:{y}[l{i}]',
                            f'[c{i}]crop={w}:{h}:{u}:{v}[r{i}]',
                            f"[a{i}][r{i}]overlay={x}:{y}:enable='eq(n,{f})':format=yuv420[t{i}]",
                            f"[t{i}][l{i}]overlay={u}:{v}:enable='eq(n,{f})':format=yuv420[z{i}]"])
            if i:
                filters[-5] = f'[z{i-1}]'+filters[-5]
        filt = ';'.join(filters).rsplit('[z',1)[0]
    else:
        f,x,y,w,h,col = {
            'tip':(254,936,552,16,16,'white'),
            'piston':(254,974,520,24,24,'white'),
            'conflict':(254,982,528,8,8,'0x032428'),
            'uncertain':(254,800,560,12,10,'0x606060'),
            'dry':(216,1352,596,16,12,'0x0a101d'),
            'cover':(254,800,560,12,10,'0x929292'),
            'barrel':(254,1032,470,44,50,'white')
        }[mode]
        filt = f"drawbox={x}:{y}:{w}:{h}:{col}:fill:enable='eq(n,{f})'"
    filt += ',setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709'
    return ['-vf',filt,'-c:v','libx264','-threads','3','-preset','veryfast','-qp','0',
            '-pix_fmt','yuv420p','-r','60','-fps_mode','cfr']


def fault(b):
    f = BARS[b['bar']][0]+19
    return (f'exchange exposed ink and blank paper on F{f} through F{f+4}',
            f'ink F{f}: 136 ahead, 136 late, 0 erased',mutate(b,'swap'))
