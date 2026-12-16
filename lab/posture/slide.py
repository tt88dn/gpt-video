"""Retain the original encoded contact challenge alongside the default posture fault."""
import json
from pathlib import Path
import subprocess as sp
from tempfile import TemporaryDirectory

from lab.core import ROOT, load, media_command, require
from lab.cases.sunstride import shoe_fault
from lab.quality import verify


def check(path):
    b = load('sunstride')
    with TemporaryDirectory() as tmp:
        base = Path(tmp)
        verify(b,path,base/'clean.jpg')
        bad = base/'slide.mp4'
        label,reason,args = shoe_fault(b)
        cmd = media_command('-i',path,*args,'-video_track_timescale','60000',
                            '-movie_timescale','60000',bad)
        sp.run(cmd,check=True)
        try:
            verify(b,bad,base/'damaged.jpg')
        except ValueError as err:
            require(str(err).startswith(reason),f'wrong failure: {err}')
            return dict(mutation=label,rejected=True,reason=str(err))
        raise ValueError('shoe fault was not rejected')


if __name__ == '__main__':
    print(json.dumps(check(ROOT/'build/sunstride/sunstride.mp4'),indent=2))
