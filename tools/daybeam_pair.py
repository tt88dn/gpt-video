"""Decoded, paired controls for Daybeam. The artist supplies only the straight fixture."""
import hashlib
from math import sqrt
from pathlib import Path
import subprocess as sp
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from lab.__main__ import audit, write_receipt
from lab.cases.daybeam import LIMITS, diagnostics, geometry, measure, mutate, summarize
from lab.challenges import challenge
from lab.core import ROOT, checked, load, media_command, render, require, sha
from lab.quality import inspect_streams, verify

EDIT = list(range(148,153))
WINDOW = list(range(147,154))


def scan(b,path):
    inspect_streams(b,path)
    cmd = media_command('-i',path,'-pix_fmt','rgb24','-fps_mode','passthrough','-f','rawvideo','-')
    stamps, probes, shots, unknown = [], [], {}, {}
    with sp.Popen(cmd, stdout=sp.PIPE) as sub:
        try:
            for f in range(b['frames']):
                raw = sub.stdout.read(1920*1080*3)
                require(len(raw)==1920*1080*3, f'short decode F{f}')
                stamps.append(hashlib.sha256(raw).digest())
                rgb = np.frombuffer(raw,np.uint8).reshape(1080,1920,3)
                if f in WINDOW:
                    shots[f] = rgb
                try:
                    probes.append(measure(f,b,rgb))
                except ValueError as exc:
                    require(str(exc).startswith('unknown:'), str(exc))
                    unknown[f] = str(exc)
            require(not sub.stdout.read(1) and sub.wait()==0, 'bad decoder exit')
        finally:
            if sub.poll() is None:
                sub.kill()
    require(len(set(stamps))==len(stamps), 'repeated RGB frame')
    row = dict(media_sha256=sha(path), unique_rgb_frames=len(stamps))
    if unknown:
        row.update(status='unknown', unknown_frames=list(unknown), reason=next(iter(unknown.values())))
        return row,stamps,shots,None
    p = np.asarray(probes)
    try:
        summarize(b,p)
        row['status'] = 'pass'
    except ValueError as exc:
        require(not str(exc).startswith('unknown:'), str(exc))
        row.update(status='reject', reason=str(exc))
    errors = diagnostics(b,p)
    g = geometry(p)
    row.update(misses={k:np.flatnonzero(v>LIMITS[k]).tolist() for k,v in errors.items()},
               maxima={k:round(float(v.max()),6) for k,v in errors.items()},
               signed_height_px=np.round(g['bend'][WINDOW],5).tolist(),
               both_lengths_px=np.round(g['lengths'][WINDOW],5).tolist())
    return row,stamps,shots,p


def almost_straight(b,tmp,video,path):
    from lab.scenes.daybeam import compose
    # Reach further for one frame while keeping both lengths. The pivots and
    # stripes are still visible: it is the branch decision we withhold.
    png = tmp/'straight.png'
    compose(150,b,2*sqrt(480**2-20**2)).save(png)
    graph = ("[1:v]scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[still];"
             "[0:v][still]overlay=enable='eq(n,150)',"
             "setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709")
    sp.run(media_command('-i',video,'-i',png,'-filter_complex',graph,
                         '-c:v','libx264','-threads','3','-preset','veryfast','-qp','0',
                         '-pix_fmt','yuv420p','-r','60','-fps_mode','cfr',
                         '-video_track_timescale','60000','-movie_timescale','60000',path),check=True)


def isolate(row,before,after,original,altered):
    # A change to the endpoints, lengths or stripe registration would make
    # this a different experiment. No pixel outside the panel should change.
    expected = {k:(EDIT if k in ('wrong_side','elbow_px','axis_deg')
                   else [148,153] if k in ('pivot_step_px','axis_step_deg') else []) for k in LIMITS}
    require(row['misses']==expected, f'unexpected failures {row}')
    require(np.array_equal(original[:,[0,2]],altered[:,[0,2]]),'an endpoint moved')
    difference = np.abs(geometry(original)['lengths']-geometry(altered)['lengths'])
    require(difference.max()<.12, 'reflection changed a length')
    for f in EDIT:
        a,z = before[f],after[f]
        require(np.array_equal(a[258:702,468:1320][::-1],z[258:702,468:1320]),
                'the panel was not reflected exactly')
        y,x = np.where(np.any(a!=z,axis=2))
        require(x.min()>=468 and x.max()<1320 and y.min()>=258 and y.max()<702,
                'outside the panel changed')
        require(np.allclose(altered[f,1],original[f,1]*[1,-1]+[0,959],rtol=0,atol=1e-8),
                'elbow centre was not reflected')
    row.update(identical_endpoint_pairs=len(original), reflected_panels=len(EDIT),
               max_link_change_px=round(float(difference.max()),6), changed_pixels_outside_panel=0)


