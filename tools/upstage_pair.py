"""Keep the endpoints, break the joint; keep the joint, bend one rail."""
import hashlib
from pathlib import Path
import subprocess as sp
import tempfile

import numpy as np
from PIL import Image,ImageDraw,ImageFont

from lab.__main__ import audit,write_receipt
from lab.cases.upstage import (LIMITS,diagnostics,geometry,measure,mutate,summarize)
from lab.challenges import challenge
from lab.core import ROOT,checked,load,media_command,render,require,sha
from lab.quality import inspect_streams,verify

SPAN=list(range(73,78))


def scan(path,b):
    inspect_streams(b,path)
    probes,hashes,images,unknown=[],[],{},{}
    cmd=media_command('-i',path,'-pix_fmt','rgb24','-fps_mode','passthrough','-f','rawvideo','-')
    with sp.Popen(cmd,stdout=sp.PIPE) as sub:
        try:
            for f in range(b['frames']):
                raw=sub.stdout.read(1920*1080*3)
                require(len(raw)==1920*1080*3,f'short read F{f}')
                rgb=np.frombuffer(raw,np.uint8).reshape(1080,1920,3)
                digest=hashlib.sha256(raw).digest()
                require(not hashes or hashes[-1]!=digest,f'unchanged frame F{f}')
                hashes.append(digest)
                if f in SPAN:
                    images[f]=rgb
                try:
                    probes.append(measure(f,b,rgb))
                except ValueError as exc:
                    require(str(exc).startswith('unknown:'),str(exc))
                    unknown[f]=str(exc)
            require(not sub.stdout.read(1) and sub.wait()==0,'bad decode')
        finally:
            if sub.poll() is None:
                sub.kill()
    row=dict(media_sha256=sha(path),frames=len(hashes),adjacent_matches=0)
    if unknown:
        row.update(status='unknown',unknown_frames=list(unknown),reason=next(iter(unknown.values())))
        return row,hashes,images,None
    try:
        summarize(b,probes)
        row['status']='pass'
    except ValueError as exc:
        require(not str(exc).startswith('unknown:'),str(exc))
        row.update(status='reject',reason=str(exc))
    errors=diagnostics(b,probes)
    row.update(misses={k:np.flatnonzero(v>LIMITS[k]).tolist() for k,v in errors.items()},
               button_error_px={str(f):round(float(errors['button_px'][f]),5) for f in SPAN},
               maxima={k:round(float(v.max()),6) for k,v in errors.items()})
    return row,hashes,images,np.asarray(probes)


def isolate(row,original,altered,base,bad,mode):
    # All non-target observations must be exactly equal, not merely in tolerance.
    skip=4 if mode=='button' else 7
    require(np.array_equal(np.delete(base,skip,axis=1),np.delete(bad,skip,axis=1)),
            'an unrelated measurement changed')
    cross,lengths,_=geometry(base)
    other,changed_lengths,_=geometry(bad)
    require(np.array_equal(lengths,changed_lengths) and np.array_equal(cross,other),
            'lengths or axes changed')
    for f in row['changed_frames']:
        y,x=np.where(np.any(altered[f]!=original[f],axis=2))
        if mode=='button':
            require(np.hypot(x-cross[f,0],y-cross[f,1]).max()<51,'outside the face changed')
            require(np.allclose(bad[f,4]-base[f,4],[24,0],atol=.001,rtol=0),
                    'button did not move as intended')
        else:
            require(x.min()>=850 and x.max()<1050 and
                    np.max(np.abs(y-base[f,7].mean()))<14,'outside the rail changed')
    row.update(identical_endpoint_pairs=2*len(base),identical_lengths=lengths.size,
               identical_axis_intersections=len(base),changed_pixels_outside_target=0)


