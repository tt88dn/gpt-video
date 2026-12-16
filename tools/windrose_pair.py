"""Windrose: isolate the mean shortcut and show the same pixels in context."""
import hashlib
from pathlib import Path
import subprocess as sp
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from lab.__main__ import audit, write_receipt
from lab.cases.windrose import LIMITS, analyse, measure, mutate, summarize
from lab.challenges import challenge
from lab.core import ROOT, checked, load, media_command, render, require, sha
from lab.quality import inspect_streams, verify

EDIT = list(range(73,78))
WINDOW = list(range(72,79))


def scan(b,path):
    inspect_streams(b,path)
    stamps,probes,shots,unknown = [],[],{},{}
    cmd = media_command('-i',path,'-pix_fmt','rgb24','-fps_mode','passthrough','-f','rawvideo','-')
    with sp.Popen(cmd,stdout=sp.PIPE) as sub:
        try:
            for f in range(b['frames']):
                raw = sub.stdout.read(1920*1080*3)
                require(len(raw)==1920*1080*3,f'short decode F{f}')
                stamps.append(hashlib.sha256(raw).digest())
                rgb = np.frombuffer(raw,np.uint8).reshape(1080,1920,3)
                if f in WINDOW or f in (0,150,225):
                    shots[f] = rgb
                try:
                    probes.append(measure(f,b,rgb))
                except ValueError as exc:
                    require(str(exc).startswith('unknown:'),str(exc))
                    unknown[f] = str(exc)
            require(not sub.stdout.read(1) and sub.wait()==0,'bad decode')
        finally:
            if sub.poll() is None:
                sub.kill()
    require(len(set(stamps))==len(stamps),'repeated RGB frame')
    row = dict(media_sha256=sha(path),unique_rgb_frames=len(stamps))
    if unknown:
        row.update(status='unknown',unknown_frames=list(unknown),reason=next(iter(unknown.values())))
        return row,stamps,shots,None
    p = np.asarray(probes)
    try:
        summarize(b,p)
        row['status'] = 'pass'
    except ValueError as exc:
        require(not str(exc).startswith('unknown:'),str(exc))
        row.update(status='reject',reason=str(exc))
    errors,uv,_,gap = analyse(b,p)
    row.update(misses={k:np.flatnonzero(v>LIMITS[k]).tolist() for k,v in errors.items()},
               maxima={k:round(float(v.max()),6) for k,v in errors.items()},
               flower_uv=np.round(uv[WINDOW],5).tolist(),
               mean_gap_px=np.round(gap[WINDOW],5).tolist(),
               head_on_gap_px=np.round(gap[[0,150]],5).tolist())
    return row,stamps,shots,p


def spoil(b,tmp,video,mode):
    dest = tmp/(mode+'.mp4')
    if mode=='steep':
        from lab.scenes.windrose import compose
        # Keep all seven caps visible but make the observed face too narrow.
        still = tmp/'steep.png'
        compose(75,b,66).save(still)
        graph = ("[1:v]scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[s];"
                 "[0:v][s]overlay=enable='eq(n,75)',"
                 "setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709")
        args = ['-i',still,'-filter_complex',graph,'-c:v','libx264','-threads','3',
                '-preset','veryfast','-qp','0','-pix_fmt','yuv420p','-r','60','-fps_mode','cfr']
    else:
        args = mutate(b,mode)
    sp.run(media_command('-i',video,*args,'-video_track_timescale','60000','-movie_timescale',
                         '60000',dest),check=True)
    return dest