def compare(path,before,after,hidden,straight,report):
    page = Image.new('RGB',(1600,1154),'#0c1531')
    pen = ImageDraw.Draw(page)
    cream,mint,rose = '#fff5c8','#72e8cf','#ff9e83'

    def label(x,y,text,size,c=cream):
        pen.text((x,y),text,font=ImageFont.load_default(size=size),anchor='lt',fill=c,
                 stroke_width=int(size>=40),stroke_fill=c)

    def tile(rgb,x,y,w,h):
        page.paste(Image.fromarray(rgb).resize((w,h),Image.Resampling.LANCZOS),(x,y))

    label(40,34,'Daybeam    /    Two ways to reach the same flower',47)
    label(40,109,'F150    /    Same blue base, green lamp and link lengths. Follow the pink elbow.',29)
    for j,(pics,key,caption,colour) in enumerate([(before,'original','PASS',mint),
                                                  (after,'reflect','FAIL',rose)]):
        x=40+772*j
        d=report[key]['signed_height_px'][3]
        label(x,174,f'{caption}    /    {abs(d):.1f} px '+('above' if d<0 else 'below')+' the line',29,colour)
        tile(pics[150],x,225,744,419)
        for k in range(10):
            pen.line([(x+207+29*k,411),(x+220+29*k,411)],fill=cream,width=3)
    label(40,681,'Fault sequence    /    Five wrong poses. The jump back to F153 also fails.',29)
    for j,f in enumerate(WINDOW):
        x=40+220*j
        tile(after[f][226:734,588:1198],x,733,201,167)
        label(x+65,918,f'F{f}',23,rose if f in EDIT else mint)
    label(40,1009,'UNKNOWN',29,rose)
    label(40,1062,'Do not infer the bend.',24)
    tile(hidden[228:452,684:1104],365,981,252,134)
    label(641,1034,'Elbow hidden',25)
    tile(straight[334:594,310:1510],878,994,497,108)
    label(1390,1034,'Near straight',24)
    page.save(path,quality=93,subsampling=0)


def reject(b,path,tmp,why):
    try:
        verify(b,path,tmp/'unexpected.jpg')
    except ValueError as exc:
        require(str(exc).startswith(why), f'wrong rejection: {exc}')
        return str(exc)
    raise ValueError('unexpected pass')


def run(folder):
    audit('daybeam',ROOT/'build',True)
    b = load('daybeam')
    video = folder/'daybeam.mp4'
    first,hashes,before,p = scan(b,video)
    require(first['status']=='pass','bad baseline')
    report = dict(frame_index_origin=0, window=WINDOW, elbow=b['elbow'], original=first, limits=LIMITS)
    with tempfile.TemporaryDirectory(dir=folder) as work:
        tmp = Path(work)
        for mode,why in [('reflect','wrong_side F148:'), ('stripe','axis_px F150:'),
                         ('elbow','unknown: elbow'), ('mint','unknown: mint'),
                         ('orange','unknown: orange'), ('straight','unknown: near-straight arm F150')]:
            path = tmp/(mode+'.mp4')
            if mode=='straight':
                almost_straight(b,tmp,video,path)
            else:
                sp.run(media_command('-i',video,*mutate(b,mode),'-video_track_timescale',
                                     '60000','-movie_timescale','60000',path),check=True)
            row,stamps,shots,q = scan(b,path)
            changed = [f for f,(a,z) in enumerate(zip(hashes,stamps,strict=True)) if a!=z]
            require(changed==(EDIT if mode=='reflect' else [150]),str(changed))
            row['changed_frames'] = changed
            require(row.get('reason','').startswith(why),str(row))
            if mode=='reflect':
                isolate(row,before,shots,p,q)
                after = shots
            elif mode=='stripe':
                require(row['misses']=={k:[150] if k in ('axis_px','stripe_mid_px') else []
                                       for k in LIMITS},str(row))
                require(np.array_equal(np.delete(p,3,1),np.delete(q,3,1)), 'unrelated features moved')
                require(np.allclose(q[150,3]-p[150,3],[0,4]),'expected a four-pixel offset')
                row.update(identical_pivots=900, mint_offset_px=[0,4])
            else:
                require(row['unknown_frames']==[150],str(row))
                if mode=='elbow':
                    hidden = shots[150]
                elif mode=='straight':
                    straight = shots[150]
            report[mode] = row
            print('Daybeam:',mode,row['reason'],flush=True)
        compare(tmp/'comparison.jpg',before,after,hidden,straight,report)
        other = checked(dict(b,elbow='below' if b['elbow']=='above' else 'above'))
        alternate = tmp/'alternate.mp4'
        render(other,alternate)
        good = verify(other,alternate,tmp/'alternate.jpg')
        report['alternate'] = dict(media_sha256=sha(alternate), measurements=good['picture']['measurements'],
                                   rejected_under_original=reject(b,alternate,tmp,'wrong_side F0:'),
                                   negative_control=challenge(other,alternate))
        report['comparison_sha256'] = sha(tmp/'comparison.jpg')
        report['alternate_sheet_sha256'] = sha(tmp/'alternate.jpg')
        write_receipt(tmp/'paired.json',report)
        audit('daybeam',ROOT/'build',True)
        require(sha(video)==first['media_sha256'],'master changed')
        for name in ('alternate.jpg','comparison.jpg','paired.json'):
            (tmp/name).replace(folder/name)


if __name__=='__main__':
    run(ROOT/'build/daybeam')
