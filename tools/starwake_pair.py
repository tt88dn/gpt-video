"""Read every frame again, including those after a rejection; prove what was preserved."""
from hashlib import sha256
import subprocess as sp
from pathlib import Path
import tempfile
import numpy as np
from PIL import Image,ImageDraw,ImageFont

from lab.__main__ import audit,write_receipt
from lab.cases import starwake as gate
from lab.challenges import challenge
from lab.core import ROOT,checked,load,media_command,render,require,sha
from lab.quality import inspect_streams,verify


TESTS = {
    'swap': ('sun_age F118:',list(range(118,123))),
    'blink': ('moon_age F167:',[167]),
    'cover': ('unknown: echo count sun F120',[120]),
    'scar': ('unknown: echo visibility sun F120',[120]),
    'duplicate': ('unknown: echo count sun F120',[120]),
    'early': ('unknown: echo count sun F11',[11]),
    'head': ('unknown: head count sun F120',[120]),
    'gap': ('unknown: head count moon F0',[0])
}


def scan(b,path,keep):
    info = inspect_streams(b,path)
    probes,missing,pictures,digests = [],{},{},[]
    cmd = media_command('-i',path,'-pix_fmt','rgb24','-fps_mode','passthrough','-f','rawvideo','-')
    with sp.Popen(cmd,stdout=sp.PIPE) as proc:
        try:
            for f in range(240):
                raw = proc.stdout.read(1920*1080*3)
                require(len(raw)==1920*1080*3,f'incomplete F{f}')
                digests.append(sha256(raw).digest())
                rgb = np.frombuffer(raw,np.uint8).reshape(1080,1920,3)
                if f in keep:
                    pictures[f] = rgb
                try:
                    obs = gate.measure(f,b,rgb)
                    probes.append(obs)
                    for k,(_,stamps) in enumerate(obs):
                        if len(stamps)!=sum(t<=f for t in gate.DELAYS[b['afterglow']]):
                            missing[f] = f'unknown: echo count {gate.SIDES[k]} F{f}'
                except ValueError as exc:
                    require(str(exc).startswith('unknown:'),str(exc))
                    missing[f] = str(exc)
            require(not proc.stdout.read(1) and proc.wait()==0,'decode error')
        finally:
            if proc.poll() is None:
                proc.kill()
    require(len(set(digests))==240,'repeated frame')
    item = dict(media_sha256=sha(path),exact_pts=info['exact_pts'],unique_rgb_frames=240)
    trace = None
    if missing:
        item.update(status='unknown',reason=next(iter(missing.values())),unreadable_frames=list(missing))
        try:
            gate.summarize(b,probes)
        except ValueError as exc:
            require(str(exc).startswith('unknown:'),str(exc))
        else:
            raise ValueError('accepted incomplete evidence')
    else:
        trace = gate.inspect(b,probes)
        try:
            item.update(status='pass',measurements=gate.summarize(b,probes))
        except ValueError as exc:
            item.update(status='reject',reason=str(exc),age_errors=gate.faults(b,trace))
    return item,trace,pictures,digests,probes


def luma(path,which):
    filt = "select='between(n,%d,%d)',extractplanes=y"%(which[0],which[-1])
    data = sp.check_output(media_command('-i',path,'-vf',filt,'-fps_mode','passthrough','-f','rawvideo','-'))
    return np.frombuffer(data,np.uint8).reshape(len(which),1080,1920)


def exchange(frame,corners):
    x,y,u,v = corners
    expected = frame.copy()
    expected[y-16:y+16,x-16:x+16] = frame[v-16:v+16,u-16:u+16]
    expected[v-16:v+16,u-16:u+16] = frame[y-16:y+16,x-16:x+16]
    return expected


def conserved(b,mode,video,path,before,after,base,trace,original,observed):
    windows = gate.windows(b,mode)
    affected = int(mode=='blink')
    for f in range(240):
        for k in range(2):
            require(original[f][k][0]==observed[f][k][0],'head moved')
            rows = list(base[f][k])
            if f in windows and k==affected:
                for j in (0,2):
                    age,_,x,y,_,d = rows[j]
                    _,rank,_,_,tone,_ = base[f][k][2-j]
                    rows[j] = age,rank,x,y,tone,d
            require(rows==trace[f][k],f'not an isolated brightness swap F{f}')
    a,c = luma(video,list(windows)),luma(path,list(windows))
    sums = []
    for j,(f,rect) in enumerate(windows.items()):
        require(np.array_equal(exchange(before[f],rect),after[f]),f'RGB mismatch F{f}')
        require(np.array_equal(exchange(a[j],rect),c[j]),f'Y mismatch F{f}')
        require(np.array_equal(a[j].sum(),c[j].sum()),'changed Y sum')
        sums.append(dict(frame=f,original_Y=int(a[j].sum()),altered_Y=int(c[j].sum()),
                         centres_xy=list(rect),changed_rgb_pixels=int((before[f]!=after[f]).any(axis=2).sum())))
    return dict(unchanged_heads=480,unchanged_echo_positions=1296,unchanged_other_dial_frames=240,
                exact_RGB_and_Y_patch_exchange=True,box_side=32,frame_luma=sums)


