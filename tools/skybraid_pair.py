"""Skybraid controls. Compare the whole decode before showing the local change."""
import hashlib
from pathlib import Path
import subprocess as sp
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from lab.__main__ import audit,write_receipt
from lab.cases.skybraid import LIMITS,NAMES,errors,measure,mutate,summarize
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
    row=dict(media_sha256=sha(path),frames=len(stamps),last_rgb_sha256=stamps[-1].hex(),
             adjacent_matches=0)
    if missing:
        row.update(status='unknown',reason=next(iter(missing.values())),unknown_frames=list(missing))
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


def isolate(row,base,edited,original,swapped):
    frames=list(range(148,153))
    require(row['misses']=={k:frames if k=='order_errors' else [] for k in LIMITS},'wrong fault')
    require(np.array_equal(np.delete(base,15,axis=1),np.delete(edited,15,axis=1)),
            'another measurement changed')
    distance=[]
    for f in frames:
        yy,xx=np.where(np.any(original[f]!=swapped[f],axis=2))
        d=np.abs(xx-base[f,8])+np.abs(yy-base[f,9])
        require(d.max()<=68,'changed pixels outside the crossing')
        distance.append(round(float(d.max()),5))
    row.update(identical_crossing_positions=900,identical_slopes=1800,
               identical_terminals=1200,identical_last_frame=True,
               maximum_changed_pixel_l1_px=distance,outside_68px_diamond_changed=0,
               middle_before=[NAMES[int(j)] for j in base[147:154,15]],
               middle_after=[NAMES[int(j)] for j in edited[147:154,15]],
               window=list(range(147,154)))


def comparison(path,images,b):
    page=Image.new('RGB',(1472,1250),'#190f2c')
    pen=ImageDraw.Draw(page)
    ivory,mint,gold='#fff0d2','#61e4cc','#ffc563'
    def label(x,y,s,size,col=ivory):
        pen.text((x,y),s,font=ImageFont.load_default(size=size),anchor='lt',fill=col,
                 stroke_width=int(size>39),stroke_fill=col)
    def paste(rgb,xy,wh):
        page.paste(Image.fromarray(rgb).resize(wh,Image.Resampling.LANCZOS),xy)
    label(40,35,'Skybraid   /   Which ribbon is on top?',48)
    label(42,104,'Watch the middle crossing. Both movies have the same paths, endpoints and final frame.',27)
    first=b['first_over'].title()
    middle='Rose' if first=='Jade' else 'Jade'
    for j,(mode,caption,colour) in enumerate([('original',f'PASS    /    {middle} crosses over',mint),
                                              ('swap',f'FAIL    /    {first} crosses over',gold)]):
        x=40+704*j
        label(x,167,caption,31,colour)
        paste(images[mode][150],(x,220),(688,387))
        paste(images[mode][150][448:632,809:1111],(x,624),(688,419))
    label(40,1072,'F147',24)
    label(40,1110,'to F153',24)
    label(40,1160,'Faulty clip',22,gold)
    for i,f in enumerate(range(147,154)):
        x=222+173*i
        paste(images['swap'][f][480:600,895:1025],(x,1061),(148,137))
        label(x+38,1210,f'F{f}',22,gold if 148<=f<=152 else mint)
    page.save(path,quality=93,subsampling=0)


def run(folder):
    audit('skybraid',ROOT/'build',True)
    b=load('skybraid')
    master=folder/'skybraid.mp4'
    before,hashes,images,base=scan(master,b)
    require(before['status']=='pass','bad original')
    report=dict(frame_index_origin=0,limits=LIMITS,original=before)
    sheets={'original':images}
    with tempfile.TemporaryDirectory(dir=folder) as name:
        tmp=Path(name)
        for mode,why in [('swap','order_errors F148:'),('arm','unknown: free span C2 F150'),
                         ('centre','unknown: overlap C2 F150')]:
            path=tmp/(mode+'.mp4')
            sp.run(media_command('-i',master,*mutate(mode),'-video_track_timescale','60000',
                                 '-movie_timescale','60000',path),check=True)
            row,stamps,edited,probes=scan(path,b)
            frames=list(range(148,153)) if mode=='swap' else [150]
            changed=[j for j,(u,v) in enumerate(zip(hashes,stamps,strict=True)) if u!=v]
            require(changed==frames and row.get('reason','').startswith(why),f'{mode}: {row}')
            row['changed_frames']=changed
            if mode=='swap':
                require(row['status']=='reject','order not rejected')
                isolate(row,base,probes,images,edited)
                sheets[mode]=edited
                comparison(tmp/'comparison.jpg',sheets,b)
            else:
                require(row.get('unknown_frames')==frames,f'wrong occlusion: {row}')
            report[mode]=row
            print('Skybraid:',mode,row['reason'],flush=True)
        alt=checked(dict(b,first_over=NAMES[1-NAMES.index(b['first_over'])]))
        video=tmp/'alternate.mp4'
        render(alt,video)
        good=verify(alt,video,tmp/'alternate.jpg')
        rejected=challenge(alt,video)
        try:
            verify(b,video,tmp/'unexpected.jpg')
        except ValueError as exc:
            require(str(exc).startswith('order_errors F0:'),str(exc))
            report['alternate']=dict(first_over=alt['first_over'],media_sha256=sha(video),
                                     measurements=good['picture']['measurements'],
                                     negative_control=rejected,rejected_under_original=str(exc))
        else:
            raise ValueError('wrong layer brief accepted')
        report['comparison_sha256']=sha(tmp/'comparison.jpg')
        report['alternate_sheet_sha256']=sha(tmp/'alternate.jpg')
        write_receipt(tmp/'paired.json',report)
        audit('skybraid',ROOT/'build',True)
        require(sha(master)==before['media_sha256'],'master changed')
        for item in ('comparison.jpg','alternate.jpg','paired.json'):
            (tmp/item).replace(folder/item)


if __name__=='__main__':
    run(ROOT/'build/skybraid')
