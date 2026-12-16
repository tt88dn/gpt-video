"""Check the two unchanged actors against vertical and horizontal prop faults."""
import json
from pathlib import Path
import subprocess as sp
import tempfile
import zlib

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from lab.__main__ import audit
from lab.cases.fireside import control, measure, poses, summarize
from lab.challenges import damage
from lab.core import ROOT, checked, load, media_command, require, sha
from lab.quality import inspect_streams


def scan(b,path):
    inspect_streams(b,path)
    cmd = media_command('-i',path,'-pix_fmt','rgb24','-fps_mode','passthrough','-f','rawvideo','-')
    rows,pics = [],{}
    prior = None
    with sp.Popen(cmd,stdout=sp.PIPE) as p:
        try:
            for f in range(b['frames']):
                raw = p.stdout.read(1920*1080*3)
                require(len(raw)==1920*1080*3, f'truncated at F{f}')
                crc = zlib.crc32(raw)
                require(crc!=prior,'repeated frames')
                prior = crc
                rgb = np.frombuffer(raw,np.uint8).reshape(1080,1920,3)
                rows.append(measure(f,b,rgb))
                if f in (0,150,299):
                    pics[f] = Image.fromarray(rgb)
            require(not p.stdout.read(1) and p.wait()==0,'bad decode')
        finally:
            if p.poll() is None:
                p.kill()
    return rows,pics


