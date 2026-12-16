"""Read the numbered rims and the unchanged art as two independent channels."""
from functools import lru_cache
from math import hypot
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from lab.core import require

FORMAT = (1920, 1080, 420, False)
EXTRA_INPUTS = ('tools/glasshouse_pair.py',)
# Reviewed locations in the illustration. The answer cue list is not ground truth.
TRUTH = (('Kite',996,186), ('Snail',1238,951), ('Key',295,393),
         ('Cup',518,713), ('Butterfly',647,300), ('Letter',795,922))
BOX = (20,20,1460,1060)
# Two interior paint swatches per item: independent of the ring or any hidden data.
SWATCHES = (((-10,-8,'fb8052'),(10,-13,'ffca52')), ((20,17,'75c4a1'),(-10,-26,'fbae46')),
            ((-18,-17,'173e40'),(6,7,'ffca52')), ((-27,8,'8073af'),(-6,-18,'8b4030')),
            ((-26,-17,'bf5432'),(26,-17,'bf5432')), ((5,8,'bf5432'),(0,-13,'fffbed')))
ANGLE = np.arange(72)*np.pi/36


def validate(b):
    for prop,lo,hi in (('first_ring',140,210),('spacing',16,34)):
        require(type(b.get(prop)) is int and lo <= b[prop] <= hi, f'invalid {prop}')
    targets = b.get('targets')
    require(isinstance(targets,list) and len(targets)==6, 'six targets required')
    for t,(name,x,y) in zip(targets,TRUTH):
        require(isinstance(t,dict) and type(t.get('x')) is int and type(t.get('y')) is int
                and t == dict(name=name,x=x,y=y), f'wrong object or location: {name}')


def _berry(img):
    r,g,b = img.transpose(2,0,1)
    return (r>155)&(g<60)&(b>47)&(b<130)


def _normal(mask):
    y,x = np.nonzero(mask)
    require(len(x)>80, 'missing answer numeral')
    crop = mask[y.min():y.max()+1,x.min():x.max()+1]
    require(7<=crop.shape[1]<=26 and 19<=crop.shape[0]<=32, 'bad answer glyph bounds')
    return np.asarray(Image.fromarray(crop).resize((20,28),Image.Resampling.NEAREST))


@lru_cache(maxsize=1)
def _numerals():
    masks = []
    for n in range(1,7):
        im = Image.new('L',(50,50))
        ImageDraw.Draw(im).text((25,25),str(n),font=ImageFont.load_default(size=37),
                                anchor='mm',fill=255,stroke_width=1)
        masks.append(_normal(np.asarray(im)>136))
    return np.stack(masks)


def _read(rgb,x,y):
    glyph = rgb[y-18:y+18,x-15:x+15].min(axis=2)>162
    costs = np.mean(_numerals()!=_normal(glyph),axis=(1,2))
    best,next_best = sorted(costs)[:2]
    require(best<.17 and next_best-best>.031, 'ambiguous answer numeral')
    return int(np.argmin(costs))+1


def _rim(rgb,x,y,f):
    # This window includes a possible 80 px horizontal miss. The tab extends
    # upwards and right, so seed the fit with the bottom and left rim edges.
    lo,top = x-158,max(20,y-131)
    mask = _berry(rgb[top:min(1060,y+113),lo:x+160])
    area = int(mask.sum())
    if area < 55:
        return None
    require(4000 < area < 6000, f'broken or doubled answer at F{f}')
    cols = np.flatnonzero(mask.sum(axis=0)>6)
    rows = np.flatnonzero(mask.sum(axis=1)>6)
    require(len(cols) and len(rows), f'scattered ink at F{f}')
    left = lo + int(cols[0])
    base = top + int(rows[-1])
    cx,cy = left+65,base-65
    row = np.flatnonzero(mask[cy-top-7:cy-top+8].sum(axis=0)>7)
    col = np.flatnonzero(mask[:,cx-lo-7:cx-lo+8].sum(axis=1)>7)
    require(len(row)>10 and len(col)>10, f'missing radial edges at F{f}')
    cx = lo + (int(row[0])+int(row[-1]))/2
    cy = top + (int(col[0])+int(col[-1]))/2
    xx = np.rint(cx+60.5*np.cos(ANGLE)).astype(int)
    yy = np.rint(cy+60.5*np.sin(ANGLE)).astype(int)
    require((xx>=lo).all() and (xx<lo+mask.shape[1]).all() and
            (yy>=top).all() and (yy<top+mask.shape[0]).all(), f'clipped circle at F{f}')
    clear_of_tab = (xx-cx-57)**2+(yy-cy+57)**2 > 32**2
    require(mask[yy-top,xx-lo][clear_of_tab].all(), f'incomplete circle at F{f}')
    digit = _read(rgb,round(cx)+57,round(cy)-57)
    return (cx,cy,digit)


