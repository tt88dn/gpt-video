"""Validate two graphic scan orders and isolate exact defects in encoded copies."""
from hashlib import sha256
import subprocess as sp
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from lab.__main__ import audit, write_receipt
from lab.cases import slipstream as gate
from lab.challenges import challenge
from lab.core import ROOT, checked, load, media_command, render, require, sha
from lab.quality import inspect_streams, verify


TESTS = {
    'reverse': ('upper_readout F148:',list(range(148,153))),
    'blink': ('lower_readout F185:',[185]),
    'cover': ('unknown: stripe visibility upper F150',[150]),
    'lamp': ('unknown: lamp pair upper F150',[150]),
    'station': ('unknown: fixed station F150',[150]),
    'stop': ('unknown: motion upper F132',list(range(133,137)))
}


def scan(b,path,keep):
    info = inspect_streams(b,path)
    probes,hidden,images,hashes = [],{},{},[]
    cmd = media_command('-i',path,'-pix_fmt','rgb24','-fps_mode','passthrough','-f','rawvideo','-')
    with sp.Popen(cmd,stdout=sp.PIPE) as proc:
        try:
            for f in range(300):
                raw = proc.stdout.read(1920*1080*3)
                require(len(raw)==1920*1080*3,f'partial F{f}')
                hashes.append(sha256(raw).digest())
                rgb = np.frombuffer(raw,dtype=np.uint8).reshape(1080,1920,3)
                if f in keep:
                    images[f] = rgb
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
    row = dict(media_sha256=sha(path),unique_rgb_frames=300,exact_pts=info['exact_pts'])
    trace = None
    if hidden:
        row.update(status='unknown',unreadable_frames=list(hidden),reason=next(iter(hidden.values())))
    else:
        trace = np.asarray(probes,dtype=float)
        try:
            row.update(status='pass',measurements=gate.summarize(b,trace))
        except ValueError as exc:
            row.update(reason=str(exc))
            if str(exc).startswith('unknown: motion '):
                speed = gate.velocity(trace[:,:,0])
                row.update(status='unknown',unresolved_velocity={
                    name:np.flatnonzero(~np.isfinite(speed[:,k])).tolist() for k,name in enumerate(gate.LANES)})
            else:
                bad = gate.inspect(b,trace)[3]
                row.update(status='reject',wrong_order={
                    name:np.flatnonzero(bad[:,k]).tolist() for k,name in enumerate(gate.LANES)})
    return row,trace,images,hashes


def invariants(before,after,changes):
    """Check the centroid, edges and row fit of *both* panels at every instant."""
    expected = before.copy()
    for k,frames in enumerate(changes):
        for j in (1,3,4):
            expected[frames,k,j] *= -1
    require(np.array_equal(expected,after),'not an isolated panel reversal')
    return dict(same_centre_tracks=600,same_top_bottom_absolute_offsets=600,same_midpoints=600,
                same_absolute_slopes=600,same_row_fit_errors=600,same_areas=600,same_width_rows=76800)


def exact_flip(before,after,mode,indices):
    x,y = gate.PATCH[mode]
    counts = []
    for f in indices:
        expected = before[f].copy()
        expected[y:y+128,x:x+96] = before[f][y:y+128,x:x+96][::-1]
        require(np.array_equal(expected,after[f]),f'not an exact RGB row flip F{f}')
        counts.append(int((before[f]!=after[f]).any(axis=2).sum()))
    return dict(crop_xywh=[x,y,96,128],outside_crop_bit_identical=True,changed_pixels=counts)


