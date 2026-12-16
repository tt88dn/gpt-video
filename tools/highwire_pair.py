"""Compare a supported balance, its mirrored load, and one missing landing."""
import hashlib
from pathlib import Path
import subprocess as sp
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from lab.__main__ import audit,write_receipt
from lab.cases.highwire import LIMITS,diagnostics,measure,mutate,project,summarize
from lab.core import ROOT,load,media_command,require,sha
from lab.quality import inspect_streams


def scan(b,path):
    inspect_streams(b,path)
    probes,missing,frames,hashes=[],{},{},[]
    cmd=media_command('-i',path,'-pix_fmt','rgb24','-fps_mode','passthrough','-f','rawvideo','-')
    with sp.Popen(cmd,stdout=sp.PIPE) as p:
        try:
            for f in range(b['frames']):
                raw=p.stdout.read(1920*1080*3)
                require(len(raw)==1920*1080*3,f'short frame F{f}')
                rgb=np.frombuffer(raw,np.uint8).reshape(1080,1920,3)
                digest=hashlib.sha256(raw).digest()
                require(not hashes or hashes[-1][0]!=digest,f'duplicate F{f}')
                hashes.append((digest,hashlib.sha256(rgb[316:]).digest(),
                               hashlib.sha256(rgb[:812]).digest()))
                if f in (58,150,180):
                    frames[f]=Image.fromarray(rgb)
                try:
                    probes.append(measure(f,b,rgb))
                except ValueError as exc:
                    require(str(exc).startswith('unknown:'),str(exc))
                    missing[f]=str(exc)
            require(not p.stdout.read(1) and p.wait()==0,'incomplete decode')
        finally:
            if p.poll() is None:
                p.kill()
    info=dict(media_sha256=sha(path),decoded_frames=len(hashes),adjacent_matches=0)
    if missing:
        info.update(status='unknown',unknown_frames=list(missing),reason=next(iter(missing.values())))
        return info,frames,hashes
    try:
        summarize(b,probes)
        info['status']='pass'
    except ValueError as exc:
        require(not str(exc).startswith('unknown:'),str(exc))
        info.update(status='reject',reason=str(exc))
    d,margin=diagnostics(b,probes)
    xs=np.asarray([project(i,p)[0] for i,p in enumerate(probes)])
    # The deliberately weak alternative includes a raised foot.
    union=[p['soles'][0]['start']<=x<=p['soles'][1]['end'] for p,x in zip(probes,xs)]
    info.update(misses={k:np.flatnonzero(v>LIMITS[k]).tolist() for k,v in d.items()},
                maxima={k:round(float(v.max()),5) for k,v in d.items()},
                inside_two_shoe_span_f54_62=int(sum(union[54:63])),
                projected_x_f58=round(float(xs[58]),3),
                margin_f58_px=round(float(margin[58]),3),
                footprint_f58=[probes[58]['soles'][0][k] for k in ('start','end')],
                right_gap_f180_px=probes[180]['soles'][1]['gap'],
                flight_frames=np.flatnonzero(np.isnan(margin)).tolist())
    return info,frames,hashes


