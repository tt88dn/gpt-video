"""Play two actual decodes back to back; compare the local seam, not a poster."""
import hashlib
import json
from pathlib import Path
import subprocess as sp
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from lab.__main__ import audit
from lab.cases.moonchime import SPLIT, measure, permute, summarize
from lab.challenges import damage
from lab.core import ROOT, checked, load, media_command, render, require, sha
from lab.quality import inspect_streams, verify


def scan(b,path):
    """Decode a real repeat; inspect both sides of its internal transition."""
    inspect_streams(b,path)
    cmd = media_command('-stream_loop','1','-i',path,'-map','0:v:0','-pix_fmt','rgb24',
                        '-fps_mode','passthrough','-f','rawvideo','-')
    n,w,h = b['frames'],b['width'],b['height']
    hashes,track,crops = [],[],[]
    cut = 3*w*SPLIT
    with sp.Popen(cmd,stdout=sp.PIPE) as p:
        try:
            for i in range(n*2):
                raw = p.stdout.read(w*h*3)
                require(len(raw)==w*h*3,f'partial loop at F{i}')
                pieces = tuple(hashlib.sha256(data).digest() for data in
                               (memoryview(raw)[:cut],memoryview(raw)[cut:]))
                require(not hashes or hashes[-1]!=pieces,f'whole frame repeated at F{i}')
                if i>=n:
                    require(hashes[i-n]==pieces,f'repeat changed at F{i-n}')
                hashes.append(pieces)
                rgb = np.frombuffer(raw,np.uint8).reshape(h,w,3)
                track.append(measure(i%n,b,rgb))
                if n-2<=i<=n+1:
                    x,y = (960,896) if b['join']=='crossing' else (1466,667)
                    crops.append(Image.fromarray(rgb[y-98:y+98,x-143:x+143]))
            require(not p.stdout.read(1) and p.wait()==0,'loop decode incomplete')
        finally:
            if p.poll() is None:
                p.kill()
    velocities = np.diff(track[n-2:n+2],axis=0)
    summary = dict(media_sha256=sha(path),decoded_frames=len(track),matched_repeat_frames=n,
                   adjacent_whole_frame_matches=0,
                   seam_xy_px_per_frame=np.round(velocities,4).tolist())
    return summary,hashes[:n],track[:n],crops


def reject(b,rows):
    try:
        summarize(b,rows)
    except ValueError as exc:
        require(str(exc).startswith('seam velocity '),f'unrelated failure: {exc}')
        return str(exc)
    raise ValueError('bad motion unexpectedly accepted')


def exact(a,z,order):
    require(len(a)==len(z)==len(order),'wrong plate count')
    for f,k in enumerate(order):
        require(a[f][0]==z[f][0],f'upper planet changed at F{f}')
        require(a[k][1]==z[f][1],f'wrong lower plate at F{f}')
    return dict(upper_regions_sha256_matched=len(a),lower_regions_sha256_matched=len(z),
                changed_frames=[i for i in range(len(a)) if a[i]!=z[i]],
                first_and_last_identical_to_original=(a[0]==z[0] and a[-1]==z[-1]))


