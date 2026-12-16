"""Verify both complete gel orders and try to slip a small local change past the gate."""
from pathlib import Path
import subprocess as sp
import tempfile
from hashlib import sha256

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from lab.__main__ import audit, write_receipt
from lab.cases import tintango as gate
from lab.core import ROOT, checked, load, media_command, render, require, sha
from lab.challenges import challenge
from lab.quality import inspect_streams, verify

TESTS = {
    'swap': ('wrong_order F73:',list(range(73,78))),
    'blink': ('wrong_order F225:',[225]),
    'haze': ('unknown: unresolved overlap F75',[75]),
    'rim': ('unknown: missing or ambiguous rim F75',[75]),
    'chip': ('unknown: covered reference F75',[75])
}
KEEP = [73,74,75,76,77,225]


def scan(b,path,keep):
    inspect_streams(b,path)
    rows,hidden,frames,digests = [],{}, {},[]
    cmd = media_command('-i',path,'-pix_fmt','rgb24','-fps_mode','passthrough','-f','rawvideo','-')
    with sp.Popen(cmd,stdout=sp.PIPE) as proc:
        try:
            for f in range(300):
                raw = proc.stdout.read(1920*1080*3)
                require(len(raw)==1920*1080*3,f'partial frame {f}')
                digests.append(sha256(raw).digest())
                rgb = np.frombuffer(raw,dtype=np.uint8).reshape(1080,1920,3)
                if f in keep:
                    frames[f] = rgb
                try:
                    rows.append(gate.measure(f,b,rgb))
                except ValueError as exc:
                    require(str(exc).startswith('unknown:'),str(exc))
                    hidden[f] = str(exc)
            require(not proc.stdout.read(1) and proc.wait()==0,'unreliable decode')
        finally:
            if proc.poll() is None:
                proc.kill()
    require(len(set(digests))==300,'unexpected repeated frame')
    row = dict(media_sha256=sha(path),unique_rgb_frames=300)
    trace = None
    if hidden:
        row.update(status='unknown',unknown_frames=list(hidden),reason=next(iter(hidden.values())))
    else:
        trace = np.array(rows)
        try:
            gate.summarize(b,trace)
            row.update(status='pass')
        except ValueError as exc:
            require(str(exc).startswith('wrong_order '),str(exc))
            row.update(status='reject',reason=str(exc),
                       reversed_frames=np.flatnonzero(trace[:,17]).tolist())
    return row,trace,frames,digests


def prove_edit(mode,row,before,after,alternate,trace,bad):
    """Exact RGB equality outside the box; also compare with an actual reverse render."""
    checks = []
    for f in row['changed_frames']:
        x,y = gate.patch_xy(f if mode!='blink' else 75)
        crop = np.s_[y:y+48,x:x+48]
        changes = (after[f]!=before[f]).any(axis=2)
        require(changes.sum()==2304 and changes[crop].all(),'bad patch extent')
        left,top,right,bottom,left2,top2,right2,bottom2,phase = trace[f,:9].astype(int)
        require(max(left,left2)+16<=x and x+48<=min(right,right2)-16 and
                max(top,top2)+16<=y and y+48<=min(bottom,bottom2)-16 and
                11<=(x-phase)%100<=42 and 11<=y%100<=42,'patch touches an edge')
        # No model needed to bound the change to a naive overlap-average reading.
        area = np.s_[max(top,top2)+16:min(bottom,bottom2)-16,
                     max(left,left2)+16:min(right,right2)-16]
        shift = abs(before[f][area].mean(axis=(0,1))-after[f][area].mean(axis=(0,1))).max()
        require(shift<2,'an average would reveal this patch')
        delta = abs(after[f][crop].astype(int)-alternate[f][crop]).max()
        item = dict(frame=f,xy=[x,y],changed_pixels=2304,
                    overlap_mean_channel_shift=round(float(shift),5),
                    max_channel_distance_from_rendered_alternate=int(delta))
        if mode=='haze':
            require(delta>=25,'haze resembles an approved order')
        else:
            require(delta<=7,'colour inconsistent with real opposite order')
            require(np.array_equal(trace[:,:17],bad[:,:17]),'geometry, phase or coverage changed')
            require(row['reversed_frames']==row['changed_frames'],'wrong rejection interval')
            require(bad[f,21]<gate.MIX_TOL,'naive mean check failed')
            item.update(reversed_samples=int(bad[f,17]),mean_residual=round(float(bad[f,21]),4))
        checks.append(item)
    row.update(samples=checks,unchanged_rgb_outside_patch_frames=300)
    if mode!='haze':
        row.update(unchanged_geometry_and_coverage_frames=300,
                   total_reversed_samples=int(bad[:,17].sum()))


