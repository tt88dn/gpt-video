"""Local entrypoint: render, decode, perturb, re-check and bind evidence."""
import argparse
import json
import os
from pathlib import Path
import platform
import subprocess as sp
import sys
import tempfile

import PIL
import numpy as np

from lab.core import CATALOG, ROOT, bindings, load, render, require, sha
from lab.quality import verify
from lab.challenges import challenge


def write_receipt(path, data):
    path.write_text(json.dumps(data, indent=2, sort_keys=True, allow_nan=False)+'\n', encoding='utf8')


def run(name):
    b = load(name)
    before = bindings(name)
    target = ROOT/'build'/name
    target.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=target) as tmp:
        job = Path(tmp)
        mp4, sheet = job/(name+'.mp4'), job/'sheet.jpg'
        print(f'{name}: rendering {b["frames"]} native frames', flush=True)
        render(b, mp4)
        result = verify(b, mp4, sheet)
        result['negative_control'] = challenge(b, mp4)
        require(before == bindings(name), 'source changed during test; rerun')
        result.update(
            case=name, schema=1, inputs_sha256=before, sheet_sha256=sha(sheet),
            media_sha256=sha(mp4), media_bytes=mp4.stat().st_size,
            toolchain={'python': platform.python_version(), 'numpy': np.__version__,
                       'pillow': PIL.__version__,
                       'ffmpeg': sp.check_output(['ffmpeg','-version'], text=True).split()[2]})
        receipt = job/'proof.json'
        write_receipt(receipt, result)
        # A proof is only current if its hashes also match. Publish it last.
        for file in (mp4, sheet, receipt):
            os.replace(file, target/file.name)
    print(f'{name}: PASS → build/{name}/proof.json', flush=True)


def audit(name, bundle, media=False):
    directory = bundle/name
    proof = json.loads((directory/'proof.json').read_text(encoding='utf8'))
    require(proof['case'] == name and proof['schema'] == 1, 'receipt case or version mismatch')
    require(proof['inputs_sha256'] == bindings(name), f'stale source or brief: {name}')
    require(proof['sheet_sha256'] == sha(directory/'sheet.jpg'), 'stale sheet')
    require(proof['negative_control']['rejected'] is True, 'control not rejected')
    if not media:
        review = json.loads((directory/'review.json').read_text(encoding='utf8'))
        require(review['proof_sha256'] == sha(directory/'proof.json'), 'review is for a different proof')
        require(review['case'] == name and review['reviewed_sheets'] is True, 'missing decoded review')
    if media:
        require(proof['media_sha256'] == sha(directory/(name+'.mp4')), 'stale media')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('run','verify','audit','challenge'))
    parser.add_argument('case', nargs='?', choices=(*CATALOG, 'all'), default='all')
    parser.add_argument('--file', type=Path, help='MP4 for verify or challenge of one case')
    parser.add_argument('--local', action='store_true', help='audit build, including media, instead of evidence')
    args = parser.parse_args()
    if args.file and (args.case == 'all' or args.action not in ('verify','challenge')):
        parser.error('--file needs one case and verify or challenge')
    if args.local and args.action != 'audit':
        parser.error('--local is only for audit')
    for name in CATALOG if args.case == 'all' else [args.case]:
        if args.action == 'run':
            run(name)
        elif args.action == 'audit':
            audit(name, ROOT/('build' if args.local else 'evidence'), args.local)
            print(name, 'current media and inputs' if args.local else 'current inputs and sheet only')
        else:
            b = load(name)
            path = (args.file or ROOT/'build'/name/(name+'.mp4')).resolve(strict=True)
            if args.action == 'verify':
                with tempfile.TemporaryDirectory() as tmp:
                    result = verify(b, path, Path(tmp)/'sheet.jpg')
            else:
                result = challenge(b, path)
            print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, KeyError, TypeError, sp.CalledProcessError) as exc:
        sys.exit(f'FAILED: {exc}')
