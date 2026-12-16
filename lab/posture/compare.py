"""Reproduce the matched comparison in the review; no model or old MP4 required."""
from contextlib import contextmanager
import json
from pathlib import Path
import subprocess as sp
import tempfile

import numpy as np

from lab.cases.sunstride import measure
from lab.challenges import damage
from lab.core import ROOT, load, media_command, require, sha
from lab.posture.drawn import residuals
from lab.quality import verify


@contextmanager
def reader(path):
    cmd = media_command('-threads','2','-i',path,'-map','0:v:0','-pix_fmt','rgb24',
                        '-fps_mode','passthrough','-f','rawvideo','pipe:1')
    with sp.Popen(cmd,stdout=sp.PIPE) as proc:
        try:
            yield proc.stdout
            require(not proc.stdout.read(1) and proc.wait() == 0,'trailing frame or decode error')
        finally:
            if proc.poll() is None:
                proc.kill()


def frame(stream):
    data = stream.read(1920*1080*3)
    require(len(data)==1920*1080*3,'partial frame')
    return np.frombuffer(data,np.uint8).reshape(1080,1920,3)


def row(f,b,image):
    c,m = measure(f,b,image)
    r = residuals(f,b,m)
    return dict(lean_error_deg=round(r['lean_deg'],3),head_error_px=round(r['head_px'],3),
                pelvic_error_px=round(r['pelvis_px'],3),toe_error_px=round(abs(c['pivot'].real-c['pin']),3),
                elbow_drive_error_deg=round(r['elbow_drive_deg'],3),
                knee_drive_error_deg=round(r['knee_drive_deg'],3))


def compare(path):
    b = load('sunstride')
    changes, interval = [],[]
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        verify(b,path,folder/'clean.jpg')
        bad = folder/'fault.mp4'
        _,why = damage(b,path,bad)
        try:
            verify(b,bad,folder/'unexpected.jpg')
        except ValueError as exc:
            require(str(exc).startswith(why),f'wrong rejection: {exc}')
        else:
            raise ValueError('posture fault missed')
        with reader(path) as a,reader(bad) as z:
            for f in range(b['frames']):
                clean,warped = frame(a),frame(z)
                if not np.array_equal(clean,warped):
                    changes.append(f)
                require(np.array_equal(clean[580:],warped[580:]),f'lower image changed at F{f}')
                if 145 <= f <= 155:
                    interval.append(dict(frame=f,revision=row(f,b,clean),injected_shear=row(f,b,warped)))
        require(changes==list(range(146,155)),'change escaped its window')
        return dict(revision_sha256=sha(path),control_sha256=sha(bad),
                    comparison_sha256=sha(Path(__file__)), frames_checked=b['frames'],
                    unchanged_rows_inclusive=[580,1079], difference_frames=changes, interval=interval)


if __name__ == '__main__':
    print(json.dumps(compare(ROOT/'build/sunstride/sunstride.mp4'),indent=2,sort_keys=True))
