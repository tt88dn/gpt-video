"""Compare two approved depth briefs and lossless edits of the delivered master."""
from hashlib import sha256
from pathlib import Path
import subprocess as sp
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from lab.__main__ import audit, write_receipt
from lab.cases import twinrise as gate
from lab.challenges import challenge
from lab.core import ROOT, checked, load, media_command, render, require, sha
from lab.quality import inspect_streams, verify

TESTS = {
    'swap': ('star_disparity F148:',list(range(148,153))),
    'blink': ('star_disparity F185:',[185]),
    'cover': ('unknown: missing emblem F150',[150]),
    'duplicate': ('unknown: duplicate emblem F150',[150]),
    'screw': ('unknown: screen screw count F150',[150])
}


def scan(b,path,keep):
    """Continue past the first fault; do not let an erasure become a signed depth."""
    inspect_streams(b,path)
    probes,hidden,frames,hashes = [],{},{},[]
    cmd = media_command('-i',path,'-pix_fmt','rgb24','-fps_mode','passthrough','-f','rawvideo','-')
    with sp.Popen(cmd,stdout=sp.PIPE) as proc:
        try:
            for f in range(300):
                raw = proc.stdout.read(1920*1080*3)
                require(len(raw)==1920*1080*3,f'partial frame {f}')
                hashes.append(sha256(raw).digest())
                rgb = np.frombuffer(raw,dtype=np.uint8).reshape(1080,1920,3)
                if f in keep:
                    frames[f] = rgb
                try:
                    probes.append(gate.measure(f,b,rgb))
                except ValueError as exc:
                    require(str(exc).startswith('unknown:'),str(exc))
                    hidden[f] = str(exc)
        finally:
            if len(hashes)<300:
                proc.kill()
        require(not proc.stdout.read(1) and proc.wait()==0,'unreliable decode')
    require(len(set(hashes))==300,'repeated RGB frame')
    row = dict(media_sha256=sha(path),unique_rgb_frames=300)
    trace = None
    if hidden:
        row.update(status='unknown',unknown_frames=list(hidden),reason=next(iter(hidden.values())))
    else:
        trace = np.array(probes,dtype=int)
        try:
            gate.summarize(b,trace)
            row.update(status='pass')
        except ValueError as exc:
            require(str(exc).startswith('star_disparity '),str(exc))
            bad = np.flatnonzero(trace[:,4]-trace[:,6]!=(24 if b['star']=='near' else -24))
            row.update(status='reject',reason=str(exc),wrong_sign_frames=bad.tolist())
    return row,trace,frames,hashes


def compare_tracks(near,other,expected):
    """Both origins, both Y coordinates, ring and unsigned star geometry must agree."""
    require(np.array_equal(near[:,[0,1,2,3,5,7,8,9,10,11]],other[:,[0,1,2,3,5,7,8,9,10,11]]),
            'registration, vertical alignment or ring moved')
    require(np.all(near[:,4]+near[:,6]==other[:,4]+other[:,6]),'star midpoint changed')
    d = other[:,4]-other[:,6]
    require(np.all(abs(d)==24) and np.flatnonzero(d<0).tolist()==expected,'wrong disparity change')
    return dict(same_registered_midpoint_frames=300,same_vertical_alignment_frames=300,
                same_absolute_disparity_frames=300,same_stud_spans_frames=300,
                same_ring_positions_frames=300,reversed_frames=expected)


def exchanged(original,edited,frames):
    """Prove pixel permutation, not just the direction of the two decoded marks."""
    w,h,x1,y1,x2,y2 = gate.WINDOW
    left = np.s_[y1:y1+h,x1:x1+w]
    right = np.s_[y2:y2+h,x2:x2+w]
    counts = []
    for f in frames:
        expected = original[f].copy()
        expected[left] = original[f][right]
        expected[right] = original[f][left]
        require(np.array_equal(edited[f],expected),f'not an exact registered exchange at F{f}')
        counts.append(int(np.count_nonzero((edited[f]!=original[f]).any(axis=2))))
    return dict(window_wh_x1y1_x2y2=list(gate.WINDOW),changed_pixel_counts=counts,
                exact_rgb_crop_exchange=True,unchanged_rgb_outside_windows_frames=300)


