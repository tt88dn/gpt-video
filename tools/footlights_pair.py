"""Isolate counterweight errors and audit even the frames after a rejection."""
from hashlib import sha256
from pathlib import Path
import subprocess as sp
import tempfile

import numpy as np
from PIL import Image,ImageDraw,ImageFont

from lab.__main__ import audit,write_receipt
from lab.cases import footlights as gate
from lab.challenges import challenge
from lab.core import ROOT,checked,load,media_command,render,require,sha
from lab.quality import inspect_streams,verify

TESTS = {
    'balance':('copper_route F65: +32 px',list(range(65,70))),
    'reversal':('copper_route F189: -24 px',[189]),
    'guide':('unknown: guide copper F120',[120]),
    'anchor':('unknown: anchor jade F120',[120]),
    'traveller':('unknown: traveller copper F120',[120]),
    'weight':('unknown: weight jade F120',[120]),
    'gap':('unknown: route count copper F120',[120]),
    'branch':('unknown: extra branch jade F120',[120]),
    'turn':('unknown: turn coverage copper F120',[120]),
    'seam':('unknown: hem copper F120',[120]),
    'mirror':('spoke phase guide copper F67',[67])
}


def decode(path,plane='rgb'):
    dims = (1080,1920,3) if plane=='rgb' else (1080,1920)
    flags = ['-pix_fmt','rgb24'] if plane=='rgb' else ['-vf','extractplanes=y']
    cmd = media_command('-i',path,*flags,'-fps_mode','passthrough','-f','rawvideo','-')
    with sp.Popen(cmd,stdout=sp.PIPE) as proc:
        try:
            size = int(np.prod(dims))
            for f in range(240):
                data = proc.stdout.read(size)
                require(len(data)==size,f'decode error at F{f}')
                yield f,np.frombuffer(data,np.uint8).reshape(dims)
            require(not proc.stdout.read(1) and proc.wait()==0,'unclean decode')
        finally:
            if proc.poll() is None:
                proc.kill()


def crosscheck(path,b,probes):
    """No hubs. Read the bottom of the lower arc and the end of the outer strip on Y."""
    cols = (80,80) if b['rig']=='house' else (64,96)
    for f,y in decode(path,'y'):
        for k,x in enumerate(cols):
            wing = y[:,32:416] if not k else y[:,1887:1503:-1]
            low = np.flatnonzero(wing[400:880,240]>176)
            stop = np.flatnonzero(wing[210:960,x]<=176)
            require(low.size and stop.size,'unreadable luma samples')
            t = int(low[-1])+400+1-64
            end = int(stop[0])+210
            require((t,end+38)==probes[f][k][1:3],f'independent Y mismatch F{f}')


def scan(b,path,keep):
    info = inspect_streams(b,path)
    phase_errors = {}
    probes,pics,missing,hashes = [],{},{},[]
    for f,rgb in decode(path):
        hashes.append(sha256(rgb).digest())
        if f in keep:
            pics[f] = rgb
        try:
            probes.append(gate.measure(f,b,rgb))
        except ValueError as exc:
            if str(exc).startswith('spoke phase '):
                phase_errors[f] = str(exc)
            else:
                require(str(exc).startswith('unknown:'),str(exc))
                missing[f] = str(exc)
    require(len(set(hashes))==240,'duplicate decoded frame')
    item = dict(media_sha256=sha(path),exact_pts=info['exact_pts'],unique_rgb_frames=240)
    if missing:
        item.update(status='unknown',reason=next(iter(missing.values())),unreadable_frames=list(missing))
        require(len(probes)+len(missing)==240,'missing observation count')
    elif phase_errors:
        item.update(status='reject',reason=next(iter(phase_errors.values())),phase_frames=list(phase_errors))
    else:
        crosscheck(path,b,probes)
        item.update(independent_Y_pairs=480)
        try:
            item.update(status='pass',measurements=gate.summarize(b,probes))
        except ValueError as exc:
            errors = gate.inspect(b,probes)
            require(errors,'unclassified error')
            item.update(status='reject',reason=str(exc),errors=errors)
    return item,probes,pics,hashes


def conserved(original,changed,frames,pics,indices,dy):
    samples = []
    for f,(old,new) in enumerate(zip(original,changed)):
        for k,(a,c) in enumerate(zip(old,new)):
            r,t,w,inner,middle,outer,hem = a
            offset = (dy if k==0 else -dy) if f in indices else 0
            require(c==(r,t,w+offset,inner,middle,outer+offset,hem),f'not an isolated return offset F{f}')
        lengths = [sum(row[3:6]) for row in new]
        require(sum(lengths)==2608 and sum(row[0] for row in new)==100,'combined route changed')
        if f in indices:
            # Every decoded channel must match the exact translation, including untouched pixels.
            expected = frames[f].copy()
            for x,delta in [(48,dy),(1744,-dy)]:
                expected[340+delta:900+delta,x:x+128] = frames[f][340:900,x:x+128]
            require(np.array_equal(expected,pics[f]),f'ROI mismatch F{f}')
            samples.append(dict(frame=f,straight_px=lengths,pendant_y=[row[2] for row in new],
                                changed_rgb_pixels=int((frames[f]!=pics[f]).any(axis=2).sum())))
    return dict(identical_hems=480,identical_travellers=480,identical_inner_and_middle_spans=960,
                unchanged_combined_routes=240,unchanged_endpoints=True,exact_rgb_translation=True,
                unchanged_stage_x_inclusive=[176,1743],changes=samples)


