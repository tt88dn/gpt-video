"""Swap the glass, not the lamps. Test what an unlabelled sharpness score misses."""
import hashlib
from pathlib import Path
import subprocess as sp
import tempfile

import numpy as np
from PIL import Image,ImageDraw,ImageFont

from lab.__main__ import audit,write_receipt
from lab.cases.crosslight import (LIMITS,backend,diagnostics,measure,mutate,
                                  path as centres,summarize,target,windows)
from lab.core import ROOT,load,media_command,require,sha
from lab.quality import inspect_streams


def glass(f,rgb):
    # Inset by eight pixels to exclude the splice and chroma boundary.
    cv=backend()
    hashes=[]
    energy=0
    for x,y in windows(f):
        crop=rgb[y+8:y+178,x+8:x+360]
        hashes.append(hashlib.sha256(crop.tobytes()).digest())
        gray=cv.cvtColor(crop,cv.COLOR_RGB2GRAY)
        lap=cv.Laplacian(gray,cv.CV_64F)
        energy+=int(np.sum(lap*lap))
    return hashes,energy


def scan(path,b):
    inspect_streams(b,path)
    rows,frames,seen,unknown,patches=[],{},[],{},{}
    cmd=media_command('-i',path,'-pix_fmt','rgb24','-fps_mode','passthrough','-f','rawvideo','-')
    with sp.Popen(cmd,stdout=sp.PIPE) as sub:
        try:
            for f in range(b['frames']):
                raw=sub.stdout.read(1920*1080*3)
                require(len(raw)==1920*1080*3,f'short read F{f}')
                rgb=np.frombuffer(raw,np.uint8).reshape(1080,1920,3)
                digest=hashlib.sha256(raw).digest()
                require(not seen or seen[-1]!=digest,f'unchanged frame F{f}')
                seen.append(digest)
                if f in (50,b['cross_at']):
                    frames[f]=Image.fromarray(rgb)
                if 48<=f<=52:
                    patches[f]=glass(f,rgb)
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
        return row,frames,seen,patches,None
    try:
        summarize(b,rows)
        row['status']='pass'
    except ValueError as e:
        require(not str(e).startswith('unknown:'),str(e))
        row.update(status='reject',reason=str(e))
    errors=diagnostics(b,rows)
    obs=np.array([p[1] for p in rows])
    row.update(misses={k:np.flatnonzero(v>LIMITS[k]).tolist() for k,v in errors.items()},
               sigma_px_at_f50=np.round(obs[50].mean(axis=(1,2)),5).tolist(),
               sigma_px_at_cross=np.round(obs[b['cross_at']].mean(axis=(1,2)),5).tolist(),
               inset_laplacian_energy={str(f):v[1] for f,v in patches.items()})
    return row,frames,seen,patches,(np.array([p[0] for p in rows]),obs)


def comparison(out,frames,report,b):
    panel=Image.new('RGB',(1536,1160),'#151a34')
    pen=ImageDraw.Draw(panel)
    cream,mint,amber='#fff0d3','#8ff4dd','#ffab80'

    def title(x,y,txt,size,col=cream):
        pen.text((x,y),txt,font=ImageFont.load_default(size=size),anchor='lt',fill=col,
                 stroke_width=int(size>38),stroke_fill=col)

    title(42,32,'Crosslight    /    Which cabin is in focus?',44)
    title(42,97,'The first two columns have exactly the same combined window detail. Look at the stars.',27)
    for k,(name,f,label) in enumerate([('original',50,'PASS   /   As directed'),
                                       ('swap',50,'FAIL   /   Glass exchanged'),
                                       ('original',b['cross_at'],'PASS   /   Midpoint')]):
        x=42+490*k
        col=amber if name=='swap' else mint
        title(x,160,f'F{f}    {label}',27,col)
        values=report[name]['sigma_px_at_f50' if f==50 else 'sigma_px_at_cross']
        for j,(cx,cy) in enumerate(np.rint(centres(f)).astype(int)):
            y=210+j*425
            crop=frames[name][f].crop((cx-250,cy-205,cx+250,cy+185))
            panel.paste(crop.resize((470,367),Image.Resampling.LANCZOS),(x,y))
            title(x,y+381,('Coral','Jade')[j]+f'    /    {values[j]:.2f} px',25,col)
    title(42,1083,'Measured blur (sigma): smaller means sharper. Both cars should soften together at the handoff.',26)
    panel.save(out,quality=94,subsampling=0)


def run(folder):
    audit('crosslight',ROOT/'build',True)
    b=load('crosslight')
    master=folder/'crosslight.mp4'
    report=dict(limits=LIMITS,subject_order=['coral','jade'],cross_at=b['cross_at'])
    frames={}
    base,frames['original'],seen,patches,(pos,obs)=scan(master,b)
    require(base['status']=='pass','wrong baseline')
    report['original']=base
    with tempfile.TemporaryDirectory(dir=folder) as temp:
        tmp=Path(temp)
        for name,reason in [('swap','focus_sigma_px F48:'),('lamp','unknown: coral lamp'),
                            ('edge','unknown:')]:
            mp4=tmp/(name+'.mp4')
            sp.run(media_command('-i',master,*mutate(b,name),'-video_track_timescale','60000',
                                 '-movie_timescale','60000',mp4),check=True)
            row,frames[name],hashes,panels,metrics=scan(mp4,b)
            require(row.get('reason','').startswith(reason),f'{name}: {row}')
            interval=list(range(48,53)) if name=='swap' else [b['cross_at']]
            changed=[i for i,(a,c) in enumerate(zip(seen,hashes)) if a!=c]
            require(changed==interval,f'{name}: wrong changed frames {changed}')
            row['changed_frames']=changed
            if name!='swap':
                require(row['unknown_frames']==interval,'wrong unknown span')
                if name=='edge':
                    require('window edge' in row['reason'] or 'stripe' in row['reason'],
                            'missing stripe rejected for wrong reason')
            else:
                require(row['misses']==dict(path_px=[],focus_sigma_px=interval,
                                            subject_sigma_px=interval,cross_gap_px=[]),
                        'wrong exchange detection')
                for f in interval:
                    require(patches[f][0]==panels[f][0][::-1] and patches[f][1]==panels[f][1],
                            f'inset pixels not exactly exchanged F{f}')
                loc,bad=metrics
                require(np.array_equal(loc,pos),'unexpected change in measured lamps')
                drift=abs(bad.mean(axis=(1,2,3))-obs.mean(axis=(1,2,3)))
                require(drift.max()<.01,'overall mean changed')
                goals=np.array([target(f,b) for f in interval])
                diff=abs(bad[interval]-goals[:,:,None,None])
                require(np.all(diff>LIMITS['focus_sigma_px']),'some stripes did not switch')
                row.update(exactly_swapped_insets=2*len(interval),unchanged_lamp_centres=2*len(pos),
                           worst_aggregate_change_px=round(float(drift.max()),6),
                           affected_profiles=int(diff.size),min_error_px=round(float(diff.min()),5),
                           max_error_px=round(float(diff.max()),5))
            report[name]=row
        comparison(tmp/'comparison.jpg',frames,report,b)
        report['comparison_sha256']=sha(tmp/'comparison.jpg')
        write_receipt(tmp/'paired.json',report)
        audit('crosslight',ROOT/'build',True)
        require(sha(master)==base['media_sha256'],'master changed')
        for name in ('comparison.jpg','paired.json'):
            (tmp/name).replace(folder/name)
    print('Crosslight: handoff passed, glass exchange rejected, two occlusions unknown.')


if __name__=='__main__':
    run(ROOT/'build/crosslight')