def compare(out,frames,edits,trace,swapped):
    bg,ink,cream,rose,cyan,gold = '#10213a','#1a3153','#fff2d6','#ff9270','#85e1ce','#f9c774'
    page = Image.new('RGB',(1580,1180),bg)
    d = ImageDraw.Draw(page)
    def text(x,y,s,n,c=cream):
        d.text((x,y),s,fill=c,font=ImageFont.load_default(size=n),anchor='lt',
               stroke_width=int(n>=40),stroke_fill=c)
    def crop(im,x,y,w,h,ratio=1):
        region = Image.fromarray(im)
        page.paste(region.resize((w*ratio,h*ratio),Image.Resampling.LANCZOS),(x,y))
    text(40,34,'Twinrise     /     A depth reversal in five frames',46)
    text(40,102,'F150     Align the four corner screws first. The dashed line marks x = 480 in each registered view.',27,gold)
    for j,(name,im,row,c) in enumerate([('Original',frames[150],trace[150],cyan),
                                         ('Views exchanged',edits['swap'][150],swapped[150],rose)]):
        x = 40+760*j
        d.rounded_rectangle((x,158,x+739,804),18,ink)
        text(x+24,184,name,32,c)
        text(x+461,184,'L - R  =  %+d px'%(row[4]-row[6]),29,c)
        for eye,label in enumerate(('Left','Right')):
            u = x+22+354*eye
            dx,dy = row[2*eye:2*eye+2]
            sx,sy = eye*960+dx+480,dy+280
            crop(im[sy-150:sy+186,sx-168:sx+168],u,244,336,336)
            for y in range(248,576,14):
                d.line((u+168,y,u+168,y+6),gold,2)
            text(u+24,601,label+'    x = '+str(row[4+2*eye]),26,c)
            crop(im[sy-32:sy+32,sx-84:sx+84],u,653,168,64,2)
            for y in range(657,777,14):
                d.line((u+168,y,u+168,y+6),gold,2)
    text(40,838,'Same midpoint, size and vertical alignment. The ring balloon stays at -16 px.',27,cream)
    text(40,897,'No depth verdict without all the marks',29,gold)
    for i,(tag,x,y,message) in enumerate([('cover',476,284,'Star covered'),
                                          ('duplicate',476,284,'Two rings in one view'),
                                          ('screw',60,58,'Corner screw hidden')]):
        u = 40+505*i
        crop(edits[tag][150][y-56:y+56,x-56:x+56],u,963,112,112)
        text(u+134,982,message,24)
        text(u+134,1026,'Unknown',23,rose)
    text(40,1120,'Decoded crops   /   F148 to F152 only   /   Pixel offsets relative to the frame, not physical distances.',22,gold)
    page.save(out,quality=93,subsampling=0)


def run(folder):
    b = load('twinrise')
    require(b['star']=='near','paired study expects near')
    audit('twinrise',ROOT/'build',True)
    video = folder/'twinrise.mp4'
    base,trace,before,hashes = scan(b,video,[148,149,150,151,152,185])
    require(base['status']=='pass','invalid original')
    report = dict(original=base,frame_index_origin=0,
                  trace=dict(columns=['screen_lx','screen_ly','screen_rx','screen_ry',
                                      'star_lx','star_ly','star_rx','star_ry',
                                      'ring_lx','ring_ly','ring_rx','ring_ry'],
                             units='Panel offsets then registered centres in pixels. F0 first.',
                             rows=trace[:,:12].tolist()))
    with tempfile.TemporaryDirectory(dir=folder) as work:
        tmp = Path(work)
        other = checked(dict(b,star='far'))
        alt = tmp/'alternate.mp4'
        render(other,alt)
        result = verify(other,alt,tmp/'alternate.jpg')
        reverse,far,_,_ = scan(other,alt,[])
        require(reverse['status']=='pass','invalid far render')
        reverse.update(compare_tracks(trace,far,list(range(300))))
        try:
            verify(b,alt,tmp/'mismatch.jpg')
        except ValueError as exc:
            mismatch = str(exc)
            require(mismatch.startswith('star_disparity F0:'),mismatch)
        else:
            raise ValueError('far render cleared the near brief')
        reverse.update(measurements=result['picture']['measurements'],rejected_under_original=mismatch,
                       negative_control=challenge(other,alt))
        report['alternate'] = reverse
        print('Far profile checked against both briefs',flush=True)
        edits = {}
        for mode,(reason,expected) in TESTS.items():
            file = tmp/(mode+'.mp4')
            sp.run(media_command('-i',video,*gate.mutate(b,mode),'-video_track_timescale','60000',
                                 '-movie_timescale','60000',file),check=True)
            row,bad,images,checks = scan(b,file,expected)
            row['changed_frames'] = [f for f in range(300) if checks[f]!=hashes[f]]
            require(row['changed_frames']==expected and row.get('reason','').startswith(reason),str(row))
            if mode in ('swap','blink'):
                require(row.get('wrong_sign_frames')==expected,'wrong error interval')
                row.update(compare_tracks(trace,bad,expected))
                row.update(exchanged(before,images,expected))
                row['star_xy_l_r'] = bad[expected,4:8].tolist()
                if mode=='swap':
                    swapped = bad
            else:
                require(row.get('unknown_frames')==expected,'wrong uncertainty interval')
            edits[mode] = images
            report[mode] = row
            print(mode,row['reason'],flush=True)
        compare(tmp/'comparison.jpg',before,edits,trace,swapped)
        report['comparison_sha256'] = sha(tmp/'comparison.jpg')
        report['alternate_sheet_sha256'] = sha(tmp/'alternate.jpg')
        write_receipt(tmp/'paired.json',report)
        audit('twinrise',ROOT/'build',True)
        require(sha(video)==base['media_sha256'],'master changed')
        for name in ('alternate.jpg','comparison.jpg','paired.json'):
            (tmp/name).replace(folder/name)
    print('Twinrise: both depth briefs and all controls confirmed',flush=True)


if __name__=='__main__':
    run(ROOT/'build/twinrise')
