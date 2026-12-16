"""Freeze the ink, not the spools. Then freeze one winding without its hub."""
import hashlib
from pathlib import Path
import subprocess as sp
import tempfile

import numpy as np
from PIL import Image,ImageDraw,ImageFont

from lab.__main__ import audit,write_receipt
from lab.cases.hedgerow import LIMITS,errors,measure,mutate,summarize
from lab.challenges import challenge
from lab.core import ROOT,checked,load,media_command,render,require,sha
from lab.quality import inspect_streams,verify

SPAN=list(range(68,73))


def scan(path,b):
    inspect_streams(b,path)
    probes,hashes,images,unknown=[],[],{},{}
    cmd=media_command('-i',path,'-pix_fmt','rgb24','-fps_mode','passthrough','-f','rawvideo','-')
    with sp.Popen(cmd,stdout=sp.PIPE) as sub:
        try:
            for f in range(b['frames']):
                raw=sub.stdout.read(1920*1080*3)
                require(len(raw)==1920*1080*3,f'short read F{f}')
                rgb=np.frombuffer(raw,np.uint8).reshape(1080,1920,3)
                digest=hashlib.sha256(raw).digest()
                require(not hashes or hashes[-1]!=digest,f'unchanged frame F{f}')
                hashes.append(digest)
                if 67<=f<=73:
                    images[f]=rgb
                try:
                    probes.append(measure(f,b,rgb))
                except ValueError as exc:
                    require(str(exc).startswith('unknown:'),str(exc))
                    unknown[f]=str(exc)
            require(not sub.stdout.read(1) and sub.wait()==0,'bad decode')
        finally:
            if sub.poll() is None:
                sub.kill()
    row=dict(media_sha256=sha(path),frames=len(hashes),adjacent_matches=0)
    if unknown:
        row.update(status='unknown',unknown_frames=list(unknown),reason=next(iter(unknown.values())))
        return row,hashes,images,None
    try:
        summarize(b,probes)
        row['status']='pass'
    except ValueError as exc:
        require(not str(exc).startswith('unknown:'),str(exc))
        row.update(status='reject',reason=str(exc))
    e=errors(b,probes)
    row.update(misses={k:np.flatnonzero(v>LIMITS[k]).tolist() for k,v in e.items()},
               window={k:np.round(v[67:74],5).tolist() for k,v in e.items()},
               maxima={k:round(float(v.max()),6) for k,v in e.items()})
    return row,hashes,images,np.asarray(probes)


def isolate(row,original,altered,base,bad,mode):
    changed=[4,5,6,7] if mode=='print' else [2]
    require(np.array_equal(np.delete(base,changed,axis=1),np.delete(bad,changed,axis=1)),
            'an unrelated measurement changed')
    for f in SPAN:
        require(np.array_equal(bad[f,changed],base[67,changed]),'incorrect source frame')
        y,x=np.where(np.any(altered[f]!=original[f],axis=2))
        if mode=='print':
            require(x.min()>=648 and x.max()<1272 and y.min()>=506 and y.max()<674,
                    'outside the printed strip changed')
            require(np.array_equal(altered[f][506:674,648:1272],original[67][506:674,648:1272]),
                    'the entire pattern must be held')
        else:
            radius=np.hypot(x-1569.75,y-589.75)
            require(radius.min()>142 and radius.max()<250,'outside the right winding changed')
    row.update(identical_angles=600,identical_border_readings=1200,
               identical_radii=600 if mode=='print' else 595,
               changed_pixels_outside_target=0,source_frame=67)
    if mode=='print':
        row['signed_print_lag_px']=np.round((bad-base)[68:73,[4,6]],5).tolist()
    else:
        row['signed_right_radius_lag_px']=np.round((bad-base)[68:73,2],5).tolist()
        row['identical_prints']=600


