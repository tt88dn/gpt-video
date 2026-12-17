"""Read the two faces and isolate transfer defects in the decoded artwork."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import subprocess as sp
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from lab.__main__ import audit, write_receipt
from lab.cases import robinpress as gate
from lab.challenges import challenge, damage
from lab.core import ROOT, checked, load, media_command, render, require, sha
from lab.quality import inspect_streams, verify

TAGS=['-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709',
      '-color_trc','bt709','-color_range','tv','-video_track_timescale','60000',
      '-movie_timescale','60000']
COVERS=dict(eye=(1652,488,40,40),breast=(1546,604,40,40),tail=(1494,468,40,40),
            tab=(1512,342,36,36),pin=(1396,380,36,36),shoe=(1196,516,28,48),
            blank=(1428,390,312,300))
COPIES=dict(double_eye=('40:40:1652:488','1652:580'),
            double_tab=('36:36:1512:342','1620:342'),
            double_pin=('36:36:1396:380','1444:380'),
            early=('312:300:180:390','1332:390'),
            offset=('312:300:1428:390','1434:390'))
FRAMES={'first':[93,94,95],'early':[165],'open':[70],'shoe':[166]}
ERRORS={'mirror':'parity','first':'parity','early':'chronology','open':'contact','offset':'geometry'}


def mutate(mode,src,out,b):
    if mode=='mirror':
        damage(b,src,out)
        return
    f=FRAMES.get(mode,[225])[0]
    enable=f"enable='eq(n,{f})'"
    if mode in COVERS:
        x,y,w,h=COVERS[mode]
        vf=f'drawbox={x}:{y}:{w}:{h}:0xfff0c5:fill:{enable}'
    elif mode=='other_side':
        vf=("split[a][b];[b]crop=200:44:1484:338,hflip[tab];"
            "[a][tab]overlay=1484:338:enable='eq(n,225)'")
    elif mode=='first':
        vf=("split[a][b];[b]crop=312:300:804:390,hflip[patch];"
            "[a][patch]overlay=804:390:enable='between(n,93,95)'")
    elif mode in ('line','open'):
        if mode=='line':
            # Move only the breast jewel to within a pixel of the eye-tail line.
            rect,to='40:40:1546:604','1546:474'
        else:
            rect,to='28:48:668:516','664:516'
        w,h,x,y=rect.split(':')
        vf=(f'split[a][b];[b]crop={rect}[patch];[a]drawbox={x}:{y}:{w}:{h}:0x102536:fill:'
            f'{enable}[empty];[empty][patch]overlay={to}:{enable}')
    else:
        crop,to=COPIES[mode]
        vf=f'split[a][b];[b]crop={crop}[patch];[a][patch]overlay={to}:{enable}'
    sp.run(media_command('-threads',2,'-i',src,'-vf',vf,'-c:v','libx264','-threads',2,
                         '-preset','veryfast','-qp',0,*TAGS,out),check=True)


def scan(path,b,ref=None):
    stream=inspect_streams(b,path)
    cmd=media_command('-threads',2,'-i',path,'-pix_fmt','rgb24',
                      '-fps_mode','passthrough','-f','rawvideo','-')
    rows,hashes,changed,absent=[],[],[],{}
    with sp.Popen(cmd,stdout=sp.PIPE) as proc:
        try:
            for f in range(240):
                data=proc.stdout.read(1920*1080*3)
                require(len(data)==1920*1080*3,f'short decode F{f}')
                hashes.append(sha256(data).digest())
                if f==225:
                    still=Image.frombytes('RGB',(1920,1080),data)
                # Only share a measurement if all decoded RGB bytes match.
                if ref is not None:
                    if ref[0][f]==hashes[-1]:
                        rows.append(ref[1][f])
                        continue
                    changed.append(f)
                try:
                    rgb=np.frombuffer(data,np.uint8).reshape(1080,1920,3)
                    rows.append(gate.measure(f,b,rgb))
                except ValueError as e:
                    require(str(e).startswith('unknown:'),str(e))
                    rows.append(None)
                    absent[f]=str(e)
            require(not proc.stdout.read(1) and proc.wait()==0,'incomplete decode')
        finally:
            if proc.poll() is None:
                proc.kill()
    require(len(set(hashes))==240,'repeated RGB frames')
    rec=dict(sha256=sha(path),unique_rgb_frames=240,exact_pts=stream['exact_pts'],
             readings=gate.assess(b,rows),absent=absent)
    if ref is not None:
        rec.update(changed_rgb_frames=changed,changes=[rows[i] for i in changed])
    if rows[225] is not None:
        rec['F225']=gate.reading(225,b,rows[225])
    try:
        rec.update(verified=gate.summarize(b,rows),status='pass')
    except ValueError as e:
        rec.update(status='unknown' if str(e).startswith('unknown:') else 'reject',reason=str(e))
    return rec,hashes,rows,still


def native(path,back=False):
    """Independent median coordinates on the native subsampled chroma planes."""
    cmd=media_command('-threads',2,'-i',path,'-vf','crop=1920:240:0:420',
                      '-pix_fmt','yuv420p','-f','rawvideo','-')
    seen,errors,areas=0,[],[]
    with sp.Popen(cmd,stdout=sp.PIPE) as proc:
        for f in range(240):
            raw=proc.stdout.read(1920*240*3//2)
            require(len(raw)==1920*240*3//2,f'short chroma decode F{f}')
            u,v=np.frombuffer(raw,np.uint8,offset=1920*240).reshape(2,120,960)
            for j,(lo,hi) in enumerate(((110,285),(401,559),(680,856))):
                x,y=u[:,lo:hi],v[:,lo:hi]
                planes=((x>180)&(y>122)&(y<154),(x>95)&(x<125)&(y>24)&(y<55),
                        (x>136)&(x<159)&(y>191)&(y<237))
                n=[np.count_nonzero(mask) for mask in planes]
                if f<(0,70,166)[j]:
                    require(max(n)<5,'stray chroma before transfer')
                    continue
                require(min(n)>108 and max(n)<208,'uncertain chroma label')
                p,q,r=[np.median(np.argwhere(mask),axis=0)*2 for mask in planes]
                # Row, column order. Use a determinant rather than contour extraction.
                aa=((q[1]-p[1])*(r[0]-p[0])-(r[1]-p[1])*(q[0]-p[0]))/2
                if (aa<0)!=(j==1 or (j==2 and back)):
                    errors.append([f,j])
                seen+=1
                areas.append(float(abs(aa)))
        require(not proc.stdout.read(1) and proc.wait()==0,'chroma decode failed')
    return dict(triangles=seen,abs_area_range=[min(areas),max(areas)],wrong_sign=errors)


def compress(src,out,b):
    sp.run(media_command('-threads',2,'-i',src,'-c:v','libx264','-threads',2,
                         '-crf',24,'-preset','fast',*TAGS,out),check=True)
    return scan(out,b)[0]


def plate(folder,pics,data):
    dark,cream,gold,rose,mint='#0b2336','#fff0c5','#fcc062','#ff8e76','#82ebc7'
    im=Image.new('RGB',(1596,1210),dark)
    d=ImageDraw.Draw(im)
    def text(x,y,s,size=26,colour=cream):
        d.text((x,y),s,font=ImageFont.load_default(size),anchor='lt',fill=colour)
    text(40,34,'Robinpress     /     The bird that turned around',47)
    text(42,110,'F225    Two transfers. Same centre and size. Read the pink viewing tab before judging the bird.',27,gold)
    for i,(key,label,detail) in enumerate((('original','Front   /   correct','Tab left, bird right'),
                                         ('mirror','Front   /   wrong','Tab left, bird left'),
                                         ('alternate','Back   /   correct','Tab right, bird left'))):
        x=38+511*i
        c=rose if key=='mirror' else mint
        text(x,196,label,34,c)
        im.paste(pics[key].crop((1348,304,1820,776)),(x,260))
        text(x,762,detail,30)
        mark=data[key]['F225']['marks'][-1]
        text(x,824,'Signed area on screen',22,gold)
        text(x,862,f"{mark['area']:+,.1f} sq px",36,c)
        text(x,941,'After viewing-side correction',22,gold)
        sign=data[key]['F225']['front_signs'][-1]
        text(x,981,'Positive' if sign>0 else 'Negative',36,c)
    d.line((40,1070,1556,1070),gold,2)
    text(42,1105,'Read the jewels in order: violet eye, green breast, pink tail. Each contact should reverse the sign.',26)
    text(42,1155,'Native crops from the decoded files. These are cutaway views of a toy, not a physical press model.',21,mint)
    im.save(folder/'comparison.jpg',quality=94,subsampling=0)


def run(folder):
    b=load('robinpress')
    require(b['faces']==['front']*3,'restore the three front views for the paired study')
    gate.backend().setNumThreads(1)
    audit('robinpress',ROOT/'build',True)
    src=folder/'robinpress.mp4'
    master,hashes,rows,still=scan(src,b)
    require(master['status']=='pass','invalid original')
    master['native']=native(src)
    require(master['native']['wrong_sign']==[],'chroma mismatch')
    out=dict(original=master,observations=rows,transfer='libx264 fast CRF 24, two threads',
             order='[frame, x centres, front signs of faces, two shoe pairs relative to x=544 and 1184, three arrays of local x,y coordinates for eye, breast, tail]. Empty ink array means blank.',
             native_check='Median positions from native Cb, Cr. Each error is [frame, surface index from zero].')
    pics={'original':still}
    with tempfile.TemporaryDirectory(dir=folder) as d:
        temp=Path(d)
        def trial(mode):
            path=temp/(mode+'.mp4')
            mutate(mode,src,path,b)
            rec,_,obs,im=scan(path,b,(hashes,rows))
            expected=FRAMES.get(mode,[225])
            require(rec['changed_rgb_frames']==expected,mode+' edit escaped interval')
            r=rec['readings']
            key=ERRORS.get(mode,'missing')
            ok='unknown' if key=='missing' else 'reject'
            print(mode,rec['status'],rec.get('reason'),rec['absent'],flush=True)
            require(rec['status']==ok and r[key]==expected and
                    not any(r[k] for k in ('parity','contact','chronology','geometry','missing') if k!=key),
                    mode+' failed isolation')
            if mode=='other_side':
                require(rec['absent'][225]=='unknown: viewing side F225','viewside was guessed')
            if mode=='line':
                require(rec['absent'][225].startswith('unknown: ill-conditioned'),'not collinear')
            if mode in ('mirror','first'):
                chroma=native(path)
                require(chroma['wrong_sign']==[[f,2 if mode=='mirror' else 1] for f in expected],
                        'native sign disagreement')
                rec.update(native=chroma)
            if mode=='mirror':
                before,after=master['F225']['marks'][-1],rec['F225']['marks'][-1]
                require(rows[225][:4]==obs[225][:4] and rows[225][-1][:2]==obs[225][-1][:2],
                        'contact, face or earlier print changed')
                require(abs(before['area']+after['area'])<10 and
                        max(abs(before[k]-after[k]) for k in ('size','centre','alignment'))<.1,
                        'mirror was not size and location matched')
                require(still.crop((0,0,1428,1080)).tobytes()==im.crop((0,0,1428,1080)).tobytes(),
                        'first two windows changed')
                rec.update(unchanged_roller_frames=240,compressed=compress(path,temp/'fault24.mp4',b))
                require(rec['compressed']['status']!='pass','lossy fault passed')
            return mode,rec,im if mode=='mirror' else None
        def reverse():
            alt=checked(dict(b,faces=['front','front','back']))
            path=temp/'back.mp4'
            render(alt,path)
            proof=verify(alt,path,temp/'alternate.jpg')
            rec,_,observed,im=scan(path,alt)
            require(proof['picture']['measurements']==rec['verified'],'reverse failed')
            try:
                gate.summarize(b,observed)
            except ValueError as exc:
                require(str(exc)=='unknown: hardware or view F0','unexpected view error')
                rec['wrong_brief']=str(exc)
            else:
                raise ValueError('back approved as front')
            rec.update(negative_control=challenge(alt,path),native=native(path,True))
            require(not rec['native']['wrong_sign'],'back sign mismatch')
            return rec,im
        with ThreadPoolExecutor(max_workers=3) as pool:
            alt=pool.submit(reverse)
            transfer=pool.submit(compress,src,temp/'master24.mp4',b)
            for mode,rec,image in pool.map(trial,('mirror','first','line','open','other_side',*COVERS,*COPIES)):
                out[mode]=rec
                if image:
                    pics[mode]=image
            out['alternate'],pics['alternate']=alt.result()
            master['compressed']=transfer.result()
        plate(temp,pics,out)
        out.update(comparison_sha256=sha(temp/'comparison.jpg'),
                   alternate_sheet_sha256=sha(temp/'alternate.jpg'))
        write_receipt(temp/'paired.json',out)
        audit('robinpress',ROOT/'build',True)
        require(sha(src)==master['sha256'],'original changed')
        for name in ('paired.json','alternate.jpg','comparison.jpg'):
            (temp/name).replace(folder/name)
    print('Two sides, seventeen isolated edits and two CRF transfers checked.')


if __name__=='__main__':
    run(ROOT/'build/robinpress')
