"""Measure a camera-corrected echo, a single stale wing and two lost references."""
import hashlib
from pathlib import Path
import subprocess as sp
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from lab.__main__ import audit, write_receipt
from lab.cases.stillwater import LIMITS, diagnostics, measure, mutate, summarize
from lab.core import ROOT, load, media_command, require, sha
from lab.quality import inspect_streams


def timing(probes):
    """An independent lag estimate is meaningful only on the moving interval."""
    source = np.array([p['source'] for p in probes])
    reflected = np.array([p['reflected'] for p in probes])
    rms = {}
    for lag in range(-4,5):
        err = reflected[64:88] - source[64-lag:88-lag]
        rms[lag] = round(float(np.sqrt(np.mean((err**2).sum(axis=1)))),5)
    order = sorted(rms,key=rms.get)
    require(rms[order[0]] < 1 and rms[order[1]]-rms[order[0]] > 3,
            'unknown: lag not uniquely resolved in moving window')
    return dict(interval_inclusive=[64,87],rms_px=rms,measured_lag_frames=order[0])


def scan(b,path):
    inspect_streams(b,path)
    cmd = media_command('-i',path,'-pix_fmt','rgb24','-fps_mode','passthrough','-f','rawvideo','-')
    probes,hashes,unknown,stills = [],[],{},{}
    with sp.Popen(cmd,stdout=sp.PIPE) as proc:
        try:
            for f in range(b['frames']):
                raw = proc.stdout.read(1920*1080*3)
                require(len(raw)==1920*1080*3,f'partial decode F{f}')
                rgb = np.frombuffer(raw,np.uint8).reshape(1080,1920,3)
                # The upper bird stays above y=480 at both mutation windows.
                # Lower-eye crop only used to isolate the F136 wing fault.
                checks = dict(frame=hashlib.sha256(raw).digest(),
                              upper=hashlib.sha256(rgb[:480]).digest(),
                              hover_eye=hashlib.sha256(rgb[672:774,1024:1104].tobytes()).digest())
                require(not hashes or checks['frame']!=hashes[-1]['frame'],f'duplicated F{f}')
                hashes.append(checks)
                if f in (74,136):
                    stills[f] = Image.fromarray(rgb)
                try:
                    probes.append(measure(f,b,rgb))
                except ValueError as exc:
                    require(str(exc).startswith('unknown:'),str(exc))
                    unknown[f] = str(exc)
            require(not proc.stdout.read(1) and proc.wait()==0,'incomplete decode')
        finally:
            if proc.poll() is None:
                proc.kill()
    entry = dict(media_sha256=sha(path),decoded_frames=len(hashes),adjacent_matches=0)
    if unknown:
        entry.update(status='unknown',unknown_frames=list(unknown),reason=next(iter(unknown.values())))
        return entry,hashes,stills,None
    try:
        summarize(b,probes)
        entry.update(status='pass')
    except ValueError as exc:
        require(not str(exc).startswith('unknown:'),str(exc))
        entry.update(status='reject',reason=str(exc))
    d = diagnostics(b,probes)
    entry.update(moving=timing(probes),maxima={k:round(float(v.max()),6) for k,v in d.items()},
                 misses={k:np.flatnonzero(v>LIMITS[k]).tolist() for k,v in d.items()},
                 hover_max_eye_px=round(float(d['mirror_px'][124:b['second_launch']+1].max()),6))
    return entry,hashes,stills,d


