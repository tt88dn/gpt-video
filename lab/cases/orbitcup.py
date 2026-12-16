"""Recover each moving score plate from its visible ink, not the renderer."""
from math import cos, sin, tau, hypot

import numpy as np

from lab.core import require

FORMAT = (1920, 1080, 360, False)
TEAMS = ('sun','moon','ring')
COLOURS = np.array([[255,97,69],[69,97,255],[102,234,172]])
# Seven segment patterns read clockwise from the cap, then the waist.
DIGITS = ('1111110','0110000','1101101','1111001','0110011',
          '1011011','1011111','1110000','1111111','1111011')
SEGS = ((0,-27),(16,-14),(16,14),(0,27),(-16,14),(-16,-14),(0,0))


def validate(b):
    require(b.get('dataset') == 'synthetic', 'this plate is for synthetic data')
    scores = b['points']
    require(isinstance(scores,dict) and set(scores) == set(TEAMS), 'need sun, moon and ring')
    for pair in (*scores.values(), b['update'], b['reorder']):
        require(type(pair) is list and len(pair) == 2 and
                all(type(v) is int for v in pair), 'enter two integer endpoints')
    (s,S), (m,M), (r,R) = [scores[t] for t in TEAMS]
    require(10 <= r < m < s <= S < M <= 99 and r <= R < S,
            'start sun first; finish moon first and ring last; no losses')
    require(M-S >= 19, 'reserve 19 points for clear passage on the same row')
    a,c = b['update']
    d,z = b['reorder']
    require(24 <= a <= 66 and 110 <= c-a <= 160 and
            c+8 <= d and 60 <= z-d <= 100 and z <= 310,
            'finish counting before reordering with room to read both states')


def _phase(f, bounds):
    start,stop = bounds
    t = min(max(f-start,0),stop-start)/(stop-start)
    return 1-(1-t)**2*(1+2*t)


def _centre(rgb, x, y, f):
    # Find both outer edges on each axis. The crop is predicted; the ink
    # itself determines where the symbol and the readout are measured.
    i,j = round(x),round(y)
    axes = (rgb[j-2:j+3,i-63:i+64],rgb[j-63:j+64,i-2:i+3].swapaxes(0,1))
    pos = []
    for origin, strip in zip((i,j),axes):
        rich = (strip.max(axis=2)>171) & (np.ptp(strip,axis=2)>85)
        hits = np.flatnonzero(rich.sum(axis=0) >= 3)
        require(len(hits)>12 and 103 <= hits[-1]-hits[0] <= 113, f'lost dial at F{f}')
        pos.append(float(origin-63+(hits[0]+hits[-1])/2))
    return tuple(pos)


def _patch(rgb,x,y):
    i,j = round(x),round(y)
    return rgb[j-1:j+2,i-1:i+2].astype(float).mean(axis=(0,1))


def _icon(rgb,x,y,scale):
    # Distinguish the crescent's shadow, the sun's open gaps and the
    # ringed planet's white disc without using category colours.
    pos = ((8,20),(-22,-10),(-16,5),(2,-7),(5,-16),(23,8),(17,17))
    bits = tuple(int(_patch(rgb,x+u*scale,y+v*scale).mean()>145) for u,v in pos)
    return bits


def _colour(rgb,x,y,scale):
    samples = np.array([_patch(rgb,x+48*scale*cos(tau*i/12),y+48*scale*sin(tau*i/12))
                        for i in range(12)])
    distances = np.abs(samples[:,None,:]-COLOURS).max(axis=2)
    choice = distances.mean(axis=0).argmin()
    return TEAMS[choice] if distances[:,choice].max() < 45 else 'mixed'


def _number(rgb,x,y,n=2,scale=1):
    total = 0
    for i in range(n):
        centre = x+50*scale*(i-(n-1)/2)
        bits = ''.join('1' if _patch(rgb,centre+scale*u,y+scale*v).mean()>110 else '0'
                       for u,v in SEGS)
        if bits not in DIGITS:
            return None
        total = 10*total + DIGITS.index(bits)
    return total


