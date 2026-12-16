"""Which presses left a stitch? Compare full decodes, not only their endpoints."""
import hashlib
from pathlib import Path
import subprocess as sp
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from lab.__main__ import audit,write_receipt
from lab.cases.heartline import LIMITS,errors,measure,mutate,summarize
from lab.challenges import challenge
from lab.core import ROOT,checked,load,media_command,render,require,sha
from lab.quality import inspect_streams,verify


def scan(path,b,frames):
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
                if f in frames:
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
    return row,stamps,shots,np.asarray(probes)


def isolate(mode,frames,row,base,altered,original,edited):
    col,dx,dy,radius,key=(25,0,-42,66,'bridge_fraction') if mode=='bridge' else (
        16,138,-126,24,'stitch_fraction')
    require(row['misses']=={k:frames if k==key else [] for k in LIMITS},'wrong detection')
    require(np.array_equal(np.delete(base,col,axis=1),np.delete(altered,col,axis=1)),
            'another measurement changed')
    for f in frames:
        x,y=base[f,:2]+[dx,dy]
        yy,xx=np.where(np.any(original[f]!=edited[f],axis=2))
        require(np.abs(xx-x).max()<radius+7 and np.abs(yy-y).max()<10,'outside seam changed')
        u,v=np.rint(base[f,2:4]).astype(int)
        area=np.s_[v-130:v+17,u-17:u+18]
        require(np.array_equal(original[f][area],edited[f][area]),'needle pixels changed')
    window=[frames[0]-1,*frames,frames[-1]+1]
    require(np.all(altered[frames,col]>.90) and np.all(base[frames,col]<.05),'weak mutation')
    row.update(identical_needle_positions=360,identical_press_states=360,
               identical_hoop_positions=360,identical_last_frame=True,
               altered_pixels_outside_target=0,window=window,
               thread_before=np.round(base[window,col],6).tolist(),
               thread_after=np.round(altered[window,col],6).tolist())


def comparison(path,images,base,r):
    page=Image.new('RGB',(1500,1310),'#251d36')
    pen=ImageDraw.Draw(page)
    ivory,mint,gold='#fff1d6','#7cf3d4','#ffc75e'
    def label(x,y,s,size,col=ivory):
        pen.text((x,y),s,font=ImageFont.load_default(size=size),anchor='lt',fill=col,
                 stroke_width=int(size>40),stroke_fill=col)
    label(43,40,'Heartline    /    The stitch that never happened',49)
    label(44,114,'The needle follows the same path in both columns. Both movies end on the same picture.',28)
    for i,caption in enumerate(('PASS    /    Two separate patches','FAIL    /    Gold crosses the cut')):
        x=42+720*i
        label(x,184,caption,32,mint if not i else gold)
        shot=images['bridge' if i else 'original'][159]
        page.paste(Image.fromarray(shot).resize((694,390),Image.Resampling.LANCZOS),(x,240))
        for index,(f,mode,dx,dy,w,h) in enumerate([(159,'bridge',0,-94,402,148),
                                                   (r+6,'early',115,-109,302,104)]):
            a,b=np.rint(base[f,:2]+[dx,dy]).astype(int)
            rgb=images[mode if i else 'original'][f]
            crop=Image.fromarray(rgb[b-h//2:b+h//2,a-w//2:a+w//2])
            page.paste(crop.resize((694,round(h*694/w)),Image.Resampling.LANCZOS),
                       (x,695 if not index else 1017))
    label(43,648,'F159    /    The cut is complete. The raised needle must leave the gap empty.',25)
    label(43,968,f'F{r+6}    /    Separate test: the first top edge is not due until F{r+24}.',25)
    page.save(path,quality=92,subsampling=0)


def run(folder):
    audit('heartline',ROOT/'build',True)
    master=folder/'heartline.mp4'
    b=load('heartline')
    r=b['return_at']
    cases={'bridge':list(range(157,162)),'early':list(range(r+4,r+8)),
           'needle':[159],'hoop':[159]}
    before,hashes,images,base=scan(master,b,cases['bridge']+cases['early'])
    require(before['status']=='pass','bad original')
    report=dict(frame_index_origin=0,limits=LIMITS,return_at=r,original=before)
    shots={'original':images}
    with tempfile.TemporaryDirectory(dir=folder) as name:
        tmp=Path(name)
        for mode,frames in cases.items():
            path=tmp/(mode+'.mp4')
            sp.run(media_command('-i',master,*mutate(b,mode),'-video_track_timescale','60000',
                                 '-movie_timescale','60000',path),check=True)
            row,stamps,edited,probes=scan(path,b,frames)
            changed=[j for j,(u,v) in enumerate(zip(hashes,stamps,strict=True)) if u!=v]
            require(changed==frames,f'{mode}: altered frames {changed}')
            row['changed_frames']=changed
            if mode in ('needle','hoop'):
                require(row.get('unknown_frames')==frames and row['reason']==f'unknown: {mode} F159',
                        f'wrong occlusion: {row}')
            else:
                require(row['status']=='reject',f'{mode}: {row}')
                isolate(mode,frames,row,base,probes,images,edited)
                shots[mode]=edited
            report[mode]=row
            print('Heartline:',mode,row['reason'],flush=True)
        comparison(tmp/'comparison.jpg',shots,base,r)
        alt=checked(dict(b,return_at=388-r))
        video=tmp/'alternate.mp4'
        render(alt,video)
        good=verify(alt,video,tmp/'alternate.jpg')
        rejected=challenge(alt,video)
        try:
            verify(b,video,tmp/'unexpected.jpg')
        except ValueError as exc:
            require(str(exc).startswith('needle_px F'),str(exc))
            report['alternate']=dict(return_at=alt['return_at'],media_sha256=sha(video),
                                     measurements=good['picture']['measurements'],
                                     negative_control=rejected,rejected_under_original=str(exc))
        else:
            raise ValueError('wrong return accepted')
        report['comparison_sha256']=sha(tmp/'comparison.jpg')
        report['alternate_sheet_sha256']=sha(tmp/'alternate.jpg')
        write_receipt(tmp/'paired.json',report)
        audit('heartline',ROOT/'build',True)
        require(sha(master)==before['media_sha256'],'master changed')
        for item in ('comparison.jpg','alternate.jpg','paired.json'):
            (tmp/item).replace(folder/item)


if __name__=='__main__':
    run(ROOT/'build/heartline')