def comparison(stills,data,path,b):
    """Same coordinates and scale on both sides. Guides only on the eye details."""
    im = Image.new('RGB',(1504,1222),'#0b1436')
    pen = ImageDraw.Draw(im)
    white,aqua,orange = '#ffedc3','#62f3ce','#ff9f61'
    def text(x,y,value,size,col=white):
        pen.text((x,y),value,font=ImageFont.load_default(size=size),fill=col,anchor='lt',
                 stroke_width=int(size>30),stroke_fill=col)

    text(32,27,'Stillwater   /   A two-frame echo',45)
    text(32,92,'F074   /   Follow the green eye. Both versions have the same flight, shoreline and camera move.',26)
    # Follow a revised flight height using only the approved upper eye;
    # the delayed version must never be given its own crop alignment.
    p = measure(74,b,np.asarray(stills['original'][74]))
    line = 540 + p['camera'][1]
    y = round(line-p['source'][1])
    for i,name in enumerate(('original','late')):
        x = 32+i*736
        col = (aqua,orange)[i]
        text(x,151,('PASS    /    In sync','FAIL    /    Reflection 33 ms late')[i],31,col)
        hero = stills[name][74]
        im.paste(hero.resize((704,396),Image.Resampling.LANCZOS),(x,200))
        # Magnify matched crops without aligning their eyes independently.
        for j,cy in enumerate((y,2*line-1-y)):
            src = hero.crop((834,cy-32,986,cy+32))
            u = x+356*j
            im.paste(src.resize((348,147),Image.Resampling.LANCZOS),(u,611))
            for v in (611,743):
                pen.rectangle((u+173,v,u+176,v+14),fill=white)
            text(u,772,('Bird','Reflection')[j],22)
        text(x,824,'Eye mismatch: %.2f px' % data[name]['mirror_px'][74],25,col)
    text(32,893,'F136   /   The bird hovers. Both eyes match, but the wing on the right is two frames behind.',26)
    for i,name in enumerate(('original','feathers')):
        x = 32+i*736
        im.paste(stills[name][136].crop((620,638,1324,892)),(x,940))
        text(x+12,955,'%.1f%% fan mismatch' % (data[name]['fan_loss'][136]*100),22,(aqua,orange)[i])
    im.save(path,quality=93,subsampling=0)


def run(folder):
    audit('stillwater',ROOT/'build',True)
    b = load('stillwater')
    source = folder/'stillwater.mp4'
    stills,values = {},{}
    good,baseline,stills['original'],values['original'] = scan(b,source)
    require(good['status']=='pass' and good['moving']['measured_lag_frames']==0,'bad original')
    report = dict(original=good,limits=LIMITS,comparison_frames=[74,136])
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        for mode,interval,expected in [('late',list(range(64,88)),'mirror_px F64:'),
                                       ('feathers',[136],'fan_loss F136:'),
                                       ('eye',[74],'unknown: eye'),
                                       ('shore',[74],'unknown: broken')]:
            path = Path(tmp)/(mode+'.mp4')
            sp.run(media_command('-i',source,*mutate(mode),'-video_track_timescale','60000',
                                 '-movie_timescale','60000',path),check=True)
            entry,digests,stills[mode],values[mode] = scan(b,path)
            require(entry.get('reason','').startswith(expected),f'{mode}: {entry}')
            changed = [f for f,(a,z) in enumerate(zip(baseline,digests)) if a['frame']!=z['frame']]
            require(changed==interval,'unexpected mutation window')
            parts = ['upper','hover_eye'] if mode=='feathers' else ['upper']
            matches = {k:sum(a[k]==z[k] for a,z in zip(baseline,digests)) for k in parts}
            require(min(matches.values())==b['frames'],f'{mode}: altered protected pixels')
            entry.update(changed_frames=changed,identical_rgb_hashes=matches)
            if mode in ('late','feathers'):
                misses = entry['misses']
                require(not misses['camera_px'] and not misses['flight_px'],'source changed')
                require(misses['mirror_px']==(interval if mode=='late' else []),'eye miss interval')
                require(misses['fan_loss']==interval,'wing miss interval')
                lag = entry['moving']['measured_lag_frames']
                require(lag==(2 if mode=='late' else 0),'lag not recovered')
            else:
                require(entry['unknown_frames']==interval,'unknown range mismatch')
            report[mode] = entry
        comparison(stills,values,Path(tmp)/'comparison.jpg',b)
        report['comparison_sha256'] = sha(Path(tmp)/'comparison.jpg')
        write_receipt(Path(tmp)/'paired.json',report)
        audit('stillwater',ROOT/'build',True)
        require(sha(source)==good['media_sha256'],'source changed')
        for name in ('comparison.jpg','paired.json'):
            (Path(tmp)/name).replace(folder/name)
    print('Stillwater: 2-frame lag and a stale wing rejected; lost eye or shoreline unknown.')


if __name__=='__main__':
    run(ROOT/'build/stillwater')
