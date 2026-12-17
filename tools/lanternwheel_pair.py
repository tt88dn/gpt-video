"""Same two turns, different clocks. Compare complete H.264 deliveries and local edits."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from math import atan2, cos, degrees, hypot, radians, sin
from pathlib import Path
import subprocess as sp
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from lab.__main__ import audit, write_receipt
from lab.cases import lanternwheel as gate
from lab.challenges import damage
from lab.core import ROOT, checked, load, media_command, render, require, sha
from lab.quality import inspect_streams, verify
from lab.scenes.lanternwheel import draw

TAGS=['-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709',
      '-color_trc','bt709','-color_range','tv','-video_track_timescale','60000',
      '-movie_timescale','60000']


def frames(path,n=240,planar=False):
    size=1920*1080*(3 if not planar else 1.5)
    cmd=media_command('-threads',2,'-i',path,'-pix_fmt','yuv420p' if planar else 'rgb24',
                      '-fps_mode','passthrough','-f','rawvideo','-')
    with sp.Popen(cmd,stdout=sp.PIPE) as pipe:
        try:
            for f in range(n):
                buf=pipe.stdout.read(int(size))
                require(len(buf)==size,f'bad decode F{f}')
                pixels=np.frombuffer(buf,np.uint8)
                yield pixels if planar else pixels.reshape(1080,1920,3)
            require(not pipe.stdout.read(1) and pipe.wait()==0,'trailing data')
        finally:
            if pipe.poll() is None:
                pipe.kill()


def direct(yuv):
    """Second method: raw Y plane and chroma moments. No RGB contours or ellipse fits."""
    plane=1920*1080
    y=yuv[:plane].reshape(1080,1920)
    u,v=yuv[plane:].reshape(2,540,960)[:,30:510,240:720]
    yy,xx=np.nonzero(y[500:580,920:1000]>219)
    require(1050<xx.size<1420,'unknown: independent hub')
    hub=np.array([xx.mean()+920.5,yy.mean()+500.5])

    def point(mask):
        yy,xx=np.nonzero(mask)
        require(138<xx.size<342 and max(np.ptp(xx),np.ptp(yy))<22,
                'unknown: independent chroma spot')
        return np.array([xx.mean()*2+481,yy.mean()*2+61])
    violet=point((u>164)&(v>151))
    lime=point((u<77)&(v<116))
    red=point((u>116)&(v>202))
    ice=point((u>141)&(v<53))
    return [*hub,hypot(*(red-hub)),hypot(*(ice-hub)),*(violet-lime)]


def cross_check(path,rows,steps):
    points=np.array([direct(img) for img in frames(path,planar=True)])
    arms=points[:,4:]
    p,q=arms[:-1],arms[1:]
    signed=np.degrees(np.arctan2(p[:,0]*q[:,1]-p[:,1]*q[:,0],(p*q).sum(axis=1)))
    ref=np.array([[r.hub_x,r.hub_y,r.scarlet,r.ice] for r in rows])
    err=np.abs(points[:,:4]-ref)
    # Independent velocity ratio over whole dwell intervals, without integrating a schedule.
    outer=signed[:24].mean()
    inner=signed[94:145].mean()
    inertia=28800+(points[:,2:4]**2).sum(axis=1)
    result=dict(max_hub_px=float(err[:,:2].max()),max_radius_px=float(err[:,2:].max()),
                max_step_deg=float(abs(signed-steps).max()),signed_total_deg=float(signed.sum()),
                measured_speed_ratio=float(inner/outer),
                free_prediction=float(inertia[:25].mean()/inertia[94:146].mean()))
    require(result['max_hub_px']<.32 and result['max_radius_px']<.85
            and result['max_step_deg']<.12,'direct read disagrees: '+str(result))
    return result


def scan(path,b):
    inspect_streams(b,path)
    readings,pictures,digests=[],{},[]
    for f,rgb in enumerate(frames(path)):
        readings.append(gate.measure(f,b,rgb))
        digests.append(sha256(rgb).digest())
        if f in (0,24,63,64,65,119,120,121,122,123,145,176,239):
            pictures[f]=rgb.copy()
    details=gate.assess(b,readings)
    second=cross_check(path,readings,details['signed_steps_deg'])
    compact={k:details[k] for k in ('errors','boundary','worst','total_turn_deg')}
    report=dict(compact,drive=b['drive'],turns_clockwise=b['turns_clockwise'],
                bytes=path.stat().st_size,sha256=sha(path),independent_yuv=second,
                frames=len(readings),samples=[dict(f=f,red=readings[f].scarlet,
                blue=readings[f].ice,unwrapped=details['phase_deg'][f],
                step=details['signed_steps_deg'][f-1] if f else None) for f in pictures])
    return report,readings,pictures,digests,details


def rejection(b,path,tmp,reason):
    try:
        verify(b,path,tmp/'reject.jpg')
    except ValueError as ex:
        require(str(ex).startswith(reason),f'unexpected rejection: {ex}')
        return str(ex)
    raise ValueError('fault was approved')


def exposures(b):
    """Each of these interventions is evaluated in context, as a substitute for F120."""
    rgb=np.asarray(draw(120,b))
    yield 'untouched','pass',rgb
    yield 'slip','step_deg',np.asarray(draw(120,b,rotate_deg=.75))
    yield 'half_turn','unknown:',np.asarray(draw(120,b,rotate_deg=180))
    yield 'too_fast','unknown:',np.asarray(draw(120,b,rotate_deg=17))
    yield 'red_out','position_px',np.asarray(draw(120,b,red_shift=7))
    yield 'blue_out','position_px',np.asarray(draw(120,b,blue_shift=7))
    yield 'time_shift','step_deg',np.asarray(draw(119,b))
    yield 'mirrored_view','unknown:',rgb[:,::-1]
    yield 'inverted_view','unknown:',rgb[::-1]
    yy,xx=np.ogrid[-539.5:540,-959.5:960]
    interior=(xx*xx+yy*yy)<476**2
    for name,reverse in [('reflect_rotor',rgb[:,::-1]),('flip_rotor',rgb[::-1])]:
        q=rgb.copy()
        q[interior]=reverse[interior]
        yield name,'unknown:',q
    a=radians(gate.measure(120,b,rgb).arm)

    def patch(x,y,s=8):
        h=round(960+x*cos(a)-y*sin(a))
        v=round(540+x*sin(a)+y*cos(a))
        return np.s_[v-s:v+s,h-s:h+s]
    for item,x,y in [('hub',0,0),('red',184,0),('blue',-184,0),('violet',432,0),
                     ('lime',-432,0),('key',421,42),('shell_A',184,56),
                     ('shell_B',-184,-56),('left_rail',-303,-19),('right_rail',308,19)]:
        q=rgb.copy()
        q[patch(x,y)]=[7,27,50]
        yield 'missing_'+item,'unknown:',q
    for item,x in [('lanterns',184),('tips',432)]:
        q=rgb.copy()
        p1,p2=patch(x,0,23),patch(-x,0,23)
        q[p1],q[p2]=rgb[p2],rgb[p1]
        yield 'exchange_'+item,'unknown:',q
    for item,x in [('red',184),('blue',-184),('tip',432),('hub',0)]:
        q=rgb.copy()
        q[patch(0,313,23)]=rgb[patch(x,0,23)]
        yield 'duplicate_'+item,'unknown:',q
    for label,where in [('bezel',np.s_[220:230,555:575]),('small_hole',patch(-432,0,2))]:
        q=rgb.copy()
        q[where]=[6,24,43]
        yield label,'unknown:',q


def isolated(b,base,tmp):
    path=tmp/'edits.mp4'
    vf=('scale=out_color_matrix=bt709:out_range=tv,setsar=1,format=yuv420p,'
        'setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709')
    cmd=media_command('-f','rawvideo','-pix_fmt','rgb24','-s:v','1920x1080','-r',60,
                      '-i','pipe:0','-vf',vf,'-c:v','libx264','-threads',3,
                      '-preset','veryfast','-crf',16,*TAGS,path)
    labels=[]
    with sp.Popen(cmd,stdin=sp.PIPE) as p:
        try:
            for key,want,img in exposures(b):
                p.stdin.write(img.tobytes())
                labels.append((key,want))
        finally:
            p.stdin.close()
        require(p.wait()==0,'isolated exposures failed to encode')
    results={}
    for (label,expected),rgb in zip(labels,frames(path,len(labels)),strict=True):
        trial=base.copy()
        result='pass'
        try:
            trial[120]=gate.measure(120,b,rgb)
            gate.summarize(b,trial)
        except ValueError as exc:
            result=str(exc)
        require(result.startswith(expected),f'{label}: {result}, expected {expected}')
        results[label]=result
    return dict(sha256=sha(path),results=results)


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
    result='unknown: no interpolation across missing frames' if unknown else 'pass'
    if not unknown:
        try:
            gate.summarize(b,rows)
        except ValueError as exc:
            result=str(exc)
    return dict(sha256=sha(out),unreadable=unknown,readable=len(rows),outcome=result)


def graphic(path,pictures,info):
    board=Image.new('RGB',(1560,1360),'#062233')
    p=ImageDraw.Draw(board)
    mint,gold,rose,pale,muted='#5de4ce','#ffd187','#ff827e','#fff2d7','#a8c4c9'

    def text(x,y,string,size,colour=pale,anchor='la'):
        p.text((x,y),string,font=ImageFont.load_default(size=size),fill=colour,anchor=anchor)

    text(48,24,'Lanternwheel    /    Two turns, two clocks',47)
    text(50,92,'Same start, same finish, same travel along the rails. Compare the violet pin at frame 64.',27,muted)
    for name,x,title,c in [('free',48,'Free spin',mint),('motor',794,'Motor drive',gold)]:
        p.rounded_rectangle((x,154,x+718,779),26,'#103246')
        text(x+29,174,title,33,c)
        text(x+686,182,f"{info[name]['phase_deg'][64]:+.1f} deg",26,c,'ra')
        pic=Image.fromarray(pictures[name][64]).crop((420,0,1500,1080))
        board.paste(pic.resize((504,504),Image.Resampling.LANCZOS),(x+107,225))
        text(x+359,742,'F64    /    angle from the right, clockwise',20,muted,'ma')
    p.rounded_rectangle((48,808,902,1320),26,'#103246')
    text(76,832,'Travel per frame',30)
    text(870,842,'degrees',22,muted,'ra')
    for v in (1,2,3,4,5):
        y=1220-71*(v-1)
        p.line((128,y,842,y),'#345467',1)
        text(104,y,str(v),18,muted,'rm')
    for f in (1,60,120,180,239):
        text(128+3*(f-1),1241,'F'+str(f),18,muted,'ma')
    for k,c in [('motor',gold),('free',mint)]:
        p.line([(128+3*i,1220-71*(s-1)) for i,s in enumerate(info[k]['signed_steps_deg'])],
               c,4,joint='curve')
    text(489,908,'Tucked in',19,mint,'ma')
    text(151,1044,'Motor',20,gold)
    text(151,1176,'Free',20,mint)
    text(73,1282,'239 signed steps measured from the decoded arm',21,muted)
    p.rounded_rectangle((925,808,1512,1320),26,'#103246')
    text(951,832,'One backward step',30,rose)
    text(951,886,'Swap F121 and F122 at the inner stop.',22)
    text(951,922,'The total still reads 720 degrees.',22)
    for i,f in enumerate((121,122,123)):
        x=951+i*182
        pic=Image.fromarray(pictures['swap'][f]).crop((493,73,1427,1007))
        board.paste(pic.resize((170,170),Image.Resampling.LANCZOS),(x,978))
        text(x+85,1173,'F'+str(f),21,muted,'ma')
        step=info['swap']['signed_steps_deg'][f-1]
        text(x+85,1209,f'{step:+.2f} deg',23,rose if step<0 else pale,'ma')
    text(951,1272,'All three steps miss the free-spin brief.',21,muted)
    board.save(path,quality=92,subsampling=0)


def main():
    b=load('lanternwheel')
    require(b['drive']=='free' and b['turns_clockwise']==2,'restore clockwise free motion')
    motor=checked(dict(b,drive='motor'))
    reverse=checked(dict(b,turns_clockwise=-2))
    root=ROOT/'build/lanternwheel'
    audit('lanternwheel',ROOT/'build',True)
    with tempfile.TemporaryDirectory(dir=root) as work:
        tmp=Path(work)
        files={k:tmp/(k+'.mp4') for k in ('motor','reverse','swap','pulse')}
        files['free']=root/'lanternwheel.mp4'
        with ThreadPoolExecutor(max_workers=2) as pool:
            job=pool.submit(render,reverse,files['reverse'])
            render(motor,files['motor'])
            job.result()
        _,why=damage(b,files['free'],files['swap'])
        # Replace exactly one delivery frame with the other brief's actual picture.
        sp.run(media_command('-i',files['free'],'-i',files['motor'],
            '-filter_complex',"[0:v][1:v]overlay=enable='eq(n,120)'",
            '-c:v','libx264','-threads',2,'-preset','veryfast','-qp',0,*TAGS,files['pulse']),
            check=True)
        print('Alternate timelines encoded. Checking drive declarations.',flush=True)
        reports,rows,pictures,digests,info={},{},{},{},{}
        for name,path in files.items():
            brief={'motor':motor,'reverse':reverse}.get(name,b)
            reports[name],rows[name],pictures[name],digests[name],info[name]=scan(path,brief)
            if name in ('motor','free','reverse'):
                gate.summarize(brief,rows[name])
                ratio=reports[name]['independent_yuv']
                target=1 if name=='motor' else ratio['free_prediction']
                require(abs(ratio['measured_speed_ratio']-target)<.006,'dwell ratio disagrees')
            print('Read '+name,flush=True)
        for name,indices in [('swap',[121,122]),('pulse',[120])]:
            changed=[f for f in range(240) if digests[name][f]!=digests['free'][f]]
            require(changed==indices,'unintended image change')
            require([digests[name][f] for f in indices]==
                    ([digests['motor'][120]] if name=='pulse' else
                     [digests['free'][122],digests['free'][121]]),'wrong substituted RGB')
            reports[name]['changed_rgb_frames']=changed
            for k,failed in info[name]['errors'].items():
                want={'phase_deg':indices,'step_deg':indices+[indices[-1]+1]}.get(k,[])
                require(failed==want and not info[name]['boundary'][k],
                        'unexpected edit result '+name+' '+k)
        require(info['swap']['signed_steps_deg'][121]<0,'direction not reversed')
        swaps={}
        for name,wrong in [('motor',b),('free',motor),('reverse',b)]:
            effect=gate.assess(wrong,rows[name])
            errors=effect['errors']
            require(len(errors['step_deg'])>=225 and not errors['position_px']
                    and not errors['lateral_px'],'wrong drive was not isolated')
            if name!='reverse':
                require(errors['phase_deg']==list(range(1,239)) and not errors['turn_error_deg']
                        and not effect['boundary']['phase_deg'],'wrong control endpoints')
            swaps[name]=dict(errors=errors,boundary=effect['boundary'],worst=effect['worst'],
                             tested_as=wrong['drive'],turns=wrong['turns_clockwise'])
        # Check the actual public delivery verifier as well as the per-reading diagnostic.
        with ThreadPoolExecutor(max_workers=2) as pool:
            jobs={k:pool.submit(verify,brief,files[k],tmp/(k+'.jpg'))
                  for k,brief in [('motor',motor),('reverse',reverse)]}
            checks={k:job.result()['picture']['measurements'] for k,job in jobs.items()}
        for name,why_prefix in [('motor','step_deg F1 '),('swap',why),('pulse','step_deg F120 ')]:
            reports[name]['rejected_under_free']=rejection(b,files[name],tmp,why_prefix)
        delta=max(max(abs(a.scarlet-z.scarlet),abs(a.ice-z.ice))
                  for a,z in zip(rows['free'],rows['motor']))
        require(delta<.6,'the two radial programs differ')
        graphic(tmp/'comparison.jpg',pictures,info)
        data=dict(case='lanternwheel',proof_sha256=sha(root/'proof.json'),deliveries=reports,
                  max_pair_radius_difference_px=delta,comparison_sha256=sha(tmp/'comparison.jpg'),
                  checks=checks,other_briefs=swaps,isolated=isolated(b,rows['free'],tmp),
                  independent_yuv_frames=sum(map(len,rows.values())),
                  crf24={k:transfer(b,files[k],tmp) for k in ('free','motor')})
        audit('lanternwheel',ROOT/'build',True)
        write_receipt(tmp/'paired.json',data)
        for item in ('motor.mp4','reverse.mp4','swap.mp4','pulse.mp4','comparison.jpg','paired.json'):
            (tmp/item).replace(root/item)
    print('Lanternwheel: both drives and reverse pass. Exchanged frames and single pulse fail.')


if __name__=='__main__':
    main()
