"""Exchange only the shadow colours. Independently compare the native luma."""
import hashlib
from pathlib import Path
import subprocess as sp
import tempfile

import numpy as np
from PIL import Image,ImageDraw,ImageFont

from lab.__main__ import audit,write_receipt
from lab.cases.umbra import (LIMITS,RX,RY,RW,RH,diagnostics,measure,mutate,summarize)
from lab.core import ROOT,load,media_command,require,sha
from lab.quality import inspect_streams


def native(path):
    # Read decoded 8-bit limited-range Y, *not* a conversion from RGB.
    raw=sp.check_output(media_command('-i',path,'-vf',"select='between(n,148,152)',extractplanes=y",
                                      '-pix_fmt','gray','-fps_mode','passthrough','-f','rawvideo','-'))
    frames=np.frombuffer(raw,np.uint8).reshape(5,1080,1920)
    # Y' < 175 in full-range RGB is approximately code 166 here.
    masks=frames[:,RY:RY+RH,RX:RX+RW]<166
    return frames,masks


def scan(path,b):
    inspect_streams(b,path)
    rows,seen,unknown=[],[],{}
    cmd=media_command('-i',path,'-pix_fmt','rgb24','-fps_mode','passthrough','-f','rawvideo','-')
    with sp.Popen(cmd,stdout=sp.PIPE) as sub:
        try:
            for f in range(b['frames']):
                raw=sub.stdout.read(1920*1080*3)
                require(len(raw)==1920*1080*3,f'short read F{f}')
                rgb=np.frombuffer(raw,np.uint8).reshape(1080,1920,3)
                digest=hashlib.sha256(raw).digest()
                require(not seen or seen[-1]!=digest,f'unchanged frame F{f}')
                seen.append(digest)
                if f==150:
                    sample=Image.fromarray(rgb)
                try:
                    rows.append(measure(f,b,rgb))
                except ValueError as e:
                    require(str(e).startswith('unknown:'),str(e))
                    unknown[f]=str(e)
            require(not sub.stdout.read(1) and sub.wait()==0,'bad decode')
        finally:
            if sub.poll() is None:
                sub.kill()
    row=dict(media_sha256=sha(path),frames=len(seen),adjacent_matches=0)
    if unknown:
        row.update(status='unknown',unknown_frames=list(unknown),reason=next(iter(unknown.values())))
        return row,sample,seen,None
    try:
        summarize(b,rows)
        row['status']='pass'
    except ValueError as e:
        require(not str(e).startswith('unknown:'),str(e))
        row.update(status='reject',reason=str(e))
    errors=diagnostics(b,rows)
    row.update(misses={k:np.flatnonzero(v>LIMITS[k]).tolist() for k,v in errors.items()},
               iou_f150=np.round(1-rows[150][1][:,0],7).tolist(),
               remote_f150=rows[150][1][:,1].astype(int).tolist())
    return row,sample,seen,rows


def comparison(out,frames,report,b):
    page=Image.new('RGB',(1440,1530),'#211d36')
    pen=ImageDraw.Draw(page)
    cream,mint,coral='#fff1cf','#87e8c3','#ff8f94'

    def title(x,y,txt,size,col=cream):
        pen.text((x,y),txt,font=ImageFont.load_default(size=size),anchor='lt',fill=col,
                 stroke_width=int(size>36),stroke_fill=col)

    title(42,34,'Umbra    /    One hare, two shadows',44)
    n=report['swap']['union_pixels'][2]
    title(42,98,f'Frame 150    /    Same silhouette: {n:,} pixels. Every brightness sample is identical.',28)
    for i,(name,label) in enumerate([('original','PASS    /    Matched to the lamps'),
                                     ('swap','FAIL    /    Colours exchanged')]):
        x=42+690*i
        col=mint if i==0 else coral
        title(x,160,label,30,col)
        page.paste(frames[name].crop((627,16,1293,916)),(x,213))
        a,c=report[name]['iou_f150']
        title(x,1128,f'Mask match     Rose lamp {100*a:.1f}%    Jade lamp {100*c:.1f}%',24,col)
    title(42,1191,'A second fault: the ear is clipped for just one frame.',30)
    tx=round(960-.75*b['nearest'])-76
    remote=max(report['tip']['remote_f150'])
    for i,(name,label) in enumerate([('original','PASS    /    Intact ear'),
                                     ('tip',f'FAIL    /    {remote} pixels beyond tolerance')]):
        x=42+690*i
        crop=frames[name].crop((tx-111,585,tx+111,651))
        page.paste(crop.resize((666,198),Image.Resampling.LANCZOS),(x,1242))
        title(x,1460,label,26,mint if i==0 else coral)
    page.save(out,quality=94,subsampling=0)


def run(folder):
    audit('umbra',ROOT/'build',True)
    b=load('umbra')
    master=folder/'umbra.mp4'
    report=dict(limits=LIMITS,lamp_order=['rose','jade'],frame_index_origin=0)
    frames={}
    base,frames['original'],seen,probes=scan(master,b)
    require(base['status']=='pass','wrong baseline')
    report['original']=base
    light,union=native(master)
    with tempfile.TemporaryDirectory(dir=folder) as temp:
        tmp=Path(temp)
        for name,reason in [('swap','shape_loss F148:'),('tip','remote_pixels F150:'),
                            ('lamp','unknown: rose light'),('cutout','unknown: cutout'),
                            ('neutral','unknown: shadow identities')]:
            mp4=tmp/(name+'.mp4')
            sp.run(media_command('-i',master,*mutate(b,name),'-video_track_timescale','60000',
                                 '-movie_timescale','60000',mp4),check=True)
            row,frames[name],hashes,bad=scan(mp4,b)
            require(row.get('reason','').startswith(reason),f'{name}: {row}')
            interval=list(range(148,153)) if name=='swap' else [150]
            changed=[i for i,(a,c) in enumerate(zip(seen,hashes,strict=True)) if a!=c]
            require(changed==interval,f'{name}: wrong changed frames {changed}')
            row['changed_frames']=changed
            if name in ('lamp','cutout','neutral'):
                require(row['unknown_frames']==interval,'wrong unknown span')
            else:
                expected={k:[] for k in LIMITS}
                expected['remote_pixels']=interval
                if name=='swap':
                    expected['shape_loss']=interval
                    alt,masks=native(mp4)
                    require(np.array_equal(alt,light) and np.array_equal(masks,union),
                            'luma or union changed')
                    iou=1-np.array([bad[f][1][:,0] for f in interval])
                    require(iou.max()<.5,'one shadow still matched')
                    row.update(identical_luma_samples=int(light.size),
                               union_pixels=union.sum(axis=(1,2)).tolist(),union_xor_pixels=0,
                               luma_sha256=hashlib.sha256(light.tobytes()).hexdigest(),
                               max_iou_affected=round(float(iou.max()),7))
                require(row['misses']==expected,f'wrong {name} detection')
                require(all(np.array_equal(a[0],c[0]) for a,c in zip(probes,bad,strict=True)),
                        'measured lamps or cutout moved')
                row['unchanged_anchors']=3*len(probes)
            report[name]=row
            print('Umbra:',name,row['reason'],flush=True)
        comparison(tmp/'comparison.jpg',frames,report,b)
        report['comparison_sha256']=sha(tmp/'comparison.jpg')
        write_receipt(tmp/'paired.json',report)
        audit('umbra',ROOT/'build',True)
        require(sha(master)==base['media_sha256'],'master changed')
        for name in ('comparison.jpg','paired.json'):
            (tmp/name).replace(folder/name)


if __name__=='__main__':
    run(ROOT/'build/umbra')