def compare(file,base,altered,alt,rows):
    ink,panel,white,gold,red,green = '#101525','#202a3f','#fff3dc','#ffbb5d','#ff8165','#52e0c7'
    page = Image.new('RGB',(1660,1230),ink)
    d = ImageDraw.Draw(page)
    def label(x,y,s,n,c=white):
        d.text((x,y),s,fill=c,anchor='lt',font=ImageFont.load_default(size=n),
               stroke_width=int(n>40),stroke_fill=c)
    label(40,34,'Footlights    /    Two curtains, two cords',46)
    label(40,103,'F67    The same curtain height. The same combined length. Only the middle pair is wrong.',27,gold)
    for i,(title,src,status,col) in enumerate([
        ('House',base,'Pass',green),('Opposite shifts',altered['balance'],'Reject',red),('Tour',alt,'Pass',green)]):
        x = 40+i*532
        d.rounded_rectangle((x,162,x+514,959),radius=18,fill=panel)
        label(x+18,185,title,31)
        label(x+390,185,status,27,col)
        rgb = src[67]
        wings = np.concatenate([rgb[84:980,32:416],rgb[84:980,1504:1888]],axis=1)
        page.paste(Image.fromarray(wings).resize((480,560),Image.Resampling.LANCZOS),(x+17,238))
        for k,row in enumerate(rows[i]):
            u = x+28+236*k
            label(u,817,'Copper' if not k else 'Jade',22,gold if not k else green)
            label(u,852,str(sum(row[3:6]))+' px',31,col)
            label(u,908,['house length','+32 px' if not k else '-32 px','new layout'][i],21)
    label(39,987,'Straight spans only: 2,608 px per pair. Each route also has two visible half-turns.',25,gold)
    for i,src in enumerate([base,altered['reversal']]):
        im = src[189]
        crops = np.concatenate([im[540:728,42:182],im[540:728,1738:1878]],axis=1)
        page.paste(Image.fromarray(crops).resize((252,169),Image.Resampling.LANCZOS),(40+i*272,1040))
    label(611,1055,'F189    Return stroke',29,green)
    label(611,1114,'Left pair: house. Right pair: copper rises 24 px and jade falls 24 px.',25)
    label(611,1171,'One wrong frame is enough. All crops are from decoded delivery files.',22,gold)
    page.save(file,quality=93,subsampling=0)


def run(folder):
    b = load('footlights')
    require(b['rig']=='house','pair requires house')
    audit('footlights',ROOT/'build',True)
    video = folder/'footlights.mp4'
    src,original,frames,digests = scan(b,video,[65,66,67,68,69,189])
    require(src['status']=='pass','bad source')
    report = dict(original=src,frame_origin=0,trace=original,
                  trace_columns='copper, jade: [guide radius, traveller y, weight y, inner, middle, return, hem y] px',
                  error_columns='frame, wing (0 copper or 1 jade), signed length error px')
    print('House verified',flush=True)
    with tempfile.TemporaryDirectory(dir=folder) as work:
        tmp = Path(work)
        alt = checked(dict(b,rig='tour'))
        path = tmp/'tour.mp4'
        render(alt,path)
        proof = verify(alt,path,tmp/'alternate.jpg')
        row,tour,other,_ = scan(alt,path,[67])
        require(row['status']=='pass' and row['measurements']==proof['picture']['measurements'],'bad tour')
        require(all(a[1]==v[1] and a[3:5]==v[3:5] and a[6]==v[6]
                    for pair,new in zip(original,tour) for a,v in zip(pair,new)),'curtain changed')
        row.update(unchanged_travellers_and_hems=480,negative_control=challenge(alt,path))
        try:
            gate.summarize(b,tour)
        except ValueError as exc:
            require(str(exc)=='unknown: rig copper F0',str(exc))
            row.update(blocked_under_house=str(exc))
        else:
            raise ValueError('tour layout passed house brief')
        report['alternate'] = row
        print('Tour verified',flush=True)
        images = {}
        for mode,(reason,indices) in TESTS.items():
            file = tmp/(mode+'.mp4')
            sp.run(media_command('-i',video,*gate.mutate(b,mode),'-video_track_timescale','60000',
                                 '-movie_timescale','60000',file),check=True)
            item,obs,pics,hashes = scan(b,file,indices)
            changes = [j for j in range(240) if hashes[j]!=digests[j]]
            require(changes==indices and item.get('reason')==reason,str((mode,changes,item)))
            item['changed_frames'] = changes
            if mode in ('balance','reversal'):
                dy = 32 if mode=='balance' else -24
                require(item['errors']==[(f,k,dy if k==0 else -dy) for f in indices for k in (0,1)],
                        'unexpected offsets')
                item.update(conserved(original,obs,frames,pics,indices,dy))
                images[mode] = pics
                if mode=='balance':
                    shifted = obs[67]
            elif mode=='mirror':
                expected = frames[67].copy()
                expected[132:204,126:198] = frames[67][132:204,197:125:-1]
                require(item.get('phase_frames')==[67] and np.array_equal(expected,pics[67]),
                        'not a single isolated spoke reflection')
                item.update(exact_rgb_reflection=True)
            else:
                require(item.get('unreadable_frames')==indices,'unexpected visibility loss')
            report[mode] = item
            print(mode,item['reason'],flush=True)
        compare(tmp/'comparison.jpg',frames,images,other,[original[67],shifted,tour[67]])
        report.update(comparison_sha256=sha(tmp/'comparison.jpg'),alternate_sheet_sha256=sha(tmp/'alternate.jpg'))
        write_receipt(tmp/'paired.json',report)
        audit('footlights',ROOT/'build',True)
        require(sha(video)==src['media_sha256'],'source changed')
        for name in ('alternate.jpg','comparison.jpg','paired.json'):
            (tmp/name).replace(folder/name)
    print('Two briefs and eleven controls verified',flush=True)


if __name__=='__main__':
    run(ROOT/'build/footlights')