def measure(f,b,rgb):
    progress,sort = (_phase(f,b[k]) for k in ('update','reorder'))
    # A changed axis can misrepresent correct endpoint values.
    for tick in range(0,101,20):
        label = _number(rgb,216+14*tick,274,len(str(tick)),.45)
        require(label==tick, f'axis {tick} reads {label} at F{f}')
    readings = []
    for k,team in enumerate(TEAMS):
        v0,v1 = b['points'][team]
        value = (1-progress)*v0 + progress*v1
        tx = 216+14*value
        ty = (390+194*sort,584-194*sort,778)[k]
        x,y = _centre(rgb,tx,ty,f)
        drift = hypot(tx-x,ty-y)
        require(drift <= 1.6, f'{team} scale or rank drift at F{f}: {drift:.2f} px')
        require(_icon(rgb,x,y,1)==ICONS[team], f'{team} emblem mismatch at F{f}')
        key = 124+k*397
        require(_icon(rgb,key,972,38/54)==ICONS[team] and
                _colour(rgb,key,972,38/54)==team, f'{team} legend mismatch at F{f}')
        score = _number(rgb,x+115,y)
        require(score is not None and abs(score-value) <= .5000001,
                f'{team} digits disagree at F{f}: {score} vs {value:.3f}')
        readings.append((score,_colour(rgb,x,y,1),drift,x,y))
    return readings


def summarize(b,probes):
    require(len(probes)==b['frames'], 'incomplete score run')
    defects = [(f,team,col) for f,row in enumerate(probes)
               for team,(_,col,*_) in zip(TEAMS,row) if team!=col]
    if defects:
        # A generic colour error must not accidentally certify the control.
        lo = sum(b['reorder'])//2+1
        swapped = [(f,t,c) for f in range(lo,lo+18) for t,c in
                   [('sun','moon'),('moon','sun')]]
        prefix = 'exact leader swap' if defects == swapped else 'team colour reassigned'
        raise ValueError(f'{prefix}: {len(defects)} badge errors; '
                         f'frames={len(set(f for f,_,_ in defects))}; '
                         f'first={defects[0]}; last={defects[-1]}; '
                         f'bookends intact={not any(f in (0,len(probes)-1) for f,_,_ in defects)}')
    distances = [hypot(row[0][3]-row[1][3],row[0][4]-row[1][4]) for row in probes]
    a,z = b['reorder']
    return dict(verified_badges=len(probes)*3, verified_legend_keys=len(probes)*3,
                verified_score_digits=len(probes)*6, verified_axis_ticks=len(probes)*6,
                colour_mismatches=0,
                opening_points={t:item[0] for t,item in zip(TEAMS,probes[0])},
                closing_points={t:item[0] for t,item in zip(TEAMS,probes[-1])},
                rank_change_frames=z-a+1, final_order=[t for t,x in
                    sorted(zip(TEAMS,probes[-1]),key=lambda p:p[1][4])],
                minimum_passing_distance_px=round(min(distances[a:z+1]),2),
                worst_position_error_px=round(max(v[2] for row in probes for v in row),3),
                position_limit_px=1.6, score_rounding_limit_points=.5)


def keyframes(b):
    a,c = b['update']
    d,z = b['reorder']
    return [0,(a+c)//2,c,d+(z-d)//4,(d+z)//2,d+3*(z-d)//4,z,b['frames']-1]


def fault(b):
    # Swap the high-chroma red and blue inks after the leaders pass, but
    # leave the letters, plot geometry, bottom legend and both bookends alone.
    start = sum(b['reorder'])//2+1
    end = start+17
    mask = 'gt(Y,310)*lt(Y,680)*gt(abs(r(X,Y)-b(X,Y)),90)'
    graph = ("format=gbrp,geq="
             f"r='if({mask},b(X,Y),r(X,Y))':g='g(X,Y)':"
             f"b='if({mask},r(X,Y),b(X,Y))':"
             f"enable='between(n,{start},{end})',"
             "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,"
             "setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709")
    args = ['-vf',graph,'-c:v','libx264','-threads','3','-preset','veryfast',
            '-crf','15','-pix_fmt','yuv420p']
    return f'swap the leaders’ inks during F{start}–{end}', 'exact leader swap', args


ICONS = {
    'sun': (0,0,0,1,0,0,1),
    'moon': (1,1,1,0,0,0,1),
    'ring': (0,0,1,1,1,0,0),
}
