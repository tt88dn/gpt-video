"""Compare a full half-pitch shift, three local slips and an unreadable wheel."""
import hashlib
from pathlib import Path
import subprocess as sp
import tempfile
from unittest.mock import patch

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from lab.__main__ import audit, write_receipt
from lab.cases.bloomwork import (CONTACT_PX, MESH_PITCH, RUBY_DEG, STEP_DEG,
                                diagnostics, measure, mutate, summarize)
from lab.core import ROOT, load, media_command, render, require, sha
from lab.quality import inspect_streams
from lab.scenes import bloomwork

FRAMES = (0,94,310)


def offset_render(b,out):
    """Only the negative source is changed. The verifier never sees this function."""
    original=bloomwork.pose

    def shifted(frame,brief):
        a,z=original(frame,brief)
        return a,z+10  # Half of 360 / 18, on every frame.

    with patch.object(bloomwork,'pose',shifted):
        render(b,out)


def digest(array):
    return hashlib.sha256(array.tobytes()).digest()


def scan(b,path):
    inspect_streams(b,path)
    cmd=media_command('-i',path,'-map','0:v:0','-pix_fmt','rgb24',
                      '-fps_mode','passthrough','-f','rawvideo','-')
    rows,hashes,missing,images=[],[],[],{}
    with sp.Popen(cmd,stdout=sp.PIPE) as proc:
        try:
            for f in range(b['frames']):
                raw=proc.stdout.read(1080*1920*3)
                require(len(raw)==1080*1920*3,f'incomplete decode F{f}')
                rgb=np.frombuffer(raw,np.uint8).reshape(1080,1920,3)
                parts=dict(frame=hashlib.sha256(raw).digest(),
                           turquoise_body=digest(rgb[172:908,304:1008]),
                           gold_body=digest(rgb[372:708,1176:1512]),
                           contact=digest(rgb[468:612,1014:1094]),
                           gold_far_side=digest(rgb[218:862,1552:1654]))
                require(not hashes or parts['frame']!=hashes[-1]['frame'],f'hold at F{f}')
                hashes.append(parts)
                if f in FRAMES:
                    images[f]=Image.fromarray(rgb)
                try:
                    rows.append(measure(f,b,rgb))
                except ValueError as exc:
                    require(str(exc).startswith('unknown:'),str(exc))
                    missing.append((f,str(exc)))
            require(not proc.stdout.read(1) and proc.wait()==0,'decode did not finish')
        finally:
            if proc.poll() is None:
                proc.kill()
    result=dict(media_sha256=sha(path),decoded_frames=len(hashes),adjacent_matches=0)
    if missing:
        result.update(status='unknown',unknown_frames=[f for f,_ in missing],
                      reason=missing[0][1])
        return result,hashes,images,None
    d=diagnostics(b,rows)
    try:
        summarize(b,rows)
        result.update(status='pass')
    except ValueError as exc:
        result.update(status='unknown' if str(exc).startswith('unknown:') else 'reject',
                      reason=str(exc))
    result.update(max_step_error_deg=round(float(d['step_deg'].max()),6),
                  max_angle_error_deg=round(float(d['angle_deg'].max()),6),
                  max_contact_error_px=round(float(d['contact_px'].max()),6),
                  min_phase_error_pitch=round(float(d['mesh_pitch'].min()),6),
                  max_phase_error_pitch=round(float(d['mesh_pitch'].max()),6),
                  phase_misses=int(np.sum(d['mesh_pitch']>MESH_PITCH)),
                  contact_misses=int(np.sum(d['contact_px']>CONTACT_PX)),
                  angle_misses=int(np.sum(d['angle_deg']>RUBY_DEG)))
    return result,hashes,images,d


