"""Overtone: isolate the signed half-wave and preserve every unsigned reading."""
import hashlib
from pathlib import Path
import subprocess as sp
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from lab.__main__ import audit,write_receipt
from lab.cases.overtone import LIMITS,errors,measure,mutate,summarize,sites,unresolved
from lab.challenges import challenge
from lab.core import ROOT,checked,load,media_command,render,require,sha
from lab.quality import inspect_streams,verify


def scan(path,b):
    inspect_streams(b,path)
    stamps,shots,probes,missing=[],{},[],{}
    cmd=media_command('-i',path,'-pix_fmt','rgb24','-fps_mode','passthrough','-f','rawvideo','-')
    with sp.Popen(cmd,stdout=sp.PIPE) as stream:
        try:
            for f in range(b['frames']):
                raw=stream.stdout.read(1920*1080*3)
                require(len(raw)==1920*1080*3,f'incomplete picture F{f}')
                stamp=hashlib.sha256(raw).digest()
                require(not stamps or stamp!=stamps[-1],f'repeat F{f}')
                stamps.append(stamp)
                rgb=np.frombuffer(raw,np.uint8).reshape(1080,1920,3)
                if 147<=f<=153:
                    shots[f]=rgb
                try:
                    probes.append(measure(f,b,rgb))
                except ValueError as exc:
                    require(str(exc).startswith('unknown:'),str(exc))
                    missing[f]=str(exc)
            require(not stream.stdout.read(1) and stream.wait()==0,'failed decode')
        finally:
            if stream.poll() is None:
                stream.kill()
    row=dict(media_sha256=sha(path),frames=len(stamps),first_rgb_sha256=stamps[0].hex(),
             last_rgb_sha256=stamps[-1].hex(),
             adjacent_matches=0)
    if missing:
        row.update(status='unknown',reason=next(iter(missing.values())),unknown_frames=list(missing))
        return row,stamps,shots,None
    weak=unresolved(b,sites(np.asarray(probes)[:,5:]))
    if len(weak):
        row.update(status='unknown',reason=f'unknown: sign F{weak[0]}',unknown_frames=weak.tolist())
        return row,stamps,shots,None
    e=errors(b,probes)
    try:
        summarize(b,probes)
        row['status']='pass'
    except ValueError as exc:
        require(not str(exc).startswith('unknown:'),str(exc))
        row.update(status='reject',reason=str(exc))
    row.update(misses={k:np.flatnonzero(v>LIMITS[k]).tolist() for k,v in e.items()},
               maxima={k:round(float(v.max()),6) for k,v in e.items()})
    return row,stamps,shots,np.array(probes)


def isolate(row,base,edited,original,mirror):
    frames=list(range(148,153))
    expected={key:[] for key in LIMITS}
    expected.update(phase_mismatch=frames,signed_profile_px=frames,quarter_step_px=frames+[153])
    require(row['misses']==expected,'unexpected error in signed control: '+str(row['misses']))
    require(np.array_equal(base[:,:5],edited[:,:5]),'bridge or span changed')
    wave,flipped=base[:,5:],edited[:,5:]
    require(np.array_equal(np.abs(wave),np.abs(flipped)),'unsigned profile changed')
    require(np.array_equal(wave[:,:602],flipped[:,:602]) and
            np.array_equal(wave[:,-2:],flipped[:,-2:]),'left, node or endpoint changed')
    require(np.array_equal(wave[frames,602:-2],-flipped[frames,602:-2]),'incomplete reflection')
    for f in frames:
        old,new=original[f],mirror[f]
        y,x=np.where(np.any(old!=new,axis=2))
        require(x.min()>=962 and x.max()<1558 and y.min()>=380 and y.max()<700,
                f'intervention changed the wrong region F{f}')
        require(np.array_equal(new[380:700,962:1558],old[380:700,962:1558][::-1]),
                f'not an exact decoded reflection F{f}')
    row.update(identical_bridge_pairs=len(base),identical_absolute_readings=wave.size,
               identical_left_halves=len(base),identical_centres=len(base),identical_end_pairs=len(base),
               exact_rgb_reflections=len(frames),window=list(range(147,154)),
               left_centre_right_before_px=sites(wave)[147:154].tolist(),
               left_centre_right_after_px=sites(flipped)[147:154].tolist())


