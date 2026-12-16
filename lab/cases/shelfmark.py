"""Observe pointer, target, action glyph and shelf numeral as separate channels."""
import numpy as np

from lab.core import require

FORMAT = (1920, 1080, 360, False)


def validate(b):
    for key,lo,hi in (('press',84,132),('hold',8,18),('pending',48,90),('landing_x',1580,1680)):
        require(type(b.get(key)) is int and lo <= b[key] <= hi,
                f'{key} must be an integer in [{lo}, {hi}]')


def _pointer(rgb,f):
    r,g,b = rgb[180:1010,1372:1876].transpose(2,0,1)
    yellow = (r>214)&(g>193)&(b<90)
    pink = (r>211)&(g<95)&(b>102)&(b<186)
    ny,npink = int(yellow.sum()),int(pink.sum())
    down = npink>ny
    require((1650<npink<2200 and ny<90) if down else (2450<ny<3150 and npink<90),
            f'pointer missing or ambiguous at F{f}')
    y,x = np.nonzero(pink if down else yellow)
    # The first well-supported row and column of the fill locate the tip.
    # A lone compression speck must not pull a click across the screen.
    rows = np.flatnonzero(np.bincount(y)>=4)
    cols = np.flatnonzero(np.bincount(x)>=4)
    w,h = (52,69) if down else (64,84)
    require(abs(np.ptp(rows)-h)<=8 and abs(np.ptp(cols)-w)<=8 and
            np.count_nonzero((x<cols[0]+9)&(y<rows[0]+9))>29,
            f'arrow silhouette missing at F{f}')
    return complex(1372+cols[0]-1,180+rows[0]-3),down


def _pattern(mask,yes,no):
    def filled(x,y):
        return mask[y-1:y+2,x-1:x+2].sum()>=6
    return all(filled(x,y) for x,y in yes) and not any(filled(x,y) for x,y in no)


def _count(rgb,f):
    # Distinguish the hole and rim of a zero from the stem and flag of a one.
    # A green badge by itself is not a saved print.
    badge = rgb[100:172,1682:1754]
    dark = badge.max(axis=2)<125
    light = badge.min(axis=2)>192
    zero = _pattern(dark,[(25,35),(46,35),(35,19),(35,51)],[(35,35)])
    one = _pattern(light,[(39,19),(39,35),(39,51),(30,23)],[(25,35),(46,35),(29,51)])
    require(zero!=one, f'unreadable shelf count at F{f}')
    return int(one)


def _action(rgb,f):
    r,g,b = rgb[600:824,910:1810].transpose(2,0,1)
    masks = {'add':(r<128)&(g<100)&(b>150),
             'pending':(r>220)&(g>128)&(g<191)&(b<108),
             'saved':(r<70)&(g>92)&(g<150)&(b>75)&(b<140)}
    active = [k for k,m in masks.items() if m.sum()>81000]
    require(len(active)==1, f'ambiguous button at F{f}')
    mode = active[0]
    mask = masks[mode]
    rows = np.flatnonzero(mask.sum(axis=1)>350)
    cols = np.flatnonzero(mask.sum(axis=0)>55)
    require(len(rows)>0 and len(cols)>0 and abs(np.ptp(rows)-146)<4 and
            abs(np.ptp(cols)-758)<4, f'wrong button bounds at F{f}')
    left,right = int(cols[0])+910,int(cols[-1])+910
    top,bottom = int(rows[0])+600,int(rows[-1])+600
    glyph = rgb[top+33:top+113,left+45:left+125]
    pale = glyph.min(axis=2)>195
    dark = glyph.max(axis=2)<113
    if mode=='add':
        ok = _pattern(pale,[(40,21),(40,59),(21,40),(59,40)],[(20,20),(60,60)])
    elif mode=='pending':
        ok = _pattern(dark,[(40,18),(40,62),(27,27),(53,53),(27,53),(53,27),(40,40)],
                      [(22,40),(40,51)])
    else:
        ok = _pattern(pale,[(19,42),(33,57),(49,43),(64,26)],[(40,19),(60,59)])
    require(ok, f'wrong {mode} icon at F{f}')
    return mode,(left,top,right,bottom)


