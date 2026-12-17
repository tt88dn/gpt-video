"""Challenge a known stereo duet. Preserve actual overlaps, contacts and listening perspective."""
from hashlib import sha256
from pathlib import Path
import subprocess as sp
import tempfile

import numpy as np
from PIL import Image,ImageDraw,ImageFont

from lab.__main__ import audit,write_receipt
from lab.cases import bellhop as eye
from lab.challenges import damage
from lab.core import ROOT,SPF,RATE,load,checked,require,sha,media_command
from lab.quality import inspect_streams,verify
from lab.scenes.bellhop import draw
from lab.sound import bellhop as ear

TAGS=['-video_track_timescale','60000','-movie_timescale','60000']
H264=['-c:v','libx264','-preset','veryfast','-threads','2','-pix_fmt','yuv420p',
      '-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709']
TONES=ear.TONES


def pcm(path):
    return np.frombuffer(sp.check_output(media_command('-i',path,'-map','0:a','-f','f32le','-')),
                         '<f4').reshape(-1,2).astype(float)


def digest(path):
    return sha256(sp.check_output(media_command('-i',path,'-map','0:v','-c:v','copy',
                                               '-f','h264','-'))).hexdigest()


def attach(master,audio,out):
    sp.run(media_command('-i',master,'-f','f32le','-ac','2','-ar',RATE,'-i','pipe:0',
                         '-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','256k',
                         *TAGS,out),input=audio.astype('<f4').tobytes(),check=True)


def frames(path,n):
    cmd=media_command('-threads','2','-i',path,'-map','0:v','-pix_fmt','rgb24',
                      '-fps_mode','passthrough','-f','rawvideo','-')
    with sp.Popen(cmd,stdout=sp.PIPE) as p:
        try:
            for _ in range(n):
                raw=p.stdout.read(1080*1920*3)
                require(len(raw)==1080*1920*3,'short frame')
                yield np.frombuffer(raw,np.uint8).reshape(1080,1920,3)
            require(not p.stdout.read(1) and p.wait()==0,'trailing frame')
        finally:
            if p.poll() is None:
                p.kill()


def ledger(path,b):
    rows=[]
    plates={}
    for f,image in enumerate(frames(path,256)):
        row=eye.measure(f,b,image)
        rows.append(row)
        if f in (56,84,119,120,121,144,172):
            plates[f]=image
        # Check a different band of the same image: two outer columns of the head.
        # The upper face and lime pad together form a continuous light bridge.
        for q in row:
            x,y=round(960+q.x),round(537+q.y)
            luma=image[y-122:y-115,[x-26,x+26]]@[.2126,.7152,.0722]
            require(bool((luma.min(axis=0)>175).all())==q.contact,f'bridge check F{f}')
    eye.summarize(b,rows)
    _,hits,_,_=eye.assess(b,rows)
    return rows,hits,plates


def replay(b,audio,hits):
    heard,stats=ear.observe(b,audio)
    faults=ear.inspect(b,heard,hits)
    require(faults==ear.inspect(b,heard),'score/visible discrepancy')
    # No authored calibration here: recover both templates from the two opening
    # solo recordings, then solve via sums and products on each 22-frame chord.
    def part(f):
        return audio[f*SPF:(f+ear.RING)*SPF]
    u,v=(part(f).mean(axis=1) for f in (8,32))
    a,b0,c=np.sum(u*u),np.sum(u*v),np.sum(v*v)
    det=a*c-b0*b0
    require(det>.96*a*c,'solo identity lost')
    readings=[]
    for f in (56,120,144):
        duet=part(f)
        d,e=(np.sum(s[:,None]*duet,axis=0) for s in (u,v))
        gains=((c*d-b0*e)/det,(a*e-b0*d)/det)
        for t,(left,right) in zip(TONES,gains):
            independent=float((right-left)/(right+left))
            signed=float(np.median(heard[f][t]))
            require(abs(independent-signed)<.008,f'independent sign F{f}')
            readings.append(dict(frame=f,tone=t,x_px=hits[f,t],median_pan=signed,
                                 solo_calibrated_pan=independent))
    return dict(**stats,chords=readings,wrong=faults)


