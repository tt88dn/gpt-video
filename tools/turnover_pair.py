"""Adversarial edits to the encoded scoreboard. Run with the stock linkage."""
import hashlib
from pathlib import Path
import subprocess as sp
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from lab.__main__ import audit, write_receipt
from lab.cases.turnover import LIMITS, analyse, measure, mutate, summarize, travel
from lab.challenges import challenge
from lab.core import ROOT, checked, load, media_command, render, require, sha
from lab.quality import inspect_streams, verify

LEAD = list(range(54,85))
TESTS = {
    'lead': ('hundreds_px F54:', LEAD),
    'borrow': ('units_px F225:', [225]),
    'crank': ('angle_deg F225:', [225]),
    'glyph': ('wrong_digit F0:', [0]),
    'stamp': ('unknown: incomplete or contradictory index F0', [0]),
    'pin': ('unknown: hidden or ambiguous pin F0', [0]),
    'lamp': ('unknown: lamp F0', [0]),
    'cover': ('unknown: obscured or unrecognised numeral F0', [0]),
}


def scan(b, path, keep):
    """Keep measuring after a miss. Never fill in an unobservable frame."""
    inspect_streams(b, path)
    hashes, outside, rows, images, missing = [], [], [], {}, {}
    args = media_command('-i',path,'-pix_fmt','rgb24','-fps_mode','passthrough','-f','rawvideo','-')
    with sp.Popen(args,stdout=sp.PIPE) as proc:
        try:
            for f in range(300):
                raw = proc.stdout.read(1920*1080*3)
                require(len(raw)==1920*1080*3, f'short read F{f}')
                hashes.append(hashlib.sha256(raw).digest())
                rgb = np.frombuffer(raw,np.uint8).reshape(1080,1920,3)
                if f in keep:
                    images[f] = rgb
                if f in LEAD:
                    copy = rgb.copy()
                    copy[384:704,344:584] = 0
                    outside.append(hashlib.sha256(copy).digest())
                try:
                    rows.append(measure(f,b,rgb))
                except ValueError as exc:
                    require(str(exc).startswith('unknown:'),str(exc))
                    missing[f] = str(exc)
            require(not proc.stdout.read(1) and proc.wait()==0,'bad decode')
        finally:
            if proc.poll() is None:
                proc.kill()
    require(len(set(hashes))==300,'unexpected repeated frame')
    result = dict(media_sha256=sha(path),unique_rgb_frames=len(hashes))
    if missing:
        result.update(status='unknown',unknown_frames=list(missing),reason=next(iter(missing.values())))
        return result,hashes,outside,images,None
    data = np.array(rows)
    try:
        summarize(b,data)
        result['status'] = 'pass'
    except ValueError as exc:
        require(not str(exc).startswith('unknown:'),str(exc))
        result.update(status='reject',reason=str(exc))
    errors = analyse(b,data)
    result.update(travel=travel(data),
                  misses={k:np.flatnonzero(v>LIMITS[k]).tolist() for k,v in errors.items()},
                  maxima={k:round(float(v.max()),6) for k,v in errors.items()})
    return result,hashes,outside,images,data


def isolate(mode, row, p, q):
    if mode in ('lead','borrow'):
        column,metric,delta = (5,'hundreds_px',12) if mode=='lead' else (7,'units_px',1)
        frames = TESTS[mode][1]
        intended = p.copy()
        intended[frames,column] = p[np.array(frames)+delta,column]
        require(np.array_equal(q,intended),f'{mode}: not an isolated wheel advance')
        require(row['misses'][metric]==frames,'miss interval')
        for key in ('centres_at_0_150_299','total_abs_travel_px'):
            require(row['travel'][key]==travel(p)[key],key)
        row.update(unchanged_crank_and_other_wheels=300,advance_frames=delta)
        f = frames[int(np.argmax(np.abs(p[frames,column]-q[frames,column])))]
        row.update(peak_frame=f,original_px=p[f,5:8].astype(int).tolist(),
                   altered_px=q[f,5:8].astype(int).tolist())
    elif mode=='glyph':
        require(np.array_equal(p[:,:8],q[:,:8]) and q[0,8:].tolist()==[1,1,0]
                and row['misses']['wrong_digit']==[0],'not a glyph-only edit')
        row.update(unchanged_crank_and_indices=300)
    elif mode=='crank':
        require(np.array_equal(p[:,4:],q[:,4:]) and row['misses']['angle_deg']==[225]
                and row['misses']['engagement_px']==[225],'not a crank-only edit')
        row.update(unchanged_print_and_indices=300)
    else:
        require(row['unknown_frames']==[0],'unexpected hidden interval')


