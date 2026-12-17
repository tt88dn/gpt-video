"""Decoded full-length pairs and isolated replay of damaged exposures on one control reel."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import subprocess as sp
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from lab.__main__ import audit, write_receipt
from lab.cases import silkmark as gate
from lab.challenges import challenge, damage
from lab.core import ROOT, checked, load, media_command, render, require, sha
from lab.quality import inspect_streams, verify

TAGS = ['-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709',
        '-color_trc','bt709','-color_range','tv','-video_track_timescale','60000',
        '-movie_timescale','60000']
# Independent faults in separate exposures. Every untouched decoded frame must be identical.
EDITS = {35:'outside_pin',64:'edge',71:'cover_letter',72:'cover_braid',73:'corner',
         74:'holdout',75:'duplicate',76:'bent',77:'oblique',78:'missing_dots_or_check',
         79:'missing_applied',80:'missing_choice',81:'selector',82:'applied',
         83:'readiness',96:'letter_only',97:'braid_only',98:'false_agreement',
         99:'broken_stroke',100:'blank',175:'undo_early',216:'undo_stale'}
FAULTS = {'selector':['selection'],'applied':['applied','monogram','braid'],
          'readiness':['readiness'],'letter_only':['monogram'],'braid_only':['braid'],
          'false_agreement':['applied'],'undo_early':['applied','monogram','braid'],
          'undo_stale':['monogram','braid']}


def frames(path,yuv=False):
    cmd = media_command('-threads','2','-i',path,'-pix_fmt','yuv420p' if yuv else 'rgb24',
                        '-fps_mode','passthrough','-f','rawvideo','-')
    size = 1080*1920*3//(2 if yuv else 1)
    with sp.Popen(cmd,stdout=sp.PIPE) as p:
        try:
            for f in range(300):
                data=p.stdout.read(size)
                require(len(data)==size,f'incomplete frame F{f}')
                yield f,data
            require(not p.stdout.read(1) and p.wait()==0,'decode failed')
        finally:
            if p.poll() is None:
                p.kill()


def native(path,rows):
    """Cross-check the colour reader. Direct 5x5 luma windows on the declared camera."""
    coords = np.array([(u,v) for v in range(-113,68,30) for u in range(-60,61,30)]
                      +[(u,139) for u in range(-105,106,30)])
    letters = {'A':'01110100011000111111100011000111011','B':'11110100011000111110100011000111110'}
    totals = []
    for f,data in frames(path,True):
        if f<70:
            continue
        y = np.frombuffer(data,np.uint8,count=1080*1920).reshape(1920,1080)
        # Fit all six ideal reference points by least squares, not four measured corners.
        matrix,output = [],[]
        for (u,v),(x,z) in zip(gate.HARDWARE.astype(float),gate.reference(f)):
            matrix.extend([[u,v,1,0,0,0,-u*x,-v*x],[0,0,0,u,v,1,-u*z,-v*z]])
            output.extend((x,z))
        H = np.r_[np.linalg.lstsq(matrix,output,rcond=None)[0],1].reshape(3,3)
        uv = np.column_stack([coords,np.ones(len(coords))])@H.T
        xy = np.rint(uv[:,:2]/uv[:,2:]).astype(int)
        values = np.array([y[j-2:j+3,i-2:i+3] for i,j in xy])
        dark = (values<95).all(axis=(1,2))
        pale = (values>158).all(axis=(1,2))
        require(np.all(dark^pale),f'unclear secondary read F{f}')
        key = ''.join('1' if bit else '0' for bit in dark)
        require(key==letters[rows[f].letter]+rows[f].braid,f'luma differs F{f}')
        totals.append([sum(map(int,key[:35])),sum(map(int,key[35:]))])
    require(totals==[[20,4]]*230,'unexpected occupancy')
    return dict(agreement=9890,frames=len(totals),ink_cells_each_frame=totals[0],
                basis='Five by five luma samples at expected positions; cross-check, not registration')


def digest(rgb):
    # 4 px padding around the two edits protects the neighbouring chroma reconstruction.
    a = rgb.copy()
    for x,y,w,h in gate.copied_fields({'apply_b':45})[1]:
        a[y-4:y+h+4,x-4:x+w+4]=0
    return sha256(a.tobytes()).hexdigest()


def scan(path,b,base=None):
    streams = inspect_streams(b,path)
    rows,miss,pics,hashes,exterior = [],{},{},[],{}
    for f,data in frames(path):
        rgb = np.frombuffer(data,np.uint8).reshape((1920,1080,3))
        hashes.append(sha256(data).hexdigest())
        if 96<=f<=100:
            exterior[f] = digest(rgb)
        if f in (98,200):
            pics[f] = Image.fromarray(rgb)
        if base and hashes[f]==base[1][f]:
            rows.append(base[0][f])
            continue
        try:
            rows.append(gate.measure(f,b,rgb))
        except ValueError as exc:
            require(str(exc).startswith('unknown:'),str(exc))
            miss[f]=str(exc)
            rows.append(None)
    require(len(set(hashes))==300,'repeated image')
    rec = dict(sha256=sha(path),rgb_unique=len(set(hashes)),exact_pts=streams['exact_pts'],
               missing=miss,visible_readings=sum(row is not None and row.view=='inside' for row in rows))
    if not miss:
        rec['faults'] = gate.assess(b,rows)
    try:
        rec['measurements'] = gate.summarize(b,rows)
        rec['status'] = 'pass'
    except ValueError as exc:
        rec.update(status='unknown' if str(exc).startswith('unknown:') else 'reject',reason=str(exc))
    return rec,rows,pics,hashes,exterior


def planes(data):
    n = 1080*1920
    a = np.frombuffer(data,np.uint8)
    return a[:n].reshape(1920,1080),a[n:n+n//4].reshape(960,540),a[n+n//4:].reshape(960,540)


def editor(path,source):
    # Source YUV rectangles are copied exactly. The wrong mark is from a later pose repeat.
    need = {0,40,65,96,216,217,218}
    saved = {f:data for f,data in frames(source,True) if f in need}
    cmd = media_command('-f','rawvideo','-pix_fmt','yuv420p','-s:v','1080x1920','-r','60',
                        '-i','pipe:0','-vf','setsar=1,setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709','-c:v','libx264','-threads','2','-preset','veryfast',
                        '-qp','0',*TAGS,path)
    with sp.Popen(cmd,stdin=sp.PIPE) as p:
        try:
            for f,data in frames(source,True):
                if f in EDITS:
                    data = bytearray(data)
                    original = bytes(data)
                    letter,trim = gate.copied_fields({'apply_b':45})[1]
                    def box(x,y,w,h,frm=None,dx=0,dy=0):
                        for i,(dst,src) in enumerate(zip(planes(data),planes(saved.get(frm,original)))):
                            k = 2 if i else 1
                            out = dst[y//k:(y+h)//k,x//k:(x+w)//k]
                            if frm is None:
                                out[:] = 16 if i==0 else 128
                            else:
                                out[:] = src[(y+dy)//k:(y+dy+h)//k,(x+dx)//k:(x+dx+w)//k]
                    def spot(x,y,r=22,frm=None,dx=0):
                        box(2*round(x/2)-r,2*round(y/2)-r,2*r,2*r,frm,dx)
                    pins=gate.reference(f)
                    if f in (35,73):
                        spot(*pins[0])
                    elif f==64:
                        box(300,702,480,200)
                    elif f==71:
                        box(500,760,86,86)
                    elif f==72:
                        box(450,904,200,120)
                    elif f==74:
                        spot(*pins[5])
                    elif f==75:
                        spot(pins[0,0]-80,pins[0,1],22,'self',80)
                    elif f==76:
                        spot(*pins[5],28,'self',-10)
                    elif f==77:
                        box(0,260,1080,1140,65)
                    elif f==78:
                        box(808,1612,100,100)
                    elif f==79:
                        box(656,1630,92,128)
                    elif f==80:
                        box(322,1588,212,212)
                    elif f==81:
                        box(74,1574,462,244,0)
                    elif f in (82,175):
                        box(650,1626,110,136,0)
                    elif f==83:
                        box(774,1608,178,172,40)
                    elif f in (96,97,98):
                        if f!=97:
                            box(*letter,frm=f+120)
                        if f!=96:
                            box(*trim,frm=f+120)
                        if f==98:
                            box(650,1626,110,136,0)
                    elif f==99:
                        # A nick joining two letter cells, away from either centre.
                        H = gate.backend().getPerspectiveTransform(gate.ENDS,np.float32(pins[:4]))
                        x,y = gate.backend().perspectiveTransform(np.array([[[-45.,-113.]]]),H)[0,0]
                        spot(x,y,2)
                    elif f==100:
                        box(296,586,476,494)
                    elif f==216:
                        box(*letter,frm=96)
                        box(*trim,frm=96)
                p.stdin.write(data)
        finally:
            p.stdin.close()
        require(p.wait()==0,'spliced control encode')


def controls(path,source,b,base):
    editor(path,source)
    receipt,rows,pics,hashes,_ = scan(path,b,base)
    changed = [f for f in range(300) if hashes[f]!=base[1][f]]
    require(changed==list(EDITS),'unrelated frame changed')
    require(receipt['status']=='unknown','mixed reel must not clear')
    tests={}
    for f,key in EDITS.items():
        one=base[0].copy()
        one[f]=rows[f]
        test=dict(frame=f,observation=rows[f])
        try:
            if one[f] is None:
                raise ValueError(receipt['missing'][f])
            test['faults']={k:v for k,v in gate.assess(b,one).items() if v}
            gate.summarize(b,one)
        except ValueError as exc:
            test.update(status='unknown' if str(exc).startswith('unknown:') else 'reject',reason=str(exc))
        if key in FAULTS:
            require(test.get('status')=='reject' and test['faults']=={k:[f] for k in FAULTS[key]},
                    key+str(test))
        else:
            require(test.get('status')=='unknown',key+str(test))
        tests[key]=test
    return dict(reel=receipt,replaced_frames=changed,independent_replays=tests),pics


def transfer(src,out,b):
    sp.run(media_command('-threads','2','-i',src,'-c:v','libx264','-threads','2',
                         '-preset','fast','-crf','24',*TAGS,out),check=True)
    return scan(out,b)[0]


def plate(path,views):
    page = Image.new('RGB',(1616,1480),'#fff5e6')
    d = ImageDraw.Draw(page)
    ink,rose,jade = '#402436','#ae334b','#105b55'
    def label(x,y,value,size,colour=ink,weight=0):
        d.text((x,y),value,font=ImageFont.load_default(size=size),anchor='lm',fill=colour,
               stroke_width=weight)
    label(54,66,'Which letter is on the strap?',64,ink,1)
    label(54,142,'SILKMARK    /    F98     /     1.633 s     /     SELECTED  B',28,rose,1)
    for x,t in ((54,'Inside lining'),(456,'Choice and applied initial'),(1145,'Decoded state')):
        label(x,217,t,30,ink,1)
    for k,(mode,state,why,detail,colour) in enumerate((
          ('original','B applied','Correct lining','Applied B at F45',jade),
          ('stale','B applied','Stale A for five frames','F96 through F100',rose),
          ('alternate','A still applied','Correct while waiting','B takes effect at F104',jade))):
        y=249+383*k
        d.rounded_rectangle((35,y-8,1580,y+363),radius=23,fill='#f4e4cd')
        crop=views[mode][98].crop((286,599,726,1049))
        page.paste(crop.resize((346,354),Image.Resampling.LANCZOS),(54,y))
        card=views[mode][98].crop((70,1434,1006,1846))
        page.paste(card.resize((654,288),Image.Resampling.LANCZOS),(456,y+32))
        label(1145,y+52,'FAIL' if mode=='stale' else 'PASS',25,colour,1)
        label(1145,y+121,state,40,ink,1)
        label(1145,y+193,why,31,colour,1)
        label(1145,y+253,detail,26)
    label(54,1439,'Decoded crops at two scales. Both initials fill 20 cells. Each braid has four dark stitches.',28)
    page.save(path,quality=94,subsampling=0)


def run(folder):
    b=load('silkmark')
    require((b['apply_b'],b['apply_a'])==(45,200),'restore apply_b=45, apply_a=200')
    audit('silkmark',ROOT/'build',True)
    gate.backend().setNumThreads(1)
    source=folder/'silkmark.mp4'
    base,rows,pics,hashes,ext=scan(source,b)
    require(base['status']=='pass','original did not clear')
    base['observations']=rows
    base['luma']=native(source,rows)
    report=dict(original=base,fields=list(gate.Reading._fields),frame_origin=0,
                transfer='libx264 fast CRF 24, two threads',
                camera='Exterior F0-58, turning edge F59-69, required lining F70-299',
                local_control_method='Replace one exposure with a decoded edit; all untouched frames match by RGB SHA-256')
    print('Original: 300 frames, 230 inserts',flush=True)
    with tempfile.TemporaryDirectory(dir=folder) as work:
        tmp=Path(work)
        def alternate():
            config=checked(dict(b,apply_b=104,apply_a=210))
            path=tmp/'pending.mp4'
            render(config,path)
            verified=verify(config,path,tmp/'alternate.jpg')
            rec,other,view,_,_=scan(path,config)
            require(rec['status']=='pass' and rec['measurements']==verified['picture']['measurements'],
                    'alternate verification')
            rec['luma']=native(path,other)
            rec.update(observations=other,against_original=gate.assess(b,other),
                       negative_control=challenge(config,path))
            require(rec['against_original']['applied']==list(range(45,104))+list(range(200,210))
                    and other[98][:3]==('B','A',False) and other[98].letter=='A','pending cue')
            return rec,view

        def stale():
            path=tmp/'stale.mp4'
            damage(b,source,path)
            rec,other,view,sums,outside=scan(path,b,(rows,hashes))
            affected=[f for f in range(300) if sums[f]!=hashes[f]]
            require(rec['status']=='reject' and affected==list(range(96,101)) and
                    rec['faults']==dict(selection=[],applied=[],readiness=[],monogram=affected,braid=affected),
                    'stale lining did not isolate both channels')
            require(ext==outside and all(a[:4]==z[:4] and a[6:]==z[6:] for a,z in zip(rows,other)),
                    'outside or hardware changed')
            rec.update(changed_frames=affected,observations=[other[f] for f in affected],
                       unchanged_outside_rgb_sha256=outside,luma=native(path,other),
                       unchanged_frames=295,matching_ui=300,matching_hardware=289,
                       changed_cells_per_insert=dict(monogram=4,braid=6))
            rec['transfer']=transfer(path,tmp/'stale24.mp4',b)
            require(rec['transfer']['status']!='pass','stale transfer passed')
            return rec,view

        with ThreadPoolExecutor(max_workers=3) as pool:
            later=pool.submit(alternate)
            old=pool.submit(stale)
            edits=pool.submit(controls,tmp/'edits.mp4',source,b,(rows,hashes))
            compressed=pool.submit(transfer,source,tmp/'original24.mp4',b)
            report['local'],_=edits.result()
            print('Replayed isolated controls:',len(EDITS),flush=True)
            report['stale'],stale_pics=old.result()
            report['alternate'],other_pics=later.result()
            base['transfer']=compressed.result()
        plate(tmp/'comparison.jpg',dict(original=pics,stale=stale_pics,alternate=other_pics))
        report.update(comparison_sha256=sha(tmp/'comparison.jpg'),
                      alternate_sheet_sha256=sha(tmp/'alternate.jpg'))
        write_receipt(tmp/'paired.json',report)
        audit('silkmark',ROOT/'build',True)
        require(sha(source)==base['sha256'],'master changed during review')
        for name in ('comparison.jpg','alternate.jpg','paired.json'):
            (tmp/name).replace(folder/name)
    print('Two briefs passed. A stale initial and braid failed F96 through F100.')


if __name__=='__main__':
    run(ROOT/'build/silkmark')