def comparison(path,pictures,base,held):
    page=Image.new('RGB',(1512,1322),'#10263a')
    pen=ImageDraw.Draw(page)
    milk,mint,amber='#fff2cc','#7ef5d0','#ffc85a'
    def label(x,y,text,size,col=milk):
        pen.text((x,y),text,font=ImageFont.load_default(size=size),anchor='lt',fill=col,
                 stroke_width=int(size>=40),stroke_fill=col)
    label(43,39,'Hedgerow   /   When the print stops',49)
    label(45,118,'Frame 72     Two moving reels, one frozen piece of paper.',31)
    for j,name in enumerate(('original','print')):
        x=44+j*730
        colour=amber if j else mint
        label(x,190,'FAIL    /    Print held at F67' if j else 'PASS    /    Print moving right',32,colour)
        frame=Image.fromarray(pictures[name])
        page.paste(frame.resize((694,390),Image.Resampling.LANCZOS),(x,248))
        u,v=np.rint(base[72,[4,5]]).astype(int)
        detail=frame.crop((u-86,v-65,u+86,v+65)).resize((688,520),Image.Resampling.NEAREST)
        page.paste(detail,(x+3,656))
        # The ticks sit at the correct swallow's eye on both sides.
        for start in (657,1132):
            pen.line([(x+475,start),(x+475,start+43)],fill='#10263a',width=11)
            pen.line([(x+475,start),(x+475,start+43)],fill=mint,width=5)
        delta=base[72,4]-held[72,4] if j else 0
        label(x,1202,f'Swallow lag: {delta:.2f} px',30,colour)
    label(44,1260,'The mint ticks line up with the original eye. Both rims and both purple beads match exactly.',25)
    page.save(path,quality=93,subsampling=0)


def run(folder):
    audit('hedgerow',ROOT/'build',True)
    b=load('hedgerow')
    master=folder/'hedgerow.mp4'
    report=dict(limits=LIMITS,travel=b['travel'],frame_index_origin=0,window_frames=list(range(67,74)))
    orig,seen,images,base=scan(master,b)
    require(orig['status']=='pass','invalid baseline')
    report['original']=orig
    pictures={'original':images[72]}
    with tempfile.TemporaryDirectory(dir=folder) as temp:
        tmp=Path(temp)
        for mode,reason in [('print','paint_px F68:'),('coil','radius_px F68:'),
                            ('rim','unknown: right rim F72'),('rose','unknown: rose print F72')]:
            path=tmp/(mode+'.mp4')
            sp.run(media_command('-i',master,*mutate(b,mode),'-video_track_timescale','60000',
                                 '-movie_timescale','60000',path),check=True)
            row,hashes,edited,probes=scan(path,b)
            require(row.get('reason','').startswith(reason),f'{mode}: {row}')
            changed=[i for i,(a,c) in enumerate(zip(seen,hashes,strict=True)) if a!=c]
            require(changed==(SPAN if mode in ('print','coil') else [72]),f'{mode}: {changed}')
            row['changed_frames']=changed
            if mode in ('print','coil'):
                isolate(row,images,edited,base,probes,mode)
                misses=row['misses']
                if mode=='print':
                    expected={k:[] for k in LIMITS}
                    expected.update(paint_px=SPAN,registration_px=SPAN,
                                    paint_step_px=SPAN+[73],slip_px=SPAN+[73])
                    require(misses==expected,'wrong print or recovery span')
                    pictures[mode]=edited[72]
                    comparison(tmp/'comparison.jpg',pictures,base,probes)
                else:
                    require(misses['radius_px']==SPAN and misses['area_px2'] and
                            set(misses['area_px2'])<=set(SPAN) and
                            not any(misses[k] for k in ('angle_deg','paint_px','border_px','paint_step_px')),
                            'wrong winding control')
            else:
                require(row['unknown_frames']==[72],'wrong missing reference')
            report[mode]=row
            print('Hedgerow:',mode,row['reason'],flush=True)

        alt=checked(dict(b,travel=208 if b['travel']==256 else 256))
        path=tmp/'alternate.mp4'
        render(alt,path)
        good=verify(alt,path,tmp/'alternate.jpg')
        negative=challenge(alt,path)
        try:
            verify(b,path,tmp/'unexpected.jpg')
        except ValueError as exc:
            require(str(exc).startswith('radius_px F'),str(exc))
            report['alternate']=dict(media_sha256=sha(path),rejected_under_original=str(exc),
                                     measurements=good['picture']['measurements'],
                                     negative_control=negative)
        else:
            raise ValueError('wrong travel accepted')
        report['comparison_sha256']=sha(tmp/'comparison.jpg')
        report['alternate_sheet_sha256']=sha(tmp/'alternate.jpg')
        write_receipt(tmp/'paired.json',report)
        audit('hedgerow',ROOT/'build',True)
        require(sha(master)==orig['media_sha256'],'master changed')
        for name in ('comparison.jpg','alternate.jpg','paired.json'):
            (tmp/name).replace(folder/name)


if __name__=='__main__':
    run(ROOT/'build/hedgerow')