def ratio_db(samples):
    energy=(samples**2).mean(axis=0)
    return float(10*np.log10(energy[1]/energy[0]))


def preserve(b,audio,wrong,hits):
    native=ear.synth(b)
    stale=ear.synth(b,stale=True)
    require(np.array_equal(native.sum(axis=1),stale.sum(axis=1)),'dry mono changed')
    require(abs(ratio_db(native)-ratio_db(stale))<1e-10,'dry balance changed')
    # Replay the actual decoded master without another encoder pass, then report
    # (not erase) the difference introduced by encoding the negative AAC control.
    exact=audio.copy()
    exact[112*SPF:168*SPF]=audio[112*SPF:168*SPF,::-1]
    require(np.array_equal(audio.mean(axis=1),exact.mean(axis=1)),'PCM sum changed')
    faults=ear.inspect(b,ear.observe(b,exact)[0],hits)
    require(len(faults)==4,'exact-sum control escaped')
    delta=wrong.mean(axis=1)-audio.mean(axis=1)
    # Opposite whole-mix dominance within one chord, despite the fixed note identities.
    early=ratio_db(audio[120*SPF:122*SPF])
    late=ratio_db(audio[132*SPF:138*SPF])
    require(early<-.5 and late>.5,'dominance did not change')
    require(abs(ratio_db(wrong)-ratio_db(audio))<.02,'global balance changed')
    return dict(dry_equal_mono=True,dry_original_db=ratio_db(native),dry_stale_db=ratio_db(stale),
                pcm_swap_equal_mono=True,pcm_swap_wrong_sources=len(faults),
                pcm_swap_db=ratio_db(exact),original_db=ratio_db(audio),stale_aac_db=ratio_db(wrong),
                aac_mono_rms_difference=float(np.sqrt(np.mean(delta**2))),
                aac_mono_correlation=float(np.corrcoef(audio.mean(1),wrong.mean(1))[0,1]),
                overall_right_over_left_db_F120_121=early,overall_right_over_left_db_F132_137=late)


def expect_unknown(fn):
    try:
        fn()
    except ValueError as exc:
        require(str(exc).startswith('unknown:'),f'incorrect refusal: {exc}')
        return str(exc)
    raise ValueError('unverifiable observation passed')


def sound_controls(master,b,hits,tmp):
    """Each control is a whole MP4 with original H.264 and freshly encoded AAC."""
    report={}
    for name in ('one_stale','one_window','centre','same_tone','quiet','edge','inside','late','right_late',
                 'extra','distorted'):
        audio=ear.synth(b)
        start=120*SPF
        u,v=(ear.voice(t) for t in TONES)
        chord=audio[start:start+len(u)]
        if name in ('one_stale','one_window','centre','same_tone','quiet','edge','inside'):
            p={'centre':0,'edge':.44,'inside':.46,'same_tone':.48}.get(name,-.48)
            alt=(v if name=='same_tone' else u)[:,None]*[1-p,1+p]+v[:,None]*[1.48,.52]
            if name=='quiet':
                alt=v[:,None]*[1.48,.52]
            if name=='one_window':
                chord[4*SPF:5*SPF]=alt[4*SPF:5*SPF]
            else:
                chord[:]=alt
        elif name=='right_late':
            chord[:,1]=np.roll(chord[:,1],1)
        elif name=='late':
            chord[:]=np.roll(chord,1,axis=0)
        elif name=='extra':
            audio[90*SPF:91*SPF]=u[:SPF,None]
        else:
            chord[:SPF]+=np.random.default_rng(916).normal(0,.055,(SPF,2))
        path=tmp/(name+'.mp4')
        attach(master,audio,path)
        inspect_streams(b,path)
        require(digest(path)==digest(master),'video diverged')
        decoded=pcm(path)
        if name in ('one_stale','one_window','inside'):
            notes,metrics=ear.observe(b,decoded)
            wrong=ear.inspect(b,notes,hits)
            fs=list(range(120,142)) if name=='one_stale' else [124]
            expected=[] if name=='inside' else [dict(strike=120,tone='coral',frames=fs)]
            require(wrong==expected,f'fault did not isolate {name}: {wrong}')
            verdict=dict(wrong=wrong,post_pan=notes[120]['coral'],**metrics)
        else:
            verdict=expect_unknown(lambda:ear.check_audio(b,decoded))
            reason={'quiet':'missing or inseparable','same_tone':'missing or inseparable',
                    'centre':'centred or uncalibrated','edge':'centred or uncalibrated',
                    'late':'attack displacement F120','right_late':'source timing F120',
                    'extra':'unexpected audio',
                    'distorted':'low confidence'}
            require(reason[name] in verdict,f'unexpected rejection {name}: {verdict}')
        report[name]=dict(result=verdict,media_sha256=sha(path))
    return report


