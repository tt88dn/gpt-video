"""Paired decoded tracks, edited controls and independent chroma-plane checks."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import subprocess as sp
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from lab.__main__ import audit, write_receipt
from lab.cases import pearlwake as gate
from lab.challenges import challenge, damage
from lab.core import ROOT, checked, load, media_command, render, require, sha
from lab.quality import inspect_streams, verify
from lab.scenes.pearlwake import paint

TAGS = ['-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709',
        '-color_trc','bt709','-color_range','tv','-video_track_timescale','60000',
        '-movie_timescale','60000']
COVERS = dict(stone=(856,476,48,48),rim=(782,480,24,40),stud=(90,90,44,44),
              cropped=(1068,480,100,200))
COPIES = dict(duplicate=('184:184:788:408','356:408'),wrong_stone=('44:44:1018:558','858:478'))
CONTACTS = dict(near=((878,500),(1040,580)),miss=((870,500),(1040,580)),
                held=((880,500),(1040,580)))


def swap_render(path,b):
    with sp.Popen(media_command('-f','rawvideo','-pix_fmt','rgb24','-s:v','1920x1080',
                                '-r','60','-i','pipe:0','-vf','scale=out_color_matrix=bt709:'
                                'out_range=tv,setsar=1,format=yuv420p,setparams=range=tv:'
                                'color_primaries=bt709:color_trc=bt709:colorspace=bt709',
                                '-c:v','libx264',
                                '-threads','3','-preset','veryfast','-crf','16',*TAGS,
                                '-movflags','+faststart',path),stdin=sp.PIPE) as proc:
        try:
            for f in range(240):
                proc.stdin.write(paint(f,b,swap=True).tobytes())
        finally:
            proc.stdin.close()
        require(proc.wait()==0,'swap encode')


def perturb(mode,source,out,b):
    if mode=='nudge':
        damage(b,source,out)
        return
    args = ['-threads','2','-i',source]
    data = None
    if mode in CONTACTS:
        f = 121 if mode=='held' else 120
        data = paint(f,b,centres=CONTACTS[mode]).crop((736,366,1184,714)).tobytes()
        args += ['-f','rawvideo','-s:v','448x348','-pix_fmt','rgb24','-r','60','-i','pipe:0',
                 '-filter_complex',"[1:v]scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[n];"
                 f"[0:v][n]overlay=736:366:enable='eq(n,{f})':format=yuv420,"
                 "setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709"]
    elif mode in COVERS:
        x,y,w,h = COVERS[mode]
        args += ['-vf',f"drawbox={x}:{y}:{w}:{h}:0x123743:fill:enable='eq(n,120)'"]
    elif mode in COPIES:
        crop,to = COPIES[mode]
        args += ['-vf',f"split[a][b];[b]crop={crop}[p];[a][p]overlay={to}:enable='eq(n,120)'"]
    else:
        require(mode=='shake','unrecognized edit')
        args += ['-vf',"split[a][b];[a][b]overlay=2:4:enable='eq(n,120)'"]
    sp.run(media_command(*args,'-c:v','libx264','-threads','2','-preset','veryfast',
                         '-qp','0',*TAGS,out),input=data,check=True)


def frames(path,pix,bytes_per_frame):
    cmd = media_command('-threads','2','-i',path,'-pix_fmt',pix,'-fps_mode','passthrough',
                        '-f','rawvideo','-')
    with sp.Popen(cmd,stdout=sp.PIPE) as proc:
        try:
            for f in range(240):
                data = proc.stdout.read(bytes_per_frame)
                require(len(data)==bytes_per_frame,f'short decode F{f}')
                yield f,data
            require(not proc.stdout.read(1) and proc.wait()==0,'bad decode')
        finally:
            if proc.poll() is None:
                proc.kill()


def independent(path,trace):
    """Use native U/V pixels only. Test impulse direction by exact integer cross products."""
    track = []
    for f,data in frames(path,'yuv420p',1920*1080*3//2):
        u,v = np.frombuffer(data,np.uint8,offset=1920*1080).reshape(2,540,960)
        pair = []
        for m in ((u<69)&(v>137)&(v<162),(u>172)&(v>115)&(v<144)):
            y,x = np.nonzero(m)
            require(142<len(x)<230,f'unsafe chroma footprint F{f}')
            pair.append([round(x.mean()*2+1),round(y.mean()*2+1)])
        track.append(pair)
    require(np.array_equal(trace,track),'chroma and RGB centres disagree')
    a = np.asarray(track)
    r = a[:,1]-a[:,0]
    sq = (r*r).sum(axis=1)
    f = int(np.argmin(sq))
    require(sq[f]==32000,'independent contact')
    # Long baselines from the start and finish instead of phase medians.
    total = (a[-1]-a[f])*f-(a[f]-a[0])*(239-f)
    cross = r[f,0]*total[:,1]-r[f,1]*total[:,0]
    area,rem = np.divmod(cross,f*(239-f))
    require(not np.any(rem),'nonintegral impulse')
    return dict(centres_agree=480,contact_frame=f,
                cross_centre_vector_by_velocity_change=area.tolist())


def coords(rows):
    return np.array([[d[:2] for d in row] for row in rows])


def simple_comparison(a,b):
    def metrics(p):
        r = p[:,1]-p[:,0]
        v = np.diff(p,axis=0)
        return ((r*r).sum(axis=1),p.sum(axis=1),v.sum(axis=1),(v*v).sum(axis=(1,2)))
    names = ('same_separations','same_midpoints','same_total_momenta','same_total_energies')
    return {name:int(np.count_nonzero(np.all((x==y).reshape(len(x),-1),axis=1)))
            for name,x,y in zip(names,metrics(a),metrics(b))}


def scan(path,b):
    stream = inspect_streams(b,path)
    rows,images,hashes,absent = [],{},{},{}
    for f,data in frames(path,'rgb24',1920*1080*3):
        rgb = np.frombuffer(data,np.uint8).reshape(1080,1920,3)
        hashes[f] = sha256(data).digest()
        if f in (120,154):
            images[f] = rgb
        try:
            rows.append(gate.measure(f,b,rgb))
        except ValueError as exc:
            require(str(exc).startswith('unknown:'),str(exc))
            absent[f] = str(exc)
            rows.append(None)
    require(len(set(hashes.values()))==240,'non-unique RGB frames')
    result = dict(sha256=sha(path),unique_rgb_frames=240,exact_pts=stream['exact_pts'],
                  absent=absent,observed_frames=240-len(absent))
    try:
        result['readings'] = gate.assess(b,rows)
        gate.summarize(b,rows)
        result.update(status='pass')
    except ValueError as exc:
        result.update(status='unknown' if str(exc).startswith('unknown:') else 'reject',reason=str(exc))
    return result,rows,images,hashes


def transfer(source,out,b):
    sp.run(media_command('-i',source,'-c:v','libx264','-threads','2','-preset','fast',
                         '-crf','24',*TAGS,out),check=True)
    return scan(out,b)[0]


def plate(path,views,report):
    navy,gold,coral,jade,ivory = '#062436','#fad48e','#ff7676','#58f7d3','#fff6de'
    page = Image.new('RGB',(1576,1270),navy)
    d = ImageDraw.Draw(page)
    def text(x,y,msg,size=26,colour=ivory):
        d.text((x,y),msg,fill=colour,font=ImageFont.load_default(size=size),anchor='lt')
    text(46,37,'Pearlwake   /   Which way should the koi go?',48)
    text(47,109,'The top two rows have identical puck separations. Watch the angle of the coral counter after contact.',30,gold)
    for x,label in ((46,'F120    /    contact'),(507,'F154    /    34 frames later'),(1087,'Sideways change   /   px per frame')):
        text(x,179,label,25)
    for i,(mode,label,sub) in enumerate((('original','Elastic rebound','e = 1.0'),
                                        ('swap','Whole velocities swapped','e = 1.0'),
                                        ('alternate','Softer rebound','e = 0.5'))):
        y = 224+322*i
        for x,f,crop,size in ((46,120,(740,390,1180,690),(440,300)),
                              (507,154,(634,266,1320,814),(376,300))):
            sample = Image.fromarray(views[mode][f]).crop(crop)
            page.paste(sample.resize(size,Image.Resampling.LANCZOS),(x,y))
        m = report[mode]['readings']
        # A compact graph of the decoded coral path, with contact at its bend.
        ox,oy = 1007,y+153
        d.line((887,y+150,1063,y+150),fill='#285266',width=2)
        u,v = m['pre_xy'][0]
        for k in range(-21,0,2):
            x,z = ox+k*u,oy+k*v
            d.ellipse((x-2,z-2,x+2,z+2),fill=ivory)
        u,v = m['post_xy'][0]
        x,z = ox+22*u,oy+22*v
        d.line(((x,z),(ox,oy)),fill=coral,width=5)
        length = (u*u+v*v)**.5
        a,h = u/length,v/length
        d.polygon([(x+4*a,z+4*h),(x-10*a+7*h,z-10*h-7*a),
                   (x-10*a-7*h,z-10*h+7*a)],fill=coral)
        d.ellipse((ox-6,oy-6,ox+6,oy+6),fill=gold)
        text(901,y+238,'Coral path',22,coral)
        c = coral if mode=='swap' else jade
        text(1087,y+16,label,30,c)
        text(1087,y+75,sub+'    /    '+report[mode]['status'].upper(),25,gold)
        for j,(name,colour) in enumerate((('Coral',coral),('Jade',jade))):
            dv = m['measured_impulse_nt'][j][1]
            text(1087,y+144+j*46,name,27,colour)
            text(1217,y+144+j*46,f'{dv:+.3f}' if dv else '0.000',27)
        text(1087,y+253,'Energy: 21.5 to '+str(m['total_kinetic_energy'][1]),23)
    text(46,1209,'Decoded crops at two scales. Dots mark the approach; arrows show the exit. Only the middle row has a sideways kick.',24,gold)
    page.save(path,quality=94,subsampling=0)


def run(folder):
    b = load('pearlwake')
    require(b['restitution']==1,'restore the elastic brief')
    gate.backend().setNumThreads(1)
    audit('pearlwake',ROOT/'build',True)
    source = folder/'pearlwake.mp4'
    base,rows,pics,hashes = scan(source,b)
    require(base['status']=='pass','original failed')
    ref = coords(rows)
    base['native'] = independent(source,ref)
    require(base['native']['cross_centre_vector_by_velocity_change']==[0,0],'original impulse')
    report = dict(original=base,observations=rows,frame_origin=0,
                  disk_fields=list(gate.Disk._fields),order=b['bodies'],
                  units='px, frames, masses of one; xy right/down, nt normal/tangent',
                  transfer='libx264 fast CRF 24, two threads')
    views = dict(original=pics)
    with tempfile.TemporaryDirectory(dir=folder) as work:
        tmp = Path(work)
        def trial(mode):
            path = tmp/(mode+'.mp4')
            perturb(mode,source,path,b)
            result,obs,_,digests = scan(path,b)
            changed = [f for f in hashes if hashes[f]!=digests[f]]
            wanted = list(range(152,157)) if mode=='nudge' else [121 if mode=='held' else 120]
            require(changed==wanted,mode+' changed the wrong frames')
            result.update(changed_frames=changed,changes=[obs[f] for f in changed])
            if mode=='nudge':
                require(result['status']=='reject' and result['reason']=='sideways step F152',mode)
                m = result['readings']
                delta = np.zeros_like(ref)
                delta[152:157,0] = [2,-4]
                require(np.array_equal(coords(obs)-ref,delta) and m['tangential_step_ends']==[152,157]
                        and m['displaced_frames']==wanted and not m['normal_step_ends'],mode+' track')
                result['native'] = independent(path,coords(obs))
            elif mode in CONTACTS:
                require(result['status']=='unknown' and not result['absent'] and
                        np.array_equal(coords(obs)[wanted[0]],CONTACTS[mode]),mode+' contact')
            else:
                require(result['status']=='unknown' and list(result['absent'])==wanted,
                        mode+' coverage')
            print(mode,result['status'],result['absent'] or result.get('reason'),flush=True)
            return mode,result

        def other(mode):
            path = tmp/(mode+'.mp4')
            config = checked(dict(b,restitution=.5)) if mode=='alternate' else b
            if mode=='alternate':
                render(config,path)
                verified = verify(config,path,tmp/'alternate.jpg')
            else:
                swap_render(path,b)
            result,obs,view,_ = scan(path,config)
            require(not result['absent'],str(result['absent']))
            trace = coords(obs)
            result.update(observations=obs,native=independent(path,trace),
                          against_original=simple_comparison(ref,trace))
            cross = result['native']['cross_centre_vector_by_velocity_change']
            require(np.array_equal(trace[:121],ref[:121]),'incoming paths changed')
            if mode=='alternate':
                require(result['status']=='pass' and cross==[0,0] and
                        gate.summarize(config,obs)==verified['picture']['measurements'],'soft control')
                result['negative_control'] = challenge(config,path)
                try:
                    gate.summarize(b,obs)
                except ValueError as exc:
                    result['wrong_brief'] = str(exc)
                require(result.get('wrong_brief')=='wrong normal impulse at contact','normal control')
            else:
                require(result['status']=='reject' and result['reason']=='sideways impulse at contact'
                        and cross==[400,-400] and result['against_original']==dict(
                            same_separations=240,same_midpoints=240,same_total_momenta=239,
                            same_total_energies=239),'bad swap control')
                result['compressed'] = transfer(path,tmp/'swap24.mp4',b)
                require(result['compressed']['status']!='pass','compressed swap approved')
            print(mode,result['status'],cross,flush=True)
            return result,view

        with ThreadPoolExecutor(max_workers=3) as pool:
            soft = pool.submit(other,'alternate')
            swap = pool.submit(other,'swap')
            compressed = pool.submit(transfer,source,tmp/'master24.mp4',b)
            modes = ('nudge',*CONTACTS,*COVERS,*COPIES,'shake')
            for mode,result in pool.map(trial,modes):
                report[mode] = result
            report['alternate'],views['alternate'] = soft.result()
            report['swap'],views['swap'] = swap.result()
            base['compressed'] = compressed.result()
        plate(tmp/'comparison.jpg',views,report)
        report.update(comparison_sha256=sha(tmp/'comparison.jpg'),
                      alternate_sheet_sha256=sha(tmp/'alternate.jpg'))
        write_receipt(tmp/'paired.json',report)
        audit('pearlwake',ROOT/'build',True)
        require(sha(source)==base['sha256'],'master changed during review')
        for name in ('comparison.jpg','alternate.jpg','paired.json'):
            (tmp/name).replace(folder/name)
    print('Decoded elastic, soft and swapped tracks, eleven local edits and two transfers')


if __name__=='__main__':
    run(ROOT/'build/pearlwake')
