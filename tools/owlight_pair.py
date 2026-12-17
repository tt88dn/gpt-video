"""Decoded, shot-specific comparison for the two-eye cue. No new model or footage."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import subprocess as sp
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from lab.__main__ import audit, write_receipt
from lab.cases import owlight as gate
from lab.challenges import challenge, damage
from lab.core import ROOT, checked, load, media_command, render, require, sha
from lab.quality import inspect_streams, verify

TAGS=['-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709',
      '-color_trc','bt709','-color_range','tv','-video_track_timescale','60000',
      '-movie_timescale','60000']
EDITS={45:'left_covered',46:'right_covered',47:'corner',48:'chin',49:'crown',
       50:'bend',51:'duplicate_rivet',52:'honey_hidden',53:'mint_hidden',54:'near',
       55:'duplicate_fly',56:'necklace_hidden',57:'sclera_damaged',58:'left_only',
       59:'right_only',60:'edge',61:'missing_pinpoint',62:'pendant_only',63:'both_wrong',
       64:'duplicated_pupil',65:'off_camera',66:'collapsed',67:'black_left',68:'black_right',69:'lost_large_glint',
       70:'lost_small_glint',140:'late_eyes',141:'late_all'}
NEG={'left_only':['left'],'right_only':['right'],'pendant_only':['pendant'],
     'both_wrong':['left','right'],'late_eyes':['left','right'],
     'late_all':['left','right','pendant']}


def frames(path,yuv=False):
    cmd=media_command('-threads','2','-i',path,'-pix_fmt','yuv420p' if yuv else 'rgb24',
                      '-fps_mode','passthrough','-f','rawvideo','-')
    n=1920*1080*3//(2 if yuv else 1)
    with sp.Popen(cmd,stdout=sp.PIPE) as p:
        try:
            for f in range(240):
                data=p.stdout.read(n)
                require(len(data)==n,f'short F{f}')
                yield f,data
            require(not p.stdout.read(1) and p.wait()==0,'decode')
        finally:
            if p.poll() is None:
                p.kill()


def native(path,rows,b):
    """Separate check on the raw luma plane: bounding boxes, no contour or colour fit."""
    flags=[[],[]]
    disagreement=[]
    for f,data in frames(path,True):
        image=np.frombuffer(data,np.uint8,count=1920*1080).reshape(1080,1920)
        ref,targets=gate.plan(f)
        A,rhs=[],[]
        for (u,v),(x,y) in zip(gate.FACE,ref):
            A.extend([[u,v,1,0,0,0,-x*u,-x*v],[0,0,0,u,v,1,-y*u,-y*v]])
            rhs.extend((x,y))
        H=np.r_[np.linalg.lstsq(A,rhs,rcond=None)[0],1].reshape(3,3)
        inverse=np.linalg.inv(H)
        def transform(m,z):
            q=m@np.r_[z,1]
            return q[:2]/q[2]
        lights=[transform(inverse,pt) for pt in targets]
        for i,centre in enumerate(gate.CENTRES):
            u,v=np.rint(transform(H,centre)).astype(int)
            y,x=np.ogrid[-112:113,-112:113]
            active=(image[v-112:v+113,u-112:u+113]<94)&(y*y+x*x<111**2)
            j,k=np.nonzero(active)
            require(len(j)>3600,f'unknown native dark fill F{f}')
            pupil=transform(inverse,[u+(k.min()+k.max())*.5-112,v+(j.min()+j.max())*.5-112])
            disagreement.append(np.linalg.norm(pupil-rows[f].pupils[i]))
            q=np.clip((f-b['turn'])/24,0.,1.)
            w=q*q*(3-2*q)
            rays=[42*(p-centre)/np.linalg.norm(p-centre) for p in lights]
            if np.linalg.norm(pupil-centre-(1-w)*rays[0]-w*rays[1])>3:
                flags[i].append(f)
    require(max(disagreement)<1.8,'independent pupil centre')
    return dict(luma_boxes=480,peak_difference=round(float(max(disagreement)),5),over_three=flags,
                basis='raw luma bounding box below 94, six nominal camera points, nominal lanterns')


def angles(row):
    # Signed turn in y-down face coordinates. Only called while honey is fully held.
    a=np.asarray(row.lanterns[0])-row.sockets
    d=np.asarray(row.pupils)-row.sockets
    return np.rad2deg(np.arctan2(a[:,0]*d[:,1]-a[:,1]*d[:,0],(a*d).sum(axis=1))).round(4).tolist()


def scan(path,b,prior=None):
    s=inspect_streams(b,path)
    hashes,rows,missing,images,exterior=[],[],{}, {},{}
    for f,data in frames(path):
        raw=np.frombuffer(data,np.uint8).reshape((1080,1920,3))
        hashes.append(sha256(data).hexdigest())
        if 58<=f<=62:
            masked=raw.copy()
            for x,y,w,h,dy in gate.PATCHES:
                masked[y+dy-4:y+dy+h+4,x-4:x+w+4]=0
            exterior[f]=sha256(masked.tobytes()).hexdigest()
        if f in (60,144):
            images[f]=Image.fromarray(raw)
        if prior and hashes[f]==prior[1][f]:
            rows.append(prior[0][f])
            continue
        try:
            rows.append(gate.measure(f,b,raw))
        except ValueError as exc:
            require(str(exc).startswith('unknown:'),str(exc))
            missing[f]=str(exc)
            rows.append(None)
    require(len(set(hashes))==240,'repeat')
    rec=dict(sha256=sha(path),pts=s['exact_pts'],distinct_rgb=len(set(hashes)),unreadable=missing)
    try:
        faults,errors=gate.assess(b,rows)
        rec.update(faults=faults,peak_mean=round(float(np.linalg.norm(errors.mean(axis=1),axis=1).max()),5),
                   peak_each=np.linalg.norm(errors,axis=2).max(axis=0).round(5).tolist(),
                   residuals_F60=errors[60].round(5).tolist(),bearing_F60_deg=angles(rows[60]))
        rec['measurements']=gate.summarize(b,rows)
        rec['status']='pass'
    except ValueError as exc:
        rec.update(status='unknown' if str(exc).startswith('unknown:') else 'reject',reason=str(exc))
    return rec,rows,images,hashes,exterior


def encode(path,b):
    # One independent change per exposure. Unedited frames are not used for the replays.
    from lab.scenes.owlight import draw
    cmd=media_command('-f','rawvideo','-pix_fmt','rgb24','-s:v','1920x1080','-r','60',
                      '-i','pipe:0','-vf','scale=out_color_matrix=bt709:out_range=tv,setsar=1,format=yuv420p,setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709',
                      '-c:v','libx264','-threads','2','-preset','veryfast','-crf','16',*TAGS,path)
    with sp.Popen(cmd,stdin=sp.PIPE) as p:
        try:
            for f in range(240):
                pins,flies=gate.plan(f)
                if f in (58,59,60,63):
                    move={58:((0,12),(0,0)),59:((0,0),(0,-11)),
                          60:((0,2.4),(0,0)),63:((0,13),(0,13))}[f]
                    im=draw(f,b,offset=move)
                elif f==62:
                    im=draw(f,b,cue=1)
                elif f in (140,141):
                    im=draw(f,dict(b,turn=156),cue=1 if f==140 else 0)
                else:
                    im=draw(f,b)
                d=ImageDraw.Draw(im)
                def mark(xy,r=23):
                    x,y=map(round,xy)
                    d.rectangle((x-r,y-r,x+r,y+r),'#1c2c47')
                def move(xy,delta,r,copy=False):
                    x,y=map(round,xy)
                    chip=im.crop((x-r,y-r,x+r+1,y+r+1))
                    if not copy:
                        mark(xy,r)
                    im.paste(chip,(x-r+round(delta[0]),y-r+round(delta[1])))
                if f in (45,46):
                    mark((785 if f==45 else 1110,540 if f==45 else 594),60)
                if f in (47,48,49):
                    mark(pins[{47:0,48:5,49:4}[f]])
                if f==50:
                    move(pins[5],(14,0),18)
                if f==51:
                    move(pins[1],(83,0),17,True)
                if f in (52,53):
                    mark(flies[f-52],35)
                if f==54:
                    move(flies[1],flies[0]-flies[1]+[95,0],37)
                if f==55:
                    move(flies[0],(0,102),37,True)
                if f==56:
                    mark((960,974),40)
                if f==57:
                    mark((842,608),14)
                if f==61:
                    mark(flies[0],3)
                if f==64:
                    d.ellipse((845,550,874,580),'#341f44')
                if f==65:
                    im=Image.fromarray(np.roll(np.asarray(im),13,axis=1))
                if f==66:
                    move(pins[0],(324,20),19)
                if f in (67,68,69,70):
                    # A dark patch can leave both fitted outer edges untouched.
                    from lab.scenes.owlight import plate as plane, xy
                    H=plane(f*np.pi/120)
                    u=-155 if f!=68 else 155
                    a=np.array(xy(np.linalg.inv(H),*flies[0]))-[u,0]
                    centre=np.array([u,0])+42*a/np.linalg.norm(a)
                    shift={69:(-12,-14),70:(12,-3)}.get(f,(0,0))
                    x,y=xy(H,*(centre+shift))
                    r=7 if f in (67,68) else 5
                    d.rectangle((x-r,y-r,x+r,y+r),'black' if f in (67,68) else '#1d2040')
                p.stdin.write(im.tobytes())
        finally:
            p.stdin.close()
        require(p.wait()==0,'control encode')


def controls(path,b,rows):
    encode(path,b)
    rec,edits,_,_,_=scan(path,b)
    require(rec['status']=='unknown','mixed reel must block')
    results={}
    for f,key in EDITS.items():
        replay=rows.copy()
        replay[f]=edits[f]
        entry=dict(frame=f)
        try:
            if not replay[f]:
                raise ValueError(rec['unreadable'][f])
            entry['residual']=gate.residuals(b,f,replay[f]).round(5).tolist()
            entry['faults']={k:v for k,v in gate.assess(b,replay)[0].items() if v}
            gate.summarize(b,replay)
        except ValueError as exc:
            entry.update(status='unknown' if str(exc).startswith('unknown:') else 'reject',reason=str(exc))
        if key in NEG:
            require(entry.get('status')=='reject' and entry['faults']=={k:[f] for k in NEG[key]},key+str(entry))
        else:
            require(entry.get('status')=='unknown',key+str(entry))
        results[key]=entry
    return dict(reel=rec,isolated=results)


def transfer(source,path,b):
    sp.run(media_command('-threads','2','-i',source,'-c:v','libx264','-threads','2',
                         '-preset','fast','-crf','24',*TAGS,path),check=True)
    rec,rows,*_=scan(path,b)
    # Report any known contradiction even if another frame is not readable.
    seen={'left':[],'right':[],'pendant':[]}
    for f,p in enumerate(rows):
        if p is None:
            continue
        for side,delta in zip(('left','right'),gate.residuals(b,f,p)):
            if np.linalg.norm(delta)>gate.FAIL:
                seen[side].append(f)
        if abs(p.seam-round(112*gate.blend(f,b)))>3:
            seen['pendant'].append(f)
    rec['visible_conflicts']=seen
    return rec


def plate(path,report,views):
    sky,cream,honey,teal,rose='#151e38','#ffe9c5','#ffcd73','#6ee7d4','#ff9989'
    page=Image.new('RGB',(1640,1472),sky)
    d=ImageDraw.Draw(page)
    def label(x,y,msg,size,col=cream,w=0):
        d.text((x,y),msg,fill=col,anchor='lm',font=ImageFont.load_default(size=size),stroke_width=w)
    label(50,63,'The average hides two wandering eyes',62,cream,1)
    label(54,138,'OWLIGHT    /    F60    /    1.000 s    /    HONEY TARGET',25,honey,1)
    for j,(mode,title,col) in enumerate([('original','Both eyes follow honey',teal),('opposite','The pupils split apart',rose)]):
        x=48+j*791
        im=views[mode][60].crop((596,329,1325,846))
        page.paste(im,(x,186))
        label(x,753,title,39,col,1)
        rec=report[mode]
        err=np.array(rec['residuals_F60'])
        lengths=np.linalg.norm(err,axis=1)
        label(x,816,'Left    %.2f         Right    %.2f         Mean    %.2f'%(
              lengths[0],lengths[1],np.linalg.norm(err.mean(axis=0))),27)
        label(x,864,'Bearing errors     %+.2f°    /    %+.2f°'%tuple(rec['bearing_F60_deg']),26)
    d.line((48,912,1570,912),'#624e60',2)
    label(48,962,'F144    /    TWO VALID CUES',25,honey,1)
    for j,key in enumerate(('original','alternate')):
        x=48+j*791
        im=views[key][144].crop((514,340,1406,1078))
        page.paste(im.resize((451,373),Image.Resampling.LANCZOS),(x,1006))
        label(x+470,1100,'Mint' if j==0 else 'Honey',42,teal if j==0 else honey,1)
        label(x+470,1170,'Turn complete' if j==0 else 'Turn still ahead',28)
        label(x+470,1217,'F108 to F132' if j==0 else 'F156 to F180',26)
    label(48,1425,'Decoded crops. Distances use face units. Mean is the length of the average residual vector.',26)
    page.save(path,quality=94,subsampling=0)


def compact(rows,b):
    return [[r.frame,r.seam,*gate.residuals(b,r.frame,r).round(5).ravel().tolist(),
             r.pose_px,r.holdout,r.target_px] for r in rows]


def run(folder):
    b=load('owlight')
    require(b['turn']==108,'restore turn 108')
    audit('owlight',ROOT/'build',True)
    gate.backend().setNumThreads(1)
    source=folder/'owlight.mp4'
    baseline,rows,view,hashes,ext=scan(source,b)
    require(baseline['status']=='pass','original frames')
    baseline['trace']=compact(rows,b)
    baseline['native']=native(source,rows,b)
    require(baseline['native']['over_three']==[[],[]],'native original')
    report=dict(original=baseline,frame_origin=0,transfer='libx264 fast CRF 24, two threads',
                trace_columns=['frame','mint_seam','left_dx','left_dy','right_dx','right_dy',
                               'pose_px','holdout_units','target_px'],
                note='Signed displacements in the rectified painting, x right, y down. No real eye inference.')
    print('Read 480 pupils in the original.',flush=True)
    with tempfile.TemporaryDirectory(dir=folder) as work:
        tmp=Path(work)
        def opposite():
            bad=tmp/'split.mp4'
            damage(b,source,bad)
            rec,other,pic,hash2,exterior=scan(bad,b,(rows,hashes))
            changed=[f for f in range(240) if hash2[f]!=hashes[f]]
            require(changed==list(range(58,63)) and ext==exterior and rec['status']=='reject'
                    and rec['faults']==dict(left=changed,right=changed,pendant=[]),'isolation')
            require(rec['peak_mean']<gate.PASS and all(a[:2]==c[:2] and a[3:]==c[3:]
                    for a,c in zip(rows,other)),'unexpected change beyond pupils')
            rec.update(same_exterior_sha256=ext,unchanged_rgb_frames=235,
                       changed_trace=compact(other[58:63],b),native=native(bad,other,b))
            require(rec['native']['over_three']==[changed,changed],'native fault')
            rec['transfer']=transfer(bad,tmp/'split24.mp4',b)
            require(rec['transfer']['status']!='pass','fault cleared after transfer')
            return rec,pic

        def alternate():
            later=checked(dict(b,turn=156))
            path=tmp/'late.mp4'
            render(later,path)
            verified=verify(later,path,tmp/'alternate.jpg')
            rec,other,pic,_,_=scan(path,later)
            require(rec['status']=='pass' and rec['measurements']==verified['picture']['measurements'],
                    'alternate verification')
            rec.update(native=native(path,other,later),trace=compact(other,later),
                       negative_control=challenge(later,path))
            require(rec['native']['over_three']==[[],[]],'native alternate')
            wrong=gate.residuals(b,144,other[144])
            rec['against_original_F144']=wrong.round(5).tolist()
            require(np.linalg.norm(wrong,axis=1).min()>65 and other[144].seam==0 and rows[144].seam>108,
                    'the target must really change')
            return rec,pic

        with ThreadPoolExecutor(3) as pool:
            alt=pool.submit(alternate)
            bad=pool.submit(opposite)
            edits=pool.submit(controls,tmp/'controls.mp4',b,rows)
            transfer_job=pool.submit(transfer,source,tmp/'original24.mp4',b)
            report['local']=edits.result()
            print('Replayed',len(EDITS),'single-exposure controls.',flush=True)
            report['opposite'],split=bad.result()
            report['alternate'],late=alt.result()
            baseline['transfer']=transfer_job.result()
        plate(tmp/'comparison.jpg',report,dict(original=view,opposite=split,alternate=late))
        report.update(comparison_sha256=sha(tmp/'comparison.jpg'),
                      alternate_sheet_sha256=sha(tmp/'alternate.jpg'))
        write_receipt(tmp/'paired.json',report)
        audit('owlight',ROOT/'build',True)
        require(sha(source)==baseline['sha256'],'master changed')
        for name in ('comparison.jpg','alternate.jpg','paired.json'):
            (tmp/name).replace(folder/name)
    print('Both target changes passed. Opposite pupil shifts failed both eyes on F58-62.')


if __name__=='__main__':
    run(ROOT/'build/owlight')
