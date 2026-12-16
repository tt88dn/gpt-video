"""Independent upper-dial gate. Never infer a missing planet from a passing ruby."""
import argparse
import json
from math import cos, dist, sin, tau
from pathlib import Path
import subprocess as sp
import tempfile

import PIL
from PIL import Image, ImageChops, ImageFilter

from lab.__main__ import audit
from lab.cases.moonchime import SPLIT
from lab.core import ROOT, load, media_command, require, sha
from lab.quality import inspect_streams

LIMIT = 1.5


def locate(dial):
    """Find the turquoise interior anywhere on the dial; ignore the highlight."""
    r,g,b = dial.split()
    core = ImageChops.logical_and(r.point(lambda x:255*(x<144),'1'),
                                  g.point(lambda x:255*(x>185),'1'))
    core = ImageChops.logical_and(core,b.point(lambda x:255*(x>153),'1'))
    clean = core.convert('L').filter(ImageFilter.MedianFilter(3))
    bounds = clean.getbbox()
    if not bounds or not 110<=clean.histogram()[255]<=165:
        return None
    left,top,right,bottom = bounds
    if not (13<=right-left<=17 and 13<=bottom-top<=17):
        return None
    return 780+(left+right-1)/2,42+(top+bottom-1)/2


def inspect(b,path):
    inspect_streams(b,path)
    cmd = media_command('-i',path,'-vf','crop=360:360:780:42','-pix_fmt','rgb24',
                        '-fps_mode','passthrough','-f','rawvideo','-')
    unknown,failed,errors = [],[],[]
    with sp.Popen(cmd,stdout=sp.PIPE) as proc:
        try:
            for f in range(b['frames']):
                data = proc.stdout.read(360*360*3)
                require(len(data)==360*360*3,f'truncated dial at F{f}')
                centre = locate(Image.frombytes('RGB',(360,360),data))
                if centre is None:
                    unknown.append(f)
                    continue
                alpha = f*tau/300
                error = dist(centre,(960+151*sin(alpha),222-151*cos(alpha)))
                errors.append(error)
                if error>LIMIT:
                    failed.append(f)
            require(not proc.stdout.read(1) and proc.wait()==0,'dial decode failed')
        finally:
            if proc.poll() is None:
                proc.kill()
    return dict(status='fail' if failed else 'unknown' if unknown else 'pass',
                visible_frames=len(errors),unknown_frames=unknown,failed_frames=failed,
                max_error_px=round(max(errors),4) if errors else None,limit_px=LIMIT,
                media_sha256=sha(path))


def lower_hash(path):
    # The original YUV samples below the split must survive both upper edits.
    cmd = media_command('-i',path,'-vf',f'crop=iw:ih-{SPLIT}:0:{SPLIT}',
                        '-pix_fmt','yuv420p','-f','hash','-hash','sha256','-')
    return sp.check_output(cmd,text=True).strip().split('=')[-1]


def run(folder):
    b = load('moonchime')
    audit('moonchime',folder.parent,True)
    source = folder/'moonchime.mp4'
    original = inspect(b,source)
    require(original['status']=='pass','planet track not approved')
    digest = lower_hash(source)
    results = dict(original=original,proof_sha256=sha(folder/'proof.json'),pillow=PIL.__version__,
                   inspector_sha256=sha(Path(__file__)),unchanged_lower_yuv_sha256=digest)
    order = list(range(300))
    order[1],order[4] = 4,1
    sequence = ' '.join(map(str,order))
    swap = (f"[0:v]split[a][b];[a]crop=iw:{SPLIT}:0:0,shuffleframes=mapping='{sequence}'[c];"
            f"[b]crop=iw:ih-{SPLIT}:0:{SPLIT}[d];[c][d]vstack,settb=1/60,setpts=N")
    mask = r"drawbox=x=1088:y=200:w=46:h=46:color=0x101532:t=fill:enable=eq(n\,75)"
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        for label,graph in [('swap',swap),('covered',mask)]:
            out = Path(tmp)/(label+'.mp4')
            graph += ',setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709'
            sp.run(media_command('-i',source,'-filter_complex_threads','2','-filter_complex',graph,
                                 '-c:v','libx264','-qp','0','-threads','3','-preset','veryfast',
                                 '-pix_fmt','yuv420p','-r','60','-fps_mode','cfr','-colorspace','bt709',
                                 '-color_primaries','bt709','-color_trc','bt709','-color_range','tv',
                                 '-video_track_timescale','60000','-movie_timescale','60000',out),check=True)
            z = inspect(b,out)
            require(lower_hash(out)==digest,'lower plates changed')
            require((z['status'],z['failed_frames'],z['unknown_frames'])==
                    (('fail',[1,4],[]) if label=='swap' else ('unknown',[],[75])),
                    f'unexpected {label} result: {z}')
            results[label] = z
    audit('moonchime',folder.parent,True)
    return results


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--file',type=Path,help='Check only the upper orbit of a candidate MP4.')
    args = parser.parse_args()
    result = inspect(load('moonchime'),args.file) if args.file else run(ROOT/'build/moonchime')
    print(json.dumps(result,indent=2,sort_keys=True,allow_nan=False))
    if args.file and result['status']!='pass':
        raise SystemExit(1)
