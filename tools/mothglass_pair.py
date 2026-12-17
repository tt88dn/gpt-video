"""Check the labelled materials, reversed walk-off, gaps and ambiguous evidence."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from math import asin, atan2, cos, degrees, radians, sin, tau
from pathlib import Path
import subprocess as sp
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from lab.__main__ import audit, write_receipt
from lab.cases import mothglass as gate
from lab.challenges import damage
from lab.core import ROOT, checked, load, media_command, render, require, sha
from lab.quality import inspect_streams, verify
from lab.scenes.mothglass import draw

TAGS=['-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709',
      '-color_trc','bt709','-color_range','tv','-video_track_timescale','60000',
      '-movie_timescale','60000']


def encode(images,path):
    """Apply the same delivery transform to interventions as to the original."""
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


def direct(rgb,ratio):
    """Six local cuts and a scalar formula, not a line fit or a rig measurement."""
    def height(x,name):
        r,g,b=np.moveaxis(rgb[397:683,x-4:x+4],2,0)
        ink={'gold':(g>165)&(r>202)&(b<110),
             'white':(r>205)&(g>220)&(b>175),
             'rose':(r>210)&(g<115)&(b>90)&(b<182)}[name]
        require(ink.sum(axis=0).min()>=9,'unknown: incomplete cross-section')
        return float(397.5+np.nonzero(ink)[0].mean())
    def crossings(y):
        r,g,b=np.moveaxis(rgb[y-2:y+2,565:1355],2,0)
        ink=(g>212)&(b>175)&(r<137)
        x=np.nonzero(ink)[1]+565.5
        require(84<len(x)<178,'unknown: missing crossings')
        return np.array([x[x<960].mean(),x[x>960].mean()])
    top,bottom=crossings(412),crossings(668)
    a,z=[atan2(d,256) for d in top-bottom]
    inner=degrees(atan2(height(1040,'white')-height(880,'white'),160))
    measured=height(1408,'rose')-height(512,'gold')
    beta=asin(sin(a)/ratio)
    projection=(top[1]-top[0]+bottom[1]-bottom[0])/2*cos(a)
    offset=projection*sin(a-beta)/cos(beta)
    return dict(front=degrees(a),back=degrees(z),middle=inner,offset=measured,
                predicted=float(offset))


def scan(path,b,other=None):
    inspect_streams(b,path)
    rows,alternate,deltas,digests=[],[],[],[]
    stills={}
    for f,rgb in enumerate(frames(path)):
        r=gate.measure(f,b,rgb)
        rows.append(r)
        if other:
            alternate.append(gate.measure(f,other,rgb))
        cross=direct(rgb,b['index_ratio'])
        deltas.append([abs(getattr(r,name)-v) for name,v in cross.items()])
        digests.append(sha256(rgb).digest())
        if f in (0,30,60,119,120,121,150,180,239):
            stills[f]=rgb.copy()
    cross_check=dict(zip(cross,map(float,np.max(deltas,axis=0))))
    require(all(cross_check[key]<.55 for key in ('front','back','middle')) and
            cross_check['offset']<1.8 and cross_check['predicted']<1.6,
            'independent scan disagrees: '+str(cross_check))
    worst=max(rows,key=lambda r:abs(r.offset-r.predicted))
    info=dict(frames=len(rows),sha256=sha(path),bytes=path.stat().st_size,
              faults=gate.assess(b,rows),index_ratio=b['index_ratio'],
              max_entry_px=max(abs(r.entry) for r in rows),max_exit_px=max(abs(r.exit) for r in rows),
              max_parallel_deg=max(abs(r.incident-r.emergent) for r in rows),
              max_offset_error_px=abs(worst.offset-worst.predicted),worst_frame=worst.frame,
              max_incident_deg=max(abs(r.incident) for r in rows),
              max_emergent_deg=max(abs(r.emergent) for r in rows),
              cross_check_max_differences_deg_or_px=cross_check,
              samples=[rows[f]._asdict() for f in stills])
    if other:
        info['under_other_brief']={name:len(fs) for name,fs in gate.assess(other,alternate).items()}
    return info,rows,stills,digests


COVERS={
    'front':(803,420,29,36),'back':(1210,445,35,39),
    'top_corner':(991,165,36,35),'foot_corner':(894,881,42,36),
    'incident':(514,516,18,48),'middle':(920,568,15,40),'emergent':(1310,606,28,43),
    'spark':(1524,619,33,19),'dial':(950,971,20,20),
    'meeting_one':(732,531,20,20),'meeting_two':(1106,617,20,20),
    'slot':(966,587,2,9),
}


def exposures(b):
    """Every exposure has its own intended frame, not a synthetic film timeline."""
    slant=np.asarray(draw(60,b))
    normal=np.asarray(draw(0,b))
    other=checked(dict(b,index_ratio=1.25))
    yield 'intact',60,slant
    yield 'other_material_straight',0,np.asarray(draw(0,other))
    yield 'other_material_tilted',60,np.asarray(draw(60,other))
    yield 'wrong_direction',60,np.asarray(draw(60,b,True))
    yield 'late',30,np.asarray(draw(29,b))
    yield 'other_tilt',60,np.asarray(draw(180,b))
    for label,(x,y,w,h) in COVERS.items():
        q=slant.copy()
        q[y:y+h,x:x+w]=[16,14,38]
        yield label,60,q
    for label,colour,x,y,w,h in (
        ('third_face',[57,255,233],568,252,14,210),
        ('second_incident',[255,207,35],440,476,208,14),
        ('second_middle',[255,251,224],920,465,143,14),
        ('second_emergent',[255,68,124],1280,580,203,14)):
        q=slant.copy()
        q[y:y+h,x:x+w]=colour
        yield label,60,q
    q=normal.copy()
    q[534:547,775:776]=0
    yield 'seam',0,q
    q=normal.copy()
    q[514:564,408:784]=np.roll(q[514:564,408:784],10,axis=0)
    yield 'separate_entry',0,q
    q=normal.copy()
    for x in range(1144,1512):
        q[512:576,x]=np.roll(q[512:576,x],round((x-1144)/28),axis=0)
    yield 'angled_exit',0,q
    q=normal.copy()
    for y in range(212,868):
        q[y,1096:1176]=np.roll(q[y,1096:1176],round((y-540)/40),axis=0)
    yield 'wedge',0,q
    yield 'bench_roll',60,np.roll(slant,5,axis=0)
    q=normal.copy()
    q[209:880,1000:1260]=normal[209:880,995:1255]
    yield 'stretched_slab',0,q


def isolated(b,rows,tmp):
    p=tmp/'exposures.mp4'
    probes=list(exposures(b))
    encode((image for _,_,image in probes),p)
    expected=dict(intact='pass',other_material_straight='pass',other_material_tilted='bend_in',
                  wrong_direction='bend_in',late='phase',other_tilt='phase',
                  separate_entry='entry',angled_exit='parallel')
    observations={}
    for (name,f,_),rgb in zip(probes,frames(p,len(probes)),strict=True):
        try:
            row=gate.measure(f,b,rgb)
            gate.summarize(b,[*rows[:f],row,*rows[f+1:]])
            outcome='pass'
        except ValueError as ex:
            outcome=str(ex)
        require(outcome.startswith(expected.get(name,'unknown:')),f'{name}: {outcome}')
        observations[name]=dict(frame=f,outcome=outcome)
    try:
        gate.summarize(b,[rows[0]._replace(frame=f) for f in range(240)])
    except ValueError as ex:
        reason=str(ex)
        require(reason.startswith('unknown: insufficient views'),'wrong straight-view refusal')
    else:
        raise ValueError('normal incidence alone identified a material')
    return dict(sha256=sha(p),results=observations,normal_only_ledger=reason)


def transfer(path,b,tmp):
    p=tmp/('crf24-'+path.name)
    sp.run(media_command('-threads',2,'-i',path,'-c:v','libx264','-preset','veryfast',
                         '-threads',2,'-crf',24,*TAGS,p),check=True)
    inspect_streams(b,p)
    rows,unknown=[],{}
    for f,rgb in enumerate(frames(p)):
        try:
            rows.append(gate.measure(f,b,rgb))
        except ValueError as ex:
            require(str(ex).startswith('unknown:'),'unclassified transfer error')
            unknown[f]=str(ex)
            rows.append(None)
    faults=gate.assess(b,rows)
    if not any(faults.values()):
        gate.summarize(b,rows)
        outcome='pass'
    elif unknown or faults['boundary']:
        outcome='not verified'
    else:
        outcome='rejected'
    return dict(sha256=sha(p),outcome=outcome,unreadable=unknown,
                counts={k:len(v) for k,v in faults.items()})


def graphic(path,rows,stills):
    """Same scale for all three exposures. Nothing is redrawn inside the crops."""
    board=Image.new('RGB',(1592,1314),'#100e26')
    pen=ImageDraw.Draw(board)
    ivory,grey,mint,rose,gold='#fff0cf','#c9b8d3','#53f0d4','#ff7091','#ffcd60'
    def text(x,y,s,size,c=ivory,anchor='la'):
        pen.text((x,y),s,font=ImageFont.load_default(size=size),fill=c,anchor=anchor)
    text(44,24,'MOTHGLASS     /     TWO INTERFACES',21,gold)
    text(44,59,'Parallel rays. Which one misses?',49)
    text(1544,42,'Decoded H.264    /    60 fps',22,grey,'ra')
    text(1544,79,'Positive shifts point down.',22,grey,'ra')
    for k,(label,title,desc,col) in enumerate((
        ('dense','Ratio 1.50','The spark moves down.',mint),
        ('reverse','Wrong side','Same tilt. The spark rises.',rose),
        ('haze','Ratio 1.25','Less bend, still down.',gold))):
        y=148+285*k
        pen.rounded_rectangle((42,y,465,y+264),20,'#282040')
        text(68,y+19,'F60    /    '+title,27,col)
        text(68,y+65,desc,23)
        r=rows[label][60]
        text(66,y+110,f'{r.offset:+.2f} px',51,col)
        text(68,y+191,f'Expected   {r.predicted:+.2f} px',23,grey)
        text(68,y+224,f'Inside       {r.middle:+.2f} deg',21,grey)
        region=Image.fromarray(stills[label][60]).crop((350,386,1586,694))
        board.paste(region.resize((1060,264),Image.Resampling.LANCZOS),(486,y))
    pen.rounded_rectangle((42,1011,848,1274),20,'#282040')
    text(68,1028,'Signed shift through the swing',25)
    text(820,1033,'pixels',19,grey,'ra')
    for v in (-80,0,80):
        y=1158+v*.87
        pen.line((135,y,812,y),'#584a70',1)
        text(117,y,str(v),17,grey,'rm')
    for f in (0,60,120,180,239):
        text(135+2.8*f,1242,'F'+str(f),16,grey,'ma')
    for label,c in [('dense',mint),('reverse',rose),('haze',gold)]:
        pen.line([(135+2.8*r.frame,1158+.87*r.offset) for r in rows[label]],c,4,joint='curve')
    pen.rounded_rectangle((866,1011,1546,1274),20,'#282040')
    text(888,1028,'One broken join at the straight crossing',25)
    for i,f in enumerate((119,120,121)):
        x=888+i*216
        crop=Image.fromarray(stills['drop'][f]).crop((1058,492,1214,588))
        board.paste(crop.resize((201,124),Image.Resampling.LANCZOS),(x,1073))
        text(x+100,1215,f'F{f}    {rows["drop"][f].exit:+.2f} px',20,
             rose if f==120 else mint,'ma')
    board.save(path,quality=94,subsampling=0)


def rejected(b,path,tmp,prefix):
    try:
        verify(b,path,tmp/(path.stem+'-rejected.jpg'))
    except ValueError as ex:
        require(str(ex).startswith(prefix),f'wrong rejection: {ex}')
        return str(ex)
    raise ValueError('control accepted')


def main():
    b=load('mothglass')
    require(b['index_ratio']==1.5,'restore the 1.50 brief and rerun Mothglass')
    other=checked(dict(b,index_ratio=1.25))
    root=ROOT/'build/mothglass'
    audit('mothglass',ROOT/'build',True)
    with tempfile.TemporaryDirectory(dir=root) as work:
        tmp=Path(work)
        paths=dict(dense=root/'mothglass.mp4',haze=tmp/'haze.mp4',
                   reverse=tmp/'reverse.mp4',drop=tmp/'drop.mp4')
        with ThreadPoolExecutor(max_workers=2) as pool:
            second=pool.submit(render,other,paths['haze'])
            encode((draw(f,b,True) for f in range(240)),paths['reverse'])
            second.result()
        _,why=damage(b,paths['dense'],paths['drop'])
        checked_other=verify(other,paths['haze'],tmp/'haze.jpg')
        drop=rejected(b,paths['drop'],tmp,why)
        reverse=rejected(b,paths['reverse'],tmp,'bend_in F1 (238 frames)')
        reports,rows,stills,digests={},{},{},{}
        for k,path in paths.items():
            brief=other if k=='haze' else b
            swap={'dense':other,'haze':b}.get(k)
            reports[k],rows[k],stills[k],digests[k]=scan(path,brief,swap)
            if swap:
                gate.summarize(brief,rows[k])
                wrong=reports[k]['under_other_brief']
                require(min(wrong[n] for n in ('bend_in','bend_out','offset'))>=225,
                        'materials not distinguishable')
        tilted=[f for f in range(240) if f not in (0,120)]
        for k,names,indices in (('reverse',('bend_in','bend_out','offset'),tilted),
                                ('drop',('exit','offset','spark'),[120])):
            for name,errors in reports[k]['faults'].items():
                require(errors==(indices if name in names else []),k+': unexpected '+name)
        require(all(abs(rows[k][f].offset)<.85 for k in ('dense','haze','reverse')
                    for f in (0,120)),'straight crossing moved')
        require(all(rows['reverse'][f].offset*rows['dense'][f].offset<0 for f in tilted),
                'not all tilted views reversed')
        changed=[i for i in range(240) if digests['dense'][i]!=digests['drop'][i]]
        require(changed==[120] and np.array_equal(stills['dense'][120][:,:1134],
                stills['drop'][120][:,:1134]),'more than the exit area changed')
        graphic(tmp/'comparison.jpg',rows,stills)
        data=dict(case='mothglass',proof_sha256=sha(root/'proof.json'),
                  comparison_sha256=sha(tmp/'comparison.jpg'),deliveries=reports,
                  second_material=checked_other['picture']['measurements'],
                  straight_frames=[0,120],opposite_signs=len(tilted),
                  reverse_rejection=reverse,drop_rejection=drop,changed_rgb_frames=changed,
                  independent_scans=960,isolated=isolated(b,rows['dense'],tmp),
                  crf24={k:transfer(paths[k],b,tmp) for k in ('dense','reverse')})
        audit('mothglass',ROOT/'build',True)
        write_receipt(tmp/'paired.json',data)
        for item in ('haze.mp4','reverse.mp4','drop.mp4','comparison.jpg','paired.json'):
            (tmp/item).replace(root/item)
    print(f'Mothglass: {reverse}; {drop}. Both declared ratios pass.')


if __name__=='__main__':
    main()
