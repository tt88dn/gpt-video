"""Replay matched cuts, legitimate parts views and missing observations from decoded media."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import subprocess as sp
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from lab.__main__ import audit, write_receipt
from lab.cases import pipcart as gate
from lab.challenges import damage
from lab.core import ROOT, checked, load, media_command, render, require, sha
from lab.quality import audio_check, inspect_streams, verify

TAGS=['-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709',
      '-color_trc','bt709','-color_range','tv','-video_track_timescale','60000',
      '-movie_timescale','60000']
EDITS={36:'assembled_early',41:'button_without_wheel',78:'button_early',91:'seat_late',
       103:'button_gone',105:'wrong_unit',106:'mark_hidden',107:'hub_hidden',108:'rim_hidden',
       109:'axle_blacked',110:'bolt_missing',111:'extra_bolt',112:'holdout',113:'camera',
       114:'bare',115:'bad_spoke',116:'under_button',117:'wrong_cut',118:'cap_hidden',
       148:'tray_obscured',150:'undeclared_insert',151:'undeclared_removal',
       152:'tray_empty_wrong',154:'missing_role',156:'two_roles',160:'rack_wheel_hidden',
       163:'loose_cap_hidden',191:'insert_overrun',192:'seat_unsecured',224:'final_latch',253:'rear_fender'}
NEG={'assembled_early':['wheel','button'],'button_without_wheel':['prerequisite','button'],
     'button_early':['button'],'seat_late':['wheel'],'button_gone':['button'],
     'bare':['wheel','button'],'under_button':['prerequisite','wheel'],
     'seat_unsecured':['button'],'final_latch':['button']}


def frames(path,n=288,pix='rgb24'):
    cmd=media_command('-threads','2','-i',path,'-map','0:v','-pix_fmt',pix,
                      '-fps_mode','passthrough','-f','rawvideo','-')
    size=1920*1080*3//(2 if pix=='yuv420p' else 1)
    with sp.Popen(cmd,stdout=sp.PIPE) as process:
        try:
            for f in range(n):
                raw=process.stdout.read(size)
                require(len(raw)==size,f'truncated frame F{f}')
                yield f,raw
            require(not process.stdout.read(1) and process.wait()==0,'decode length')
        finally:
            if process.poll() is None:
                process.kill()


def digest(path,pix):
    data=sp.check_output(media_command('-i',path,'-map','0:a:0','-c:a',
        'copy' if pix=='adts' else 'pcm_f32le','-f',pix,'-'))
    return sha256(data).hexdigest()


def independent(path,rows):
    # Second observer: native luma, no chroma segmentation or affine fit.
    rois=[(-135,-84),(135,-84),(15,14),(-15,14)]
    trace=[]
    for f,data in frames(path,pix='yuv420p'):
        y=np.frombuffer(data,np.uint8,count=1920*1080).reshape(1080,1920)
        o,s=gate.camera(f)
        sample=[]
        for u,v in np.rint(o+s*np.asarray(rois)).astype(int):
            sample.append(float(y[v-2:v+3,u-2:u+3].mean()))
        a,b,c,d=sample
        require((max(a,b)<120 or min(a,b)>161) and
                (max(c,d)<83 or min(c,d)>137),'unreadable luma')
        require((max(a,b)<120,min(c,d)>137)==rows[f][2:4],f'luma disagrees F{f}')
        trace.append(sample)
    return dict(readings=576,basis='5x5 mean Y, left and right mounting block and two button flanks',
                minimum=np.min(trace,axis=0).round(3).tolist(),maximum=np.max(trace,axis=0).round(3).tolist(),
                at_F114=trace[114])


def scan(path,b,*,cross=True):
    streams=inspect_streams(b,path)
    record=dict(media_sha256=sha(path),pts=streams['exact_pts'],audio=audio_check(b,path),
                adts_sha256=digest(path,'adts'),pcm_sha256=digest(path,'f32le'))
    rows,images,hashes,filtered,unknown=[],{},[],{},{}
    for f,data in frames(path):
        raw=np.frombuffer(data,np.uint8).reshape(1080,1920,3)
        hashes.append(sha256(data).hexdigest())
        if f in (18,114,162,206,272):
            images[f]=Image.fromarray(raw)
        if 112<=f<=116:
            x,y,w,h=gate.PATCH
            mask=raw.copy()
            mask[y-3:y+h+3,x-3:x+w+3]=0
            filtered[f]=sha256(mask.tobytes()).hexdigest()
        try:
            rows.append(gate.measure(f,b,raw))
        except ValueError as e:
            require(str(e).startswith('unknown:'),str(e))
            unknown[f]=str(e)
            rows.append(None)
    record['distinct_frames']=len(set(hashes))
    require(record['distinct_frames']==288,'repeat')
    record['unknown']=unknown
    record['visible_conflicts']=[f for f,(q,(want,_,_)) in enumerate(zip(rows,gate.ledger(b)))
                                 if q and q[2:4]!=want]
    if unknown:
        record['status']='unknown'
    else:
        record['faults']=gate.assess(b,rows)
        try:
            record['measurements']=gate.summarize(b,rows)
            record['status']='pass'
        except ValueError as e:
            record.update(status='unknown' if str(e).startswith('unknown:') else 'reject',reason=str(e))
        if cross:
            record['luma']=independent(path,rows)
            record['trace']=[[q.frame,q.mark,int(q.seated),int(q.capped),q.tray,
                              q.registration,q.holdout] for q in rows]
    return record,rows,images,hashes,filtered


def edit(f,b):
    from lab.scenes.pipcart import draw
    state={36:(True,True),41:(False,True),78:(True,True),91:(False,False),103:(True,False),
           114:(False,False),116:(False,True),192:(True,False),224:(True,False)}
    if f in (150,160,163):
        b=dict(b,fourth_shot='insert')
    elif f==151:
        b=dict(b,fourth_shot='remove')
    im=draw({117:48,191:192}.get(f,f),b,state=state.get(f))
    d=ImageDraw.Draw(im)
    o,s=gate.camera(f)
    def mark(x,y,r,c='#171f37'):
        u,v=o+s*np.array([x,y])
        d.rectangle((u-s*r,v-s*r,u+s*r,v+s*r),c)
    if f==105: mark(-397,-118,12,'#65e6c9')
    if f==106: mark(-301,-118,13)
    if f==107: mark(0,0,155)
    if f==108: mark(0,121,8)
    if f==109: mark(0,0,12,'black')
    if f==110: mark(-191,-176,20)
    if f==111:
        u,v=o+s*np.array([282,-172])
        d.ellipse((u-23,v-23,u+23,v+23),'#ed38cd')
    if f==112:
        mark(0,-215,21)
        u,v=o+s*np.array([12,-215])
        d.ellipse((u-24,v-24,u+24,v+24),'#ed38cd')
    if f==113: im=Image.fromarray(np.roll(np.asarray(im),11,axis=1))
    if f==115: mark(82,0,18,'#163c50')
    if f==118: mark(0,-15,5)
    if f==148: mark(454,0,75)
    if f==152:
        mark(466,-226,13,'#ee5548')
        mark(528,-226,13,'#65e6c9')
    if f==154: mark(466,-226,16)
    if f==156: mark(528,-226,13,'#65e6c9')
    if f==160: mark(454,123,12)
    if f==163: mark(666,0,30)
    if f==253: mark(-640,166,9)
    return im


def isolated(path,b,rows):
    # Compact reel: a separate H.264 exposure per control. Replay the single
    # decoded observation at its original timeline address, never the scene data.
    cmd=media_command('-f','rawvideo','-pix_fmt','rgb24','-s:v','1920x1080','-r','60',
        '-i','pipe:0','-vf','scale=out_color_matrix=bt709:out_range=tv,setsar=1,format=yuv420p',
        '-c:v','libx264','-threads','2','-preset','veryfast','-crf','16',*TAGS,path)
    with sp.Popen(cmd,stdin=sp.PIPE) as p:
        try:
            for f in EDITS:
                p.stdin.write(edit(f,b).tobytes())
        finally:
            p.stdin.close()
        require(p.wait()==0,'controls encode')
    results={}
    keys=list(EDITS)
    for i,data in frames(path,len(EDITS)):
        f=keys[i]; key=EDITS[f]
        raw=np.frombuffer(data,np.uint8).reshape(1080,1920,3)
        r=dict(reel_index=i,frame=f)
        try:
            p=gate.measure(f,b,raw)
            r['observed']=list(p)
            replay=rows.copy()
            replay[f]=p
            r['faults']={k:v for k,v in gate.assess(b,replay).items() if v}
            gate.summarize(b,replay)
        except ValueError as e:
            r.update(status='unknown' if str(e).startswith('unknown:') else 'reject',reason=str(e))
        if key in NEG:
            require(r.get('status')=='reject' and r.get('faults')=={k:[f] for k in NEG[key]},str(r))
        else:
            require(r.get('status')=='unknown',key+str(r))
        results[key]=r
    return dict(reel_sha256=sha(path),replays=results)


def transfer(source,path,b):
    sp.run(media_command('-i',source,'-c:v','libx264','-threads','2','-preset','fast','-crf','24',
                         '-c:a','copy',*TAGS,path),check=True)
    return scan(path,b,cross=False)[0]


def plate(path,views):
    bg,cream,teal,red,yellow='#172738','#ffedce','#74e7cd','#ff947a','#ffc664'
    page=Image.new('RGB',(1580,1470),bg)
    d=ImageDraw.Draw(page)
    def label(x,y,msg,size,col=cream,w=0):
        d.text((x,y),msg,fill=col,anchor='lm',font=ImageFont.load_default(size=size),stroke_width=w)
    label(48,60,'Where did the wheel go?',61,cream,1)
    label(50,130,'PIPCART    /    F114     1.900 s    /    Same carriage, same click track',27,yellow,1)
    for j,key in enumerate(('inspect','dropout')):
        x=48+756*j
        im=views[key][114].crop((26,112,1482,1072))
        page.paste(im.resize((728,480),Image.Resampling.LANCZOS),(x,174))
        label(x,696,'The wheel is still seated' if not j else 'The old hub is back',36,teal if not j else red,1)
        label(x,748,'Secured at F96. Star button visible.' if not j else 'Wrong for five frames, F112 through F116.',26)
    d.line((48,805,1532,805),'#926566',2)
    label(48,857,'F162    /    Two legitimate reasons to show the bare hub',33,yellow,1)
    for j,key in enumerate(('insert','remove')):
        x=48+756*j
        im=views[key][162].crop((130,152,1820,944))
        page.paste(im.resize((728,341),Image.Resampling.LANCZOS),(x,900))
        label(x,1282,'Exploded view' if not j else 'Removal',36,teal,1)
        label(x,1336,'Wheel on the left. The timeline stays locked.' if not j else
              'Wheel on the right. Refit it, then the button.',25)
        label(x,1380,'F192 returns to an already secured wheel.' if not j else
              'F192 shows an uncapped wheel until F224.',25)
    page.save(path,quality=92,subsampling=0)


def run(folder):
    b=load('pipcart')
    require(b['fourth_shot']=='inspect','restore the inspect brief')
    audit('pipcart',ROOT/'build',True)
    gate.backend().setNumThreads(1)
    src=folder/'pipcart.mp4'
    base,rows,hero,hashes,exterior=scan(src,b)
    require(base['status']=='pass','baseline')
    report=dict(inspect=base,frame_origin=0,scope='Front wheel and brass button in six graphic views.',
                trace_columns=['frame','chassis','wheel','button','tray','registration_px','holdout_px'],
                transfer='libx264 fast CRF 24, 2 threads, original audio copied')
    views={'inspect':hero}
    print('Decoded the trolley and six foley cues.',flush=True)
    with tempfile.TemporaryDirectory(dir=folder) as work:
        tmp=Path(work)
        def variant(mode):
            alt=checked(dict(b,fourth_shot=mode))
            path=tmp/(mode+'.mp4')
            render(alt,path)
            result=verify(alt,path,tmp/(mode+'.jpg'))
            rec,other,shots,_,_=scan(path,alt)
            require(rec['status']=='pass' and rec['measurements']==result['picture']['measurements'],
                    mode+' verification')
            rec['sheet_sha256']=sha(tmp/(mode+'.jpg'))
            rec['return_state_F192']=list(other[192][2:4])
            rec['chronological_F162']=list(list(gate.ledger(alt))[162][2])
            rec['visible_F162']=list(other[162][2:4])
            require(rec['visible_F162']==[False,False] and other[192].capped==(mode=='insert'),
                    'wrong return')
            try:
                gate.summarize(b,other)
            except ValueError as exc:
                require(str(exc)=='unknown: shot role F144',str(exc))
                rec['without_role']=str(exc)
            else:
                raise ValueError('unannounced tray accepted')
            return rec,shots

        def dropout():
            path=tmp/'dropout.mp4'
            damage(b,src,path)
            rec,other,pic,h,outer=scan(path,b)
            changed=[f for f in range(288) if hashes[f]!=h[f]]
            require(rec['status']=='reject' and changed==list(range(112,117)) and
                    rec['faults']==dict(prerequisite=[],wheel=changed,button=changed),'wheel dropout')
            require(outer==exterior and all(p[4:]==q[4:] and p.mark==q.mark
                    for p,q in zip(rows,other)),'changed carriage or camera')
            require(all(rec[k]==base[k] for k in ('audio','adts_sha256','pcm_sha256')),'foley changed')
            rec.update(changed=changed,same_complete_frames=283,same_exterior_sha256=outer,
                       same_last_frame_sha256=h[-1],same_audio=True)
            rec['transfer']=transfer(path,tmp/'bad24.mp4',b)
            require(rec['transfer']['status']!='pass','fault cleared after transfer')
            return rec,pic

        with ThreadPoolExecutor(4) as pool:
            jobs={mode:pool.submit(variant,mode) for mode in ('insert','remove')}
            jobs['dropout']=pool.submit(dropout)
            trans=pool.submit(transfer,src,tmp/'original24.mp4',b)
            report['local']=isolated(tmp/'edits.mp4',b,rows)
            print('Checked',len(EDITS),'isolated observations.',flush=True)
            for key,job in jobs.items():
                report[key],views[key]=job.result()
                print(key,report[key]['status'],flush=True)
            base['transfer']=trans.result()
        plate(tmp/'comparison.jpg',views)
        report['comparison_sha256']=sha(tmp/'comparison.jpg')
        write_receipt(tmp/'paired.json',report)
        audit('pipcart',ROOT/'build',True)
        require(sha(src)==base['media_sha256'],'master changed')
        for name in ('comparison.jpg','insert.jpg','remove.jpg','paired.json'):
            (tmp/name).replace(folder/name)
    print('Pipcart: both authorized views passed. The hidden rollback was caught.')


if __name__=='__main__':
    run(ROOT/'build/pipcart')