def compare(out, before, edits, report):
    navy,cream,gold,green,pink = '#152943','#ffedbd','#ffc061','#7aebc9','#ff9084'
    page = Image.new('RGB',(1584,1120),navy)
    pen = ImageDraw.Draw(page)

    def text(x,y,msg,size,colour=cream):
        pen.text((x,y),msg,font=ImageFont.load_default(size=size),fill=colour,anchor='lt',
                 stroke_width=int(size>=42),stroke_fill=colour)

    def patch(rgb,x,y,w,h):
        page.paste(Image.fromarray(rgb).resize((w,h),Image.Resampling.LANCZOS),(x,y))

    text(42,32,'Turnover    /    The point that never happened',47)
    text(42,107,'Same crank, same stops, same 560 px of travel per wheel. Watch the first digit.',30,gold)
    for i,(label,rgb,colour,offset) in enumerate([
            ('F69   /   In time',before[69],green,'original_px'),
            ('F69   /   Twelve frames early',edits['lead'],pink,'altered_px')]):
        x = 42+764*i
        text(x,178,label,31,colour)
        patch(rgb[298:778,266:1666],x,227,736,252)
        px = '   /   '.join(str(v) for v in report['lead'][offset])
        text(x,504,'Wheel positions:   '+px+' px',27)
    text(42,590,'On the way back, a one-frame slip moves only the units wheel by 22 px.',29,gold)
    samples = [('F225   /   In time',before[225][356:732,864:1184],green),
               ('F225   /   Early',edits['borrow'][356:732,864:1184],pink),
               ('F0   /   Original',before[0][356:732,304:624],green),
               ('F0   /   Wrong print',edits['glyph'][356:732,304:624],pink),
               ('F0   /   Unknown',edits['cover'][356:732,304:624],cream)]
    for i,(title,rgb,colour) in enumerate(samples):
        x = 42+304*i
        patch(rgb,x,658,280,329)
        text(x,1012,title,24,colour)
    text(42,1071,'Decoded crops   /   Frames numbered from zero   /   The covered digit is not a reading.',21)
    page.save(out,quality=93,subsampling=0)


def alternate(b,tmp):
    other = checked(dict(b,coupling='cascade'))
    video = tmp/'cascade.mp4'
    render(other,video)
    good = verify(other,video,tmp/'alternate.jpg')
    try:
        verify(b,video,tmp/'mismatch.jpg')
    except ValueError as exc:
        wrong = str(exc)
        require(wrong.startswith('hundreds_px F66:'),wrong)
    else:
        raise ValueError('cascade passed the locked brief')
    return dict(media_sha256=sha(video),measurements=good['picture']['measurements'],
                rejected_under_original=wrong,negative_control=challenge(other,video))


def run(folder):
    b = load('turnover')
    require(b['coupling']=='together','paired proof starts with the together brief')
    audit('turnover',ROOT/'build',True)
    video = folder/'turnover.mp4'
    base, hashes, outside, before, p = scan(b,video,[0,69,225])
    require(base['status']=='pass','bad original')
    report = dict(original=base,limits=LIMITS,frame_index_origin=0)
    pictures = {}
    with tempfile.TemporaryDirectory(dir=folder) as work:
        tmp = Path(work)
        for mode,(reason,frames) in TESTS.items():
            file = tmp/(mode+'.mp4')
            sp.run(media_command('-i',video,*mutate(b,mode),'-video_track_timescale','60000',
                                 '-movie_timescale','60000',file),check=True)
            sample = 69 if mode=='lead' else frames[0]
            row, checks, mask, shots, q = scan(b,file,[sample])
            changes = [f for f in range(300) if checks[f]!=hashes[f]]
            require(changes==frames,f'{mode}: unexpected edits {changes}')
            require(row.get('reason','').startswith(reason),str(row))
            row['changed_frames'] = changes
            isolate(mode,row,p,q)
            if mode=='lead':
                require(mask==outside,'RGB changes outside hundreds')
                row.update(unchanged_outside_hundreds=300)
                report['trace'] = dict(columns=['hub_x','hub_y','pin_x','pin_y','plus',
                                                'hundreds','tens','units','early_hundreds'],
                                       units='Rows from F0. Crank xy in px relative to dial centre, '
                                             'rounded to 0.00001. Last four columns in px.',
                                       rows=np.round(np.column_stack((p[:,:8],q[:,5])),5).tolist())
            report[mode] = row
            pictures[mode] = shots[sample]
            print(mode,row['reason'],flush=True)
        compare(tmp/'comparison.jpg',before,pictures,report)
        report['alternate'] = alternate(b,tmp)
        report['comparison_sha256'] = sha(tmp/'comparison.jpg')
        report['alternate_sheet_sha256'] = sha(tmp/'alternate.jpg')
        write_receipt(tmp/'paired.json',report)
        audit('turnover',ROOT/'build',True)
        require(sha(video)==base['media_sha256'],'master changed')
        for name in ('alternate.jpg','comparison.jpg','paired.json'):
            (tmp/name).replace(folder/name)
    print('Turnover: paired checks and alternate confirmed',flush=True)


if __name__=='__main__':
    run(ROOT/'build/turnover')