def compare(file,original,trace,alternate,other,images,flipped):
    ink,panel,cream,mint,red,gold = '#0d2436','#19394e','#fff2d9','#8ce1d2','#ff8d69','#ffcf77'
    page = Image.new('RGB',(1680,1290),ink)
    d = ImageDraw.Draw(page)
    def label(x,y,s,n,c=cream):
        d.text((x,y),s,fill=c,font=ImageFont.load_default(size=n),anchor='lt',
               stroke_width=int(n>=42),stroke_fill=c)
    def crop(im,cx,cy,w,h,x,y,n):
        area = Image.fromarray(im[cy-h//2:cy+h//2,cx-w//2:cx+w//2])
        page.paste(area.resize((w*n,h*n),Image.Resampling.NEAREST),(x,y))
    label(42,36,'Slipstream    /    One stripe reads backwards',49)
    label(42,112,'F150    Follow each train from the lamps. Read its white stripe from top to bottom.',29,gold)
    cards = [('Top first',original,trace,'Pass',mint),('Upper rows flipped',images['reverse'],flipped,'Reject',red),
             ('Bottom first',alternate,other,'Pass',mint)]
    for i,(title,frames,p,status,col) in enumerate(cards):
        x = 42+i*536
        d.rounded_rectangle((x,178,x+520,1005),18,panel)
        label(x+20,204,title,31)
        label(x+396,204,status,29,col)
        for k,y in enumerate(gate.HEIGHTS):
            top = 264+365*k
            crop(frames[150],960,y,244,142,x+16,top,2)
            dx = int(p[150,k,3]-p[150,k,1])
            label(x+21,top+304,('Right   +4' if k==0 else 'Left     -4')+' px/frame',23,gold)
            label(x+283,top+304,'Stripe  %+d px'%dx,25,col if not k else mint)
    label(42,1040,'Not verified',30,gold)
    for i,(mode,x,y,why) in enumerate([('cover',960,366,'Stripe obscured'),('lamp',854,388,'Lamp obscured'),
                                       ('station',64,556,'Anchor obscured')]):
        u = 42+i*402
        crop(images[mode][150],x,y,58,58,u,1100,2)
        label(u+133,1121,why,25)
        label(u+133,1163,'F150',23,gold)
    label(1252,1121,'Upper train stops',25)
    label(1252,1163,'F132 to F137 unresolved',23,gold)
    label(42,1246,'Decoded crops   /   Width: 32 px on all 128 rows. Only the upper sign changes at F148 to F152 in the bad edit.',23)
    page.save(file,quality=93,subsampling=0)


def run(folder):
    b = load('slipstream')
    require(b['readout']=='top-first','pair requires the stock top-first brief')
    audit('slipstream',ROOT/'build',True)
    video = folder/'slipstream.mp4'
    source,base,frames,digests = scan(b,video,[148,149,150,151,152,185])
    require(source['status']=='pass','invalid source')
    compact = base[:,:,[0,1,2,3]].reshape(300,8).astype(int)
    report = dict(original=source,frame_index_origin=0,
                  trace=dict(columns=['upper_centre','upper_top','upper_mid','upper_bottom',
                                      'lower_centre','lower_top','lower_mid','lower_bottom'],
                             units='Centres in frame pixels. Other columns relative to each lamp midpoint.',
                             rows=compact.tolist()))
    print('Signed tracks decoded',flush=True)
    with tempfile.TemporaryDirectory(dir=folder) as work:
        tmp = Path(work)
        alt = checked(dict(b,readout='bottom-first'))
        path = tmp/'alternate.mp4'
        render(alt,path)
        proof = verify(alt,path,tmp/'alternate.jpg')
        row,other,alternate,_ = scan(alt,path,[150])
        require(row['status']=='pass' and row['measurements']==proof['picture']['measurements'],
                'invalid bottom-first delivery')
        row.update(invariants(base,other,[list(range(300))]*2))
        require(gate.inspect(b,other)[3].all(),'alternative did not reverse all 600 readouts')
        try:
            verify(b,path,tmp/'unexpected.jpg')
        except ValueError as exc:
            require(str(exc).startswith('upper_readout F0:'),str(exc))
            row.update(rejected_under_original=str(exc),wrong_panels_under_original=600)
        else:
            raise ValueError('bottom-first cleared top-first')
        row.update(negative_control=challenge(alt,path))
        report['alternate'] = row
        print('Bottom-first verified against both briefs',flush=True)
        images = {}
        for mode,(reason,indices) in TESTS.items():
            file = tmp/(mode+'.mp4')
            sp.run(media_command('-i',video,*gate.mutate(b,mode),'-video_track_timescale','60000',
                                 '-movie_timescale','60000',file),check=True)
            item,trace,pics,hashes = scan(b,file,indices)
            changed = [j for j in range(300) if hashes[j]!=digests[j]]
            require(changed==indices and item.get('reason','').startswith(reason),str((mode,changed,item)))
            item['changed_frames'] = changed
            if mode in gate.PATCH:
                k = int(mode=='blink')
                bad = [[],[]]
                bad[k] = indices
                require(item['wrong_order']==dict(zip(gate.LANES,bad)),'wrong error interval')
                item.update(invariants(base,trace,bad))
                item.update(exact_flip(frames,pics,mode,indices))
                item['observed_centre_top_mid_bottom'] = trace[indices,k,:4].astype(int).tolist()
                if mode=='reverse':
                    flipped = trace
            elif mode=='stop':
                require(item['unresolved_velocity']==dict(upper=list(range(132,138)),lower=[]),
                        'uncertain motion window')
                frozen = base.copy()
                frozen[133:137,0] = base[132,0]
                require(np.array_equal(trace,frozen),'unexpected frozen observations')
                item.update(upper_x_f131_to_f138=trace[131:139,0,0].astype(int).tolist(),
                            unchanged_lower_frames=300)
            else:
                require(item.get('unreadable_frames')==indices,'unexpected visibility loss')
            images[mode] = pics
            report[mode] = item
            print(mode,item['reason'],flush=True)
        compare(tmp/'comparison.jpg',frames,base,alternate,other,images,flipped)
        report.update(comparison_sha256=sha(tmp/'comparison.jpg'),alternate_sheet_sha256=sha(tmp/'alternate.jpg'))
        write_receipt(tmp/'paired.json',report)
        audit('slipstream',ROOT/'build',True)
        require(sha(video)==source['media_sha256'],'master changed')
        for name in ('alternate.jpg','comparison.jpg','paired.json'):
            (tmp/name).replace(folder/name)
    print('Slipstream: both readouts and six negative controls confirmed',flush=True)


if __name__=='__main__':
    run(ROOT/'build/slipstream')
