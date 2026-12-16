"""Render a second performance. Independently decode and compare the two ears."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import subprocess as sp
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from lab.__main__ import audit, write_receipt
from lab.cases import glowplay as gate
from lab.challenges import challenge, damage
from lab.core import ROOT, checked, load, media_command, render, require, sha
from lab.quality import inspect_streams, verify

TAGS=['-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709',
      '-color_trc','bt709','-color_range','tv','-video_track_timescale','60000',
      '-movie_timescale','60000']
COVERS=dict(lamp=(352,678,36,36),stud=(770,94,36,36),cuff=(1264,656,64,64),
            finger=(416,344,60,60),moon=(1088,194,112,112),arc=(1438,156,20,20))
MOVES=dict(second_lamp=('44:44:348:674','484:674'),two_stars=('112:112:1392:194','1088:194'),
           wrist=('80:80:1256:650','1268:650'))
WINDOW=list(range(118,123))


def edit(mode,src,out,b):
    if mode=='swap':
        damage(b,src,out)
        return
    if mode in COVERS:
        x,y,w,h=COVERS[mode]
        vf=f"drawbox={x}:{y}:{w}:{h}:0x372047:fill:enable='eq(n,120)'"
    else:
        patch,to=MOVES[mode]
        vf=f"split[a][b];[a]crop={patch}[c];[b][c]overlay={to}:enable='eq(n,120)'"
    sp.run(media_command('-threads',2,'-i',src,'-vf',vf,'-c:v','libx264','-threads',2,
                         '-preset','veryfast','-qp',0,*TAGS,out),check=True)


def luma(path):
    y=sp.check_output(media_command('-threads',2,'-i',path,'-vf',
                      "select='between(n,118,122)',extractplanes=y",
                      '-fps_mode','passthrough','-f','rawvideo','-'))
    return np.frombuffer(y,np.uint8).reshape(5,1080,1920)


def check_exchange(src,out):
    reference=luma(src)
    actual=luma(out)
    want=reference.copy()
    for x,z in ((1088,1392),(1392,1088)):
        want[:,194:306,x:x+112]=reference[:,194:306,z:z+112]
    require(np.array_equal(actual,want),'not an exact two-patch luma exchange')
    return dict(native_luma_samples=int(reference.size),
                native_luma_changed=[int((a!=b).sum()) for a,b in zip(reference,actual)],
                screen_y_below_110=[int((im[112:850,831:1761]<110).sum()) for im in actual])


def scan(path,b,prior=None):
    stream=inspect_streams(b,path)
    cmd=media_command('-threads',2,'-i',path,'-pix_fmt','rgb24',
                      '-fps_mode','passthrough','-f','rawvideo','-')
    hashes,rows,changed,unknown=[],[],[],{}
    with sp.Popen(cmd,stdout=sp.PIPE) as proc:
        try:
            for f in range(240):
                data=proc.stdout.read(1920*1080*3)
                require(len(data)==1920*1080*3,f'short F{f}')
                hashes.append(sha256(data).digest())
                if f==120:
                    still=Image.frombytes('RGB',(1920,1080),data)
                # Only reuse measurements after hashing every decoded RGB byte.
                if prior and prior[0][f]==hashes[-1]:
                    rows.append(prior[1][f])
                    continue
                if prior:
                    changed.append(f)
                try:
                    rgb=np.frombuffer(data,np.uint8).reshape(1080,1920,3)
                    rows.append(gate.measure(f,b,rgb))
                except ValueError as exc:
                    require(str(exc).startswith('unknown:'),str(exc))
                    unknown[f]=str(exc)
                    rows.append(None)
            require(not proc.stdout.read(1) and proc.wait()==0,'incomplete decode')
        finally:
            if proc.poll() is None:
                proc.kill()
    require(len(set(hashes))==240,'duplicate RGB frame')
    report=dict(sha256=sha(path), unique_rgb_frames=240, exact_pts=stream['exact_pts'],
                readings=gate.assess(b,rows), absent=unknown)
    if prior:
        report['changed_rgb_frames']=changed
    if rows[120]:
        report['F120']=gate.inspect(120,b,rows[120])
    try:
        report.update(verified=gate.summarize(b,rows),status='pass')
    except ValueError as exc:
        report.update(status='unknown' if str(exc).startswith('unknown:') else 'reject',
                      reason=str(exc))
    return report,hashes,rows,still


def compress(path,out,b):
    sp.run(media_command('-threads',2,'-i',path,'-c:v','libx264','-threads',2,
                         '-crf',24,'-preset','fast',*TAGS,out),check=True)
    return scan(out,b)[0]


def plate(dst,stills,data):
    dark,cream,mint,gold,rose='#171b30','#fff2cd','#69e3ce','#ffc975','#ff9184'
    im=Image.new('RGB',(1560,1212),dark)
    d=ImageDraw.Draw(im)
    def line(x,y,msg,size=26,c=cream):
        d.text((x,y),msg,font=ImageFont.load_default(size=size),anchor='lt',fill=c)
    line(40,28,'Glowplay    /    Which ear wears the moon?',46)
    line(42,102,'F120    The puppet and the paper are shown at the same instant. Follow the two holes.',28,gold)
    for i,(mode,label,c) in enumerate((('original','Original',mint),('swap','Wrong shadow',rose),
                                        ('alternate','New glove and distance',mint))):
        y=169+i*320
        original=stills[mode]
        im.paste(original.crop((210,282,530,466)).resize((480,276),Image.Resampling.LANCZOS),(40,y))
        top=274 if i==2 else 112
        im.paste(original.crop((992,top,1600,top+276)),(544,y))
        line(1182,y+19,label,28,c)
        line(1182,y+84,'Moon error',23,gold)
        err=data[mode]['F120']['errors']
        line(1182,y+121,f"{err['moon']:.2f} px",38,c)
        line(1182,y+194,f"Wrist error: {err['wrist']:.2f} px",23)
        line(1182,y+234,('1.5x' if i==2 else '2x')+' projection',23)
    line(40,1131,'Glove  /  1.5x crop',25,gold)
    line(544,1131,'Paper  /  native crop',25,gold)
    line(1182,1131,'Decoded H.264',23,cream)
    im.save(dst,quality=95,subsampling=0)


def run(folder):
    b=load('glowplay')
    require(b['lamp_to_mask']==180 and b['moon_ear']=='left','restore the near lamp and left moon')
    gate.backend().setNumThreads(1)
    audit('glowplay',ROOT/'build',True)
    src=folder/'glowplay.mp4'
    master,hashes,rows,still=scan(src,b)
    require(master['status']=='pass','original failed')
    output=dict(original=master, observations=rows,
                order='zero based; lamp xy, glove [moon,star,cuff], paper [moon,star,cuff], ink pixels',
                transfer='libx264 fast CRF 24, two threads')
    pics={'original':still}
    with tempfile.TemporaryDirectory(dir=folder) as d:
        tmp=Path(d)
        def trial(mode):
            out=tmp/(mode+'.mp4')
            edit(mode,src,out,b)
            record,_,obs,image=scan(out,b,(hashes,rows))
            frames=WINDOW if mode=='swap' else [120]
            require(record['changed_rgb_frames']==frames,mode+' spread')
            res=record['readings']
            if mode=='swap':
                require(record['status']=='reject' and not res['missing'] and
                        res['failures']==dict(master['readings']['failures'],moon=WINDOW,star=WINDOW)
                        and res['peaks']['unordered']<=2,'wrong identity response')
                require(all(r[:2]==s[:2] and r[2][2]==s[2][2] and r[3]==s[3]
                            for r,s in zip(rows,obs)),'a protected reading changed')
                record.update(check_exchange(src,out),unchanged_wrist_ink_and_glove=240,
                              changed_readings=[obs[i] for i in WINDOW])
                record['compressed']=compress(out,tmp/'swap24.mp4',b)
                require(record['compressed']['status']!='pass','compressed fault cleared')
            elif mode=='wrist':
                require(record['status']=='reject' and res['failures']==dict(
                        master['readings']['failures'], wrist=[120]),'wrist fault')
            else:
                require(record['status']=='unknown' and res['missing']==[120],mode+' visibility')
            print(mode,record['status'],record['readings']['missing'],flush=True)
            return mode,record,image if mode=='swap' else None
        def far():
            alt=checked(dict(b,lamp_to_mask=360,moon_ear='right'))
            target=tmp/'far.mp4'
            render(alt,target)
            proof=verify(alt,target,tmp/'alternate.jpg')
            record,_,observed,image=scan(target,alt)
            require(record['verified']==proof['picture']['measurements'],'alternate verification')
            wrong=gate.assess(dict(alt,moon_ear='left'),observed)
            require(wrong['failures']['ear order']==list(range(240)),'wrong ear order accepted')
            record.update(negative_control=challenge(alt,target),wrong_ear_order=240)
            return record,image
        with ThreadPoolExecutor(max_workers=3) as pool:
            other=pool.submit(far)
            transfer=pool.submit(compress,src,tmp/'original24.mp4',b)
            for mode,record,image in pool.map(trial,('swap',*MOVES,*COVERS)):
                output[mode]=record
                if image:
                    pics[mode]=image
            output['alternate'],pics['alternate']=other.result()
            master['compressed']=transfer.result()
        plate(tmp/'comparison.jpg',pics,output)
        output.update(comparison_sha256=sha(tmp/'comparison.jpg'),
                      alternate_sheet_sha256=sha(tmp/'alternate.jpg'))
        write_receipt(tmp/'paired.json',output)
        audit('glowplay',ROOT/'build',True)
        require(sha(src)==master['sha256'],'original changed')
        for name in ('comparison.jpg','alternate.jpg','paired.json'):
            (tmp/name).replace(folder/name)
    print('Two lamp distances, ten controlled edits and two transfers reviewed')


if __name__=='__main__':
    run(ROOT/'build/glowplay')