def visual_controls(b,rows,plates,tmp):
    """One short lossless-codec reel of separately indexed, isolated visual interventions."""
    experiments=[
        (120,'base','pass'),(120,'miss','contact'),(119,'early','contact'),
        (120,'drift','rail'),(119,'stretch','stroke'),(84,'central','unknown: centred bell'),
        (120,'slit_1','unknown: unproven seam'),(120,'slit_2','unknown: ambiguous clearance'),
        (120,'bar','unknown: hidden strike'),(120,'pad','unknown: hidden strike'),
        (120,'hole','unknown: unproven seam'),(120,'stud','unknown: missing or duplicate jewel'),
        (120,'second','unknown: missing or duplicate jewel'),(120,'swap','unknown: enamel'),
        (120,'stage','unknown: conflicting anchors'),(120,'missing','unknown: missing or duplicate jewel'),
        (120,'brace','unknown: missing support'),(84,'in_slot','unknown: blocked slot')]
    def source(f,edit):
        d={'miss':9,'early':0,'stretch':14,'central':0,'slit_1':1,'slit_2':2}
        if edit in d:
            return np.asarray(draw(f,b,clearance={'coral':d[edit]}))
        if edit=='drift':
            return np.asarray(draw(f,b,offset={'aqua':(4,0)}))
        rgb=plates[f].copy()
        (x,y),(a,z)=[(round(960+t.x),round(537+t.y)) for t in rows[f]]
        if edit=='bar':
            rgb[y-138:y-120,x-34:x+34]=35
        elif edit=='pad':
            rgb[y-118:y-104,x-34:x+34]=35
        elif edit=='hole':
            rgb[y-119:y-118,x-3:x+3]=36
        elif edit=='stud':
            rgb[y-19:y+19,x-19:x+19]=39
        elif edit=='second':
            rgb[100:140,850:890]=rgb[y-20:y+20,x-20:x+20]
        elif edit=='swap':
            l=rgb[y-18:y+18,x-18:x+18]
            r=rgb[z-18:z+18,a-18:a+18]
            l[:],r[:]=r.copy(),l.copy()
        elif edit=='stage':
            patch=rgb[1008:1056,927:993]
            patch[:]=np.roll(patch,6,axis=1)
        elif edit=='missing':
            rgb[1012:1052,940:980]=43
        elif edit=='brace':
            rgb[y-50:y+20,x+132:x+152]=39
        elif edit=='in_slot':
            rgb[y-144:y-137,x-16:x+16]=[185,87,116]
        return rgb
    path=tmp/'exposures.mp4'
    cmd=media_command('-f','rawvideo','-pix_fmt','rgb24','-s:v','1920x1080','-r',60,
                      '-i','pipe:0','-vf','scale=out_color_matrix=bt709:out_range=tv,setsar=1',
                      *H264,'-qp',0,*TAGS,path)
    with sp.Popen(cmd,stdin=sp.PIPE) as p:
        for f,edit,_ in experiments:
            p.stdin.write(source(f,edit).tobytes())
        p.stdin.close()
        require(p.wait()==0,'visual test encoding')
    results={}
    for (f,edit,expected),rgb in zip(experiments,frames(path,len(experiments)),strict=True):
        try:
            observed=eye.measure(f,b,rgb)
            things=eye.assess(b,rows[:f]+[observed]+rows[f+1:])[0]
            wrong={key:fs for key,fs in things.items() if fs}
            outcome=next(iter(wrong),'pass')
            require(not wrong or wrong=={outcome:[f]},'failure isolation')
        except ValueError as exc:
            outcome=str(exc)
        require(outcome.startswith(expected),f'{edit} -> {outcome}, expected {expected}')
        results[edit]=dict(frame=f,result=outcome)
    return dict(media_sha256=sha(path),isolated=results)


