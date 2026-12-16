"""Observe the two-line lockup in decoded pixels, not in renderer positions."""
from functools import lru_cache
import numpy as np
from lab.core import require

FORMAT = (1080, 1920, 360, False)
SOLO, JOINT = 120, 90
SLIP = 128

# Independent inspection of each shape: sample solid stems, bowls and terminals,
# then holes and open spaces that an opaque rectangle would also paint over.
# Coordinates are local to the glyph's upright 150-unit design grid.
SITES = {
    'S': ([(22,14),(91,12),(15,48),(51,72),(84,104),(9,137)], [(68,44),(38,106)]),
    'T': ([(10,10),(90,10),(50,55),(50,140)], [(14,61),(83,117)]),
    'A': ([(49,11),(16,62),(83,59),(50,97),(15,139),(85,139)], [(50,57),(50,133)]),
    'Y': ([(13,10),(87,10),(49,78),(49,140)], [(50,12),(14,97)]),
    'W': ([(13,10),(116,10),(65,47),(63,95),(25,135),(104,135)], [(63,15),(65,138)]),
    'I': ([(10,9),(53,10),(31,74),(8,139),(52,139)], [(6,55),(56,99)]),
    'L': ([(12,11),(16,68),(18,140),(88,139)], [(65,50),(72,99)]),
    'D': ([(14,9),(65,15),(17,76),(87,75),(13,137),(63,138)], [(51,59),(50,101)]),
}


def validate(b):
    require(b['title'] == ['STAY', 'WILD'], 'no probe set for other lettering')
    keys = ('upper_arrival','lower_arrival','dwell','stagger')
    require(all(type(b[k]) is int for k in keys), 'use integer press timing')
    a, d, hold, step = [b[k] for k in keys]
    require(44 <= a <= 58 and 74 <= d <= 90 and 124 <= hold <= 136
            and 3 <= step <= 6 and a+hold-d >= JOINT, 'invalid shared timing budget')


@lru_cache(maxsize=2)
def _sites(row):
    base_y = (615,1005)[row]
    bases = ((92,312,532,752), (92,372,516,740))[row]
    solid, counters = [], []
    for char, base_x in zip(('STAY','WILD')[row], bases):
        for out, pts in zip((solid,counters), SITES[char]):
            for x,y in pts:
                out.append((base_y + 2*y, round(base_x + 2*x + .24*(150-y))))
    # 9 x 9 patches resist single-pixel ringing at compressed edges.
    y,x = np.array(solid+counters).T
    offsets = np.arange(-4,5)
    return y[:,None,None]+offsets[:,None], x[:,None,None]+offsets, len(solid)


def _settled(rgb, row):
    ys,xs,n = _sites(row)
    r,g,b = np.moveaxis(rgb[ys,xs], -1, 0)
    bright = ((r>220) & (g>215) & (b>164) if row == 0 else
              (r>220) & (g>144) & (g<210) & (b<100))
    fill = bright.mean(axis=(1,2))
    return bool(fill[:n].min() >= .90 and fill[n:].max() <= .10)


def measure(frame, b, rgb):
    return _settled(rgb, 0), _settled(rgb, 1)


def spans(flags):
    """Half-open runs, without joining gaps or accumulating separated fragments."""
    runs = []
    start = None
    for f, hit in enumerate([*flags, False]):
        if hit and start is None:
            start = f
        elif not hit and start is not None:
            runs.append((start,f))
            start = None
    return runs


def summarize(b, probes):
    a,d = zip(*probes)
    runs = [spans(flags) for flags in (a,d,[x and y for x,y in probes])]
    longest = [max((hi-lo for lo,hi in row), default=0) for row in runs]
    upper,lower,shared = longest
    require(min(upper,lower) >= SOLO, f'word exposure too short: STAY={upper}, WILD={lower}')
    require(shared >= JOINT, f'shared exposure too short: {shared}/{JOINT} frames despite '
            f'STAY={upper}, WILD={lower}')
    for row, cue in enumerate(('upper_arrival','lower_arrival')):
        require(len(runs[row]) == 1, f'fragmented {b["title"][row]} exposure')
        lo,hi = runs[row][0]
        require(abs(lo-b[cue]) <= 6 and abs(hi-(b[cue]+b['dwell']+1)) <= 6,
                f'{cue} or exit outside settling tolerance: [{lo},{hi})')
    return dict(continuous_frames=dict(zip(('STAY','WILD','together'), longest)),
                intervals_half_open=dict(zip(('STAY','WILD','together'), runs)),
                minimum_word_frames=SOLO, minimum_shared_frames=JOINT,
                shared_seconds=round(shared/b['fps'],3), inspected_glyphs=8,
                solid_patches=sum(len(s) for s,_ in SITES.values()),
                negative_space_patches=sum(len(c) for _,c in SITES.values()))


def keyframes(b):
    a,d = b['upper_arrival'], b['lower_arrival']
    return [0, a-18, a, d-13, d+33, a+b['dwell']+12, d+b['dwell']+18, 282, b['frames']-1]


def fault(b):
    # Delay only the lower registration strip, retaining the live upper picture.
    # Padding the strip rather than the movie preserves overall PTS and duration.
    graph = ('[0:v]split[base][copy];[copy]crop=1080:390:0:972,'
             f'tpad=start={SLIP}:start_mode=clone[late];'
             '[base][late]overlay=0:972:shortest=1')
    args = ['-filter_complex',graph,'-c:v','libx264','-threads','3','-preset','veryfast',
            '-crf','15','-pix_fmt','yuv420p']
    return f'delay WILD strip by {SLIP} frames', 'shared exposure too short', args
