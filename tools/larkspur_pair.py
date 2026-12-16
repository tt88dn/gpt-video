"""Keep the whole signature, its area trace and the nib. Change only when ink appears."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import subprocess as sp
import tempfile

import numpy as np
from PIL import Image,ImageDraw,ImageFont

from lab.__main__ import audit,write_receipt
from lab.cases import larkspur as gate
from lab.challenges import challenge
from lab.core import ROOT,checked,load,media_command,render,require,sha
from lab.quality import inspect_streams,verify

TESTS = {
    'swap':('ink F245: 136 ahead, 136 late, 0 erased',list(range(245,250))),
    'old':('ink F254: 80 ahead, 0 late, 80 erased',[254]),
    'dry':('ink F216: 192 ahead, 0 late, 0 erased',[216]),
    'tip':('unknown: tip F254',[254]),
    'piston':('unknown: piston F254',[254]),
    'conflict':('unknown: contact conflict F254',[254]),
    'uncertain':('unknown: threshold conflict F254',[254]),
    'cover':('unknown: obscured page F254',[254]),
    'barrel':('unknown: barrel coverage F254',[254])
}


def decode(path,luma=False):
    dims = (1080,1920) if luma else (1080,1920,3)
    args = ['-vf','extractplanes=y'] if luma else ['-pix_fmt','rgb24']
    cmd = media_command('-threads','2','-i',path,*args,'-fps_mode','passthrough','-f','rawvideo','-')
    with sp.Popen(cmd,stdout=sp.PIPE) as proc:
        try:
            size = int(np.prod(dims))
            for f in range(300):
                data = proc.stdout.read(size)
                require(len(data)==size,f'short decode F{f}')
                yield f,np.frombuffer(data,np.uint8).reshape(dims)
            require(not proc.stdout.read(1) and proc.wait()==0,'unclean decode')
        finally:
            if proc.poll() is None:
                proc.kill()


def native_check(path,trace):
    # Count dark pixels directly on the native plane, without RGB or a tip position.
    for f,y in decode(path,True):
        field = y[100:840,320:1600]<98
        field[:124,:160] = field[:124,1120:] = False
        require(np.count_nonzero(field)-149-317==trace[f][3],f'native area F{f}')


def scan(path,b,keep):
    info = inspect_streams(b,path)
    hashes,pics,readings,unknown = [],{},[],{}
    for f,rgb in decode(path):
        hashes.append(sha256(rgb).digest())
        if f in keep:
            pics[f] = rgb
        try:
            readings.append(gate.measure(f,b,rgb))
        except ValueError as exc:
            require(str(exc).startswith('unknown:'),str(exc))
            unknown[f] = str(exc)
    require(len(set(hashes))==300,'unexpected duplicate')
    item = dict(media_sha256=sha(path),unique_rgb_frames=300,exact_pts=info['exact_pts'])
    trace,first = [],None
    if unknown:
        item.update(status='unknown',reason=next(iter(unknown.values())),missing=list(unknown))
    else:
        errors,trace,first,_ = gate.inspect(b,readings)
        if errors:
            f,a,l,r = errors[0]
            item.update(status='reject',reason=f'ink F{f}: {a} ahead, {l} late, {r} erased',errors=errors)
        else:
            item.update(status='pass',result=gate.summarize(b,readings))
        native_check(path,trace)
        item.update(native_area_matches=300)
    return item,pics,trace,first,hashes


def exchanged(b,mode,original,altered,indices):
    _,frames,trace,first,_ = original
    item,pics,changed,second,_ = altered
    require([r[:4] for r in trace]==[r[:4] for r in changed],'tip, piston or ink count changed')
    require(item['errors']==[(f,136,136,0) if mode=='swap' else (f,80,0,80)
                             for f in indices],'unexpected local damage')
    edits = []
    for f in indices:
        target = frames[f].copy()
        for t,x,y,u,v,w,h in gate.swaps(b,mode):
            if f!=t:
                continue
            src,dst = np.s_[y:y+h,x:x+w],np.s_[v:v+h,u:u+w]
            target[src],target[dst] = frames[f][dst],frames[f][src]
            ink = np.s_[y-100:y-100+h,x-320:x-320+w]
            paper = np.s_[v-100:v-100+h,u-320:u-320+w]
            require((first[paper]>f).all() and (second[paper]==f).all(),'paper was not blank')
            if mode=='swap':
                require((first[ink]==f).all(),'not a first-visible patch')
            else:
                require((first[ink]<f).all(),'not a return')
            edits.append(dict(frame=f,ink_xy=[x,y],paper_xy=[u,v],size=[w,h],
                              ink_first=[int(first[ink].min()),int(first[ink].max())],
                              paper_first=[int(first[paper].min()),int(first[paper].max())]))
        require(np.array_equal(target,pics[f]),f'not an exact RGB exchange F{f}')
    item.update(unchanged_nib_and_area=300,identical_final_frame=True,
                first_exposure_changes=int(np.count_nonzero(first!=second)),exact_rgb_swaps=edits)


def compare(path,base,swap,old,low):
    dark,cream,gold,red,blue = '#102e3e','#fff2ce','#ffbc68','#ff9c86','#72e1cc'
    page = Image.new('RGB',(1560,1230),dark)
    d = ImageDraw.Draw(page)
    def label(x,y,text,n,col=cream):
        d.text((x,y),text,anchor='lt',font=ImageFont.load_default(size=n),fill=col)
    def crop(src,f,box,pos,size):
        frame = Image.fromarray(src[f]).crop(box)
        page.paste(frame.resize(size,Image.Resampling.NEAREST),pos)
    label(40,32,'Larkspur    /    When did the ink first appear?',47)
    label(40,104,'F247     Same nib. Same visible ink area. The pen moves left.',28,gold)
    for i,(title,pics) in enumerate([('On time',base),('136 px early, 136 px late',swap)]):
        x = 40+750*i
        label(x,166,title,31,blue if not i else red)
        crop(pics,247,(968,502,1148,594),(x,220),(720,368))
    label(40,620,'F254     The upright stroke already existed. Exchanging 80 pixels breaks it for one frame.',27,gold)
    for i,pics in enumerate((base,old)):
        crop(pics,254,(824,520,1004,590),(40+750*i,678),(720,280))
    for i,(text,pics,f,box) in enumerate([
        ('Lift  /  F216',base,216,(1260,412,1600,630)),
        ('High  /  F254',base,254,(790,405,1130,623)),
        ('Low  /  F250',low,250,(790,449,1130,667))]):
        x = 40+i*498
        crop(pics,f,box,(x,1004),(280,180))
        label(x+295,1068,text,22,blue)
    page.save(path,quality=94,subsampling=0)


def run(folder):
    b = load('larkspur')
    require(b['bar']=='high','pair requires the high bar')
    audit('larkspur',ROOT/'build',True)
    video = folder/'larkspur.mp4'
    original = scan(video,b,[216,*range(245,250),254])
    src,pics,trace,_,hashes = original
    require(src['status']=='pass','invalid source')
    report = dict(original=src,frame_origin=0,trace=trace,
                  trace_columns='tip x, tip y, pressed, visible area, first exposed, seen again (px)',
                  error_columns='frame, ahead, late, erased (px)')
    print('High bar verified',flush=True)
    with tempfile.TemporaryDirectory(dir=folder) as work:
        tmp = Path(work)
        def control(mode):
            why,indices = TESTS[mode]
            path = tmp/(mode+'.mp4')
            sp.run(media_command('-i',video,*gate.mutate(b,mode),'-video_track_timescale','60000',
                                 '-movie_timescale','60000',path),check=True)
            check = scan(path,b,indices)
            item,images,_,_,altered = check
            changes = [i for i in range(300) if hashes[i]!=altered[i]]
            require(changes==indices and item.get('reason')==why,str((mode,changes,item)))
            item['changed_frames'] = changes
            if mode in ('swap','old'):
                exchanged(b,mode,original,check,changes)
            elif mode=='dry':
                require(item['errors']==[(216,192,0,0)],'unexpected lift evidence')
            else:
                require(item.get('missing')==indices,'unexpected visibility loss')
            print(mode,why,flush=True)
            return mode,item,images if mode in ('swap','old') else {}
        def alternate():
            alt = checked(dict(b,bar='low'))
            path = tmp/'low.mp4'
            render(alt,path)
            proof = verify(alt,path,tmp/'alternate.jpg')
            row,other,track,_,_ = scan(path,alt,[250])
            require(row.get('result')==proof['picture']['measurements'],'low bar mismatch')
            require(trace[:207]==track[:207] and track[222][2] and not trace[222][2],
                    'changed first stroke or invalid lift')
            row.update(negative_control=challenge(alt,path),trace=track)
            print('Low bar verified',flush=True)
            return row,other
        with ThreadPoolExecutor(max_workers=3) as pool:
            second = pool.submit(alternate)
            images = {}
            for mode,row,frames in pool.map(control,TESTS):
                report[mode],images[mode] = row,frames
            report['alternate'],other = second.result()
        compare(tmp/'comparison.jpg',pics,images['swap'],images['old'],other)
        report.update(comparison_sha256=sha(tmp/'comparison.jpg'),alternate_sheet_sha256=sha(tmp/'alternate.jpg'))
        write_receipt(tmp/'paired.json',report)
        audit('larkspur',ROOT/'build',True)
        require(sha(video)==src['media_sha256'],'source changed')
        for name in ('alternate.jpg','comparison.jpg','paired.json'):
            (tmp/name).replace(folder/name)
    print('Both layouts and nine controls verified',flush=True)


if __name__=='__main__':
    run(ROOT/'build/larkspur')
