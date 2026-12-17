"""Three water clocks, two local response errors and a second read in native YUV."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from math import hypot,pi,sqrt
from pathlib import Path
import subprocess as sp
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from lab.__main__ import audit, write_receipt
from lab.cases import reedcall as gate
from lab.challenges import damage
from lab.core import ROOT, checked, load, media_command, render, require, sha
from lab.quality import inspect_streams, verify
from lab.scenes.reedcall import draw


TAGS=['-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709',
      '-color_trc','bt709','-color_range','tv','-video_track_timescale','60000',
      '-movie_timescale','60000']


def frames(path,n=240,planar=False):
    size=1920*1080*3//(2 if planar else 1)
    cmd=media_command('-threads',2,'-i',path,'-pix_fmt','yuv420p' if planar else 'rgb24',
                      '-fps_mode','passthrough','-f','rawvideo','-')
    with sp.Popen(cmd,stdout=sp.PIPE) as pipe:
        try:
            for f in range(n):
                buf=pipe.stdout.read(size)
                require(len(buf)==size,f'bad decode F{f}')
                pixels=np.frombuffer(buf,np.uint8)
                yield pixels if planar else pixels.reshape(1080,1920,3)
            require(not pipe.stdout.read(1) and pipe.wait()==0,'trailing data')
        finally:
            if pipe.poll() is None:
                pipe.kill()


def chord_read(y):
    """Opposite row/column spans for the centre; area, not edge fits, for radius."""
    w=y>216
    # Suppress single-pixel highlights with a symmetric three-by-three core.
    a=w[1:-1,:]&w[2:,:]&w[:-2,:]
    bright=a[:,1:-1]&a[:,2:]&a[:,:-2]
    if np.count_nonzero(bright)<500:
        return None
    def axis(mask):
        full=mask.any(axis=1)
        s=mask[full]
        a=s.argmax(axis=1)
        b=mask.shape[1]-1-s[:,::-1].argmax(axis=1)
        spans=b-a+1
        mid=spans>spans.max()*.70
        return float(np.mean((a[mid]+b[mid])*.5)+.25),int(spans[spans>3].sum())
    x,area=axis(bright)
    y0,_=axis(bright.T)
    hole=area-np.count_nonzero(bright)
    require(hole>500,'unknown: unmeasurable hole')
    return x+1,y0+1,.5*(sqrt(area/pi)+sqrt(hole/pi))-.25


def reference_tips(u,v):
    """Acquire the two stationary receivers from the first unlit view."""
    u,v=u[220:320,275:685],v[220:320,275:685]
    def spot(match):
        j,i=np.nonzero(match)
        require(230<i.size<355 and np.ptp(i)<25 and np.ptp(j)<25,'unknown: chroma key')
        return (float(i.mean()*2+550.75),float(j.mean()*2+440.75))
    return spot((u>115)&(v>210)),spot((u<57)&(v<157)&(v>130))


def direct(path,rows,info):
    angles=np.arange(64)*pi/32
    n=1920*1080
    tips=None
    errors=[]
    arrivals=[]
    light_count=0
    for f,pixels in enumerate(frames(path,planar=True)):
        y=pixels[:n].reshape(1080,1920)
        if tips is None:
            tips=reference_tips(*pixels[n:].reshape(2,540,960))
        for k,(x,y0) in enumerate(tips):
            samples=y[(y0+41*np.sin(angles)).astype(int),(x+41*np.cos(angles)).astype(int)]
            value=np.median(samples)
            require((value<75 or value>140) and bool(value>140)==rows[f].lights[k],
                    f'luma response disagrees F{f}')
            light_count+=1
        c=chord_read(y)
        ring=rows[f].front
        require((c is None)==(ring is None),f'luma pulse disagrees F{f}')
        if c is not None:
            errors.append([abs(a-z) for a,z in zip(c,ring[:3])])
            if rows[f-1].front is None:
                arrivals.append([None,None])
            for k,(x,y0) in enumerate(tips):
                if arrivals[-1][k] is None and hypot(x-c[0],y0-c[1])<c[2]:
                    arrivals[-1][k]=f
    ref=[[e['contacts'][k]['frame'] for k in gate.NAMES] for e in info['events']]
    maxima=np.max(errors,axis=0)
    require(arrivals==ref and max(maxima)<.8,f'direct disagreement: {arrivals}, {maxima}')
    return dict(chroma_reference=tips,contacts_rose_gold=arrivals,collar_checks=light_count,
                ring_frames=len(errors),max_abs_difference_x_y_radius_px=maxima.tolist())


def encode(path,pictures):
    vf=('scale=out_color_matrix=bt709:out_range=tv,setsar=1,format=yuv420p,'
        'setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709')
    cmd=media_command('-f','rawvideo','-pix_fmt','rgb24','-s:v','1920x1080','-r',60,
                      '-i','pipe:0','-vf',vf,'-c:v','libx264','-threads',3,
                      '-preset','veryfast','-crf',16,*TAGS,path)
    with sp.Popen(cmd,stdin=sp.PIPE) as p:
        try:
            for image in pictures:
                p.stdin.write(image.tobytes())
        finally:
            p.stdin.close()
        require(p.wait()==0,'failed to encode intervention')


def exposures(b):
    """Independent picture interventions, each placed back into the correct timeline."""
    yield 'intact',57,'pass',draw(57,b)
    yield 'origin_only',40,'origin_px',draw(40,b,nudge=(0,-6))
    yield 'radius_only',40,'radius_px',draw(40,b,grow=3)
    yield 'rose_late',57,'rose_response',draw(57,b,delay=(1,0))
    yield 'gold_late',177,'gold_response',draw(177,b,delay=(0,1))
    yield 'on_boundary',57,'unknown:',draw(57,b,grow=-1.5)
    for label,f,x,y,s in [
            ('violet',14,925,504,13),('blue',134,995,576,13),
            ('rose',40,684,540,12),('gold',40,1236,540,12),
            ('covered_front',40,925,344,9),('lost_collar',57,724,540,7),
            ('lost_petal',71,1301,540,6),('lost_strider',74,1062,540,13)]:
        img=draw(f,b)
        ImageDraw.Draw(img).rectangle((x-s,y-s,x+s,y+s),'#061227')
        yield label,f,'unknown:',img
    for label,f,x,y in [('copy_pin',14,925,504),('copy_rose',40,684,540),
                        ('copy_gold',40,1236,540)]:
        img=draw(f,b)
        d=19 if label=='copy_pin' else 23
        img.paste(img.crop((x-d,y-d,x+d,y+d)),(611,397))
        yield label,f,'unknown:',img
    for label,x in [('nested',925),('overlap',1060),('second',1210)]:
        img=draw(40,b)
        ImageDraw.Draw(img).ellipse((x-96,408,x+96,600),outline='#f5fffa',width=8)
        yield label,40,'unknown:',img
    for label,f,c in [('wrong_pin',14,'#3872ff'),('no_flash',134,'#95f52c')]:
        x,y=(925,504) if f==14 else (995,576)
        img=draw(f,b)
        ImageDraw.Draw(img).ellipse((x-18,y-18,x+18,y+18),c)
        yield label,f,'unknown:',img
    img=draw(40,b)
    ImageDraw.Draw(img).ellipse((905,330,945,369),fill='#132547')
    yield 'broken_arc',40,'unknown:',img
    yield 'mirrored',40,'skater_px',draw(40,b).transpose(Image.Transpose.FLIP_LEFT_RIGHT)


def isolated(b,rows,tmp):
    path=tmp/'exposures.mp4'
    labels=[]
    def pictures():
        for name,f,want,pic in exposures(b):
            labels.append((name,f,want))
            yield pic
    encode(path,pictures())
    results={}
    for (name,f,want),rgb in zip(labels,frames(path,len(labels)),strict=True):
        trial=rows.copy()
        actual='pass'
        try:
            trial[f]=gate.measure(f,b,rgb)
            gate.summarize(b,trial)
        except ValueError as exc:
            actual=str(exc)
        require(actual.startswith(want),f'{name}: expected {want}, got {actual}')
        results[name]=dict(frame=f,result=actual)
    return dict(sha256=sha(path),results=results)


def late_gold(src,out,b,tmp):
    single=tmp/'closed.mp4'
    encode(single,[draw(177,b,delay=(0,1))])
    vf="[1:v]crop=244:244:1114:418[bud];[0:v][bud]overlay=1114:418:enable='eq(n,177)'"
    sp.run(media_command('-i',src,'-i',single,'-filter_complex',vf,'-c:v','libx264',
                         '-threads',2,'-preset','veryfast','-qp',0,*TAGS,out),check=True)


def transfer(b,path,tmp):
    out=tmp/(path.stem+'-transfer.mp4')
    sp.run(media_command('-i',path,'-c:v','libx264','-threads',3,
                         '-preset','veryfast','-crf',24,*TAGS,out),check=True)
    inspect_streams(b,out)
    rows,unknown=[],{}
    for f,rgb in enumerate(frames(out)):
        try:
            rows.append(gate.measure(f,b,rgb))
        except ValueError as exc:
            require(str(exc).startswith('unknown:'),'unexpected error during transfer')
            unknown[str(f)]=str(exc)
    result='unknown: no interpolation across missing views' if unknown else 'pass'
    if not unknown:
        try:
            gate.summarize(b,rows)
        except ValueError as exc:
            result=str(exc)
    return dict(sha256=sha(out),unreadable=unknown,readable=len(rows),outcome=result)


def scan(path,b):
    inspect_streams(b,path)
    rows,pictures,digests=[],{},[]
    for f,rgb in enumerate(frames(path)):
        rows.append(gate.measure(f,b,rgb))
        digests.append(sha256(rgb).digest())
        if f in (14,62,79,134,177):
            pictures[f]=rgb.copy()
    info=gate.assess(b,rows)
    native=direct(path,rows,info)
    report=dict(bytes=path.stat().st_size,sha256=sha(path),frames=len(rows),
                east_px_per_frame=b['east_px_per_frame'],independent_yuv=native,**info)
    return report,rows,pictures,digests


def interruption(base,edit,roi,frame):
    report,rows,pics,digests=edit
    changed=[f for f in range(240) if digests[f]!=base[3][f]]
    require(changed==[frame],'changes outside the intervention')
    diff=np.any(pics[frame]!=base[2][frame],axis=2)
    x,y,w,h=roi
    count=int(diff.sum())
    require(count>0 and diff[y:y+h,x:x+w].sum()==count,'pixel leaked past the crop')
    report['substitution']=dict(changed_rgb_frames=changed,rect_xywh=roi,
                                changed_pixels=count,unchanged_pixels=int(diff.size-count))


def reject(b,path,tmp,reason):
    try:
        verify(b,path,tmp/(path.stem+'-bad.jpg'))
    except ValueError as exc:
        require(str(exc).startswith(reason),f'wrong rejection: {exc}')
        return str(exc)
    raise ValueError('unexpected approval: '+path.stem)


def graphic(path,pairs):
    board=Image.new('RGB',(1600,1450),'#0b1830')
    pen=ImageDraw.Draw(board)
    mint,gold,rose,pale,muted='#7ce3c8','#ffcf75','#ff8391','#fff5da','#b4c6d9'
    def text(x,y,string,size,colour=pale,anchor='la'):
        pen.text((x,y),string,font=ImageFont.load_default(size=size),anchor=anchor,fill=colour)
    def crop(key,f,box,w,h,x,y):
        image=Image.fromarray(pairs[key][2][f]).crop(box)
        board.paste(image.resize((w,h),Image.Resampling.LANCZOS),(x,y))
    text(50,30,'Reedcall    /    The right speed, the wrong reed',48)
    text(52,100,'Frame 62. Both rings have grown 5 pixels per frame. Only one has stayed at the tap.',28,muted)
    for key,x,heading,col in [('still',48,'Still water',mint),('follow',810,'Attached to the skater',rose)]:
        pen.rounded_rectangle((x,162,x+740,752),radius=24,fill='#142b47')
        text(x+28,184,heading,32,col)
        ring=pairs[key][1][62].front
        text(x+712,192,f'Radius  {ring.radius:.1f} px',22,muted,'ra')
        crop(key,62,(445,180,1475,840),702,450,x+19,241)
        first=pairs[key][0]['events'][0]['observed_order'][0]
        text(x+370,706,f'The {first} bell is lit.',24,col,'ma')
    pen.rounded_rectangle((48,777,1550,1064),radius=24,fill='#142b47')
    text(78,803,'First contact',28)
    for i,(k,desc,col) in enumerate([('still','Still water',mint),('follow','Attached',rose),
                                     ('east','East current',gold)]):
        x=650+320*i
        text(x,803,desc,26,col,'ma')
        for j,e in enumerate(pairs[k][0]['events']):
            y=866+62*j
            if i==0:
                text(78,y,'Tap '+str(j+1)+'    /    F'+str(e['tap']),25,muted)
            one,two=e['observed_order']
            a=e['contacts'][one]['frame']
            z=e['contacts'][two]['frame']
            text(x,y,f'{one.title()} {a}   then   {two.title()} {z}',24,pale,'ma')
    text(78,1009,'The eastward current is a separate brief. It changes the first pair without following the insect.',23,muted)
    for x,key,f,u,title in [(48,'blink',79,684,'A missing beat'),(810,'late',177,1236,'A late opening')]:
        pen.rounded_rectangle((x,1091,x+740,1408),radius=24,fill='#142b47')
        text(x+28,1115,title+'    /    F'+str(f),29)
        for j,file in enumerate(('still',key)):
            xx=x+36+341*j
            crop(file,f,(u-145,422,u+145,658),244,198,xx,1175)
            text(xx+260,1272,'On' if not j else 'Off',23,mint if not j else rose,'lm')
    board.save(path,quality=92,subsampling=0)


def main():
    b=load('reedcall')
    require(b['east_px_per_frame']==0,'restore the still water brief')
    east=checked(dict(b,east_px_per_frame=1))
    root=ROOT/'build/reedcall'
    audit('reedcall',ROOT/'build',True)
    with tempfile.TemporaryDirectory(dir=root) as work:
        tmp=Path(work)
        paths={k:tmp/(k+'.mp4') for k in ('east','follow','blink','late')}
        paths['still']=root/'reedcall.mp4'
        with ThreadPoolExecutor(2) as pool:
            job=pool.submit(render,east,paths['east'])
            encode(paths['follow'],(draw(f,b,chase=True) for f in range(240)))
            job.result()
        _,why=damage(b,paths['still'],paths['blink'])
        late_gold(paths['still'],paths['late'],b,tmp)
        print('Five deliveries ready. Reading frames twice.',flush=True)
        pairs={}
        with ThreadPoolExecutor(2) as pool:
            jobs={k:pool.submit(scan,p,east if k=='east' else b) for k,p in paths.items()}
            for key,job in jobs.items():
                pairs[key]=job.result()
                print('Measured '+key,flush=True)
        reports={k:r[0] for k,r in pairs.items()}
        for key,plan in [('still',b),('east',east)]:
            gate.summarize(plan,pairs[key][1])
            wrong=b if key=='east' else east
            alt=gate.assess(wrong,pairs[key][1])
            require(len(alt['errors']['origin_px'])>=174 and alt['errors']['order']==[14],
                    'the current distinction was lost')
            reports[key]['wrong_current']=dict(origin_misses=len(alt['errors']['origin_px']),
                boundary=alt['boundary']['origin_px'],order_misses=alt['errors']['order'])
        errors=reports['follow']['errors']
        require(errors['origin_px']==list(range(15,103))+list(range(135,223))
                and errors['order']==[14,134] and errors['rose_contact']==[84,172]
                and errors['gold_contact']==[52,204] and not any(errors[k] for k in
                ('radius_px','growth_px','skater_px','tip_px','rose_response','gold_response'))
                and not any(reports['follow']['boundary'].values()),'wrong moving-source control')
        differences=[abs(a.front.radius-z.front.radius) for a,z in zip(pairs['still'][1],
                     pairs['follow'][1]) if a.front is not None]
        drift=max(hypot(r.front.x-r.emitter[0],r.front.y-r.emitter[1])
                  for r in pairs['follow'][1] if r.front is not None)
        require(max(differences)<.25 and drift<.7,'radius program or following origin changed')
        for key,f,tip,rect in [('blink',79,'rose',[576,432,216,216]),
                               ('late',177,'gold',[1114,418,244,244])]:
            interruption(pairs['still'],pairs[key],rect,f)
            for name,samples in reports[key]['errors'].items():
                want=[f] if name in (tip+'_response',tip+'_brief') else []
                require(samples==want and not any(reports[key]['boundary'].values()),
                        f'wrong local consequence {key}: {name}')
        checks={'east':verify(east,paths['east'],tmp/'east.jpg')['picture']['measurements']}
        with ThreadPoolExecutor(2) as pool:
            jobs={k:pool.submit(reject,b,paths[k],tmp,reason) for k,reason in [
                ('east','origin_px'),('follow','origin_px F15 (176 samples)'),
                ('blink',why),('late','gold_response F177 (1 samples)')]}
            for k,job in jobs.items():
                reports[k]['rejected_as_still']=job.result()
        graphic(tmp/'comparison.jpg',pairs)
        result=dict(case='reedcall',proof_sha256=sha(root/'proof.json'),deliveries=reports,
                    checks=checks,max_still_follow_radius_delta_px=max(differences),
                    max_follow_to_emitter_px=drift,comparison_sha256=sha(tmp/'comparison.jpg'),
                    independent_yuv_frames=sum(len(r[1]) for r in pairs.values()),
                    isolated=isolated(b,pairs['still'][1],tmp),
                    crf24={k:transfer(east if k=='east' else b,paths[k],tmp)
                           for k in ('still','east')})
        audit('reedcall',ROOT/'build',True)
        write_receipt(tmp/'paired.json',result)
        for name in ('east.mp4','follow.mp4','blink.mp4','late.mp4','comparison.jpg','paired.json'):
            (tmp/name).replace(root/name)
    print('Reedcall: both briefs pass. Following the skater and two isolated bell edits fail.')


if __name__=='__main__':
    main()