def plate(good,bad,path):
    paper=Image.new('RGB',(1488,1020),'#081b2a')
    draw=ImageDraw.Draw(paper)
    warm,mint,red='#ffdfa4','#65e3cf','#ffa277'

    def label(x,y,value,size,color=warm):
        draw.text((x,y),value,font=ImageFont.load_default(size=size),
                  fill=color,stroke_width=int(size>28),stroke_fill=color,anchor='lt')

    label(34,28,'Bloomwork   /   Same speed, different mesh',43)
    label(34,91,'Both wheels reverse together. Watch the dark gap between the teeth in these matched decoded frames.',24,'#f0f0e0')
    for i,(result,images,name,colour) in enumerate([
            (*good,'PASS   /   Teeth alternate',mint),(*bad,'FAIL   /   Gold wheel shifted by half a tooth',red)]):
        x=34+i*720
        label(x,145,name,29,colour)
        paper.paste(images[94].resize((688,387),Image.Resampling.LANCZOS),(x,191))
        for j,f in enumerate(FRAMES):
            u=x+234*j
            label(u,595,f'F{f:03d}',22,colour)
            paper.paste(images[f].crop((946,380,1166,700)),(u,628))
        label(x,968,'Peak step error: %.3f deg/frame   |   Phase misses: %d/360' %
              (result['max_step_error_deg'],result['phase_misses']),21,'#f0f0e0')
    paper.save(path,quality=92,subsampling=0)


def run(folder):
    audit('bloomwork',ROOT/'build',True)
    b=load('bloomwork')
    source=folder/'bloomwork.mp4'
    good,original,a,_=scan(b,source)
    require(good['status']=='pass','positive does not pass')
    report=dict(original=good,step_limit_deg=STEP_DEG,phase_limit_pitch=MESH_PITCH,
                frame_numbers=list(FRAMES),matched_overview_frame=94)
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        shifted=Path(tmp)/'half.mp4'
        offset_render(b,shifted)
        bad,_,z,_=scan(b,shifted)
        require(bad.get('reason','').startswith('tooth phase F0:')
                and bad['phase_misses']==360 and bad['min_phase_error_pitch']>.47
                and bad['max_step_error_deg']<=STEP_DEG,'offset control not isolated')
        report['constant_10_degree_offset']=bad
        plate((good,a),(bad,z),Path(tmp)/'comparison.jpg')
        cases={'rim':('tooth phase F92:',('gold_body','contact')),
               'mesh':('contact profile F92:',('gold_body','gold_far_side')),
               'shaft':('ruby angle F92:',('contact','gold_far_side')),
               'cover':('unknown: ruby 2',('contact','gold_far_side'))}
        for mode,(expected,parts) in cases.items():
            output=Path(tmp)/(mode+'.mp4')
            cmd=media_command('-i',source,*mutate(mode),'-video_track_timescale','60000',
                              '-movie_timescale','60000',output)
            sp.run(cmd,check=True)
            entry,observed,_,data=scan(b,output)
            require(entry.get('reason','').startswith(expected),f'{mode}: {entry}')
            changed=[i for i,(u,v) in enumerate(zip(original,observed)) if u['frame']!=v['frame']]
            require(changed==([94] if mode=='cover' else list(range(92,97))),f'{mode} range')
            if mode=='cover':
                require(entry.get('unknown_frames')==[94],'occlusion did not block one frame')
            else:
                key,limit={'rim':('mesh_pitch',MESH_PITCH),'mesh':('contact_px',CONTACT_PX),
                           'shaft':('angle_deg',RUBY_DEG)}[mode]
                require(np.flatnonzero(data[key]>limit).tolist()==changed,f'{mode} misses')
            checks={}
            for part in ('turquoise_body',*parts):
                checks[part]=sum(u[part]==v[part] for u,v in zip(original,observed))
                require(checks[part]==360,f'{mode} leaked into {part}')
            entry.update(changed_frames=changed,identical_rgb_region_hashes=checks)
            report[mode]=entry
        report['comparison_sha256']=sha(Path(tmp)/'comparison.jpg')
        write_receipt(Path(tmp)/'paired.json',report)
        audit('bloomwork',ROOT/'build',True)
        require(sha(source)==good['media_sha256'],'master replaced during comparison')
        for name in ('comparison.jpg','paired.json'):
            (Path(tmp)/name).replace(folder/name)
    print('Bloomwork: half-pitch, rim, mesh and shaft rejected; covered ruby unknown.')


if __name__=='__main__':
    run(ROOT/'build/bloomwork')