def compare(path,before,after,hidden,steep,report):
    page = Image.new('RGB',(1600,1160),'#fff2cd')
    pen = ImageDraw.Draw(page)
    ink,teal,red = '#312741','#145d51','#a42633'

    def label(x,y,s,size,c=ink):
        pen.text((x,y),s,font=ImageFont.load_default(size=size),anchor='lt',fill=c,
                 stroke_width=int(size>42),stroke_fill=c)

    def tile(rgb,x,y,w,h):
        page.paste(Image.fromarray(rgb).resize((w,h),Image.Resampling.LANCZOS),(x,y))

    label(42,33,'Windrose   /   Where the two spars cross',48)
    dx,dy = report['mean']['delta_px']
    motion = f'{-dx} px left'+(f' and {-dy} px up' if dy else '')
    label(42,108,f'F75    Same four corner studs. The turquoise eye moves {motion}.',31)
    for j,(shots,key,title,c) in enumerate([(before,'original','PASS',teal),(after,'mean','FAIL',red)]):
        x = 42+771*j
        u,v = report[key]['flower_uv'][3]
        gap = report[key]['mean_gap_px'][3]
        label(x,172,f'{title}     Flat position: ({u:.2f}, {v:.2f})',30,c)
        tile(shots[75][36:836,844:1644],x,224,465,465)
        tile(shots[75][302:570,1116:1384],x+467,224,276,276)
        # White ticks sit on the vertical spar, not on the displaced flower.
        for y in [230,452]:
            pen.line([(x+605,y),(x+605,y+38)],fill='#fff2cd',width=3)
        label(x+490,526,'Distance from',26)
        label(x+490,564,'screen average',26)
        label(x+490,622,f'{gap:.2f} px',39,c)
    label(42,718,'Five wrong frames   /   The print jumps left into F73 and back into F78.',29)
    for j,f in enumerate(WINDOW):
        x=42+j*219
        tile(after[f][354:518,1145:1355],x,770,201,157)
        label(x+70,940,f'F{f}',25,red if f in EDIT else teal)
    label(42,1030,'UNKNOWN',28,red)
    label(42,1076,'Do not guess.',24)
    tile(hidden[331:541,1311:1521],281,998,148,148)
    label(453,1050,'Pink stud hidden',27)
    tile(steep[48:824,862:1638],823,998,148,148)
    label(995,1050,'Too steep to trust the map',27)
    page.save(path,quality=93,subsampling=0)


def isolate(b,row,p,q,before,after):
    expected = {k:EDIT if k in ('flower_units','flower_px')
                else [73,78] if k=='flower_step_px' else [] for k in LIMITS}
    require(row['misses']==expected,f'unexpected failures: {row}')
    require(np.array_equal(p[:,:6],q[:,:6]),'a stud or tack moved')
    dy = 26 if b['flower']=='low' else 0
    require(np.allclose(q[EDIT,-1]-p[EDIT,-1],[-28,-dy]),'incorrect displacement')
    for f in EDIT:
        y,x = np.where(np.any(before[f]!=after[f],axis=2))
        require(x.min()>=1178 and x.max()<1294 and y.min()>=376 and y.max()<496+dy,
                'a pixel changed beyond the inner seal patch')
    require(max(row['mean_gap_px'][1:-1])<1.4,'not a convincing mean control')
    # The two diagonal lines intersect at the projected central print, even
    # though the arithmetic mean is only reliable in the head-on views.
    homo = np.concatenate([p[:,:4],np.ones((len(p),4,1))],axis=2)
    a,r,z,l = np.moveaxis(homo,1,0)
    cross = np.cross(np.cross(a,z),np.cross(r,l))
    centre = cross[:,:2]/cross[:,2,None]
    if not dy:
        face = np.linalg.norm(p[[0,150],-1]-p[[0,150],:4].mean(axis=1),axis=1)
        require((face<1).all(),'head-on control failed')
        actual = np.linalg.norm(p[:,-1]-centre,axis=1)
        require((actual<1.25).all(),'diagonal control failed')
        row.update(max_original_diagonal_error_px=round(float(actual.max()),5),
                   wrong_diagonal_error_px=np.round(np.linalg.norm(
                       q[EDIT,-1]-centre[EDIT],axis=1),5).tolist())
    row.update(identical_corners=1200,identical_tacks=600,delta_px=[-28,-dy],
               changed_pixels_outside_patch=0,patch_xywh=[1178,376,116,120+dy])


