"""Compare opposing ink shifts with the original in screen and cloth coordinates."""
from pathlib import Path
import hashlib
import subprocess as sp
import tempfile

import numpy as np
from PIL import Image,ImageDraw,ImageFont

from lab.__main__ import audit,write_receipt
from lab.cases.inkfold import INK,LIMITS,TRIM,backend,diagnostics,measure,mutate,summarize
from lab.core import ROOT,load,media_command,require,sha
from lab.quality import inspect_streams


def scan(path,b):
    inspect_streams(b,path)
    rows,frames,seen,unknown=[],{},[],{}
    cmd=media_command('-i',path,'-pix_fmt','rgb24','-fps_mode','passthrough','-f','rawvideo','-')
    with sp.Popen(cmd,stdout=sp.PIPE) as sub:
        try:
            for f in range(b['frames']):
                raw=sub.stdout.read(1920*1080*3)
                require(len(raw)==1920*1080*3,f'short read F{f}')
                rgb=np.frombuffer(raw,np.uint8).reshape(1080,1920,3)
                digest=hashlib.sha256(raw).digest()
                require(not seen or seen[-1][0]!=digest,f'unchanged frame F{f}')
                border=hashlib.sha256(rgb[:310])
                border.update(rgb[770:])
                border.update(rgb[310:770,930:990].tobytes())
                seen.append((digest,border.digest()))
                if f in (0,150):
                    frames[f]=Image.fromarray(rgb)
                try:
                    rows.append(measure(f,b,rgb))
                except ValueError as e:
                    require(str(e).startswith('unknown:'),str(e))
                    unknown[f]=str(e)
            require(not sub.stdout.read(1) and sub.wait()==0,'bad decode')
        finally:
            if sub.poll() is None:
                sub.kill()
    row=dict(media_sha256=sha(path),frames=len(seen),adjacent_matches=0)
    if unknown:
        row.update(status='unknown',unknown_frames=list(unknown),reason=next(iter(unknown.values())))
        return row,frames,seen,None
    try:
        summarize(b,rows)
        row['status']='pass'
    except ValueError as e:
        require(not str(e).startswith('unknown:'),str(e))
        row.update(status='reject',reason=str(e))
    errors=diagnostics(b,rows)
    obs=np.asarray([[face['ink'] for face in r] for r in rows])
    uv=np.asarray([[face['uv'] for face in r] for r in rows])
    drift=uv-INK
    row.update(misses={k:np.flatnonzero(v>LIMITS[k]).tolist() for k,v in errors.items()},
               f150_uv_error=np.round(drift[150],4).tolist(),
               f150_screen_mean_px=np.round(obs[150].mean(axis=(0,1)),5).tolist(),
               peak_ink_error_units=round(float(errors['ink_units'].max()),5),
               max_held_out_units=round(max(face['held'] for r in rows for face in r),5))
    return row,frames,seen,(obs,uv,rows[150])


