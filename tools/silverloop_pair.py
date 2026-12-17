"""Check exact RGB permutations, re-read the route in native chroma and test visibility."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import subprocess as sp
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from lab.__main__ import audit, write_receipt
from lab.cases import silverloop as gate
from lab.core import ROOT, checked, load, media_command, render, require, sha
from lab.quality import inspect_streams, verify
from lab.scenes.silverloop import draw

TAGS = ['-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709',
        '-color_trc', 'bt709', '-color_range', 'tv']
TIME = ['-video_track_timescale', 60000, '-movie_timescale', 60000]
# Every interval is half open. Source samples are reused, never interpolated.
EDITS = {
    'exchange': [(0, 73), (146, 219), (73, 146), (219, 293)],
    'nested': [(0, 146), (219, 292), (146, 219), (292, 293)],
    'slip': [(0, 79), (80, 81), (79, 80), (81, 293)],
}


def frames(path, count=293, native=False):
    fmt = 'yuv420p' if native else 'rgb24'
    size = 1920*1080*3//(2 if native else 1)
    cmd = media_command('-threads', 2, '-i', path, '-pix_fmt', fmt, '-fps_mode', 'passthrough',
                        '-f', 'rawvideo', '-')
    with sp.Popen(cmd, stdout=sp.PIPE) as proc:
        try:
            for f in range(count):
                data = proc.stdout.read(size)
                require(len(data) == size, f'incomplete sample F{f}')
                pixels = np.frombuffer(data, np.uint8)
                if native:
                    yield pixels[1920*1080:].reshape(2, 540, 960)
                else:
                    yield pixels.reshape(1080, 1920, 3)
            require(not proc.stdout.read(1) and proc.wait() == 0, 'unclosed decoder')
        finally:
            if proc.poll() is None:
                proc.kill()


def independent(path, rows, letters):
    """No RGB threshold, ellipse, ray or cancellation. Integrate two observed angle tracks."""
    tracks = []
    for f, (u, v) in enumerate(frames(path, native=True)):
        sample = []
        for key in ((v > 201) & (u > 115), (v < 60) & (u > 71), (u < 57) & (v < 170)):
            y, x = np.nonzero(key)
            require(235 < len(y) < 398, f'ambiguous chroma at F{f}')
            sample.append((2*x.mean()+.5, 2*y.mean()+.5))
        tracks.append(sample)
    xy = np.asarray(tracks)
    diff = np.linalg.norm(xy-gate.samples(rows), axis=2)
    require(diff.max() < .85, 'independent centres disagree')
    delta = xy[:, 2:]-xy[:, :2]
    turns = np.unwrap(np.arctan2(delta[:, :, 1], delta[:, :, 0]), axis=0)/(2*np.pi)
    visits = np.diff(turns[::73], axis=0)
    values = np.rint(visits)
    require(np.abs(values-visits).max() < .002, 'open visit in chroma')
    alphabet = {(1, 0): 'A', (0, 1): 'B', (-1, 0): 'a', (0, -1): 'b'}
    read = ''.join(alphabet.get(tuple(pair), '?') for pair in values)
    require(read == letters, 'chroma angle and RGB crossing disagree')
    return dict(centres=int(diff.size), max_disagreement_px=round(float(diff.max()), 6),
                turns_by_visit=visits.round(6).tolist(), letters=read,
                net_turns=values.sum(axis=0).astype(int).tolist())


def outcome(b, rows):
    try:
        gate.summarize(b, rows)
    except ValueError as exc:
        return str(exc)
    return 'pass'


def scan(path, b, key):
    inspect_streams(b, path)
    rows, hashes, images = [], [], {}
    for f, rgb in enumerate(frames(path)):
        rows.append(gate.measure(f, b, rgb))
        hashes.append(sha256(rgb).digest())
        if f in (79, 80, 110, 183):
            images[f] = Image.fromarray(rgb)
    info = gate.assess(b, rows)
    require(not info['visit_count_error'] and not info['cue_errors'], 'unexpected cue error')
    require(not any(a == z for a, z in zip(hashes, hashes[1:])), 'adjacent repeat')
    require(info['phase_errors'] == ([79, 80] if key == 'slip' else []), 'phase control changed')
    reread = independent(path, rows, info['letters'])
    report = dict(sha256=sha(path), bytes=path.stat().st_size, profile=b['route'],
                  decoded_sequence_sha256=sha256(b''.join(hashes)).hexdigest(),
                  outcome=outcome(b, rows), native_chroma=reread, **info)
    return report, hashes, images, rows


def interventions(b):
    """Encode different versions of the first cut's second picture."""
    base = draw(37, b)
    yield 'original', 'pass', base
    for label, x, y in [('rose', 620, 540), ('jade', 1300, 540), ('tip', 281, 518)]:
        for action in ('cover', 'notch', 'duplicate'):
            pic = base.copy()
            if action == 'duplicate':
                pic.paste(pic.crop((x-29, y-29, x+29, y+29)), (1530, 759))
            else:
                r = 33 if action == 'cover' else 5
                ImageDraw.Draw(pic).rectangle((x-r, y-r, x+r, y+r), '#122134')
            yield action+'_'+label, 'unknown: '+label, pic
    pic = base.copy()
    for a, z in ((620, 1300), (1300, 620)):
        pic.paste(base.crop((a-27, 513, a+27, 567)), (z-27, 513))
    yield 'exchange_pins', 'unknown:', pic
    for label, x, y, result in [('on_cut', 281, 540, 'unknown: uncertain ray'),
                                ('near_cut', 281, 537, 'unknown: uncertain ray'),
                                ('near_pin', 440, 520, 'unknown: near button'),
                                ('long_chord', 150, 412, 'unknown: sampling bound'),
                                ('radial_slip', 289, 518, 'phase_errors')]:
        pic = base.copy()
        ImageDraw.Draw(pic).rectangle((250, 487, 312, 549), '#152e48')
        pic.paste(base.crop((253, 490, 309, 546)), (x-28, y-28))
        yield label, result, pic
    pic = base.copy()
    ImageDraw.Draw(pic).ellipse((1500, 770, 1530, 800), '#fffbf4')
    yield 'loose_white_glint', 'pass', pic


