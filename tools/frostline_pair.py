"""Matched H.264 controls for two skaters sharing an overhead rink."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from math import dist, hypot, sqrt
from pathlib import Path
import subprocess as sp
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from lab.__main__ import audit, write_receipt
from lab.cases import frostline as gate
from lab.challenges import challenge, damage
from lab.core import ROOT, checked, load, media_command, render, require, sha
from lab.quality import inspect_streams, verify
from lab.scenes.frostline import paint

TAGS = ['-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709',
        '-color_trc','bt709','-color_range','tv','-video_track_timescale','60000',
        '-movie_timescale','60000']
BOXES = dict(diamond=(224,146,40,40), hat=(924,582,24,24),
             ring=(978,468,12,12), covered=(898,556,76,76))
MOVES = {'close':13, 'border':15, 'graze':16}


def perturb(mode, source, out, b):
    if mode=='mirror':
        damage(b,source,out)
        return
    args = ['-threads','2','-i',source]
    data = None
    if mode in MOVES:
        # The displayed nudge is independent of the gate, which sees only exported pixels.
        data = paint(120,b,MOVES[mode]).crop((860,440,1060,660)).tobytes()
        args += ['-f','rawvideo','-s:v','200x220','-pix_fmt','rgb24','-r','60','-i','pipe:0',
                 '-filter_complex',"[1:v]scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[n];"
                 "[0:v][n]overlay=860:440:enable='eq(n,120)':format=yuv420"]
    elif mode in BOXES:
        x,y,w,h=BOXES[mode]
        args += ['-vf', f"drawbox={x}:{y}:{w}:{h}:0x172839:fill:enable='eq(n,120)'"]
    else:
        require(mode in ('duplicate','wrong_hat'), 'unknown test')
        crop,location = (('80:80:944:466','1150:420') if mode=='duplicate'
                         else ('24:24:972:494','924:582'))
        args += ['-vf',f"split[a][b];[a]crop={crop}[v];[b][v]overlay={location}:enable='eq(n,120)'"]
    sp.run(media_command(*args,'-c:v','libx264','-threads','2','-preset','veryfast',
                         '-qp','0',*TAGS,out),input=data,check=True)


def independent(rows):
    """Exact integer quadratic signs and roots, evaluated separately from closest()."""
    windows = []
    for f,(u,v) in enumerate(zip(rows,rows[1:])):
        if u is None or v is None:
            continue
        x,y = np.subtract(*u).tolist()
        p,q = np.subtract(*v).tolist()
        # Intersections with the circle of radius 70 in relative position space.
        A = (p-x)**2+(q-y)**2
        B = 2*(x*(p-x)+y*(q-y))
        C = x*x+y*y-4900
        if not A:
            if C<0:
                windows.append([f,0.,1.])
            continue
        D = B*B-4*A*C
        if D>0:
            left = max(0.,(-B-sqrt(D))/(2*A))
            right = min(1.,(-B+sqrt(D))/(2*A))
            if left < right:
                windows.append([f,round(left,9),round(right,9)])
    return windows


def scan(path,b):
    stream = inspect_streams(b,path)
    cmd = media_command('-threads','2','-i',path,'-pix_fmt','rgb24',
                        '-fps_mode','passthrough','-f','rawvideo','-')
    rows,frames,hashes,absent = [],{},{},{}
    with sp.Popen(cmd,stdout=sp.PIPE) as proc:
        try:
            for f in range(240):
                data = proc.stdout.read(1920*1080*3)
                require(len(data)==1920*1080*3, f'short F{f}')
                rgb = np.frombuffer(data,np.uint8).reshape(1080,1920,3)
                hashes[f] = sha256(data).digest()
                if f in (119,120):
                    frames[f] = rgb
                try:
                    rows.append(gate.measure(f,b,rgb))
                except ValueError as exc:
                    require(str(exc).startswith('unknown:'),str(exc))
                    absent[f] = str(exc)
                    rows.append(None)
            require(not proc.stdout.read(1) and proc.wait()==0, 'decode failed')
        finally:
            if proc.poll() is None:
                proc.kill()
    require(len(set(hashes.values()))==240,'duplicate RGB frame')
    result = dict(media_sha256=sha(path), unique_rgb_frames=240, exact_pts=stream['exact_pts'],
                  missing=absent, nominal_overlap_windows=independent(rows))
    data = gate.assess(b,rows)
    result['measurements'] = data
    if 119 not in absent and 120 not in absent:
        coords = np.asarray(rows[119:121])
        result.update(crossing=rows[119:121],midpoint_px=round(dist(*coords.mean(axis=0)),6))
    try:
        result.update(verified=gate.summarize(b,rows),status='clear')
    except ValueError as exc:
        result.update(status='unknown' if str(exc).startswith('unknown:') else 'reject', reason=str(exc))
    if result['status']=='clear':
        require(not result['nominal_overlap_windows'], 'independent overlap')
    return result,rows,frames,hashes


def transfer(source,target,b):
    sp.run(media_command('-i',source,'-c:v','libx264','-threads','2','-preset','fast',
                         '-crf','24',*TAGS,target),check=True)
    return scan(target,b)[0]


def plate(out,views,trace,report):
    ink,light,teal,red,amber = '#0b2137','#fffae7','#57eccd','#ff8276','#ffcf7b'
    page = Image.new('RGB',(1580,1320),ink)
    d = ImageDraw.Draw(page)
    def text(x,y,msg,size=25,colour=light):
        d.text((x,y),msg,anchor='lt',fill=colour,font=ImageFont.load_default(size=size))
    text(40,34,'Frostline    /    Two frames, one crossing',48)
    text(42,105,'The disks are 70 px across. Every displayed pair clears. What happens on the way?',30,amber)
    for j,label in enumerate(('F119  /  decoded','F120  /  decoded','Closest approach  /  calculated')):
        text((40,400,766)[j],178,label,27,teal if j==2 else light)
    for k,(mode,label) in enumerate((('original','As drawn'),('mirror','Mirrored beat'),('graze','Tighter pass'))):
        y = 226+k*340
        a,z = trace[mode][119:121]
        m = report[mode]['measurements']
        t = m['fraction']
        colour = teal if not k else red
        for n,f in enumerate((119,120)):
            im = Image.fromarray(views[mode][f]).crop((848,437,1072,643))
            page.paste(im.resize((336,309),Image.Resampling.LANCZOS),(40+360*n,y))
        xa,ya = 760,y
        d.rectangle((xa,ya,xa+335,ya+308),fill='#19364a')
        def xy(p):
            return round(xa+1.5*(p[0]-848)),round(ya+1.5*(p[1]-437))
        for i,paint_colour in enumerate((red,teal)):
            pos = (1-t)*np.array(a[i])+t*np.array(z[i])
            u,v = xy(pos)
            d.line((xy(a[i]),xy(z[i])),fill=paint_colour,width=4)
            for p in (a[i],z[i]):
                x,w=xy(p)
                d.ellipse((x-4,w-4,x+4,w+4),fill=paint_colour)
            if k==1:
                # Coincident footprints: alternate colours on the same perimeter.
                for j in range(i,24,2):
                    d.arc((u-52,v-52,u+52,v+52),j*15,j*15+15,fill=paint_colour,width=5)
            else:
                d.ellipse((u-52,v-52,u+52,v+52),outline=paint_colour,width=4)
        x = 1130
        text(x,y+15,label,34,colour)
        text(x,y+79,f"F119 + {t:.3f} frame")
        text(x,y+125,f"Centre distance: {m['minimum_px']:.2f} px")
        text(x,y+166,f"Gap: {m['gap_px']:+.2f} px",27,colour)
        text(x,y+245,f"At halfway: {report[mode]['midpoint_px']:.2f} px",24,amber)
    text(40,1263,'Only under the stated linear blocking. A camera cannot show the missing fraction of a frame.',25,amber)
    page.save(out,quality=94,subsampling=0)


def run(folder):
    b = load('frostline')
    require(b['stagger_px']==88,'restore the close approach first')
    gate.backend().setNumThreads(1)
    audit('frostline',ROOT/'build',True)
    source = folder/'frostline.mp4'
    base,rows,pics,hashes = scan(source,b)
    require(base['status']=='clear' and base['measurements']['minimum_px']==88,'master')
    report = dict(original=base, trace=rows, frame_origin=0, units='pixels, frame fractions',
                  trace_order='[coral x,y], [mint x,y]', transfer='libx264 fast CRF 24, two threads',
                  nominal_overlap_windows='[frame, enter fraction, exit fraction], before uncertainty margin')
    views,trace = {'original':pics},{'original':rows}
    with tempfile.TemporaryDirectory(dir=folder) as work:
        tmp = Path(work)
        def trial(mode):
            out = tmp/(mode+'.mp4')
            perturb(mode,source,out,b)
            record,obs,images,digests = scan(out,b)
            changes = [f for f in range(240) if hashes[f]!=digests[f]]
            require(changes==[120], mode+' changed the wrong frames')
            record.update(changed_frames=changes)
            m = record['measurements']
            if mode=='mirror':
                ref = pics[120].copy()
                ref[440:660,860:1060] = pics[120][440:660,860:1060][::-1]
                require(np.array_equal(ref,images[120]),'not a decoded RGB reflection')
                require(all(dist(*r)==dist(*s) for r,s in zip(rows,obs)),'sample distances changed')
                require(m['minimum_px']==0 and m['fraction']==.5, 'wrong mirrored minimum')
                record.update(sample_distances_unchanged=240, exact_rgb_mirror=True)
                record['transfer'] = transfer(out,tmp/'mirror24.mp4',b)
                require(record['transfer']['status']!='clear','mirror approved after compression')
            if mode in MOVES:
                require(obs[120]==((984,506+MOVES[mode]),(936,594-MOVES[mode])),mode+' coordinates')
                require(record['midpoint_px']>71 and m['every_sample_clear'],mode+' baseline failed')
            if mode in ('mirror','graze'):
                require(record['status']=='reject' and m['overlapping_intervals']==[119] and
                        m['every_sample_clear'] and not m['unknown_intervals'] and not m['score_errors']
                        and [win[0] for win in record['nominal_overlap_windows']]==[119], mode+' failed')
            elif mode=='close':
                require(record['status']=='clear', 'tight but legal pass rejected')
            elif mode=='border':
                require(record['status']=='unknown' and not record['missing']
                        and m['unknown_intervals']==[119], 'borderline pass')
            else:
                require(record['status']=='unknown' and list(record['missing'])==[120] and
                        m['unknown_intervals']==[119,120],mode+' did not lose F120')
            print(mode,record['status'],record.get('reason',''),flush=True)
            return mode,record,obs,images if mode in ('mirror','graze') else None
        def wider():
            alt = checked(dict(b,stagger_px=112))
            path = tmp/'wide.mp4'
            render(alt,path)
            verified = verify(alt,path,tmp/'alternate.jpg')
            record,obs,_,_ = scan(path,alt)
            require(record.get('verified')==verified['picture']['measurements'] and
                    gate.assess(b,obs)['score_errors']==[119],'wide approach')
            record.update(negative_control=challenge(alt,path),wrong_brief_frames=[119])
            return record
        with ThreadPoolExecutor(max_workers=3) as pool:
            wide = pool.submit(wider)
            compressed = pool.submit(transfer, source,tmp/'master24.mp4',b)
            for mode,record,obs,images in pool.map(trial,('mirror',*MOVES,*BOXES,'wrong_hat','duplicate')):
                report[mode] = record
                if images:
                    views[mode],trace[mode]=images,obs
            report['alternate'] = wide.result()
            base['transfer'] = compressed.result()
        plate(tmp/'comparison.jpg',views,trace,report)
        report.update(comparison_sha256=sha(tmp/'comparison.jpg'),
                      alternate_sheet_sha256=sha(tmp/'alternate.jpg'))
        write_receipt(tmp/'paired.json',report)
        audit('frostline',ROOT/'build',True)
        require(sha(source)==base['media_sha256'],'master changed during review')
        for name in ('comparison.jpg','alternate.jpg','paired.json'):
            (tmp/name).replace(folder/name)
    print('Two approaches, ten controlled edits and two transfers decoded')


if __name__=='__main__':
    run(ROOT/'build/frostline')
