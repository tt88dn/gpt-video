"""Rebuild the second bounce and try to break the calibrated two-view measurement."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import subprocess as sp
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from lab.__main__ import audit, write_receipt
from lab.cases import yolkdrop as gate
from lab.challenges import challenge, damage
from lab.core import ROOT, checked, load, media_command, render, require, sha
from lab.quality import inspect_streams, verify

TAGS=['-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709',
      '-color_trc','bt709','-color_range','tv','-video_track_timescale','60000',
      '-movie_timescale','60000']
COVERS=dict(screw=(1070,192,36,36),clock=(1410,144,28,28),
            side=(1160,568,528,318),notch=(1548,780,52,38),
            floor=(1330,886,136,8),eye=(1462,780,58,42))
COPIES=dict(double_front=('536:350:228:536','1156:536'),
            second_pin=('36:36:1070:192','1156:192'),
            high_side=('500:288:1174:598','1174:590'),
            lateral=('500:288:1174:598','1180:598'))


def mutate(mode,src,out,b):
    if mode=='pop':
        damage(b,src,out)
        return
    if mode in COVERS:
        x,y,w,h=COVERS[mode]
        vf=f"drawbox={x}:{y}:{w}:{h}:0x0b142f:fill:enable='eq(n,120)'"
    elif mode=='border':
        # 1% extra depth: inside the explicit uncertainty band, not a pass.
        vf=gate.fault(b)[2][1].replace('480:320:flags','404:320:flags').replace('1184:566','1222:566')
    else:
        crop,to=COPIES[mode]
        vf=f"split[a][b];[b]crop={crop}[patch];[a][patch]overlay={to}:enable='eq(n,120)'"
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
                if f==120:
                    still=Image.frombytes('RGB',(1920,1080),data)
                # Only reuse readings if every decoded RGB byte is identical.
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
            require(not proc.stdout.read(1) and proc.wait()==0,'decoder did not finish')
        finally:
            if proc.poll() is None:
                proc.kill()
    require(len(set(hashes))==240,'repeated RGB frames')
    rec=dict(sha256=sha(path), unique_rgb_frames=240, exact_pts=stream['exact_pts'],
             readings=gate.assess(b,rows), absent=absent)
    if ref is not None:
        rec['changed_rgb_frames']=changed
    if rows[120] is not None:
        rec.update(F120=gate.reading(120,b,rows[120]),elevations=rows[120])
    try:
        rec.update(verified=gate.summarize(b,rows),status='pass')
    except ValueError as e:
        rec.update(status='unknown' if str(e).startswith('unknown:') else 'reject',reason=str(e))
    return rec,hashes,rows,still


def cross_section(path,y):
    # One independent horizontal chord in native limited luma. No fitted axes.
    data=sp.check_output(media_command('-i',path,'-vf',"select='eq(n,120)',extractplanes=y",
                                      '-frames:v',1,'-f','rawvideo','-'))
    luma=np.frombuffer(data,np.uint8).reshape(1080,1920)
    widths=[]
    for x in (496,1424):
        line=np.flatnonzero(luma[y,x-256:x+256]>128)
        widths.append(int(line[-1]-line[0]+1))
    return widths


def compress(src,out,b):
    sp.run(media_command('-threads',2,'-i',src,'-c:v','libx264','-threads',2,
                         '-crf',24,'-preset','fast',*TAGS,out),check=True)
    return scan(out,b)[0]


def plate(folder,pics,data):
    bg,cream,amber,mint,pink='#101931','#fff4dc','#ffc35e','#79ebce','#ff8d8d'
    im=Image.new('RGB',(1540,1150),bg)
    d=ImageDraw.Draw(im)
    def label(x,y,s,size=26,colour=cream):
        d.text((x,y),s,font=ImageFont.load_default(size),anchor='lt',fill=colour)
    label(42,32,'Yolkdrop    /    A bounce in two views',47)
    label(44,105,'F120     The first two rows have exactly the same front view. Check the width on the right.',27,amber)
    label(44,166,'FRONT',24,mint)
    label(602,166,'PROFILE',24,mint)
    for i,(key,title,col) in enumerate((('original','Original',mint),('pop','Depth pop',pink),
                                         ('alternate','Deeper squash',mint))):
        y=213+290*i
        for x,mid in ((42,496),(600,1424)):
            im.paste(pics[key].crop((mid-268,660,mid+268,916)),(x,y))
        label(1174,y+18,title,30,col)
        obs=data[key]
        label(1174,y+83,'Volume vs. rest',22,cream)
        label(1174,y+121,f"{obs['F120']['change_pct']:+.2f}%",40,col)
        label(1174,y+199,f"Depth radius  {obs['elevations'][1][2]:.1f} px",22,amber)
    label(43,1092,'Native H.264 crops. The volume test requires one axis-aligned ellipsoid and calibrated views.',23)
    im.save(folder/'comparison.jpg',quality=94,subsampling=0)


def run(folder):
    b=load('yolkdrop')
    require(b['squash_height']==82,'restore squash_height 82 before the paired study')
    gate.backend().setNumThreads(1)
    audit('yolkdrop',ROOT/'build',True)
    src=folder/'yolkdrop.mp4'
    master,hashes,rows,still=scan(src,b)
    require(master['status']=='pass','invalid original')
    master['F120_chords']=cross_section(src,804)
    out=dict(original=master,observations=rows,transfer='libx264 fast CRF 24, two threads',
             order='zero based; front, side; each [x offset, y, horizontal radius, vertical radius, maximum contour error] in px',
             chords='F120 native Y > 128: horizontal spans at row 804, or 821 for the deeper squash')
    pics={'original':still}
    with tempfile.TemporaryDirectory(dir=folder) as d:
        temp=Path(d)
        def trial(mode):
            path=temp/(mode+'.mp4')
            mutate(mode,src,path,b)
            rec,_,obs,im=scan(path,b,(hashes,rows))
            require(rec['changed_rgb_frames']==[120],mode+' edit escaped F120')
            r=rec['readings']
            if mode=='pop':
                require(rec['status']=='reject' and r['over_limit']==[120] and not any(
                    r[k] for k in ('missing','boundary','motion')),'not an isolated volume change')
                require(still.crop((0,0,960,1080)).tobytes()==im.crop((0,0,960,1080)).tobytes(),
                        'front changed')
                require(all(old[0]==new[0] for old,new in zip(rows,obs)),'front measurements changed')
                rec.update(unchanged_front_frames=240,F120_chords=cross_section(path,804))
                rec['compressed']=compress(path,temp/'pop24.mp4',b)
                require(rec['compressed']['status']!='pass','lossy fault passed')
            elif mode=='lateral':
                require(rec['status']=='reject' and r['motion']==[120] and not r['over_limit'],
                        'lateral fault')
            elif mode=='border':
                require(rec['status']=='unknown' and r['boundary']==[120],'margin was not held')
            else:
                require(rec['status']=='unknown' and r['missing']==[120],mode+' missing observation')
            print(mode,rec['status'],rec.get('reason'),flush=True)
            return mode,rec,im if mode=='pop' else None
        def deep():
            alt=checked(dict(b,squash_height=65))
            path=temp/'deep.mp4'
            render(alt,path)
            proof=verify(alt,path,temp/'alternate.jpg')
            rec,_,observed,im=scan(path,alt)
            require(proof['picture']['measurements']==rec['verified'],'alternate failed')
            wrong=gate.assess(b,observed)
            require(120 in wrong['motion'] and not wrong['over_limit'],'wrong brief accepted')
            rec.update(negative_control=challenge(alt,path),wrong_brief=wrong,
                       F120_chords=cross_section(path,821))
            return rec,im
        with ThreadPoolExecutor(max_workers=3) as pool:
            alt=pool.submit(deep)
            transfer=pool.submit(compress,src,temp/'master24.mp4',b)
            for mode,rec,image in pool.map(trial,('pop','border',*COVERS,*COPIES)):
                out[mode]=rec
                if image:
                    pics[mode]=image
            out['alternate'],pics['alternate']=alt.result()
            master['compressed']=transfer.result()
        plate(temp,pics,out)
        out.update(comparison_sha256=sha(temp/'comparison.jpg'),
                   alternate_sheet_sha256=sha(temp/'alternate.jpg'))
        write_receipt(temp/'paired.json',out)
        audit('yolkdrop',ROOT/'build',True)
        require(sha(src)==master['sha256'],'original changed')
        for name in ('paired.json','alternate.jpg','comparison.jpg'):
            (temp/name).replace(folder/name)
    print('Two squash settings, twelve single-frame edits and two transfers checked.')


if __name__=='__main__':
    run(ROOT/'build/yolkdrop')