def measure(f,b,rgb):
    tip,down = _pointer(rgb,f)
    mode,box = _action(rgb,f)
    fill = 0
    if mode=='pending':
        left,top = box[:2]
        line = rgb[top+125,left+48:left+548].max(axis=1)<112
        fill = int(line.sum())
        require(fill>=10 and line[:fill-2].all() and not line[fill+2:].any(),
                f'broken progress bar at F{f}')
    return dict(tip=tip,down=down,mode=mode,box=box,count=_count(rgb,f),fill=fill)


def summarize(b,probes):
    require(len(probes)==b['frames'], 'incomplete UI sequence')
    held = [i for i,p in enumerate(probes) if p['down']]
    require(held and held==list(range(held[0],held[-1]+1)) and held[-1]<len(probes)-1,
            'expected one complete press and release')
    down,up = held[0],held[-1]+1
    require(down==b['press'] and len(held)==b['hold'], 'wrong pointer timing')
    end = up+b['pending']
    margins,errors,button,counts = [],[],[],[]
    for i,p in enumerate(probes):
        x,y = p['tip'].real,p['tip'].imag
        left,top,right,bottom = p['box']
        if down-1<=i<=up:
            margin = min(x-left,right-x,y-top,bottom-y)
            require(margin>=30, f'pointer outside safe target at F{i}')
            margins.append(margin)
            errors.append(abs(p['tip']-complex(b['landing_x'],722)))
            require(errors[-1]<3, f'wrong landing at F{i}')
        require(abs(top-(650 if p['down'] else 642))<=2, f'button travel mismatch at F{i}')
        expected = 'add' if i<up else 'pending' if i<end else 'saved'
        require(p['mode']==expected, f'expected {expected} button at F{i}, saw {p["mode"]}')
        if expected=='pending':
            goal = 8+492*(i-up+1)/b['pending']
            require(abs(p['fill']-goal)<3, f'wrong progress at F{i}')
        button.append(p['mode'])
        counts.append(p['count'])
    fills = [p['fill'] for p in probes[up:end]]
    intervals = [z-a for a,z in zip(fills,fills[1:])]
    require(min(intervals)>0 and abs(fills[-1]-500)<3, 'pending bar did not advance')
    jumps = [abs(a['tip']-z['tip']) for a,z in zip(probes,probes[1:])]
    require(max(jumps)<16,'pointer jump')
    require(counts[end:]==[1]*(len(counts)-end), 'missing or late shelf confirmation')
    early = [i for i in range(end) if counts[i]]
    if early:
        why = ('pre-click shelf success' if early==list(range(down-12,down))
               else 'premature shelf count')
        raise ValueError(f'{why}: F{early[0]}–{early[-1]} ({len(early)} frames); '
                         f'press F{down}, release F{up}, pending intact, final count {counts[-1]}')
    return dict(press_frame=down,release_frame=up,click_span_with_hover_and_release=len(margins),
                min_target_inset_px=round(min(margins),2),max_landing_error_px=round(max(errors),2),
                max_pointer_step_px=round(max(jumps),2),pending_frames=button.count('pending'),
                progress_intervals_checked=len(intervals),min_progress_step_px=min(intervals),
                first_check_frame=button.index('saved'),first_count_one_frame=counts.index(1),
                saved_frames=counts.count(1),count_frames_checked=len(counts),
                release_to_success_ms=round(1000*(counts.index(1)-up)/b['fps'],3))


def keyframes(b):
    down = b['press']
    up = down+b['hold']
    end = up+b['pending']
    return [0,down-6,down,up,up+b['pending']//2,end-1,end,b['frames']-1]


def fault(b):
    # Replay just the real final badge, never a synthetic block of green.
    # Lossless AVC keeps all unaffected YUV samples unchanged.
    start = b['press']-12
    last = b['press']-1
    graph = ('[0:v]split[main][copy];'
             f'[copy]trim=start_frame={b["frames"]-1},crop=116:108:1660:82,setpts=PTS-STARTPTS[one];'
             f"[main][one]overlay=1660:82:enable='between(n,{start},{last})'")
    return (f'show the final shelf count at F{start}–{last} before the press',
            'pre-click shelf success',
            ['-filter_complex_threads','2','-filter_complex',graph,'-c:v','libx264',
             '-threads','3','-preset','veryfast','-crf','0','-pix_fmt','yuv420p'])
