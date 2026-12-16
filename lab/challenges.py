"""Deliberately damage encoded media; a generic decoder error is not a passing control."""
from pathlib import Path
import subprocess as sp
import tempfile

from lab.core import case, media_command, require
from lab.quality import verify


def damage(b, path, out):
    name = b['id']
    cmd = media_command('-i', path)
    fault, why, args = case(name).fault(b)
    cmd += args
    sp.run(cmd+['-video_track_timescale', '60000', '-movie_timescale', '60000', str(out)], check=True)
    return fault, why


def challenge(b, path):
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        bad = Path(tmp) / 'fault.mp4'
        fault, why = damage(b, path, bad)
        try:
            verify(b, bad, Path(tmp) / 'unexpected.jpg')
        except ValueError as exc:
            require(str(exc).startswith(why), f'control rejected for wrong reason: {exc}')
            return {'mutation': fault, 'rejected': True, 'reason': str(exc)}
        raise ValueError('negative control passed unexpectedly')
