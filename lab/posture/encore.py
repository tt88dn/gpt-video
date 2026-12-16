"""Replay Encore's encoded control and verify both briefs on one unchanged MP4."""
import json
from pathlib import Path
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from lab.cases.encore import measure
from lab.challenges import damage
from lab.core import ROOT, checked, load, require, sha
from lab.posture.compare import frame, reader
from lab.posture.target import evaluate
from lab.quality import verify


def plate(frames,angles,targets,path):
    """Two unretouched, identically cropped decoded frames with labels outside the art."""
    page = Image.new('RGB',(1200,978),'#291b43')
    pen = ImageDraw.Draw(page)
    def caption(x,y,text,size,ink):
        pen.text((x,y),text,font=ImageFont.load_default(size=size),fill=ink)
    caption(32,20,'ENCORE   /   F135',32,'#fff3ce')
    caption(835,26,'Held pose   /   F120-149',24,'#ffc380')
    for i,(im,angle,t) in enumerate(zip(frames,angles,targets)):
        x = 30+576*i
        label = 'ORIGINAL' if not i else 'SMOOTH CONTROL'
        page.paste(im.crop((590,30,1330,981)).resize((564,725),Image.Resampling.LANCZOS),(x,77))
        caption(x,826,label+'   /   '+f'{angle:.2f} deg',28,'#fff3ce')
        verdict = '30/30 match' if not i else '30/30 miss'
        caption(x,876,verdict+f" at {targets[0]:g} deg",27,'#78efcd' if not i else '#ff956b')
        if i:
            caption(x,918,f"Same file: 30/30 match at {t:g} deg",25,'#78efcd')
    page.save(path,quality=93,subsampling=0)


def compare(folder):
    b = load('encore')
    t = b['hold']
    offset = 15 if t['angle_deg']<=0 else -15
    alt = checked(dict(b,hold=dict(t,angle_deg=t['angle_deg']+offset)))
    path,sheet = folder/'encore.mp4',folder/'comparison.jpg'
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        dest = Path(tmp)
        good = verify(b,path,dest/'original.jpg')
        bad = dest/'control.mp4'
        _,why = damage(b,path,bad)
        digest = sha(bad)
        try:
            verify(b,bad,dest/'wrong.jpg')
        except ValueError as exc:
            require(str(exc).startswith(why),f'wrong rejection: {exc}')
            rejection = str(exc)
        else:
            raise ValueError('missed controlled lean')
        approved = verify(alt,bad,dest/'approved.jpg')
        angles,changed,ramp = [],[],[]
        with reader(path) as a, reader(bad) as z:
            for i in range(b['frames']):
                clean,test = frame(a),frame(z)
                if not np.array_equal(clean,test):
                    changed.append(i)
                require(np.array_equal(clean[640:],test[640:]),f'lower image changed at F{i}')
                base = measure(i,b,clean)[0]
                obs = measure(i,b,test)[0]
                angles.append(obs)
                if 90<=i<=179:
                    expected = offset*min(30,i-90,179-i)/30
                    ramp.append(abs(obs-base-expected))
                if i==135:
                    pair = [Image.fromarray(clean),Image.fromarray(test)]
                    marks = [base,obs]
        require(changed==list(range(91,179)) and max(ramp)<.2,'control timing changed')
        require(sha(bad)==digest,'control replaced between checks')
        plate(pair,marks,[t['angle_deg'],alt['hold']['angle_deg']],sheet)
        return dict(original_sha256=sha(path),control_sha256=digest,
                    checks_sha256={p:sha(ROOT/p) for p in
                                  ['lab/posture/encore.py','lab/posture/compare.py']},
                    comparison_sha256=sha(sheet),comparison_frame=135,frames_compared=len(angles),
                    comparison_deg=[round(a,4) for a in marks],
                    unchanged_rows_inclusive=[640,1079],changed_frames_inclusive=[91,178],
                    ramp_max_error_deg=round(max(ramp),4),rejection=rejection,
                    original=good['picture']['measurements'],
                    control_under_original=evaluate(angles,t),
                    same_control_under_alternative=approved['picture']['measurements'])


if __name__=='__main__':
    print(json.dumps(compare(ROOT/'build/encore'),indent=2,sort_keys=True,allow_nan=False))