def _items(rgb):
    for (name,x,y),samples in zip(TRUTH,SWATCHES):
        for dx,dy,colour in samples:
            value = np.median(rgb[y+dy-1:y+dy+2,x+dx-1:x+dx+2],axis=(0,1))
            target = np.frombuffer(bytes.fromhex(colour),np.uint8)
            require(abs(value-target).max() < 44, f'opening swatch missing: {name}')


def measure(f,b,rgb):
    if not f:
        _items(rgb)
    rings = [_rim(rgb,x,y,f) for _,x,y in TRUTH]
    # Pool every pixel, not just one tap per cell. Keep enough information to
    # compare against this file's F0 without sharing state between decoders.
    grid = np.asarray(Image.fromarray(rgb).reduce(4,box=BOX))
    return rings,grid


def _mask(marks):
    """Exclude observed rails and tabs, not target interiors or entire tiles."""
    out = np.zeros((260,360),bool)
    for mark in marks:
        if not mark:
            continue
        x,y,_ = mark
        ix,iy = int((x-20)//4),int((y-20)//4)
        x0,y0 = max(0,ix-22),max(0,iy-24)
        yy,xx = np.mgrid[y0:min(260,iy+21),x0:min(360,ix+25)]
        dx,dy = 21.5+4*xx-x,21.5+4*yy-y
        d = dx**2 + dy**2
        out[yy,xx] |= ((d>=47**2)&(d<=74**2)) | ((dx-57)**2+(dy+57)**2<=35**2)
    return out


def registration(b,probes):
    first = [None]*6
    errors = []
    for f,(marks,grid) in enumerate(probes):
        require(len(marks)==6, 'wrong number of observation windows')
        for i,((name,x,y),mark) in enumerate(zip(TRUTH,marks)):
            expected = f >= b['first_ring']+i*b['spacing']
            require((mark is not None)==expected,f'wrong reveal time at F{f}: {name}')
            if not mark:
                continue
            if first[i] is None:
                first[i] = f
            cx,cy,digit = mark
            require(digit==i+1, f'wrong answer number at F{f}: {name} reads {digit}')
            error = hypot(cx-x,cy-y)
            enclosed = [label for label,u,v in TRUTH if hypot(u-cx,v-cy)<53]
            require(enclosed==[name] and error<=2, f'ring displacement at F{f}: {name} '
                    f'{error:.2f} px, encloses {len(enclosed)} targets')
            errors.append(error)
    require(None not in first,'missing final answer')
    return dict(first_visible=first, numbered_rims=len(errors),
                max_centre_error_px=round(max(errors),3), allowed_centre_error_px=2)


def appearance(probes):
    base = probes[0][1].astype(np.int16)
    peak,global_peak,worst,checked = 0.,0.,0,0
    cache = {}
    for f,(marks,grid) in enumerate(probes):
        key = tuple(marks)
        if key not in cache:
            if len(cache)>=16:
                cache.clear()
            cache[key] = _mask(marks)
        skip = cache[key]
        strikes = _berry(grid)&~skip
        require(int(strikes.sum())<10, f'unassigned answer ink at F{f}')
        diff = np.abs(grid-base)
        diff[skip] = 0
        # A cell is 4x4 pixels. Tiles are 20x20; normalise with the complete
        # tile area so a sliver beside a rim cannot dominate the statistic.
        tiles = diff.reshape(52,5,72,5,3).sum(axis=(1,3,4),dtype=np.int32)/75
        if tiles.max()>peak:
            peak,worst = float(tiles.max()),f
        valid = int(skip.size-skip.sum())
        checked += valid
        global_peak = max(global_peak,float(diff.sum())/(3*valid))
        if tiles.max()>10 or global_peak>2.5:
            iy,ix = np.unravel_index(tiles.argmax(),tiles.shape)
            raise ValueError(f'plate changed at F{f}: tile ({20+ix*20},{20+iy*20}), '
                             f'RGB MAE {tiles.max():.3f}, global {global_peak:.3f}')
    return dict(max_tile_mae=round(peak,4),worst_tile_frame=worst,
                max_global_mae=round(global_peak,4), unmasked_cells=checked,
                tile_limit=10,global_limit=2.5,cell_px=4,tile_px=20)


def summarize(b,probes):
    require(len(probes)==b['frames'],'incomplete reveal')
    return dict(registration=registration(b,probes),artwork=appearance(probes))


def keyframes(b):
    return [0]+[b['first_ring']+i*b['spacing'] for i in range(6)]+[419]


def fault(b):
    # Alter only the ginger cat's right eye. It is not one of the six clues.
    at = b['first_ring']+5*b['spacing']
    enable = f":enable='gte(n,{at})'"
    eye = ('drawbox=x=770:y=482:w=46:h=52:color=0xf4a448:t=fill'+enable+
           ',drawbox=x=774:y=505:w=38:h=6:color=0x173e40:t=fill'+enable)
    return (f'close the cat’s right eye from F{at}; preserve every answer',
            f'plate changed at F{at}:',
            ['-vf',eye,'-c:v','libx264','-threads','3','-preset','veryfast','-qp','0',
             '-pix_fmt','yuv420p'])
