"""Seaglass controls. Compare the whole decode before showing the local change."""
import hashlib
from pathlib import Path
import subprocess as sp
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from lab.__main__ import audit,write_receipt
from lab.cases.seaglass import LIMITS,errors,measure,mutate,summarize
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


def isolate(row,base,edited,original,locked):
    frames=list(range(148,153))
    expected={key:[] for key in LIMITS}
    expected.update(level_deg=frames,level_step_deg=[148,153])
    require(row['misses']==expected,'fault not isolated to the level')
    require(np.array_equal(base[:,:10],edited[:,:10]),'flask, horizon or fill changed')
    alignment=np.abs(edited[frames,5]-edited[frames,12])
    require(alignment.max()<.10,'water not attached to the flask')
    radii=[]
    for f in frames:
        yy,xx=np.where(np.any(original[f]!=locked[f],axis=2))
        radii.append(float(np.hypot(xx-base[f,0],yy-base[f,1]).max()))
    require(max(radii)<195,'intervention touched the rim')
    def trace(array):
        return np.round(array[147:154],5).tolist()
    row.update(identical_bottles=300,identical_horizons=300,identical_fill_areas=300,
               maximum_changed_pixel_radius_px=round(max(radii),5),
               max_to_cork_deg=round(float(alignment.max()),6),window=list(range(147,154)),
               horizon_deg=trace(base[:,6]),cork_deg=trace(base[:,5]),fill_percent=trace(base[:,9]),
               surface_before_deg=trace(base[:,12]),surface_after_deg=trace(edited[:,12]))


def comparison(path,images,base,edited):
    page=Image.new('RGB',(1472,1232),'#141b39')
    pen=ImageDraw.Draw(page)
    ivory,mint,gold='#fff1ce','#83ead6','#ffbd58'
    def label(x,y,s,size,col=ivory):
        pen.text((x,y),s,font=ImageFont.load_default(size=size),anchor='lt',fill=col,
                 stroke_width=int(size>39),stroke_fill=col)
    def paste(rgb,xy,wh):
        page.paste(Image.fromarray(rgb).resize(wh,Image.Resampling.LANCZOS),xy)
    label(40,34,'Seaglass   /   A sea inside a sea',48)
    label(42,102,'The camera rolls. Look at the gold horizon, then at the water above the whale.',28)
    for j,(mode,caption,probes,colour) in enumerate([
            ('original','PASS    /    F150    /    Follows the sea',base,mint),
            ('lock','FAIL    /    F150    /    Follows the cork',edited,gold)]):
        x=40+704*j
        label(x,165,caption,31,colour)
        paste(images[mode][150],(x,218),(688,387))
        paste(images[mode][150][325:595,724:1196],(x,619),(688,394))
        label(x+6,1034,f'Horizon {probes[150,6]:+.2f} deg     Water {probes[150,12]:+.2f} deg',26,colour)
    label(40,1109,'Faulty clip',25,gold)
    label(40,1150,'F147-153',23)
    for i,f in enumerate(range(147,154)):
        x=222+173*i
        paste(images['lock'][f][359:561,735:1185],(x,1089),(156,70))
        label(x+45,1177,f'F{f}',22,gold if 148<=f<=152 else mint)
    page.save(path,quality=93,subsampling=0)


def run(folder):
    audit('seaglass',ROOT/'build',True)
    b=load('seaglass')
    master=folder/'seaglass.mp4'
    before,hashes,images,base=scan(master,b)
    require(before['status']=='pass','bad original')
    report=dict(frame_index_origin=0,limits=LIMITS,original=before)
    with tempfile.TemporaryDirectory(dir=folder) as name:
        tmp=Path(name)
        for mode,why in [('lock','level_deg F148:'),('surface','unknown: surface F150'),
                         ('horizon','unknown: horizon F150')]:
            path=tmp/(mode+'.mp4')
            sp.run(media_command('-i',master,*mutate(mode),'-video_track_timescale','60000',
                                 '-movie_timescale','60000',path),check=True)
            row,stamps,edited,probes=scan(path,b)
            frames=list(range(148,153)) if mode=='lock' else [150]
            changed=[j for j,(u,v) in enumerate(zip(hashes,stamps,strict=True)) if u!=v]
            require(changed==frames and row.get('reason','').startswith(why),f'{mode}: {row}')
            row['changed_frames']=changed
            if mode=='lock':
                require(row['status']=='reject','wrong angle not rejected')
                isolate(row,base,probes,images,edited)
                comparison(tmp/'comparison.jpg',dict(original=images,lock=edited),base,probes)
            else:
                require(row.get('unknown_frames')==frames,f'wrong occlusion: {row}')
                try:
                    verify(b,path,tmp/'unexpected.jpg')
                except ValueError as exc:
                    require(str(exc).startswith(why),str(exc))
                else:
                    raise ValueError('obscured reading accepted')
            report[mode]=row
            print('Seaglass:',mode,row['reason'],flush=True)
        alt=checked(dict(b,bank_deg=-b['bank_deg']))
        video=tmp/'alternate.mp4'
        render(alt,video)
        good=verify(alt,video,tmp/'alternate.jpg')
        rejected=challenge(alt,video)
        try:
            verify(b,video,tmp/'unexpected.jpg')
        except ValueError as exc:
            require(str(exc).startswith('roll_deg F'),str(exc))
            report['alternate']=dict(bank_deg=alt['bank_deg'],media_sha256=sha(video),
                                     measurements=good['picture']['measurements'],
                                     negative_control=rejected,rejected_under_original=str(exc))
        else:
            raise ValueError('wrong camera brief accepted')
        report['comparison_sha256']=sha(tmp/'comparison.jpg')
        report['alternate_sheet_sha256']=sha(tmp/'alternate.jpg')
        write_receipt(tmp/'paired.json',report)
        audit('seaglass',ROOT/'build',True)
        require(sha(master)==before['media_sha256'],'master changed')
        for item in ('comparison.jpg','alternate.jpg','paired.json'):
            (tmp/item).replace(folder/item)


if __name__=='__main__':
    run(ROOT/'build/seaglass')