def comparison(path,frames,metrics,report):
    cv=backend()
    panel=Image.new('RGB',(1480,1284),'#131e36')
    pen=ImageDraw.Draw(panel)
    cream,amber,mint='#fff0cb','#ffae72','#73efd6'

    def title(x,y,txt,size,color=cream):
        pen.text((x,y),txt,font=ImageFont.load_default(size=size),anchor='lt',fill=color,
                 stroke_width=int(size>38),stroke_fill=color)

    title(44,36,'Inkfold   /   Did the print move?',45)
    title(44,106,'F150    Same fold. Same seams. The four print marks still average to the same point.',27)
    for k,name in enumerate(('original','slip')):
        col=(mint,amber)[k]
        x=44+716*k
        title(x,169,('PASS    /    Anchored','FAIL    /    12 px outward per leaf')[k],30,col)
        frame=frames[name][150]
        hero=frame.crop((500,80,1490,1004)).resize((674,629),Image.Resampling.LANCZOS)
        panel.paste(hero,(x,218))
        for j in range(2):
            points=metrics[name][2][j]['trim'].astype('float32')
            m=cv.getPerspectiveTransform(points,TRIM)
            rect=cv.warpPerspective(np.asarray(frame),m,(640,760))
            a,b=INK[j,0].astype(int)
            roi=rect[b-53:b+53,a-82:a+82]
            crop=Image.fromarray(roi).resize((328,212),Image.Resampling.LANCZOS)
            xx=x+346*j
            panel.paste(crop,(xx,942))
            for low,high in ((942,981),(1118,1154)):
                pen.line((xx+164,low,xx+164,high),'#17223d',8)
                pen.line((xx+164,low,xx+164,high),col,4)
            dx=report[name]['f150_uv_error'][j][0][0]
            title(xx,1187,('Left' if not j else 'Right')+'   %+.2f units'%dx,25,col)
    title(44,878,'Eyes after unfolding each leaf. The ticks mark the intended horizontal positions.',27)
    panel.save(path,quality=92,subsampling=0)


def run(folder):
    audit('inkfold',ROOT/'build',True)
    b=load('inkfold')
    master=folder/'inkfold.mp4'
    report=dict(limits=LIMITS)
    frames,metrics={},{}
    report['original'],frames['original'],baseline,metrics['original']=scan(master,b)
    require(report['original']['status']=='pass','wrong baseline')
    with tempfile.TemporaryDirectory(dir=folder) as temp:
        tmp=Path(temp)
        for name,reason in [('slip','ink_units F148:'),('eye','unknown: eye'),
                            ('stitch','unknown: stitch'),('creep','unknown: held-out')]:
            path=tmp/(name+'.mp4')
            sp.run(media_command('-i',master,*mutate(b,name),'-video_track_timescale','60000',
                                 '-movie_timescale','60000',path),check=True)
            row,frames[name],seen,metrics[name]=scan(path,b)
            require(row.get('reason','').startswith(reason),f'{name}: {row}')
            change=[i for i,(a,c) in enumerate(zip(baseline,seen)) if a[0]!=c[0]]
            interval=list(range(148,153)) if name=='slip' else [150]
            require(change==interval,f'{name}: wrong changed frames {change}')
            row['changed_frames']=change
            if name!='slip':
                require(row['unknown_frames']==interval,'wrong unknown span')
            else:
                require(row['misses']==dict(path_px=[],ink_units=interval),'wrong slip detection')
                border_count=sum(a[1]==c[1] for a,c in zip(baseline,seen))
                require(border_count==300,'unexpected border change')
                shift=metrics[name][0]-metrics['original'][0]
                centroid=np.linalg.norm(shift.mean(axis=(1,2)),axis=1)
                expected=np.array([[[-12.,0.]],[[12.,0.]]])
                require(centroid.max()<.1 and np.max(abs(shift[interval]-expected))<.1,
                        'not a balanced print-only control')
                drift=np.linalg.norm(metrics[name][1][interval]-INK,axis=3)
                require(np.all(drift>LIMITS['ink_units']),'at least one print mark did not move')
                row.update(identical_border_crops=border_count,
                           max_screen_centroid_change_px=round(float(centroid.max()),6),
                           min_affected_error_units=round(float(drift.min()),5),
                           bad_print_observations=int(drift.size))
            report[name]=row
        comparison(tmp/'comparison.jpg',frames,metrics,report)
        report['comparison_sha256']=sha(tmp/'comparison.jpg')
        write_receipt(tmp/'paired.json',report)
        audit('inkfold',ROOT/'build',True)
        require(sha(master)==report['original']['media_sha256'],'master changed')
        for name in ('comparison.jpg','paired.json'):
            (tmp/name).replace(folder/name)
    print('Inkfold: anchored fold passed, opposite shifts rejected, three unknowns.')


if __name__=='__main__':
    run(ROOT/'build/inkfold')