def planes(raw):
    n = 1920*1080
    data = np.frombuffer(raw,np.uint8)
    require(data.size==n*3//2, 'truncated YUV frame')
    yield 1,data[:n].reshape(1080,1920)
    for start in [n,n+n//4]:
        yield 2,data[start:start+n//4].reshape(540,960)


def exact(good,bad,dx,dy):
    """Compare actual 4:2:0 samples. No threshold, pose model or RGB resampling."""
    def decoder(path):
        return sp.Popen(media_command('-i',path,'-pix_fmt','yuv420p','-fps_mode','passthrough',
                                       '-f','rawvideo','-'),stdout=sp.PIPE)
    fixed,moved = 0,0
    n = 1920*1080*3//2
    with decoder(good) as a, decoder(bad) as z:
        try:
            for f in range(300):
                aa,zz = a.stdout.read(n),z.stdout.read(n)
                require(len(aa)==len(zz)==n,'truncated YUV pair')
                if not 146<=f<=153:
                    require(aa==zz, f'art changed outside control beat at F{f}')
                    fixed+=n
                    continue
                for (s,u),(_,v) in zip(planes(aa),planes(zz)):
                    x,y,r,t = 772//s,172//s,1148//s,672//s
                    require(np.array_equal(u[:y],v[:y]) and np.array_equal(u[t:],v[t:])
                            and np.array_equal(u[y:t,:x],v[y:t,:x])
                            and np.array_equal(u[y:t,r:],v[y:t,r:]), f'actor edit at F{f}')
                    offset,lift = dx//s,dy//s
                    before = u[y+lift:t,x:r-offset]
                    after = v[y:t-lift,x+offset:r]
                    require(np.array_equal(before,after),f'prop not translated at F{f}')
                    fixed+=u.size-(t-y)*(r-x)
                    moved+=before.size
            require(not a.stdout.read(1) and not z.stdout.read(1)
                    and a.wait()==z.wait()==0,'YUV decode failed')
        finally:
            for p in (a,z):
                if p.poll() is None:
                    p.kill()
    return dict(unchanged_yuv_samples_outside_patch=fixed,translated_yuv_samples=moved)


def rejects(b,rows,why):
    try:
        summarize(b,rows)
    except ValueError as e:
        require(str(e).startswith(why),f'wrong rejection: {e}')
        return str(e)
    raise ValueError('control accepted')


def compare(b,path,variant,good,dx,dy,why):
    rows,pics = scan(b,variant)
    result = exact(path,variant,dx,dy)
    require(poses(rows)==poses(good), 'pose screen changed')
    supports = []
    for f,((x,y),hands) in enumerate(rows):
        original,ref = good[f]
        for i,hand in enumerate(hands):
            require(hand[:3]==ref[i][:3], f'joint or palm moved at F{f}')
        if 146<=f<=153:
            require(abs(x-original[0]-dx)<=1 and abs(y-original[1]+dy)<=1,
                    'tray moved by the wrong amount')
            for i,(_,_,(hx,_),gaps) in enumerate(hands):
                require(gaps is not None and abs(float(np.median(gaps))-dy)<=2,
                        'inconsistent vertical displacement')
                slip = x+(-70,70)[i]-hx
                require(abs(slip-dx)<=1, 'inconsistent side slip')
                supports.append((float(np.median(gaps)),slip))
    require(len(supports)==16,'incomplete control')
    result.update(media_sha256=sha(variant),rejection=rejects(b,rows,why),frames=[146,153],
                  matching_arm_tracks=2*len(rows),affected_hand_frames=len(supports),
                  passing_link_checks=poses(rows)['length_checks'],
                  measured_gap_range_px=[min(v[0] for v in supports),max(v[0] for v in supports)],
                  measured_slip_range_px=[min(v[1] for v in supports),max(v[1] for v in supports)])
    return result,pics[150]


def plate(good,lift,slip,out):
    """Same decoded frame number and unannotated crop for all three versions."""
    page = Image.new('RGB',(1576,1042),'#fff9e9')
    pen = ImageDraw.Draw(page)
    ink = '#142e50'
    def text(x,y,s,size,col=ink):
        pen.text((x,y),s,fill=col,font=ImageFont.load_default(size=size),
                 stroke_width=1 if size>=32 else 0,stroke_fill=col)
    text(30,17,'Fireside   /   Same arms, different support',43)
    text(30,81,'Watch the red tray travel from the yellow mitten to the lilac one.',26)
    for i,(f,caption) in enumerate([(0,'Offer'),(150,'Share'),(299,'Receive')]):
        x = 30+i*510
        page.paste(good[f].resize((496,279),Image.Resampling.LANCZOS),(x,132))
        text(x,421,f'{caption}   /   F{f}',25)
    for i,(image,caption,detail) in enumerate([(good[150],'Both palms touch','Original'),
                                              (lift,'40 px above both palms','Vertical gap'),
                                              (slip,'20 px to the right','Side slip')]):
        x = 30+i*510
        page.paste(image.crop((712,287,1208,729)),(x,491))
        text(x,945,detail+'   /   F150',30,'#146856' if not i else '#9d2938')
        text(x,990,caption,25)
    page.save(out,quality=93,subsampling=0)


def run(folder):
    b = load('fireside')
    audit('fireside',folder.parent,True)
    path = folder/'fireside.mp4'
    proof = json.loads((folder/'proof.json').read_text())
    rows,pics = scan(b,path)
    require(summarize(b,rows)==proof['picture']['measurements'],'clean run changed')
    result = dict(original_sha256=sha(path))
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        up,right = Path(tmp)/'up.mp4',Path(tmp)/'right.mp4'
        _,why = damage(b,path,up)
        result['lift'],lift = compare(b,path,up,rows,0,40,why)
        require(result['lift']['rejection']==proof['negative_control']['reason'],'control changed')
        _,why,args = control(sideways=True)
        sp.run(media_command('-i',path,*args,'-video_track_timescale','60000',
                             '-movie_timescale','60000',right),check=True)
        result['slide'],slip = compare(b,path,right,rows,20,0,why)
        # Same file and unchanged poses, but the receiver must wait one frame
        # longer or the giver should already have released the tray.
        if b['take']<130:
            later = checked(dict(b,take=b['take']+1))
            result['later_take'] = rejects(later,rows,'unplanned receiver contact')
        if b['let_go']>170:
            earlier = checked(dict(b,let_go=b['let_go']-1))
            result['earlier_release'] = rejects(earlier,rows,'unplanned giver contact')
        plate(pics,lift,slip,folder/'comparison.jpg')
        result['comparison_sha256'] = sha(folder/'comparison.jpg')
    audit('fireside',folder.parent,True)
    return result


if __name__=='__main__':
    print(json.dumps(run(ROOT/'build/fireside'),indent=2,sort_keys=True,allow_nan=False))
