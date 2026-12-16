"""Separate a two-link sleeve screen from a decoded, two-sided handoff test."""
from math import dist
import numpy as np

from lab.core import require

FORMAT = (1920, 1080, 300, False)
EXTRA_INPUTS = ('tools/fireside_pair.py',)


def validate(b):
    for field,low,high in [('take',113,130),('let_go',170,187)]:
        value = b.get(field)
        require(type(value) is int and low<=value<=high, f'invalid {field}')


def keyframes(b):
    t,r = b['take'],b['let_go']
    return [0,t-47,t,150,r,r+25,243,299]


def _box(mask,x,y,w,h,area,what,f):
    # Ignore isolated chroma flecks, never an entire missing edge.
    rows = np.flatnonzero(mask.sum(axis=1)>=5)
    cols = np.flatnonzero(mask.sum(axis=0)>=5)
    require(len(rows) and len(cols) and abs(np.ptp(rows)-h)<=4
            and abs(np.ptp(cols)-w)<=4 and area[0]<=int(mask.sum())<=area[1],
            f'{what} missing or ambiguous at F{f}')
    return float(x+(cols[0]+cols[-1])/2),float(y+(rows[0]+rows[-1])/2)


def _stud(rgb,left,top,right,bottom,radius,f):
    r,g,b = rgb[top:bottom,left:right].transpose(2,0,1)
    area = (540,820) if radius==16 else (930,1380)
    return _box((r<111)&(g>205)&(b>180),left,top,2*radius,2*radius,area,'sleeve patch',f)


def _palm(rgb,i,f):
    left = 520 if i==0 else 895
    r,g,b = rgb[632:921,left:left+505].transpose(2,0,1)
    mask = ((r>225)&(g>182)&(g<236)&(b<91) if i==0
            else (r>193)&(g>120)&(g<186)&(b>220))
    x,_ = _box(mask,left,632,110,57,(4850,6250),'palm',f)
    mid = round(x)-left
    # Forty-one adjacent vertical sections under each palm, not one marker.
    strip = mask[:,mid-20:mid+21]
    require(strip.any(axis=0).all(), f'incomplete mitten at F{f}')
    # Chroma subsampling can erode a colour boundary by two pixels. Refine
    # each edge on luma within four rows of its own measured colour support.
    seed = 632+strip.argmax(axis=0)
    ys = seed[None,:]+np.arange(-4,2)[:,None]
    patch = rgb[ys,round(x)+np.arange(-20,21)]
    hi = patch @ np.array([.2126,.7152,.0722]) > 125
    require(hi.any(axis=0).all(), f'missing mitten edge at F{f}')
    return x,seed-4+hi.argmax(axis=0)


def measure(f,b,rgb):
    r,g,blue = rgb[574:741,533:1387].transpose(2,0,1)
    lip = (r>205)&(g<82)&(blue<73)
    x,y = _box(lip,533,574,276,24,(5800,6950),'tray',f)
    # The cup itself must follow the tray. Recover the cream snowflake on
    # the amber glaze, not the handle or a registration mark in the margin.
    u,v = round(x),round(y)-115
    r,g,blue = rgb[v-56:v+57,u-56:u+57].transpose(2,0,1)
    centre = _box((r>229)&(g>205)&(blue>155),u-56,v-56,97,86,(2350,3630),'cup',f)
    require(dist((x,y-115),centre)<2.3, f'cup separated from tray at F{f}')
    tracks = []
    for i,side in enumerate((-1,1)):
        sx = 960+496*side
        shoulder = _stud(rgb,sx-28,614,sx+29,671,16,f)
        lo = 244 if i==0 else 1096
        elbow = _stud(rgb,lo,687,lo+580,950,21,f)
        hx,top = _palm(rgb,i,f)
        # Use the observed palm columns to look for the real tray above them.
        # A missing edge is never counted as a successful grip.
        m = round(hx)-533
        section = lip[:,m-20:m+21]
        gaps = None
        if section.shape[1]==41 and section.any(axis=0).all():
            gaps = top-(741-section[::-1].argmax(axis=0))
        tracks.append((shoulder,elbow,(hx,float(np.median(top))),gaps))
    return (x,y),tracks