def comparison(path,report,pictures,base):
    page=Image.new('RGB',(1592,1390),'#231835')
    pen=ImageDraw.Draw(page)
    cream,mint,amber='#fff4ca','#91f3c3','#ffb178'
    def label(x,y,text,size,col=cream):
        pen.text((x,y),text,font=ImageFont.load_default(size=size),anchor='lt',fill=col,
                 stroke_width=int(size>=40),stroke_fill=col)
    label(40,35,'Upstage    /    Same height. Same bars. Loose button.',45)
    label(40,112,'Frame 75    /    Follow the blue and orange stripes to their crossing.',29)
    cross,lengths,_=geometry(base)
    u,v=np.rint(cross[75]).astype(int)
    for j,(name,caption) in enumerate([('original','PASS    /    Centred'),('button','FAIL    /    24 px right')]):
        x=40+j*766
        colour=amber if j else mint
        label(x,172,caption,31,colour)
        im=Image.fromarray(pictures[name])
        page.paste(im.crop((440,448,1480,983)).resize((746,384),Image.Resampling.LANCZOS),(x,225))
        detail=im.crop((u-124,v-94,u+124,v+94)).resize((744,564),Image.Resampling.NEAREST)
        page.paste(detail,(x+1,641))
        for dx,dy in [(1,0),(-1,0),(0,1),(0,-1)]:
            pen.line([(x+374+dx*k,924+dy*k) for k in (132,155)],fill=cream,width=4)
        err=report[name]['button_error_px']['75']
        label(x,1236,f'Distance to crossing: {err:.2f} px',29,colour)
    label(40,1317,'The four ticks mark the fitted intersection. Neither bar nor any endpoint moved.',26)
    page.save(path,quality=93,subsampling=0)


def run(folder):
    audit('upstage',ROOT/'build',True)
    b=load('upstage')
    master=folder/'upstage.mp4'
    report=dict(limits=LIMITS,turn=b['turn'],frame_index_origin=0)
    orig,seen,images,base=scan(master,b)
    require(orig['status']=='pass','invalid baseline')
    report['original']=orig
    pictures={'original':images[75]}
    with tempfile.TemporaryDirectory(dir=folder) as temp:
        tmp=Path(temp)
        for mode,reason in [('button','button_px F73:'),('rail','rail_px F75:'),
                            ('shoe','unknown: shoe'),('axis','unknown: orange strut'),
                            ('centre','unknown: button')]:
            path=tmp/(mode+'.mp4')
            sp.run(media_command('-i',master,*mutate(b,mode),'-video_track_timescale','60000',
                                 '-movie_timescale','60000',path),check=True)
            row,hashes,edited,probes=scan(path,b)
            require(row.get('reason','').startswith(reason),f'{mode}: {row}')
            changed=[i for i,(a,c) in enumerate(zip(seen,hashes,strict=True)) if a!=c]
            require(changed==(SPAN if mode=='button' else [75]),f'{mode}: {changed}')
            row['changed_frames']=changed
            if mode in ('button','rail'):
                require(row['misses']=={k:changed if k==mode+'_px' else [] for k in LIMITS},
                        f'wrong detection span: {row}')
                isolate(row,images,edited,base,probes,mode)
                if mode=='button':
                    pictures[mode]=edited[75]
            else:
                require(row['unknown_frames']==[75],'wrong missing reference')
            report[mode]=row
            print('Upstage:',mode,row['reason'],flush=True)

        alt=checked(dict(b,turn=120 if b['turn']==150 else 150))
        path=tmp/'alternate.mp4'
        render(alt,path)
        good=verify(alt,path,tmp/'alternate.jpg')
        negative=challenge(alt,path)
        try:
            verify(b,path,tmp/'unexpected.jpg')
        except ValueError as exc:
            require(str(exc).startswith('deck_px F'),str(exc))
            report['alternate']=dict(media_sha256=sha(path),rejected_under_original=str(exc),
                                     measurements=good['picture']['measurements'],
                                     negative_control=negative)
        else:
            raise ValueError('wrong turn accepted')
        comparison(tmp/'comparison.jpg',report,pictures,base)
        report['comparison_sha256']=sha(tmp/'comparison.jpg')
        report['alternate_sheet_sha256']=sha(tmp/'alternate.jpg')
        write_receipt(tmp/'paired.json',report)
        audit('upstage',ROOT/'build',True)
        require(sha(master)==orig['media_sha256'],'master changed')
        for name in ('comparison.jpg','alternate.jpg','paired.json'):
            (tmp/name).replace(folder/name)


if __name__=='__main__':
    run(ROOT/'build/upstage')