def reject(b,path,tmp,why):
    try:
        verify(b,path,tmp/'unexpected.jpg')
    except ValueError as exc:
        require(str(exc).startswith(why),f'wrong rejection: {exc}')
        return str(exc)
    raise ValueError('unexpected pass')


def run(folder):
    audit('windrose',ROOT/'build',True)
    b = load('windrose')
    video = folder/'windrose.mp4'
    first,hashes,before,p = scan(b,video)
    require(first['status']=='pass','bad baseline')
    report = dict(frame_index_origin=0,window=WINDOW,layout=b['flower'],original=first,limits=LIMITS)
    if b['flower']=='centre':
        # A separate numerical control, not another encoded file. Replace the
        # flower throughout the loop so no inserted cuts can give it away.
        synthetic = p.copy()
        synthetic[:,-1] = p[:,:4].mean(axis=1)
        errors = analyse(b,synthetic)[0]
        report['continuous_mean_probe'] = dict(
            scope='numeric substitution on the 300 measured quadrilaterals, not a render',
            misses={k:int((v>LIMITS[k]).sum()) for k,v in errors.items()},
            max_step_px=round(float(errors['flower_step_px'].max()),6),
            head_on_units=np.round(errors['flower_units'][[0,150]],5).tolist())
        require(errors['flower_step_px'].max()<=LIMITS['flower_step_px'] and
                (errors['flower_units']>LIMITS['flower_units']).sum()>280 and
                (errors['flower_units'][[0,150]]<=LIMITS['flower_units']).all(),
                'the smooth shortcut control did not isolate registration')
    with tempfile.TemporaryDirectory(dir=folder) as work:
        tmp = Path(work)
        for mode,why in [('mean','flower_units F73:'),('shift','unknown: inconsistent tack'),
                         ('east','unknown: east'),('flower','unknown: flower'),
                         ('steep','unknown: crossed or edge-on kite')]:
            path = spoil(b,tmp,video,mode)
            row,stamps,shots,q = scan(b,path)
            changes = [i for i,(a,z) in enumerate(zip(hashes,stamps,strict=True)) if a!=z]
            require(changes==(EDIT if mode=='mean' else [75]),str(changes))
            row['changed_frames'] = changes
            require(row.get('reason','').startswith(why),str(row))
            if mode=='mean':
                isolate(b,row,p,q,before,shots)
                after = shots
            else:
                require(row['unknown_frames']==[75],str(row))
                if mode=='east':
                    hidden = shots[75]
                elif mode=='steep':
                    steep = shots[75]
            report[mode] = row
            print('Windrose:',mode,row['reason'],flush=True)
        compare(tmp/'comparison.jpg',before,after,hidden,steep,report)
        other = checked(dict(b,flower='low' if b['flower']=='centre' else 'centre'))
        alternate = tmp/'alternate.mp4'
        render(other,alternate)
        good = verify(other,alternate,tmp/'alternate.jpg')
        report['alternate'] = dict(media_sha256=sha(alternate),measurements=good['picture']['measurements'],
                                   rejected_under_original=reject(b,alternate,tmp,'flower_units F0:'),
                                   negative_control=challenge(other,alternate))
        report['comparison_sha256'] = sha(tmp/'comparison.jpg')
        report['alternate_sheet_sha256'] = sha(tmp/'alternate.jpg')
        write_receipt(tmp/'paired.json',report)
        audit('windrose',ROOT/'build',True)
        require(sha(video)==first['media_sha256'],'master changed')
        for name in ('alternate.jpg','comparison.jpg','paired.json'):
            (tmp/name).replace(folder/name)


if __name__=='__main__':
    run(ROOT/'build/windrose')