def compare(stills,report,path):
    im=Image.new('RGB',(1440,1310),'#10293c')
    pen=ImageDraw.Draw(im)
    cream,mint,red='#fff1c1','#78ffc0','#ff996a'

    def title(x,y,txt,size,col=cream):
        pen.text((x,y),txt,fill=col,font=ImageFont.load_default(size=size),anchor='lt',
                 stroke_width=int(size>30),stroke_fill=col)

    title(42,32,'Highwire   /   Which foot counts?',45)
    title(42,104,'F058    Same stance, different load. Follow the dashed line to the stage.',29)
    for j,name in enumerate(('original','wrong')):
        x=42+690*j
        y=161
        col=mint if not j else red
        crop=(464,132,1304,972)
        hero=stills[name][58].crop(crop).resize((654,654),Image.Resampling.LANCZOS)
        im.paste(hero,(x,y))
        point=report[name]['projected_x_f58']
        px=x+round((point-crop[0])*654/840)
        for a in range(y+64,y+620,19):
            pen.line((px,a,px,a+10),fill='#132032',width=6)
            pen.line((px,a,px,a+10),fill=col,width=3)
        u,v=[x+round((q-crop[0])*654/840) for q in report[name]['footprint_f58']]
        pen.line((u,y+627,v,y+627),mint,6)
        pen.ellipse((px-8,y+619,px+8,y+635),fill=col,outline='#152138',width=2)
        amount=abs(report[name]['margin_f58_px'])
        state=('PASS   /   %.1f px inside','FAIL   /   %.1f px outside')[j] % amount
        title(x,842,state,29,col)
    title(42,911,'F180    First landing frame. The right sole should meet the gold edge.',28)
    for j,name in enumerate(('original','late')):
        x=42+690*j
        detail=stills[name][180].crop((990,805,1317,934))
        im.paste(detail.resize((654,258),Image.Resampling.LANCZOS),(x,963))
        title(x,1249,('PASS   /   Contact','FAIL   /   Still 12 px above')[j],28,mint if not j else red)
    im.save(path,quality=93,subsampling=0)


def run(folder):
    audit('highwire',ROOT/'build',True)
    b=load('highwire')
    main=folder/'highwire.mp4'
    report={'limits':LIMITS}
    stills={}
    good,stills['original'],baseline=scan(b,main)
    require(good['status']=='pass' and good['flight_frames']==list(range(121,180)),
            'invalid original')
    report['original']=good
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        for mode,interval,why in [('wrong',list(range(54,63)),'outside_inset_px F54:'),
                                  ('late',[180],'contact_error F180:'),
                                  ('nose',[237],'unknown: nose'),
                                  ('sole',[237],'unknown: sole')]:
            path=Path(tmp)/(mode+'.mp4')
            sp.run(media_command('-i',main,*mutate(mode),'-video_track_timescale','60000',
                                 '-movie_timescale','60000',path),check=True)
            row,stills[mode],hashes=scan(b,path)
            require(row.get('reason','').startswith(why),f'{mode}: {row}')
            changed=[i for i,item in enumerate(hashes) if baseline[i][0]!=item[0]]
            require(changed==interval,f'{mode}: wrong mutation interval {changed}')
            row['changed_frames']=changed
            if mode=='wrong':
                count=sum(h[1]==r[1] for h,r in zip(hashes,baseline))
                require(count==300 and row['inside_two_shoe_span_f54_62']==9,
                        'weaker check no longer passes')
                require(row['margin_f58_px']<0 and good['margin_f58_px']>0,'wrong proxy')
                row['identical_lower_crops']=count
            if mode=='late':
                count=sum(h[2]==r[2] for h,r in zip(hashes,baseline))
                require(count==300 and row['right_gap_f180_px']==12,'wrong landing control')
                row['identical_upper_crops']=count
            if mode in ('wrong','late'):
                misses={k:v for k,v in row['misses'].items() if v}
                expected=('outside_inset_px',) if mode=='wrong' else ('contact_error','foot_px')
                require(misses=={k:interval for k in expected},f'unexpected misses: {misses}')
            else:
                require(row['unknown_frames']==interval,'wrong unknown window')
            report[mode]=row
        compare(stills,report,Path(tmp)/'comparison.jpg')
        report['comparison_sha256']=sha(Path(tmp)/'comparison.jpg')
        write_receipt(Path(tmp)/'paired.json',report)
        audit('highwire',ROOT/'build',True)
        require(sha(main)==good['media_sha256'],'master changed')
        for name in ('comparison.jpg','paired.json'):
            (Path(tmp)/name).replace(folder/name)
    print('Highwire: supported hold and flight passed, wrong side and late landing rejected, two unknowns.')


if __name__=='__main__':
    run(ROOT/'build/highwire')