def plate(rows,out):
    paper = Image.new('RGB',(1500,1170),'#111932')
    d = ImageDraw.Draw(paper)
    gold,mint,red = '#ffda94','#7fe9cd','#ff997b'

    def text(x,y,msg,size,colour='#fbf8ec',anchor='lt'):
        d.text((x,y),msg,font=ImageFont.load_default(size=size),fill=colour,anchor=anchor,
               stroke_width=int(size>28),stroke_fill=colour)

    text(32,30,'Moonchime   /   How does the ruby cross the cut?',42,gold)
    text(32,94,'Decoded crops at 60 fps. Numbers show horizontal travel in pixels per frame. Positive means right.',24)
    for j,k in enumerate((298,299,0,1)):
        text(450+j*295,143,f'F{k}',23,gold,'mt')
    d.line((888,137,888,1150),gold,2)
    labels = [('Crossing','Carries through',mint),('Swapped','Two steps reverse',red),
              ('Repeated','One step stalls',red),('Planned turn','Eases back left',mint)]
    for i,((stats,crops),(title,note,colour)) in enumerate(zip(rows,labels)):
        y = 180+i*245
        text(32,y+37,'PASS' if i in (0,3) else 'FAIL',21,colour)
        text(32,y+78,title,32)
        text(32,y+127,note,23)
        for j,crop in enumerate(crops):
            x = 307+j*295
            paper.paste(crop,(x,y))
            # Keep the stone unmarked. A stationary tick indicates the crop centre.
            d.line((x+143,y+197,x+143,y+204),gold,2)
        for j,(dx,_) in enumerate(stats['seam_xy_px_per_frame']):
            x = 593+j*295
            d.rectangle((x-74,y+200,x+74,y+240),fill='#111932')
            text(x,y+205,f'{dx:+.2f}',25,colour,'mt')
    paper.save(out,quality=93,subsampling=0)


def run(folder):
    original = load('moonchime')
    audit('moonchime',folder.parent,True)
    source = folder/'moonchime.mp4'
    proof = json.loads((folder/'proof.json').read_text())
    alternate = checked(dict(original,join='turn' if original['join']=='crossing' else 'crossing'))
    second = folder/(alternate['join']+'.mp4')
    render(alternate,second)
    alt = verify(alternate,second,folder/(alternate['join']+'-sheet.jpg'))
    b,turn = [checked(dict(original,join=j)) for j in ('crossing','turn')]
    videos = {original['join']:source,alternate['join']:second}
    good,hashes,track,crops = scan(b,videos['crossing'])
    eased,_,turn_track,turn_crops = scan(turn,videos['turn'])
    good['measurements'] = summarize(b,track)
    eased['measurements'] = summarize(turn,turn_track)
    for expected,receipt in [(original,proof),(alternate,alt)]:
        decoded = good if expected['join']=='crossing' else eased
        require(decoded['measurements']==receipt['picture']['measurements'],'decoded motion changed')
    result = dict(original_sha256=sha(source),original_join=original['join'],crossing=good,turn=eased,
                  turn_as_crossing=reject(b,turn_track),crossing_as_turn=reject(turn,track),
                  seam_order='F298->F299, F299->F0, F0->F1',upper_region_rows=[0,SPLIT-1])
    examples = [(good,crops)]
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        for label in ('swapped','repeated'):
            dest = Path(tmp)/(label+'.mp4')
            order = list(range(b['frames']))
            if label=='swapped':
                order[1],order[298] = 298,1
                damage(b,videos['crossing'],dest)
            else:
                order[299] = 0
                sp.run(media_command('-i',videos['crossing'],*permute(b,order),
                                     '-video_track_timescale','60000','-movie_timescale','60000',
                                     dest),check=True)
            data,changes,rows,images = scan(b,dest)
            data.update(exact(hashes,changes,order))
            data['rejection'] = reject(b,rows)
            if label=='swapped':
                require(data['first_and_last_identical_to_original']
                        and data['changed_frames']==[1,298],'not a matched swap')
                if original['join']=='crossing':
                    require(data['rejection']==proof['negative_control']['reason'],'control changed')
            else:
                require(data['changed_frames']==[299] and changes[299][1]==changes[0][1],
                        'not an isolated local repeat')
            result[label] = data
            examples.append((data,images))
    examples.append((eased,turn_crops))
    plate(examples,folder/'comparison.jpg')
    result['comparison_sha256'] = sha(folder/'comparison.jpg')
    audit('moonchime',folder.parent,True)
    return result


if __name__=='__main__':
    print(json.dumps(run(ROOT/'build/moonchime'),indent=2,sort_keys=True,allow_nan=False))