def poses(rows):
    """A 2-D sleeve screen only. It has no access to the tray or gap values."""
    worst = [0.,0.]
    elbows = [[],[]]
    palms = [[],[]]
    for f,(_,tracks) in enumerate(rows):
        for i,(shoulder,elbow,palm,_) in enumerate(tracks):
            side = (-1,1)[i]
            wrist = (palm[0]+side*50,palm[1]+42)
            require(dist(shoulder,(960+side*496,642))<1.8 and elbow[1]>shoulder[1],
                    f'sleeve anchor mismatch at F{f}')
            for j,length in enumerate((dist(shoulder,elbow),dist(elbow,wrist))):
                worst[j] = max(worst[j],abs(length-237))
                require(abs(length-237)<3, f'arm span mismatch at F{f}')
            elbows[i].append(elbow)
            palms[i].append(palm)
    def track(pts):
        return dict(x_span_px=float(np.ptp([p[0] for p in pts])),
                    max_step_px=round(max(dist(a,b) for a,b in zip(pts,pts[1:])),3))
    stats = [track(t) for t in elbows+palms]
    require(all(q['x_span_px']>165 and q['max_step_px']<13 for q in stats),
            'frozen or discontinuous sleeve')
    return dict(arm_pairs=len(rows),length_checks=len(rows)*4,
                peak_link_error_px=[round(v,3) for v in worst],elbows=stats[:2],palms=stats[2:])


def support(b,rows):
    counts = [0,0,0]
    contacts = [0,0]
    worst_x,worst_gap = 0.,0.
    for f,((x,y),tracks) in enumerate(rows):
        expected = (f<=b['let_go'],f>=b['take'])
        counts[int(expected[1])+int(not expected[0])] += 1
        for i,(_,_,(hx,hy),gaps) in enumerate(tracks):
            dx = abs(hx-x-(-70,70)[i])
            who = ('giver','receiver')[i]
            if expected[i]:
                require(gaps is not None, f'unobserved {who} support at F{f}')
                gap = float(np.median(gaps))
                require(abs(gap)<=2 and abs(gaps).max()<=2,
                        f'{who} gap at F{f}: {gap:.1f} px')
                require(dx<=1.5, f'{who} slip at F{f}: {dx:.1f} px')
                worst_gap,worst_x = max(worst_gap,abs(gap)),max(worst_x,dx)
                contacts[i]+=1
            else:
                # The inactive palm must have cleared the tray, including
                # the individual frames immediately before take and after let-go.
                require(hy-(y+12)>1.5 and (gaps is None or np.median(gaps)>1),
                        f'unplanned {who} contact at F{f}')
    t,r = b['take'],b['let_go']
    travel = [rows[j][0][0]-rows[i][0][0] for i,j in [(0,t),(t,r),(r,len(rows)-1)]]
    require(max(abs(dx-target) for dx,target in zip(travel,(182,108,182)))<=1.5,
            'missing solo or shared carry')
    return dict(giver_only=counts[0],both=counts[1],receiver_only=counts[2],
                shared_range=[t,r],supports_per_hand=contacts,
                measured_edge_sections=sum(contacts)*41,travel_by_phase_px=travel,
                max_median_gap_px=worst_gap,max_lateral_error_px=worst_x)


def summarize(b,rows):
    require(len(rows)==b['frames'],'incomplete handoff')
    arms = poses(rows)
    contact = support(b,rows)
    path = [xy for xy,_ in rows]
    require(dist(path[0],(724,696))<1.5 and dist(path[-1],(1196,696))<1.5 and
            dist(path[150],(960,660))<1.5, 'wrong tray anchor')
    peak = max(dist(a,z) for a,z in zip(path,path[1:]))
    require(peak<7 and min(z[0]-a[0] for a,z in zip(path,path[1:]))>=-1,
            'tray reversed or jumped')
    return dict(sleeves=arms,contact=contact,peak_tray_step_px=round(peak,3),
                cup_and_tray_pairs=len(rows))


def control(sideways=False):
    # At this beat both palms are at y=672. Move the cocoa, not either actor.
    # Use an even patch on the 4:2:0 grid, stopping immediately above the palms.
    crop = '356:500:772:172' if sideways else '376:460:772:212'
    graph = (f'[0:v]split[plate][src];[src]crop={crop},'
             f'pad=376:500:{20 if sideways else 0}:0:color=0x172d53[tray];'
             '[plate][tray]overlay=x=772:y=172:enable=between(n\\,146\\,153):format=yuv420,'
             'setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709')
    action,problem = ('slide 20 px right','slip') if sideways else ('lift 40 px','gap')
    return (f'{action} at F146-153, keep both palms in place',
            f'giver {problem} at F146:', ['-filter_complex_threads','3','-filter_complex',graph,
            '-c:v','libx264','-preset','veryfast','-threads','3','-qp','0','-pix_fmt','yuv420p'])


def fault(b):
    return control()