def comparison(path,images,base,edited,mode):
    page=Image.new('RGB',(1512,1096),'#0a142b')
    pen=ImageDraw.Draw(page)
    ivory,mint,gold='#ffedbe','#6bf0df','#ffbb4c'
    def label(x,y,s,size,col=ivory):
        pen.text((x,y),s,font=ImageFont.load_default(size=size),anchor='lt',fill=col,
                 stroke_width=int(size>39),stroke_fill=col)
    def paste(rgb,xy,wh):
        page.paste(Image.fromarray(rgb).resize(wh,Image.Resampling.LANCZOS),xy)
    label(38,34,'Overtone   /   The sign of a string',50)
    relation='opposite sides of the rest line' if mode==2 else 'the same side of the rest line'
    label(40,107,f'Mode {mode} requires the two quarter points on {relation}. Positive is down.',29)
    for i,(name,status,c,values) in enumerate([('original','PASS',mint,base),('mirror','FAIL',gold,edited)]):
        x=36+i*728
        label(x+4,172,f'{status}    /    F150    /    '+('As drawn' if not i else 'Right lobe reflected'),31,c)
        paste(images[name][150],(x,218),(712,401))
        q=sites(values[150:151,5:])[0]
        for j,key in enumerate(['Left quarter','Centre','Right quarter']):
            label(x+24+230*j,652,key,24)
            label(x+24+230*j,694,f'{q[j]:+.1f} px',30,c)
    label(40,786,'The faulty clip   /   Only five frames change. Both ends and the middle match.',29)
    for i,f in enumerate(range(147,154)):
        x=40+206*i
        paste(images['mirror'][f][376:704,942:1578],(x,851),(195,101))
        label(x+68,974,f'F{f}',24,gold if 148<=f<=152 else mint)
    label(40,1034,'Right half, decoded at 60 fps. Every absolute displacement still matches.',23)
    page.save(path,quality=93,subsampling=0)


def run(folder):
    audit('overtone',ROOT/'build',True)
    b=load('overtone')
    master=folder/'overtone.mp4'
    before,hashes,images,base=scan(master,b)
    require(before['status']=='pass','bad original')
    report=dict(frame_index_origin=0,limits=LIMITS,original=before)
    with tempfile.TemporaryDirectory(dir=folder) as name:
        tmp=Path(name)
        for mode,why in [('mirror','phase_mismatch F148:'),('centre','unknown: strand F150'),
                         ('bridge','unknown: bridge 320 F150'),('flat','unknown: sign F150')]:
            path=tmp/(mode+'.mp4')
            sp.run(media_command('-i',master,*mutate(mode),'-video_track_timescale','60000',
                                 '-movie_timescale','60000',path),check=True)
            row,stamps,edited,probes=scan(path,b)
            frames=list(range(148,153)) if mode=='mirror' else [150]
            changed=[j for j,(u,v) in enumerate(zip(hashes,stamps,strict=True)) if u!=v]
            require(changed==frames and row.get('reason','').startswith(why),f'{mode}: {row}')
            row['changed_frames']=changed
            if mode=='mirror':
                require(row['status']=='reject','wrong phase not rejected')
                isolate(row,base,probes,images,edited)
                comparison(tmp/'comparison.jpg',dict(original=images,mirror=edited),base,probes,b['mode'])
            else:
                require(row.get('unknown_frames')==frames,f'wrong occlusion: {row}')
                if mode=='flat':
                    require(stamps[150]==hashes[0],'flat crossing not copied from original')
                    row['source_frame']=0
                try:
                    verify(b,path,tmp/'unexpected.jpg')
                except ValueError as exc:
                    require(str(exc).startswith(why),str(exc))
                else:
                    raise ValueError('unknown reading accepted')
            report[mode]=row
            print('Overtone:',mode,row['reason'],flush=True)
        alt=checked(dict(b,mode=3-b['mode']))
        video=tmp/'alternate.mp4'
        render(alt,video)
        good=verify(alt,video,tmp/'alternate.jpg')
        rejected=challenge(alt,video)
        try:
            verify(b,video,tmp/'unexpected.jpg')
        except ValueError as exc:
            expected='centre_px F1:' if b['mode']==2 else 'unknown: sign F1'
            require(str(exc).startswith(expected),str(exc))
            report['alternate']=dict(mode=alt['mode'],media_sha256=sha(video),
                                     measurements=good['picture']['measurements'],
                                     negative_control=rejected,rejected_under_original=str(exc))
        else:
            raise ValueError('wrong mode accepted')
        report['comparison_sha256']=sha(tmp/'comparison.jpg')
        report['alternate_sheet_sha256']=sha(tmp/'alternate.jpg')
        write_receipt(tmp/'paired.json',report)
        audit('overtone',ROOT/'build',True)
        require(sha(master)==before['media_sha256'],'master changed')
        for item in ('comparison.jpg','alternate.jpg','paired.json'):
            (tmp/item).replace(folder/item)


if __name__=='__main__':
    run(ROOT/'build/overtone')
