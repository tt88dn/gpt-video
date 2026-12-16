"""Match the returning rim and spindle, then remove the contact for one frame."""
import hashlib
from pathlib import Path
import subprocess as sp
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from lab.__main__ import audit,write_receipt
from lab.cases.sidekick import LIMITS,diagnostics,measure,mutate,summarize
from lab.core import ROOT,load,media_command,require,sha
from lab.quality import inspect_streams


def scan(b,path):
    inspect_streams(b,path)
    frames,hashes,missing,probes={},{},{},[]
    y,x=np.ogrid[352:696,1040:1384]
    label=(x-1211.5)**2+(y-523.5)**2<=170**2
    cmd=media_command('-i',path,'-pix_fmt','rgb24','-fps_mode','passthrough','-f','rawvideo','-')
    with sp.Popen(cmd,stdout=sp.PIPE) as p:
        try:
            for f in range(b['frames']):
                raw=p.stdout.read(1920*1080*3)
                require(len(raw)==1920*1080*3,f'short frame F{f}')
                rgb=np.frombuffer(raw,np.uint8).reshape(1080,1920,3)
                digest=hashlib.sha256(raw).digest()
                require(f==0 or hashes[f-1][0]!=digest,f'duplicate F{f}')
                label_hash=None
                if 245<=f<=250:
                    label_hash=hashlib.sha256(rgb[352:696,1040:1384][label]).digest()
                hashes[f]=(digest,hashlib.sha256(rgb[194:854,236:882].tobytes()).digest(),label_hash)
                if f in (150,228,245):
                    frames[f]=Image.fromarray(rgb)
                try:
                    probes.append(measure(f,b,rgb))
                except ValueError as exc:
                    require(str(exc).startswith('unknown:'),str(exc))
                    missing[f]=str(exc)
            # The last read plus process exit also rules out unnoticed decoder failure.
            require(not p.stdout.read(1) and p.wait()==0,'decode failed')
        finally:
            if p.poll() is None:
                p.kill()
    info=dict(media_sha256=sha(path),decoded_frames=len(hashes),adjacent_matches=0)
    if missing:
        info.update(status='unknown',unknown_frames=list(missing),reason=next(iter(missing.values())))
        return info,frames,hashes
    try:
        summary=summarize(b,probes)
        info.update(status='pass',old_phase_false_alarms=summary['old_lock_false_alarms'])
    except ValueError as exc:
        require(not str(exc).startswith('unknown:'),str(exc))
        info.update(status='reject',reason=str(exc))
    d=diagnostics(b,probes)
    info.update(misses={k:np.flatnonzero(v>LIMITS[k]).tolist() for k,v in d.items()},
                maxima={k:round(float(v.max()),6) for k,v in d.items()},
                touch_frames=sum(p['touch'] for p in probes),
                gap_f228_px=round(float(probes[228]['gap']),4),
                lock_error_f245_deg=round(float(d['lock_deg'][245]),4))
    return info,frames,hashes


def compare(stills,report,path):
    im=Image.new('RGB',(1440,1392),'#211b47')
    pen=ImageDraw.Draw(im)
    cream,mint,red='#fff1c1','#43fcb6','#ff976e'

    def title(x,y,txt,size,col=cream):
        pen.text((x,y),txt,fill=col,font=ImageFont.load_default(size=size),anchor='lt',
                 stroke_width=int(size>30),stroke_fill=col)

    title(42,34,'Sidekick   /   When the moon comes back',47)
    title(43,105,'F150   /   Solo',29,mint)
    title(43,167,'The drums come apart.',26)
    title(43,208,'The moon runs free, then',26)
    title(43,249,'locks to a new phase.',26)
    title(43,312,'Watch both green dots.',26,red)
    thumb=stills['original'][150].crop((112,132,1808,916))
    im.paste(thumb.resize((756,350),Image.Resampling.LANCZOS),(585,92))
    title(42,468,'F228   /   First frame of the new lock. Are the coloured rims touching?',29)
    for j,name in enumerate(('original','open')):
        x=42+690*j
        col=mint if not j else red
        hero=stills[name][228].crop((732,472,1052,576)).resize((640,208),Image.Resampling.LANCZOS)
        im.paste(hero,(x,522))
        title(x,748,('PASS   /   Joined','FAIL   /   Still 12 px apart')[j],28,col)
    title(42,811,'F245   /   Same centres, same label. The outer comet has slipped on the right.',28)
    for j,name in enumerate(('original','slip')):
        x=42+690*j
        col=mint if not j else red
        im.paste(stills[name][245].crop((892,187,1532,613)),(x,863))
        line=('PASS','FAIL')[j]+'   /   Lock error: %.2f degrees' % report[name]['lock_error_f245_deg']
        title(x,1311,line,28,col)
    im.save(path,quality=93,subsampling=0)


def run(folder):
    audit('sidekick',ROOT/'build',True)
    b=load('sidekick')
    main=folder/'sidekick.mp4'
    report={'limits':LIMITS}
    stills={}
    good,stills['original'],baseline=scan(b,main)
    require(good['status']=='pass' and good['old_phase_false_alarms']==72,'invalid original')
    report['original']=good
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        for mode,window,why in [('open',[228],'state_error F228:'),
                                ('slip',list(range(245,251)),'lock_deg F245:'),
                                ('hub',[245],'unknown: spindle'),
                                ('edge',[245],'unknown: incomplete running edge')]:
            path=Path(tmp)/(mode+'.mp4')
            sp.run(media_command('-i',main,*mutate(mode),'-video_track_timescale','60000',
                                 '-movie_timescale','60000',path),check=True)
            row,stills[mode],hashes=scan(b,path)
            require(row.get('reason','').startswith(why),f'{mode}: {row}')
            changed=[i for i,p in hashes.items() if baseline[i][0]!=p[0]]
            require(changed==window,f'{mode}: wrong mutation interval {changed}')
            protected=sum(p[1]==baseline[i][1] for i,p in hashes.items())
            require(protected==b['frames'],f'{mode}: sun changed')
            row.update(changed_frames=changed,identical_sun_crops=protected)
            if mode in ('open','slip'):
                missed={k:v for k,v in row['misses'].items() if v}
                expected=('state_error','pivot_px') if mode=='open' else ('lock_deg','registration_deg')
                require(missed=={k:window for k in expected},f'unexpected failure: {missed}')
                if mode=='slip':
                    # Hash a circular crop so no donor pixels enter the check.
                    matches=sum(hashes[i][2]==baseline[i][2] and hashes[i][2] is not None
                                for i in window)
                    require(matches==len(window),'inner label changed')
                    row.update(identical_moon_labels_in_window=matches,
                               label_f245_sha256=baseline[245][2].hex())
            else:
                require(row['unknown_frames']==window,'missing evidence range')
            report[mode]=row
        compare(stills,report,Path(tmp)/'comparison.jpg')
        report['comparison_sha256']=sha(Path(tmp)/'comparison.jpg')
        write_receipt(Path(tmp)/'paired.json',report)
        audit('sidekick',ROOT/'build',True)
        require(sha(main)==good['media_sha256'],'master changed')
        for name in ('comparison.jpg','paired.json'):
            (Path(tmp)/name).replace(folder/name)
    print('Sidekick: free return passed, six-frame rim slip and one-frame open gap rejected; two unknowns.')


if __name__=='__main__':
    run(ROOT/'build/sidekick')