def compare(file,frames,other,images):
    ink,panel,ivory,gold,red,green = '#08142b','#132844','#ffeece','#fbbb5f','#ff876a','#44e1cf'
    page = Image.new('RGB',(1660,1180),ink)
    d = ImageDraw.Draw(page)
    def label(x,y,s,n,c=ivory):
        d.text((x,y),s,fill=c,anchor='lt',font=ImageFont.load_default(size=n),
               stroke_width=int(n>40),stroke_fill=c)
    def crop(rgb,x,y,cx,cy,w,h,n):
        im = Image.fromarray(rgb[cy-h//2:cy+h//2,cx-w//2:cx+w//2])
        page.paste(im.resize((w*n,h*n),Image.Resampling.NEAREST),(x,y))
    label(40,35,'Starwake    /    How old is the light?',48)
    label(40,105,'F120    Start at the white comet. Follow the three hourglasses back along its trail.',29,gold)
    for i,(title,src,status,ages,col) in enumerate([
        ('Short',frames,'Pass','12     24     36',green),
        ('Swapped',images['swap'],'Reject','36     24     12',red),
        ('Long',other,'Pass','16     32     48',green)]):
        x = 40+i*532
        d.rounded_rectangle((x,169,x+514,826),radius=22,fill=panel)
        label(x+19,191,title,32)
        label(x+380,191,status,30,col)
        crop(src[120],x+16,248,353,306,482,344,1)
        label(x+19,616,'Ages by light, in frames',23,gold)
        label(x+19,663,ages,32,col)
        label(x+19,730,'Nearest to oldest' if i!=1 else 'Oldest light nearest the head',24)
        label(x+19,774,'Sun dial   /   F120',22,gold)
    label(40,864,'Moon dial   /   F167',29,green)
    for i,src in enumerate((frames,images['blink'])):
        crop(src[167],40+i*372,922,1242,306,346,230,1)
    label(810,934,'Left: original. Right: one faulty frame.',27)
    label(810,991,'The same light is present in both pictures.',26,gold)
    label(810,1042,'The brightest stamp has moved to the oldest site.',26)
    label(810,1105,'Decoded RGB crops   /   All positions measured before grading brightness.',21,green)
    page.save(file,quality=93,subsampling=0)


def run(folder):
    b = load('starwake')
    require(b['afterglow']=='short','pair requires short afterglow')
    audit('starwake',ROOT/'build',True)
    video = folder/'starwake.mp4'
    src,base,frames,digests,original = scan(b,video,[118,119,120,121,122,167])
    require(src['status']=='pass','bad source')
    report = dict(original=src,frame_origin=0,trace_columns='sun then moon: [head xy, hourglasses [age, rank from 0, x, y, grey, residual px]]',
                  trace=[[[original[f][k][0],base[f][k]] for k in range(2)] for f in range(240)])
    print('Short trails verified',flush=True)
    with tempfile.TemporaryDirectory(dir=folder) as work:
        tmp = Path(work)
        alt = checked(dict(b,afterglow='long'))
        path = tmp/'long.mp4'
        render(alt,path)
        proof = verify(alt,path,tmp/'alternate.jpg')
        row,_,other,_,alt_probes = scan(alt,path,[120])
        require(row['status']=='pass' and row['measurements']==proof['picture']['measurements'],'bad alternate')
        require(all(a[0]==v[0] for pair,new in zip(original,alt_probes) for a,v in zip(pair,new)),'changed head')
        row.update(unchanged_heads=480,negative_control=challenge(alt,path))
        try:
            gate.summarize(b,alt_probes)
        except ValueError as exc:
            require(str(exc)=='unknown: echo count sun F12',str(exc))
            row.update(blocked_under_short=str(exc))
        else:
            raise ValueError('long passed short brief')
        report['alternate'] = row
        print('Long trails verified',flush=True)
        images = {}
        for mode,(reason,indices) in TESTS.items():
            file = tmp/(mode+'.mp4')
            sp.run(media_command('-i',video,*gate.mutate(b,mode),'-video_track_timescale','60000',
                                 '-movie_timescale','60000',file),check=True)
            item,trace,pics,hashes,obs = scan(b,file,indices)
            changes = [j for j in range(240) if hashes[j]!=digests[j]]
            require(changes==indices and item.get('reason','').startswith(reason),str((mode,changes,item)))
            item['changed_frames'] = changes
            if mode in ('swap','blink'):
                k = int(mode=='blink')
                require(item['age_errors']==[(f,k,i,48-i) for f in indices for i in (12,36)],'unexpected ages')
                item.update(conserved(b,mode,video,file,frames,pics,base,trace,original,obs))
                images[mode] = pics
            else:
                require(item.get('unreadable_frames')==indices,'unexpected visibility loss')
            report[mode] = item
            print(mode,item['reason'],flush=True)
        compare(tmp/'comparison.jpg',frames,other,images)
        report.update(comparison_sha256=sha(tmp/'comparison.jpg'),alternate_sheet_sha256=sha(tmp/'alternate.jpg'))
        write_receipt(tmp/'paired.json',report)
        audit('starwake',ROOT/'build',True)
        require(sha(video)==src['media_sha256'],'source changed')
        for name in ('alternate.jpg','comparison.jpg','paired.json'):
            (tmp/name).replace(folder/name)
    print('Two briefs and eight controls verified',flush=True)


if __name__=='__main__':
    run(ROOT/'build/starwake')
