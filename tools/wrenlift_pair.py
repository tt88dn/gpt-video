"""Three follower paths, a one-frame lift and independent decoded edge checks."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import subprocess as sp
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from lab.__main__ import audit, write_receipt
from lab.cases import wrenlift as gate
from lab.challenges import damage
from lab.core import ROOT, checked, load, media_command, render, require, sha
from lab.quality import inspect_streams, verify
from lab.scenes.wrenlift import draw

TAGS=['-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709',
      '-color_trc','bt709','-color_range','tv','-video_track_timescale','60000',
      '-movie_timescale','60000']
COVERS=dict(anchor=(591,704,30,30),holdout=(945,980,33,33),
            pivot=(940,700,40,40),rose=(1006,773,36,36),
            index=(844,436,31,31),eye=(1078,207,24,24),foot=(881,397,52,12),
            stem=(954,481,10,17),rim=(850,519,25,22),width=(821,500,18,24),
            opposite_rim=(1042,909,30,15),notch=(854,518,12,5),slit=(856,521,9,1))


def encode(images,path):
    """Use the delivery colour transform even on the short isolated-exposure reel."""
    filters=('scale=out_color_matrix=bt709:out_range=tv,setsar=1,format=yuv420p,'
             'setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709')
    cmd=media_command('-f','rawvideo','-pix_fmt','rgb24','-s:v','1920x1080','-r',60,
                      '-i','pipe:0','-vf',filters,'-c:v','libx264','-threads',3,
                      '-preset','veryfast','-crf',16,*TAGS,'-movflags','+faststart',path)
    with sp.Popen(cmd,stdin=sp.PIPE) as p:
        try:
            for image in images:
                p.stdin.write(image.tobytes())
        finally:
            p.stdin.close()
        require(p.wait()==0,'encoding failed')


def frames(path,n=240):
    cmd=media_command('-threads',2,'-i',path,'-pix_fmt','rgb24','-fps_mode','passthrough',
                      '-f','rawvideo','-')
    with sp.Popen(cmd,stdout=sp.PIPE) as p:
        try:
            for _ in range(n):
                raw=p.stdout.read(1920*1080*3)
                require(len(raw)==1920*1080*3,'truncated decode')
                yield np.frombuffer(raw,np.uint8).reshape(1080,1920,3)
            require(not p.stdout.read(1) and p.wait()==0,'trailing frames')
        finally:
            if p.poll() is None:
                p.kill()


def direct(rgb,width):
    """Independent check: vertical ink runs and a bright eye, no fitted oval or slider."""
    w=width//2
    red,green,blue=np.moveaxis(rgb[478:625,960-w:960+w],2,0)
    mint=(green>190)&(blue>135)&((red<126)|(blue>174))
    stripe=mint[:-4]&mint[1:-3]&mint[2:-2]&mint[3:-1]&mint[4:]
    require(stripe.any() and stripe[:,w-1:w+1].any(axis=0).all(),'missing direct edge')
    heights=np.where(stripe.any(axis=0),stripe.argmax(axis=0)+478,np.inf)
    glint=rgb[134:338,1050:1115].min(axis=2)>219
    require(glint.sum()>105,'missing direct highlight')
    return float(heights.min()),float(heights[w-1:w+1].mean()),float(438.5+np.nonzero(glint)[0].mean())


def scan(path,b):
    inspect_streams(b,path)
    rows,checks,digests=[],[],[]
    stills={}
    for f,rgb in enumerate(frames(path)):
        r=gate.measure(f,b,rgb)
        rows.append(r)
        peak,middle,bird=direct(rgb,r.width)
        checks.append((peak-r.rim_y,middle-r.floor,bird-r.floor,bird-peak-r.depth))
        digests.append(sha256(rgb).digest())
        if f in (0,24,32,59,60,61,90,120,180,239):
            stills[f]=rgb.copy()
    vals=np.max(np.abs(checks),axis=0)
    require(vals[0]<1.8 and vals[2]<1.3 and vals[3]<1.9,'independent reading disagrees')
    data=dict(sha256=sha(path),bytes=path.stat().st_size,frames=len(rows),
              faults=gate.assess(b,rows),
              max_depth_px=max(r.depth for r in rows),min_depth_px=min(r.depth for r in rows),
              max_depth_frame=max(rows,key=lambda r:r.depth).frame,
              min_depth_frame=min(rows,key=lambda r:r.depth).frame,
              max_abs_depth_px=max(abs(r.depth) for r in rows),
              max_offset_px=max(abs(r.contact_x) for r in rows),
              min_offset_px=min(r.contact_x for r in rows),
              max_phase_px=max(r.phase for r in rows),
              max_index_px=max(abs(r.pointer_x-r.contact_x) for r in rows),
              cross_check_max_abs_px=dict(zip(('high_point','centre_to_face','eye_to_face','depth'),
                                               map(float,vals))),
              samples=[dict(**rows[k]._asdict(),depth=rows[k].depth) for k in stills])
    return data,rows,stills,digests


def exposure_images(b):
    """Isolated exposures all refer to the intended F32, even when importing F33."""
    src=np.asarray(draw(32,b))
    yield 'intact',src
    for name,(x,y,w,h) in COVERS.items():
        q=src.copy()
        q[y:y+h,x:x+w]=[14,39,48]
        yield name,q
    for name,x,y,w,h,u,v in [('two_rose',1006,773,36,36,916,821),
                              ('two_index',844,436,31,31,925,436),
                              ('two_rail',591,704,30,30,628,741)]:
        q=src.copy()
        q[v:v+h,u:u+w]=src[y:y+h,x:x+w]
        yield name,q
    for name,x,y,w,h,shift in [('slip',844,436,31,31,9),('false_rose',1006,773,36,36,-9)]:
        q=src.copy()
        q[y:y+h,x:x+w]=[9,32,42]
        q[y:y+h,x+shift:x+shift+w]=src[y:y+h,x:x+w]
        yield name,q
    q=src.copy()
    for x in range(824,1096):
        dy=round((x-960)/35)
        q[503:521,x]=[14,39,48]
        q[503+dy:521+dy,x]=src[503:521,x]
    yield 'tilt',q
    yield 'shifted_camera',np.roll(src,4,axis=1)
    yield 'one_frame_late',np.asarray(draw(31,b))
    yield 'half_turn',np.asarray(draw(152,b))
    yield 'wrong_face',np.asarray(draw(32,dict(b,follower='probe')))
    yield 'wrong_radius',np.asarray(draw(32,b,centre_only=True))
    # Compress just the mechanism, leaving all three stage markers in place.
    q=src.copy()
    q[475:965,700:1220]=[14,39,48]
    q[475:965,726:1194]=np.asarray(Image.fromarray(src[475:965,700:1220]).resize((468,490)))
    yield 'oblique',q
    q=np.asarray(draw(32,dict(b,follower='probe'))).copy()
    q[523:547,948:954]=[14,39,48]
    yield 'occluded_probe',q


def isolated(b,rows,tmp):
    p=tmp/'exposures.mp4'
    probes=dict(exposure_images(b))
    encode(probes.values(),p)
    findings={}
    expected=dict(intact='pass',slip='index',one_frame_late='phase',half_turn='phase',
                  wrong_face='width',wrong_radius='overlap')
    for name,rgb in zip(probes,frames(p,len(probes)),strict=True):
        try:
            r=gate.measure(32,b,rgb)
            gate.summarize(b,[*rows[:32],r,*rows[33:]])
            reason='pass'
        except ValueError as ex:
            reason=str(ex)
        require(reason.startswith(expected.get(name,'unknown:')),f'{name}: {reason}')
        findings[name]=reason
    return dict(probe_frame=32,sha256=sha(p),results=findings)


def transfer(path,b,tmp):
    p=tmp/('crf24-'+path.name)
    sp.run(media_command('-threads',2,'-i',path,'-c:v','libx264','-preset','veryfast',
                         '-threads',2,'-crf',24,*TAGS,p),check=True)
    inspect_streams(b,p)
    rows=[]
    notes={}
    for f,rgb in enumerate(frames(p)):
        try:
            rows.append(gate.measure(f,b,rgb))
        except ValueError as ex:
            require(str(ex).startswith('unknown:'),'unclassified transfer error')
            notes[f]=str(ex)
            rows.append(None)
    faults=gate.assess(b,rows)
    outcome='pass'
    if any(faults.values()):
        outcome='not verified' if notes or faults['boundary'] else 'rejected'
    else:
        gate.summarize(b,rows)
    return dict(sha256=sha(p),outcome=outcome,unreadable=notes,faults=faults)


def graphic(path,rows,stills):
    """Three equally scaled decoded crops, a measured trace and one lifted frame."""
    board=Image.new('RGB',(1560,1032),'#081d26')
    pen=ImageDraw.Draw(board)
    ivory,grey,gold,red,mint='#fff1d2','#acc4c7','#ffcb75','#ff795d','#42e7c1'
    def text(x,y,s,size,c=ivory,anchor='la'):
        pen.text((x,y),s,font=ImageFont.load_default(size=size),fill=c,anchor=anchor)
    text(44,24,'WRENLIFT    /    CONTACT STUDY',21,gold)
    text(44,57,'Where does the shoe rest?',46)
    text(1516,75,'F32     /     60 fps     /     Decoded H.264',22,grey,'ra')
    for j,(name,title,desc,col) in enumerate((
          ('flat','Flat shoe','The crest carries the shoe.',mint),
          ('centre','Centre radius','The rim cuts through the flat face.',red),
          ('probe','Narrow probe','Only the tip has to clear the rim.',gold))):
        x=42+496*j
        text(x,136,title,30,col)
        text(x,176,desc,21)
        crop=Image.fromarray(stills[name][32]).crop((770,394,1150,654))
        board.paste(crop.resize((475,325),Image.Resampling.LANCZOS),(x,218))
        q=rows[name][32]
        text(x,555,f'{q.width} px wide',20,grey)
        text(x+474,553,f'{q.depth:+.2f} px',26,col,'ra')
    pen.rounded_rectangle((40,619,925,964),22,'#12323b')
    pen.rounded_rectangle((946,619,1518,964),22,'#12323b')
    text(70,640,'Lift above the axle',27)
    text(891,646,'First half turn   /   pixels',19,grey,'ra')
    for lift in (132,186,240):
        y=round(893-1.52*(lift-132))
        pen.line((131,y,884,y),'#40606a',1)
        text(107,y,str(lift),18,grey,'rm')
    for i in (0,30,60,90,120):
        text(131+i*6.25,909,'F'+str(i),17,grey,'ma')
    for name,col in [('flat',mint),('centre',red),('probe',gold)]:
        pen.line([(131+i*6.25,893-1.52*(588-r.floor)) for i,r in enumerate(rows[name][:121])],
                 col,4,joint='curve')
    pen.line((331,718,331,901),ivory,2)
    text(331,692,'F32',16,ivory,'ma')
    text(972,640,'One frame off the rim',27)
    for i,f in enumerate((59,60,61)):
        x=966+i*180
        crop=Image.fromarray(stills['raised'][f]).crop((876,410,1044,548))
        board.paste(crop,(x,693))
        text(x+84,853,'F'+str(f),19,grey,'ma')
        q=rows['raised'][f]
        text(x+84,885,f'{q.depth:+.2f} px',22,red if f==60 else mint,'ma')
    text(45,987,'Signed depth = underside minus highest covered rim in screen coordinates.  Positive: overlap.  Negative: gap.',20,grey)
    board.save(path,quality=94,subsampling=0)


def rejected(b,path,prefix,tmp):
    try:
        verify(b,path,tmp/(path.stem+'-control.jpg'))
    except ValueError as ex:
        require(str(ex).startswith(prefix),f'unexpected rejection: {ex}')
        return str(ex)
    raise ValueError('incorrect delivery passed')


def main():
    b=load('wrenlift')
    require(b['follower']=='flat','restore the flat brief and rerun Wrenlift')
    probe=checked(dict(b,follower='probe'))
    root=ROOT/'build/wrenlift'
    audit('wrenlift',ROOT/'build',True)
    with tempfile.TemporaryDirectory(dir=root) as work:
        tmp=Path(work)
        paths=dict(flat=root/'wrenlift.mp4',probe=tmp/'probe.mp4',centre=tmp/'centre.mp4',
                   raised=tmp/'raised.mp4')
        with ThreadPoolExecutor(max_workers=2) as pool:
            other=pool.submit(render,probe,paths['probe'])
            encode((draw(f,b,centre_only=True) for f in range(240)),paths['centre'])
            other.result()
        _,why=damage(b,paths['flat'],paths['raised'])
        verify(probe,paths['probe'],tmp/'probe.jpg')
        rejected(b,paths['raised'],why,tmp)
        bad=rejected(b,paths['centre'],'overlap F',tmp)
        reports,rows,stills,digests={},{},{},{}
        for k,path in paths.items():
            reports[k],rows[k],stills[k],digests[k]=scan(path,probe if k=='probe' else b)
        for k,other in (('flat',probe),('probe',b)):
            gate.summarize(b if k=='flat' else probe,rows[k])
            require(gate.assess(other,rows[k])['width']==list(range(240)),'wrong brief passed')
        altered=[f for f in range(240) if digests['flat'][f]!=digests['raised'][f]]
        require(altered==[60] and np.array_equal(stills['flat'][60][482:],stills['raised'][60][482:]),
                'single lift changed other readings')
        faults=reports['centre']['faults']
        require(len(faults['overlap'])>=200 and not any(v for k,v in faults.items()
                if k not in ('overlap','boundary')),'unexpected centre-radius results')
        require(reports['centre']['cross_check_max_abs_px']['centre_to_face']<1.6,
                'centre radius not preserved')
        cardinal=[0,60,120,180]
        require(all(abs(rows['centre'][i].depth)<.6 for i in cardinal),'extrema changed')
        require(reports['raised']['faults']['separation']==[60],'wrong separation frame')
        graphic(tmp/'comparison.jpg',rows,stills)
        data=dict(case='wrenlift',proof_sha256=sha(root/'proof.json'),
                  comparison_sha256=sha(tmp/'comparison.jpg'),deliveries=reports,
                  centre_rejection=bad,raised_rejection=why,changed_rgb_frames=altered,
                  unchanged_extrema=cardinal,wrong_brief_width_errors_each=240,
                  direct_cross_checks=960,isolated=isolated(b,rows['flat'],tmp),
                  crf24={k:transfer(paths[k],b,tmp) for k in ('flat','centre')})
        audit('wrenlift',ROOT/'build',True)
        write_receipt(tmp/'paired.json',data)
        for item in ('probe.mp4','centre.mp4','raised.mp4','comparison.jpg','paired.json'):
            (tmp/item).replace(root/item)
    print(f'Wrenlift: {bad}; {why}. Both declared contacts pass.')


if __name__=='__main__':
    main()