def transfer(master,b,tmp):
    out=tmp/'transfer.mp4'
    sp.run(media_command('-i',master,*H264,'-crf',24,'-c:a','copy',*TAGS,out),check=True)
    inspect_streams(b,out)
    require(np.array_equal(pcm(out),pcm(master)),'transfer changed the sound')
    absent={}
    rows=[]
    for f,rgb in enumerate(frames(out,256)):
        try:
            rows.append(eye.measure(f,b,rgb))
        except ValueError as exc:
            require(str(exc).startswith('unknown:'),'unclassified loss')
            absent[f]=str(exc)
    outcome='not verified'
    if not absent:
        verify(b,out,tmp/'transfer.jpg')
        outcome='pass'
    return dict(sha256=sha(out),unreadable=absent,readable=len(rows),outcome=outcome)


def comparison(path,plates,rows,reports):
    """The graph uses the recovered component gains, never a mix loudness proxy."""
    background='#17162c'
    board=Image.new('RGB',(1520,1034),background)
    pen=ImageDraw.Draw(board)
    ivory,muted,gold='#fff0ce','#bdc0dd','#ffca74'
    colours=('#ff7491','#56ece3')
    def label(x,y,text,size,colour=ivory,anchor='la'):
        pen.text((x,y),text,fill=colour,font=ImageFont.load_default(size=size),anchor=anchor)
    label(38,24,'BELLHOP    /    STEREO STUDY',22,gold)
    label(38,61,'Which side did the low D come from?',44)
    label(1480,77,'H.264  +  AAC      /      60 fps',21,muted,'ra')
    for i,(f,name) in enumerate(((56,'Low D on the left'),(84,'Passing without a strike'),
                                 (120,'Low D on the right'))):
        x=34+490*i
        board.paste(Image.fromarray(plates[f]).resize((472,266),Image.Resampling.LANCZOS),(x,134))
        label(x,417,'F'+str(f),23,gold)
        label(x+82,417,name,23)
    for x,w in ((34,956),(1014,472)):
        pen.rounded_rectangle((x,477,x+w,965),21,'#262341')
    label(63,505,'Pan by tone',30)
    for i,text in enumerate(('Coral  /  D4','Aqua  /  A4')):
        label(590+i*188,510,text,21,colours[i])
    for x,t in ((293,'LEFT'),(523,'0'),(753,'RIGHT')):
        label(x,564,t,16,muted,'ma')
    pen.line((523,596,523,923),'#999bb7',2)
    for j,(case,f,title) in enumerate((('audience',56,'Audience'),('audience',120,'Audience'),
                                      ('stale',120,'Stale pan'),('backstage',56,'Backstage'),
                                      ('backstage',120,'Backstage'))):
        y=620+j*69
        pen.line((292,y,754,y),'#575378',2)
        label(61,y-12,'F'+str(f),20,muted)
        label(133,y-12,title,20,gold if case=='stale' else ivory)
        for i,t in enumerate(TONES):
            value=next(a['median_pan'] for a in reports[case]['chords']
                       if a['frame']==f and a['tone']==t)
            x=round(523+378*value)
            z=y-10+20*i
            pen.line((523,z,x,z),colours[i],5)
            pen.ellipse((x-7,z-7,x+7,z+7),colours[i])
            label(812+79*i,y-11,f'{value:+.2f}',20,colours[i])
    label(1044,505,'Coral hammer',30)
    label(1044,552,'A white head meets the lime pad.',20,muted)
    for i,f in enumerate((119,120,121)):
        q=rows[f][0]
        x,y=round(960+q.x),round(537+q.y)
        left=1039+145*i
        crop=Image.fromarray(plates[f]).crop((x-44,y-194,x+44,y-84))
        board.paste(crop.resize((132,165),Image.Resampling.LANCZOS),(left,601))
        label(left+66,784,'F'+str(f),19,gold,'ma')
        label(left+66,812,'Touch' if q.contact else f'{q.gap:g} px',22,ivory,'ma')
    label(1043,868,'Same image, different listening side.',20)
    label(1043,903,'Only the declared reversal is valid.',20,muted)
    label(39,988,'Pan = (right gain - left gain) / (right gain + left gain).  Each bar shows the median of 22 decoded windows.',19,muted)
    board.save(path,quality=94,subsampling=0)


