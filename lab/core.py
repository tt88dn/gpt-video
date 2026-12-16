"""Shared contracts, deterministic local rendering and content bindings."""
from __future__ import annotations

import hashlib
import importlib
import json
import os
import re
from pathlib import Path
import subprocess as sp
import tempfile

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
CATALOG = tuple(sorted(p.stem for p in (ROOT/'lab/cases').glob('*.py')
                       if re.fullmatch('[a-z][a-z0-9_]*', p.stem) and p.stem != 'all'))
FPS = 60
RATE = 48000
SPF = RATE // FPS


def require(ok, why):
    if not ok:
        raise ValueError(why)


def case(name):
    require(name in CATALOG, 'unknown case')
    return importlib.import_module('lab.cases.' + name)


def sha(path):
    with path.open('rb') as handle:
        return hashlib.file_digest(handle, 'sha256').hexdigest()


def bindings(name, root=ROOT):
    """Hash actual source bytes; unrelated scene edits do not stale a receipt."""
    paths = [root / ('briefs/' + name + '.json'), root / 'requirements.txt',
             root / 'skills' / name / 'SKILL.md', root / 'lab/scenes' / (name + '.py'),
             root / 'lab/scenes/__init__.py', root / 'lab/cases/__init__.py',
             root / 'lab/cases' / (name + '.py')]
    paths.extend(root / rel for rel in getattr(case(name), 'EXTRA_INPUTS', ()))
    if case(name).FORMAT[-1]:
        paths += [root / 'lab/sound' / (name + '.py'), root / 'lab/sound/__init__.py']
    paths.extend((root / 'lab').glob('*.py'))
    return {p.relative_to(root).as_posix(): sha(p) for p in sorted(paths)}


def checked(brief):
    name = brief['id']
    require(name in CATALOG, 'unknown case')
    wanted = case(name).FORMAT
    dims = (brief['width'], brief['height'], brief['frames'], brief['audio'])
    require(dims == wanted and brief['fps'] == FPS, 'format or duration mismatch')
    require(all(type(brief[key]) is int for key in ('width', 'height', 'frames', 'fps'))
            and type(brief['audio']) is bool, 'use integer frame coordinates and a boolean audio flag')
    case(name).validate(brief)
    return brief


def load(name):
    require(name in CATALOG, 'unknown case')
    b = json.loads((ROOT / 'briefs' / (name + '.json')).read_text(encoding='utf8'))
    require(b.get('id') == name, 'case ID mismatch')
    return checked(b)


def media_command(*args):
    return ['ffmpeg', '-nostdin', '-hide_banner', '-loglevel', 'error', '-xerror', *map(str, args)]


def render(b, out):
    """No wall clock. Every frame is requested by index exactly once."""
    scene = importlib.import_module('lab.scenes.' + b['id'])
    size = (b['width'], b['height'])
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as work:
        tmp = Path(work) / 'master.mp4'
        cmd = media_command('-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s:v', '%dx%d' % size,
                            '-r', FPS, '-i', 'pipe:0')
        if b['audio']:
            samples = importlib.import_module('lab.sound.' + b['id']).synth(b)
            require(samples.shape == (b['frames'] * SPF, 2)
                    and np.isfinite(samples).all() and np.abs(samples).max() < 1,
                    'invalid input PCM')
            audio_path = Path(work) / 'mix.f32'
            samples.astype('<f4').tofile(audio_path)
            cmd += ['-f', 'f32le', '-ar', str(RATE), '-ac', '2', '-i', str(audio_path),
                    '-c:a', 'aac', '-b:a', '256k']
        filters = ('scale=out_color_matrix=bt709:out_range=tv,setsar=1,format=yuv420p,'
                   'setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709')
        cmd += ['-vf', filters,
                '-c:v', 'libx264', '-threads', '3', '-preset', 'veryfast', '-crf', '16',
                '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_trc', 'bt709',
                '-color_primaries', 'bt709', '-color_range', 'tv', '-video_track_timescale',
                '60000', '-movie_timescale', '60000', '-movflags', '+faststart', str(tmp)]
        with sp.Popen(cmd, stdin=sp.PIPE) as p:
            try:
                for frame in range(b['frames']):
                    image = scene.draw(frame, b)
                    require(image.mode == 'RGB' and image.size == size, f'bad raster at F{frame}')
                    p.stdin.write(image.tobytes())
            finally:
                p.stdin.close()
            require(p.wait() == 0, 'encoding failed')
        os.replace(tmp, out)
