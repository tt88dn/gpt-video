"""Compare decoded evidence, not renderer coordinates, inside and outside the glass."""
import hashlib
from pathlib import Path
import subprocess as sp
import tempfile

import numpy as np
from PIL import Image,ImageDraw,ImageFont

from lab.__main__ import audit,write_receipt
from lab.cases.wayfinder import (LIMITS,PORTS,diagnostics,geometry,measure,mutate,summarize)
from lab.core import ROOT,checked,load,media_command,render,require,sha
from lab.quality import inspect_streams,verify

SPAN=list(range(148,153))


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
                if f in SPAN or f+8 in SPAN:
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
               position_error_px={str(f):round(float(errors['position_px'][f]),5) for f in SPAN},
               worst_power_error=round(float(errors['power_error'].max()),7))
    return row,hashes,images,np.array(probes)


def check_insert(row,original,altered,base,bad):
    require(np.array_equal(base[:,:5],bad[:,:5]),'jewels or bezel moved')
    _,_,_,old_scale=geometry(base)
    _,_,_,new_scale=geometry(bad)
    require(np.allclose(new_scale[SPAN],old_scale[np.array(SPAN)-8],atol=1e-10,rtol=0),
            'source scale changed')
    identical=0
    for f in SPAN:
        x,y=(2*np.rint(base[f,4]/2)).astype(int)
        u,v=(2*np.rint(base[f-8,4]/2)).astype(int)
        # In decoded RGB the centre crop must be a literal copy of the earlier one.
        tile=altered[f][y-186:y+186,x-186:x+186]
        require(np.array_equal(tile,original[f-8][v-186:v+186,u-186:u+186]),'wrong insert')
        require(np.allclose(bad[f,5:]-base[f-8,5:],[x-u,y-v],atol=1e-9,rtol=0),
                'port displacement differs from crop displacement')
        yy,xx=np.where(np.any(altered[f]!=original[f],axis=2))
        require(np.hypot(xx-x,yy-y).max()<295,'exterior changed')
        identical+=tile.shape[0]*tile.shape[1]
    row.update(unchanged_exterior_references=len(base)*5,source_frames=[f-8 for f in SPAN],
               source_crop_identical_rgb_pixels=identical,changed_pixels_outside_radius_295=0,
               unchanged_source_side_lengths=3*len(SPAN))


def comparison(path,b,report,frames,base):
    page=Image.new('RGB',(1580,1520),'#0b313e')
    pen=ImageDraw.Draw(page)
    paper,mint,amber='#fff4d5','#98f3ce','#ffbc7a'
    def title(x,y,text,size,col=paper):
        pen.text((x,y),text,font=ImageFont.load_default(size=size),anchor='lt',fill=col,
                 stroke_width=int(size>=40),stroke_fill=col)
    title(40,32,'Wayfinder    /    Same zoom. Wrong shore.',48)
    title(40,109,'Frame 150    /    The rim and the four blue compass jewels are identical.',29)
    maps,rims,_,_=geometry(base)
    target=rims[150]+b['power']*(maps[150]+PORTS[0]-rims[150])
    u,v=np.rint(target).astype(int)
    for j,(name,label) in enumerate([('original','PASS    /    Current view'),('stale','FAIL    /    Eight frames late')]):
        x=40+j*764
        colour=mint if j==0 else amber
        title(x,171,label,31,colour)
        im=Image.fromarray(frames[name])
        page.paste(im.crop((592,220,1328,956)),(x,222))
        err=report[name]['position_error_px']['150']
        title(x,977,f"{b['power']:.1f}x    /    Largest position error: {err:.2f} px",27,colour)
        detail=im.crop((u-74,v-35,u+110,v+69)).resize((736,416),Image.Resampling.NEAREST)
        page.paste(detail,(x,1030))
        # Hairlines on the detail alone register the target, not the observed star.
        for ax,ay in [(1,0),(-1,0),(0,-1),(0,1)]:
            for width,c in [(7,'#103948'),(3,paper)]:
                pen.line([(x+298+ax*k,1172+ay*k) for k in (102,127)],fill=c,width=width)
    title(40,1465,'Detail    /    The four ticks mark where the pink star should be.',26)
    page.save(path,quality=92,subsampling=0)


def run(folder):
    audit('wayfinder',ROOT/'build',True)
    b=load('wayfinder')
    master=folder/'wayfinder.mp4'
    report=dict(limits=LIMITS,power=b['power'],frame_index_origin=0)
    orig,seen,images,base=scan(master,b)
    require(orig['status']=='pass','invalid baseline')
    report['original']=orig
    frames={'original':images[150]}
    with tempfile.TemporaryDirectory(dir=folder) as temp:
        tmp=Path(temp)
        for mode,reason in [('stale','position_px F148:'),('rim','unknown: rim'),
                            ('jewel','unknown: map jewel 1'),('port','unknown: star')]:
            path=tmp/(mode+'.mp4')
            sp.run(media_command('-i',master,*mutate(b,mode),'-video_track_timescale','60000',
                                 '-movie_timescale','60000',path),check=True)
            row,hashes,edited,probes=scan(path,b)
            require(row.get('reason','').startswith(reason),f'{mode}: {row}')
            changed=[i for i,(a,c) in enumerate(zip(seen,hashes,strict=True)) if a!=c]
            require(changed==(SPAN if mode=='stale' else [150]),f'{mode}: {changed}')
            row['changed_frames']=changed
            if mode=='stale':
                require(row['misses']=={k:SPAN if k=='position_px' else [] for k in LIMITS},
                        'wrong detection span')
                check_insert(row,images,edited,base,probes)
                frames[mode]=edited[150]
            else:
                require(row['unknown_frames']==[150],'wrong missing reference')
            report[mode]=row
            print('Wayfinder:',mode,row['reason'],flush=True)

        alt=checked(dict(b,power=1.6 if b['power']==2 else 2.0))
        path=tmp/'alternate.mp4'
        render(alt,path)
        good=verify(alt,path,tmp/'alternate.jpg')
        try:
            verify(b,path,tmp/'unexpected.jpg')
        except ValueError as exc:
            require(str(exc).startswith('power_error F0:'),str(exc))
            report['alternate']=dict(media_sha256=sha(path),rejected_under_original=str(exc),
                                     measurements=good['picture']['measurements'])
        else:
            raise ValueError('wrong power accepted')
        comparison(tmp/'comparison.jpg',b,report,frames,base)
        report['comparison_sha256']=sha(tmp/'comparison.jpg')
        report['alternate_sheet_sha256']=sha(tmp/'alternate.jpg')
        write_receipt(tmp/'paired.json',report)
        audit('wayfinder',ROOT/'build',True)
        require(sha(master)==orig['media_sha256'],'master changed')
        for name in ('comparison.jpg','alternate.jpg','paired.json'):
            (tmp/name).replace(folder/name)


if __name__=='__main__':
    run(ROOT/'build/wayfinder')
