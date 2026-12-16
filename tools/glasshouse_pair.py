"""Separate artwork integrity from answer registration using two faulty movies."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess as sp
import tempfile
import zlib

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont

from lab.__main__ import audit
from lab.cases.glasshouse import BOX, appearance, measure, registration, summarize
from lab.challenges import damage
from lab.core import ROOT, checked, load, media_command, render, require, sha
from lab.quality import inspect_streams, verify
from lab.scenes.glasshouse import draw, stamp


def matte(b,count):
    """Support of the actual AA stamp, bounded by independent ring geometry."""
    mask = Image.new('L',(1440,1040))
    v,u = np.mgrid[-96:96,-96:96]
    radius = u**2+v**2
    possible = ((radius>=49**2)&(radius<=72**2)) | ((u-57)**2+(v+57)**2<=33**2)
    for i,t in enumerate(b['targets'][:count]):
        alpha = stamp(i+1).getchannel('A')
        require(not np.asarray(alpha)[~possible].any(), 'stamp changes artwork beyond its bounds')
        mask.paste(alpha.point([0]+[255]*255),(t['x']-116,t['y']-116))
    return mask


def source_check(b,renderer=draw):
    baseline = renderer(0,b).crop(BOX)
    checked_pixels = 0
    masks = {}
    for f in range(b['frames']):
        count = sum(f>=b['first_ring']+k*b['spacing'] for k in range(6))
        if count not in masks:
            m = matte(b,count)
            masks[count] = m,m.histogram()[0]
        m,n = masks[count]
        delta = ImageChops.difference(renderer(f,b).crop(BOX),baseline)
        delta.paste((0,0,0),mask=m)
        require(delta.getbbox() is None, f'source drift at F{f}: {delta.getbbox()}')
        checked_pixels += n
    return dict(unmasked_rgb_pixels=checked_pixels,changed_pixels=0,frames=b['frames'],
                plate_rgb_sha256=hashlib.sha256(baseline.tobytes()).hexdigest())


def expect_failure(fn,why):
    try:
        fn()
    except ValueError as exc:
        require(str(exc).startswith(why),f'wrong failure: {exc}')
        return str(exc)
    raise ValueError('bad sample passed')


def inspect(b,path,why):
    """Drain both control files and run the *other* gate even on rejected clips."""
    streams = inspect_streams(b,path)
    observations,prior = [],None
    with sp.Popen(media_command('-i',path,'-pix_fmt','rgb24','-fps_mode','passthrough',
                                '-f','rawvideo','-'),stdout=sp.PIPE) as proc:
        try:
            for f in range(b['frames']):
                raw = proc.stdout.read(1920*1080*3)
                require(len(raw)==1920*1080*3,'truncated control')
                crc = zlib.crc32(raw)
                require(prior!=crc,'repeated control frame')
                prior = crc
                observations.append(measure(f,b,np.frombuffer(raw,np.uint8).reshape(1080,1920,3)))
            require(not proc.stdout.read(1) and proc.wait()==0,'extra frames or failed decode')
        finally:
            if proc.poll() is None:
                proc.kill()
    verdict = expect_failure(lambda:summarize(b,observations),why)
    other = (dict(artwork=appearance(observations)) if why.startswith('ring')
             else dict(registration=registration(b,observations)))
    return dict(sha256=sha(path), frames=streams['exact_pts'], rejected=verdict,passed=other)


def panel(b,path):
    """A moving playhead and six live index badges, strictly outside the art."""
    ys = [318+109*i-240 for i in range(6)]
    xs = []
    cmd = media_command('-i',path,'-vf','crop=440:820:1480:240','-pix_fmt','rgb24',
                        '-fps_mode','passthrough','-f','rawvideo','-')
    with sp.Popen(cmd,stdout=sp.PIPE) as proc:
        try:
            for f in range(b['frames']):
                raw = proc.stdout.read(820*440*3)
                require(len(raw)==820*440*3,'truncated picture key')
                strip = np.frombuffer(raw,np.uint8).reshape(820,440,3)
                r,g,blue = strip[755:789,22:416].transpose(2,0,1)
                _,x = np.nonzero((r>207)&(g>148)&(g<228)&(blue<135))
                require(85<=len(x)<=190, f'missing or doubled playhead at F{f}')
                xs.append(float(x.mean()+1502))
                for i,y in enumerate(ys):
                    red,green,_ = np.median(strip[y-6:y+7,41:48],axis=(0,1))
                    on = f>=b['first_ring']+i*b['spacing']
                    require((red>175 and green<60) if on else (red<65 and green>60),
                            f'wrong picture key highlight at F{f}, item {i+1}')
            require(not proc.stdout.read(1) and proc.wait()==0,'invalid picture key length')
        finally:
            if proc.poll() is None:
                proc.kill()
    error = float(np.max(np.abs(np.array(xs)-np.linspace(1520,1878,len(xs)))))
    require(error<1.5 and np.diff(xs).min()>0,'playhead stalled or off time')
    return dict(badge_checks=len(xs)*6, forward_intervals=len(xs)-1,
                max_playhead_error_px=round(error,4))


def still(path,f):
    raw = sp.check_output(media_command('-i',path,'-vf',f'select=eq(n\\,{f})',
                                        '-frames:v','1','-pix_fmt','rgb24','-f','rawvideo','-'))
    return Image.frombytes('RGB',(1920,1080),raw)


def comparison(b,good,wink,miss,path):
    """Same scale, same decoded instant in each control pair. No painted clues."""
    f = b['first_ring']+5*b['spacing']
    query = still(good,b['first_ring']-1)
    answer = still(good,f)
    ink,green,red = '#153e41','#12745d','#ad1740'
    page = Image.new('RGB',(1680,1240),'#fffbed')
    pen = ImageDraw.Draw(page)

    def text(x,y,s,size,c=ink):
        pen.text((x,y),s,font=ImageFont.load_default(size=size),fill=c,
                 stroke_width=int(size>30),stroke_fill=c)

    def place(image,box,xy,size):
        page.paste(image.crop(box).resize(size,Image.Resampling.LANCZOS),xy)

    text(40,20,'Glasshouse   /   One painting, six answers',48)
    text(40,92,f'QUESTION     F{b["first_ring"]-1}',26,green)
    text(856,92,f'ANSWER     F{f}',26,green)
    place(query,BOX,(40,133),(784,566))
    place(answer,BOX,(856,133),(784,566))
    text(40,740,'A   /   Watch the cat',33)
    text(856,740,'B   /   Check the letter',33)
    eye = (594,390,890,630)
    seal = (621,795,917,1035)
    for x,image,box,caption,c in [(40,answer,eye,'Original painting',green),
                                  (440,still(wink,f),eye,'Wrong eye',red),
                                  (856,answer,seal,'Centred ring',green),
                                  (1256,still(miss,f),seal,'80 px left',red)]:
        place(image,box,(x,800),(384,311))
        text(x,1124,caption,27,c)
    text(40,1178,'All six markers still match.',25)
    text(856,1178,'The art stays put. Only ring 6 moves.',25)
    page.save(path,quality=91,subsampling=0)


def run(folder):
    b = load('glasshouse')
    audit('glasshouse',folder.parent,True)
    source = folder/'glasshouse.mp4'
    proof = json.loads((folder/'proof.json').read_text())
    report = dict(original_sha256=sha(source),source=source_check(b),panel=panel(b,source))
    with tempfile.TemporaryDirectory(dir=folder) as work:
        tmp = Path(work)
        wink,miss = tmp/'wink.mp4',tmp/'miss.mp4'
        _,why = damage(b,source,wink)
        report['wink'] = inspect(b,wink,why)
        require(report['wink']['rejected']==proof['negative_control']['reason'],
                'control disagrees with receipt')
        # Deliberately skip validation for the damaged artist cue only. Compare
        # the output with the original brief and the independent location table.
        bad = deepcopy(b)
        bad['targets'][5]['x'] -= 80
        report['shifted_source'] = source_check(bad)
        require(report['shifted_source']['plate_rgb_sha256']==report['source']['plate_rgb_sha256'],
                'shift control changed the opening art')
        render(bad,miss)
        report['miss'] = inspect(b,miss,'ring displacement at F')
        # Use the same encoded movie against a one-frame-later brief. The
        # changed deadline must reject the first cue, not the artwork.
        at = b['first_ring']
        delta = 1 if at<210 else -1
        retimed = checked(dict(b,first_ring=at+delta))
        early = min(at,at+delta)
        report['timing'] = dict(new_start=at+delta, first_disagreement=early,
            rejected=expect_failure(lambda:verify(retimed,source,tmp/'retimed.jpg'),
                                    f'wrong reveal time at F{early}:'))
        image = folder/'comparison.jpg'
        comparison(b,source,wink,miss,image)
        report['comparison_sha256'] = sha(image)
    audit('glasshouse',folder.parent,True)
    return report


if __name__=='__main__':
    print(json.dumps(run(ROOT/'build/glasshouse'),indent=2,sort_keys=True,allow_nan=False))