def compare(out,master,other,edits):
    bg,cream,rose,cyan,gold = '#24162e','#fff1cf','#ff907a','#89f5e6','#ffcf79'
    page = Image.new('RGB',(1600,1120),bg)
    d = ImageDraw.Draw(page)

    def title(x,y,msg,size,c=cream):
        d.text((x,y),msg,font=ImageFont.load_default(size=size),anchor='lt',fill=c,
               stroke_width=int(size>38),stroke_fill=c)

    def place(im,x,y,w,h):
        page.paste(Image.fromarray(im).resize((w,h),Image.Resampling.LANCZOS),(x,y))

    title(40,32,'Tintango    /    Which colour is in front?',46)
    title(40,102,'F75     Same rims, same checker. Only the two complete mixes are approved.',28,gold)
    for j,(name,im,c) in enumerate([('Coral in front',master[75],rose),
                                    ('Lagoon in front',other[75],cyan)]):
        x = 40+768*j
        place(im[218:870,320:1600],x,162,752,383)
        title(x,568,name,28,c)
    title(40,638,'Inside the crossing    /    48 by 48 pixels change. The mean shifts by less than two levels.',28,gold)
    for j,(name,im,c) in enumerate([('F75    Original',master[75],cream),
                                    ('F73    Swapped',edits['swap'][73],rose),
                                    ('F75    Swapped',edits['swap'][75],rose),
                                    ('F77    Swapped',edits['swap'][77],rose),
                                    ('F75    Unknown',edits['haze'][75],gold)]):
        x = 40+307*j
        place(im[466:626,914:1074],x,707,290,290)
        title(x,1020,name,24,c)
    title(40,1081,'Decoded crops    /    A half-strength change fits neither colour recipe. It is not a pass.',20)
    page.save(out,quality=92,subsampling=0)


def run(folder):
    b = load('tintango')
    require(b['front']=='coral','paired study expects coral in front')
    audit('tintango',ROOT/'build',True)
    video = folder/'tintango.mp4'
    base,trace,before,hashes = scan(b,video,KEEP)
    require(base['status']=='pass','invalid original')
    report = dict(original=base,frame_index_origin=0,
                  trace=dict(columns=['coral_left','lagoon_left','board_phase',
                                      'dark_overlap_count','light_overlap_count','order_errors'],
                             units='Pixels and sample counts. Rows start at F0.',
                             rows=trace[:,[0,4,8,15,16,17]].astype(int).tolist()))
    with tempfile.TemporaryDirectory(dir=folder) as work:
        tmp = Path(work)
        other = checked(dict(b,front='lagoon'))
        alt = tmp/'alternate.mp4'
        render(other,alt)
        result = verify(other,alt,tmp/'alternate.jpg')
        reverse,othertrace,frames,_ = scan(other,alt,KEEP)
        require(reverse['status']=='pass' and np.array_equal(trace[:,:17],othertrace[:,:17]),
                'alternate changed geometry or coverage')
        try:
            verify(b,alt,tmp/'mismatch.jpg')
        except ValueError as exc:
            mismatch = str(exc)
            require(mismatch.startswith('wrong_order F0:'),mismatch)
        else:
            raise ValueError('alternate cleared the original brief')
        reverse.update(measurements=result['picture']['measurements'],rejected_under_original=mismatch,
                       negative_control=challenge(other,alt))
        report['alternate'] = reverse
        print('Lagoon alternative checked under both briefs',flush=True)
        edits = {}
        for mode,(reason,expected) in TESTS.items():
            file = tmp/(mode+'.mp4')
            sp.run(media_command('-i',video,*gate.mutate(b,mode),'-video_track_timescale','60000',
                                 '-movie_timescale','60000',file),check=True)
            row,bad,images,checks = scan(b,file,expected)
            row['changed_frames'] = [f for f in range(300) if checks[f]!=hashes[f]]
            require(row['changed_frames']==expected and row.get('reason','').startswith(reason),str(row))
            if row['status']=='unknown':
                require(row['unknown_frames']==expected,'uncertain interval mismatch')
            if mode in ('swap','blink','haze'):
                prove_edit(mode,row,before,images,frames,trace,bad)
                edits[mode] = images
            report[mode] = row
            print(mode,row['reason'],flush=True)
        compare(tmp/'comparison.jpg',before,frames,edits)
        report['comparison_sha256'] = sha(tmp/'comparison.jpg')
        report['alternate_sheet_sha256'] = sha(tmp/'alternate.jpg')
        write_receipt(tmp/'paired.json',report)
        audit('tintango',ROOT/'build',True)
        require(sha(video)==base['media_sha256'],'master changed')
        for name in ('alternate.jpg','comparison.jpg','paired.json'):
            (tmp/name).replace(folder/name)
    print('Tintango: local colour and uncertainty controls confirmed',flush=True)


if __name__=='__main__':
    run(ROOT/'build/tintango')