def main():
    b=load('bellhop')
    require(b['listener']=='audience','restore the audience brief and run Bellhop first')
    root=ROOT/'build/bellhop'
    audit('bellhop',ROOT/'build',True)
    master=root/'bellhop.mp4'
    rows,hits,plates=ledger(master,b)
    reverse=checked(dict(b,listener='backstage'))
    with tempfile.TemporaryDirectory(dir=root) as work:
        tmp=Path(work)
        bad=tmp/'stale.mp4'
        back=tmp/'backstage.mp4'
        _,reason=damage(b,master,bad)
        attach(master,ear.synth(reverse),back)
        track=digest(master)
        require(digest(bad)==track==digest(back),'video track changed')
        require(inspect_streams(b,bad)==inspect_streams(b,master),'unaligned timebase')
        try:
            verify(b,bad,tmp/'bad.jpg')
        except ValueError as exc:
            require(str(exc)==reason,'unexpected rejection')
        else:
            raise ValueError('stale direction passed')
        verify(reverse,back,tmp/'back.jpg')
        require(sha(tmp/'back.jpg')==sha(root/'sheet.jpg'),'different picture')
        clips={'audience':master,'stale':bad,'backstage':back}
        tracks={k:pcm(p) for k,p in clips.items()}
        data={k:replay(reverse if k=='backstage' else b,a,hits) for k,a in tracks.items()}
        require(not data['audience']['wrong'] and not data['backstage']['wrong'],'positive failed')
        require(data['stale']['wrong']==[dict(strike=f,tone=t,frames=list(range(f,f+22)))
                                        for f in (120,144) for t in TONES],'wrong sources')
        swapped=ear.inspect(b,ear.observe(b,tracks['backstage'])[0],hits)
        require(len(swapped)==10,'undeclared listening reversal passed')
        invariants=preserve(b,tracks['audience'],tracks['stale'],hits)
        comparison(tmp/'comparison.jpg',plates,rows,data)
        result=dict(case='bellhop',proof_sha256=sha(root/'proof.json'),
                    comparison_sha256=sha(tmp/'comparison.jpg'),identical_h264_sha256=track,
                    media_sha256={k:sha(p) for k,p in clips.items()},replays=data,
                    undeclared_reversal_wrong=len(swapped),invariants=invariants,
                    bridge_cross_checks=512,per_source_windows=220,
                    audio_controls=sound_controls(master,b,hits,tmp),
                    visual_controls=visual_controls(b,rows,plates,tmp),
                    transfer_crf24=transfer(master,b,tmp))
        audit('bellhop',ROOT/'build',True)
        write_receipt(tmp/'paired.json',result)
        for name in ('stale.mp4','backstage.mp4','comparison.jpg','paired.json'):
            (tmp/name).replace(root/name)
    print('Bellhop: 10 contacts, 220 source windows, 4 stale sources, 1 isolated slip at F124.')


if __name__=='__main__':
    main()