def strip(b, rows, tmp):
    out = tmp/'strip.mp4'
    vf = 'scale=out_color_matrix=bt709:out_range=tv,setsar=1,format=yuv420p'
    cmd = media_command('-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s:v', '1920x1080', '-r', 60,
                        '-i', '-', '-vf', vf, '-c:v', 'libx264', '-threads', 2, '-preset',
                        'veryfast', '-crf', 16, *TAGS, *TIME, out)
    labels, results = [], {}
    with sp.Popen(cmd, stdin=sp.PIPE) as proc:
        try:
            for label, expected, pic in interventions(b):
                labels.append((label, expected))
                proc.stdin.write(pic.tobytes())
        finally:
            proc.stdin.close()
        require(proc.wait() == 0, 'failed to encode the intervention strip')
    for (label, expected), rgb in zip(labels, frames(out, len(labels)), strict=True):
        changed = rows.copy()
        changed[37] = gate.measure(37, b, rgb)
        verdict = outcome(b, changed)
        require(verdict.startswith(expected), f'{label}: wanted {expected}, got {verdict}')
        results[label] = verdict
    return dict(frame=37, results=results, sha256=sha(out))


def transfer(b, source, tmp):
    out = tmp/(source.stem+'-transfer.mp4')
    sp.run(media_command('-i', source, '-c:v', 'libx264', '-threads', 2, '-preset', 'veryfast',
                         '-crf', 24, *TAGS, *TIME, out), check=True)
    inspect_streams(b, out)
    rows = [gate.measure(f, b, rgb) for f, rgb in enumerate(frames(out))]
    gaps = {name: [r.frame for r in rows if getattr(r, name) is None]
            for name in ('rose', 'jade', 'tip')}
    return dict(sha256=sha(out), outcome=outcome(b, rows), missing=gaps)


def try_file(b, path, tmp, expected):
    try:
        verify(b, path, tmp/(path.stem+'-'+b['route']+'.jpg'))
    except ValueError as exc:
        require(str(exc) == expected, f'wrong reason: {exc}')
        return str(exc)
    require(expected == 'pass', 'unexpected approval')
    return 'pass'


def board(path, data):
    """The proof shows decoded pictures, not artists' predictions of shuttle positions."""
    img = Image.new('RGB', (1600, 1440), '#0f1e34')
    p = ImageDraw.Draw(img)
    white, gold, mint, peach = '#fff7e2', '#ffcf7f', '#83e7c0', '#ff9e9a'
    def label(x, y, text, size=26, colour=white):
        p.text((x, y), text, fill=colour, font=ImageFont.load_default(size=size))
    def view(key, f, x, y, rect=None):
        pic = data[key][2][f]
        if rect is not None:
            pic = pic.crop(rect)
        img.paste(pic.resize((736, 414) if not rect else (190, 218),
                             Image.Resampling.LANCZOS), (x, y))
    label(42, 23, 'Silverloop    /    Zero net turns, two routes', 52)
    label(44, 99, 'Rose = A     Jade = B     Upper case: clockwise     Lower case: counterclockwise', 27, gold)
    for x, key, heading, colour in [(44, 'original', 'Interleave', mint), (820, 'exchange', 'Undo', peach)]:
        label(x, 166, heading+'     /     F110', 31, colour)
        view(key, 110, x, 222)
        row = data[key][0]
        label(x, 664, 'Crossings    '+'   '.join(row['letters']), 32, colour)
        label(x, 722, 'After cancellation: '+(row['reduced'] or 'empty'), 27)
        label(x, 766, 'Net turns: rose 0, jade 0', 27)
    p.line((44, 846, 1556, 846), '#4d6677', 2)
    label(44, 881, 'The order can be right and a step can still run backwards.', 36, gold)
    for k, key, title, colour in [(44, 'original', 'On time', mint), (820, 'slip', 'Two frames exchanged', peach)]:
        label(k, 962, title, 29, colour)
        for j in (0, 1):
            x = k+j*233
            label(x, 1015, 'F'+str(79+j), 25)
            view(key, 79+j, x, 1060, (883, 338, 1073, 556))
        row = data[key][0]
        label(k+452, 1092, 'Shot peak error', 25)
        label(k+452, 1144, f"{row['worst_phase']['px']:.2f} px", 40, colour)
        label(k+452, 1202, 'Route: '+row['letters'], 25)
    label(44, 1349, 'The two edits reuse the original pictures. Nothing is added or removed.', 27, white)
    img.save(path, quality=90, subsampling=0)


