"""Decode a standard bowing, a late string change and targeted controls."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import subprocess as sp
import tempfile

import numpy as np
from PIL import Image,ImageDraw,ImageFont

from lab.__main__ import audit,write_receipt
from lab.cases import cadenza as gate
from lab.challenges import challenge,damage
from lab.core import ROOT,checked,load,media_command,render,require,sha
from lab.quality import inspect_streams,verify

MOVIE=['-video_track_timescale','60000','-movie_timescale','60000']
LOSSLESS=['-c:v','libx264','-threads','2','-preset','veryfast','-qp','0','-pix_fmt','yuv420p']
TAGS=['-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv']
COVERS={
    'wrist':(554,480,36,36,'sleeve or ring'),
    'grip':(626,518,32,32,'sleeve or ring'),
    'bridge':(942,682,36,36,'inlay'),
    'tip':(1248,542,40,40,'ferrule'),
    'wire':(1036,514,16,12,'strings'),
    'crossing':(1036,564,16,12,'crossing'),
    'ribbon':(1006,562,14,16,'broken hair')
}
STEPS={58:8,59:18,60:26,61:18,62:8}


def decode(path,pix='rgb24'):
    fmt=['-pix_fmt',pix] if pix!='gray' else ['-vf','extractplanes=y']
    dims={'rgb24':(1080,1920,3),'gray':(1080,1920),'yuv420p':(1620,1920)}[pix]
    cmd=media_command('-threads','2','-i',path,*fmt,'-fps_mode','passthrough','-f','rawvideo','-')
    with sp.Popen(cmd,stdout=sp.PIPE) as proc:
        try:
            size=int(np.prod(dims))
            for f in range(240):
                data=proc.stdout.read(size)
                require(len(data)==size,f'short {pix} F{f}')
                yield f,np.frombuffer(data,np.uint8).reshape(dims)
            require(not proc.stdout.read(1) and proc.wait()==0,'unclean decode')
        finally:
            if proc.poll() is None:
                proc.kill()


def native(path,readings):
    """Second reading: 3x3 cores on native Y, indexed by the endpin and score."""
    bright,dark=[],[]
    for f,y in decode(path,'gray'):
        t=np.deg2rad(-5.6*np.sin(np.pi*f/120))
        for j,x in enumerate((-16,16)):
            u=round(1060+x*np.cos(t)+410*np.sin(t))
            v=round(980+x*np.sin(t)-410*np.cos(t))
            pixels=y[v-1:v+2,u-1:u+2]
            if readings[f][-1]==j:
                bright.append(int(pixels.min()))
            else:
                dark.append(int(pixels.max()))
    require(max(dark)<190<min(bright),'native wire disagreement')
    return {'cores':480,'minimum_hair_y':min(bright),'maximum_wire_y':max(dark)}


def bend(path,out):
    """Pull the elbow seam left. Warp the existing picture, not its metadata."""
    cmd=media_command('-f','rawvideo','-s:v','1920x1080','-pix_fmt','yuv420p','-r','60',
                      '-i','pipe:0','-vf','setsar=1,setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709',
                      *LOSSLESS,*TAGS,*MOVIE,out)
    with sp.Popen(cmd,stdin=sp.PIPE) as enc:
        try:
            for f,frame in decode(path,'yuv420p'):
                if f in STEPS:
                    frame=frame.copy()
                    for a,g in ((frame[:1080],1),(frame[1080:1350].reshape(540,960),2),
                                (frame[1350:].reshape(540,960),2)):
                        y,x=np.mgrid[382:552:g,486:706:g]
                        w=np.minimum((106-abs(x-596))/50,(84-abs(y-466))/44).clip(0,1)
                        dx=np.rint(STEPS[f]*w*w*(3-2*w)/g).astype(int)
                        a[y//g,x//g]=a[y//g,x//g+dx]
                enc.stdin.write(frame.tobytes())
        finally:
            enc.stdin.close()
        require(enc.wait()==0,'failed to encode bend')


def make(mode,b,source,out):
    if mode=='swap':
        damage(b,source,out)
    elif mode=='elbow':
        bend(source,out)
    else:
        if mode in COVERS:
            x,y,w,h,_=COVERS[mode]
            vf=f"drawbox={x}:{y}:{w}:{h}:0x2c2749:fill:enable='eq(n,120)'"
        else:
            a,z=(1032,1064) if mode=='under' else (1064,1032)
            vf=(f"split[a][b];[b]crop=24:24:{a}:558[patch];"
                f"[a][patch]overlay={z}:558:enable='eq(n,120)':format=yuv420")
        sp.run(media_command('-i',source,'-vf',vf,*LOSSLESS,*TAGS,*MOVIE,out),check=True)


def scan(path,b,keep=()):
    stream=inspect_streams(b,path)
    probes,missing,mismatches,pics,hashes=[],{},{},{},[]
    for f,rgb in decode(path):
        hashes.append(sha256(rgb).digest())
        if f in keep:
            pics[f]=rgb
        try:
            row=gate.measure(f,b,rgb)
            errors,*_=gate.grade(f,b,row)
            if errors:
                mismatches[f]=errors
            probes.append(row)
        except ValueError as exc:
            require(str(exc).startswith('unknown:'),str(exc))
            missing[f]=str(exc)
            probes.append(None)
    require(len(set(hashes))==240,'repeated picture')
    info=dict(media_sha256=sha(path),unique_rgb_frames=240,exact_pts=stream['exact_pts'])
    if mismatches:
        f=min(mismatches)
        info.update(status='reject',reason=f'{mismatches[f][0]} F{f}',errors=mismatches)
    if missing:
        info.update(missing=missing)
        if not mismatches:
            info.update(status='unknown',reason=next(iter(missing.values())))
    if not missing and not mismatches:
        info.update(status='pass',result=gate.summarize(b,probes))
    if not missing:
        info.update(native=native(path,probes))
    return info,pics,hashes,probes


def transferred(path,b,out,mode):
    sp.run(media_command('-i',path,'-c:v','libx264','-threads','2','-preset','fast',
                         '-crf','24','-pix_fmt','yuv420p',*TAGS,*MOVIE,out),check=True)
    info=scan(out,b)[0]
    require(mode=='original' or info['status']!='pass','lossy wrong crossing approved')
    return info


def plate(path,pics,swap,elbow,late):
    deep,light,gold,jade,rose='#18152e','#fff4cd','#ffbc6b','#68ddc1','#fe8a9d'
    page=Image.new('RGB',(1520,1324),deep)
    d=ImageDraw.Draw(page)
    def text(x,y,msg,size,c=light):
        d.text((x,y),msg,anchor='lt',fill=c,font=ImageFont.load_default(size=size))
    def put(a,box,xy,k,flt=Image.Resampling.NEAREST):
        im=Image.fromarray(a).crop(box)
        page.paste(im.resize((int(im.width*k),int(im.height*k)),flt),xy)
    text(40,30,'Cadenza    /    A change of string',48)
    text(40,103,'F120      The hand turns back. Which blue string runs behind the white ribbon?',28,gold)
    for i,(img,caption) in enumerate(((pics[120],'Right  /  as scored'),(swap[120],'Left  /  one frame late'))):
        x=40+i*740
        text(x,165,caption,30,rose if i else jade)
        put(img,(1002,541,1118,601),(x,216),6)
    text(40,613,'F60      The wrist and bow stay put. Look at the rose stone on the elbow.',28,gold)
    for i,(img,caption) in enumerate(((pics[60],'Original'),(elbow[60],'Elbow pulled 26 px left'))):
        x=40+i*740
        text(x,674,caption,28,rose if i else jade)
        put(img,(500,312,964,598),(x,720),1.5,Image.Resampling.LANCZOS)
        d.line((x+149,1157,x+149,1172),fill=gold,width=4)
    put(late[120],(1002,542,1118,600),(40,1185),2)
    text(300,1210,'A different score changes at F180. Keeping the left string here is then correct.',26,jade)
    text(300,1260,'Decoded crops. This is a drawn overlap, not evidence of contact in depth.',22)
    page.save(path,quality=94,subsampling=0)


def run(folder):
    b=load('cadenza')
    require(b['change']==120,'restore the standard score first')
    audit('cadenza',ROOT/'build',True)
    source=folder/'cadenza.mp4'
    master,pics,hashes,obs=scan(source,b,[*STEPS,120])
    require(master['status']=='pass','invalid original')
    report=dict(original=master,frame_origin=0,trace_columns=gate.FIELDS,trace=obs,
                transfer_settings='libx264 fast CRF 24, 2 threads')
    with tempfile.TemporaryDirectory(dir=folder) as work:
        tmp=Path(work)
        def test(mode):
            out=tmp/(mode+'.mp4')
            make(mode,b,source,out)
            expected=list(STEPS) if mode=='elbow' else [120]
            item,views,altered,readings=scan(out,b,expected)
            changes=[f for f in range(240) if altered[f]!=hashes[f]]
            require(changes==expected,f'{mode}: unexpected changed frames {changes}')
            item.update(changed_frames=changes)
            if mode=='swap':
                require(item.get('errors')=={120:['string']} and 'missing' not in item,str(item))
                target=pics[120].copy()
                left,right=target[558:582,1032:1056],target[558:582,1064:1088]
                left[:],right[:]=right.copy(),left.copy()
                require(np.array_equal(target,views[120]),'not an exact RGB exchange')
                require(all(r[:-1]==s[:-1] for r,s in zip(obs,readings)),'geometry changed')
                item.update(same_geometry=240,exact_rgb_exchange=True,
                            before=obs[120][-1],after=readings[120][-1],
                            transfer=transferred(out,b,tmp/'crf-swap.mp4',mode))
            elif mode=='elbow':
                require('missing' not in item and list(item.get('errors',{}))==expected,str(item))
                require(all(r[:1]+r[2:]==s[:1]+s[2:] for r,s in zip(obs,readings)),
                        'other landmarks changed')
                report_error=[]
                for f,delta in STEPS.items():
                    require(np.array_equal(pics[f][:,706:],views[f][:,706:]) and
                            np.array_equal(pics[f][552:],views[f][552:]),'warp escaped')
                    require(abs(obs[f][1][0]-readings[f][1][0]-delta)<.01,'unexpected seam drift')
                    errors,res,_,_=gate.grade(f,b,readings[f])
                    require(errors==['upper arm','forearm'],'unexpected bend result')
                    report_error.append([f,delta,round(res['upper arm'],4),round(res['forearm'],4)])
                item.update(same_other_readings=240,bend_errors=report_error,
                            columns='frame, left shift, upper arm and forearm length errors in px')
            else:
                why=COVERS[mode][-1] if mode in COVERS else 'ambiguous crossing'
                require(item.get('missing')=={120:f'unknown: {why} F120'} and
                        item['status']=='unknown',f'{mode}: {item}')
            print(mode,item['reason'],flush=True)
            return mode,item,views if mode in ('elbow','swap') else {}
        def alternate():
            alt=checked(dict(b,change=180))
            path=tmp/'late.mp4'
            render(alt,path)
            result=verify(alt,path,tmp/'alternate.jpg')
            record,images,_,altobs=scan(path,alt,[120])
            require(record.get('result')==result['picture']['measurements'],'late change failed')
            require([f for f,row in enumerate(altobs) if gate.grade(f,b,row)[0]]==list(range(120,180)),
                    'late change indistinguishable')
            record.update(negative_control=challenge(alt,path),wrong_brief_frames=[120,179])
            print('late version passed',flush=True)
            return record,images
        with ThreadPoolExecutor(max_workers=3) as pool:
            other=pool.submit(alternate)
            lossy=pool.submit(transferred,source,b,tmp/'crf-master.mp4','original')
            views={}
            for key,item,photos in pool.map(test,('swap','elbow','under','over',*COVERS)):
                report[key],views[key]=item,photos
            report['alternate'],late=other.result()
            master['transfer']=lossy.result()
        plate(tmp/'comparison.jpg',pics,views['swap'],views['elbow'],late)
        report.update(comparison_sha256=sha(tmp/'comparison.jpg'),
                      alternate_sheet_sha256=sha(tmp/'alternate.jpg'))
        write_receipt(tmp/'paired.json',report)
        audit('cadenza',ROOT/'build',True)
        require(sha(source)==master['media_sha256'],'master changed')
        for name in ('alternate.jpg','comparison.jpg','paired.json'):
            (tmp/name).replace(folder/name)
    print('Both scores, eleven controls and two additional transfers decoded',flush=True)


if __name__=='__main__':
    run(ROOT/'build/cadenza')