def main():
    b = load('silverloop')
    require(b['route'] == 'interleave', 'restore the interleaved route')
    undo = checked(dict(b, route='undo'))
    root = ROOT/'build/silverloop'
    audit('silverloop', ROOT/'build', True)
    with tempfile.TemporaryDirectory(dir=root) as work, ThreadPoolExecutor(3) as pool:
        tmp = Path(work)
        src = root/'silverloop.mp4'
        paths = dict(original=src, undo=tmp/'undo.mp4', **{k: tmp/(k+'.mp4') for k in EDITS})
        jobs = [pool.submit(render, undo, paths['undo'])]
        for k, parts in EDITS.items():
            jobs.append(pool.submit(sp.run, media_command('-i', src, *gate.permute(parts),
                                                         *TIME, paths[k]), check=True))
        for job in jobs:
            job.result()
        print('Reading all five files in RGB and native chroma.', flush=True)
        jobs = {k: pool.submit(scan, v, undo if k in ('undo', 'nested') else b, k)
                for k, v in paths.items()}
        data = {k: job.result() for k, job in jobs.items()}
        original = data['original']
        changes = {}
        for k, parts in EDITS.items():
            index = [f for lo, hi in parts for f in range(lo, hi)]
            require(sorted(index) == list(range(293)), 'not a permutation')
            source = original[1]
            hashes = data[k][1]
            require([source[f] for f in index] == hashes, 'a decoded picture changed')
            changes[k] = dict(identical_rgb_at_remapped_index=len(index),
                              same_endpoints=source[0] == hashes[0] and source[-1] == hashes[-1],
                              changed_at_original_index=sum(a != z for a, z in zip(source, hashes)),
                              source_intervals_half_open=parts)
        require(original[0]['outcome'] == data['undo'][0]['outcome'] == 'pass', 'bad reference')
        board(tmp/'comparison.jpg', data)
        print('Checking alternate briefs, isolated damage and re-encodes.', flush=True)
        reread = {label: pool.submit(try_file, plan, paths[k], tmp, expected)
                  for label, plan, k, expected in [
                      ('undo', undo, 'undo', 'pass'),
                      ('undo_under_original', b, 'undo', 'pattern empty not ABab'),
                      ('original_under_undo', undo, 'original', 'pattern ABab not empty'),
                      ('exchange_under_original', b, 'exchange', 'pattern empty not ABab'),
                      ('exchange_under_undo', undo, 'exchange', 'pass'),
                      ('nested_under_undo', undo, 'nested', 'visits ABba not AaBb'),
                      ('slip', b, 'slip', 'phase_errors F79 (count: 2)')]}
        transfers = {k: pool.submit(transfer, plan, paths[k], tmp)
                     for k, plan in [('original', b), ('undo', undo)]}
        isolated = strip(b, original[3], tmp)
        results = {k: job.result() for k, job in reread.items()}
        copies = {k: job.result() for k, job in transfers.items()}
        result = dict(case='silverloop', proof_sha256=sha(root/'proof.json'),
                      comparison_sha256=sha(tmp/'comparison.jpg'), deliveries={k: v[0] for k, v in data.items()},
                      endpoint_rgb_sha256=[original[1][f].hex() for f in (0, 292)],
                      permutations=changes, rechecked=results, isolated=isolated, crf24=copies)
        audit('silverloop', ROOT/'build', True)
        write_receipt(tmp/'paired.json', result)
        for name in ('undo.mp4', 'exchange.mp4', 'nested.mp4', 'slip.mp4',
                     'comparison.jpg', 'paired.json'):
            (tmp/name).replace(root/name)
    print('Silverloop: two approved routes, three exact picture permutations challenged.')


if __name__ == '__main__':
    main()
