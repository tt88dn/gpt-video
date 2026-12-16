"""Inkfall: compare two equal-area silhouettes, a wrong gap and unresolved evidence."""
import hashlib
from pathlib import Path
import subprocess as sp
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from lab.__main__ import audit, write_receipt
from lab.cases.inkfall import LIMITS, LEFT, errors, mutate, read, summarize
from lab.challenges import challenge
from lab.core import ROOT, checked, load, media_command, render, require, sha
from lab.quality import inspect_streams, verify


def scan(b, video):
    inspect_streams(b, video)
    r = b['release']
    probes, stamps, shots, missing = [], [], {}, {}
    cmd = media_command('-i', video, '-pix_fmt', 'rgb24', '-fps_mode', 'passthrough', '-f', 'rawvideo', '-')
    with sp.Popen(cmd, stdout=sp.PIPE) as stream:
        try:
            for f in range(b['frames']):
                raw = stream.stdout.read(1920*1080*3)
                require(len(raw) == 1920*1080*3, f'incomplete decode F{f}')
                stamp = hashlib.sha256(raw).digest()
                require(not stamps or stamp != stamps[-1], f'repeat F{f}')
                stamps.append(stamp)
                rgb = np.frombuffer(raw, np.uint8).reshape(1080, 1920, 3)
                if r-1 <= f <= r+5:
                    shots[f] = rgb
                try:
                    probes.append(read(f, rgb)[0])
                except ValueError as exc:
                    require(str(exc).startswith('unknown:'), str(exc))
                    missing[f] = str(exc)
            require(not stream.stdout.read(1) and stream.wait() == 0, 'decode failed')
        finally:
            if stream.poll() is None:
                stream.kill()
    row = dict(media_sha256=sha(video), frames=len(stamps), adjacent_matches=0,
               first_rgb_sha256=stamps[0].hex(), last_rgb_sha256=stamps[-1].hex())
    if missing:
        row.update(status='unknown', unknown_frames=list(missing), reason=next(iter(missing.values())))
        return row, stamps, shots, None
    values = errors(b, probes)
    row.update(misses={k: np.flatnonzero(v > LIMITS[k]).tolist() for k, v in values.items()},
               maxima={k: round(float(v.max()), 6) for k, v in values.items()})
    try:
        summarize(b, probes)
        row['status'] = 'pass'
    except ValueError as exc:
        require(not str(exc).startswith('unknown:'), str(exc))
        row.update(status='reject', reason=str(exc))
    return row, stamps, shots, np.asarray(probes)


def isolate(r, row, base, changed, before, after):
    frames = list(range(r, r+5))
    expected = {k: frames if k in ('bodies', 'gap_px', 'neck_px') else [] for k in LIMITS}
    require(row['misses'] == expected, str(row['misses']))
    keep = [0, 1, 2, 3, 6, 8, 9, 10, 11]
    require(np.array_equal(base[:, keep], changed[:, keep]), 'area, anchors or bounds changed')
    edits = np.zeros((1080, 1920), np.int8)
    edits[382:398, 956:964] = 1
    edits[458:474, 928:936] = -1
    for f in frames:
        require(np.array_equal((before[f] != after[f]).any(axis=2), edits != 0),
                f'RGB intervention escaped the two rectangles F{f}')
        _, old = read(f, before[f])
        q, new = read(f, after[f])
        delta = (new > 0).astype(np.int8) - (old > 0)
        require(np.array_equal(delta, edits[int(q[9]):918, LEFT:1135]),
                f'two edits did not exactly compensate F{f}')
    def series(p):
        return {name: p[r-1:r+6, i].astype(int).tolist()
                for i, name in [(4, 'bodies'), (5, 'gap_px'), (6, 'area_px2'), (7, 'neck_px')]}
    row.update(identical_areas=len(base), identical_bounds=len(base), identical_lip_glint_pairs=len(base),
               pixels_per_frame_added=int((edits > 0).sum()), pixels_per_frame_removed=int((edits < 0).sum()),
               exact_rgb_interventions=len(frames), window=list(range(r-1, r+6)),
               original=series(base), thread=series(changed),
               first_detached=int(np.flatnonzero(changed[:, 4] == 2)[0]))


def comparison(path, r, before, after, observed):
    page = Image.new('RGB', (1544, 1110), '#10253e')
    pen = ImageDraw.Draw(page)
    milk, mint, gold = '#fff8d9', '#77ebdd', '#ffb16c'

    def label(x, y, s, size, col=milk):
        pen.text((x, y), s, font=ImageFont.load_default(size=size), anchor='lt', fill=col,
                 stroke_width=int(size >= 40), stroke_fill=col)

    def paste(rgb, xy, wh):
        page.paste(Image.fromarray(rgb).resize(wh, Image.Resampling.LANCZOS), xy)

    label(42, 38, 'Inkfall   /   The last thread', 52)
    label(42, 115, 'Find the gap below the glass tip. The pale fleck inside the second drop hides the area change.', 29)
    f = r+2
    for i, (frames, caption, c) in enumerate([(before, 'PASS   /   Air gap', mint), (after, 'FAIL   /   Ink bridge', gold)]):
        x = 42+i*480
        label(x, 182, f'{caption}    F{f}', 29, c)
        paste(frames[f][270:600, 810:1110], (x, 232), (450, 495))
        text = '2 bodies   /   16 px of air' if not i else '1 body   /   8 px wide thread'
        label(x, 750, text, 26, c)
    label(1002, 182, 'Same frame, full scene', 29)
    paste(before[f], (1002, 232), (500, 281))
    label(1002, 552, 'What still matches?', 31, mint)
    label(1002, 616, f'{int(observed[f, 6]):,} ink pixels in each crop', 27)
    label(1002, 659, 'Outer bounds, lip and blue glint', 27)
    label(1002, 704, '128 pixels added, 128 removed', 27)
    label(42, 835, f'The altered clip   /   First clear gap at F{r+5}, five frames late at 60 fps.', 30)
    for i, k in enumerate(range(r-1, r+6)):
        x = 42+210*i
        paste(after[k][357:423, 905:1015], (x, 897), (198, 119))
        label(x+65, 1040, f'F{k}', 25, gold if r <= k < r+5 else mint)
    page.save(path, quality=94, subsampling=0)


def require_rejection(b, path, sheet, prefix):
    try:
        verify(b, path, sheet)
    except ValueError as exc:
        require(str(exc).startswith(prefix), f'wrong failure {exc} (expected {prefix})')
        return str(exc)
    raise ValueError('unexpected pass')


def run(folder):
    audit('inkfall', ROOT/'build', True)
    b = load('inkfall')
    r = b['release']
    video = folder/'inkfall.mp4'
    original, stamps, before, base = scan(b, video)
    require(original['status'] == 'pass', 'bad original')
    report = dict(frame_index_origin=0, limits=LIMITS, original=original)
    with tempfile.TemporaryDirectory(dir=folder) as work:
        tmp = Path(work)
        missing = tmp/'unexpected.jpg'
        for mode, prefix in [('thread', f'bodies F{r}:'), ('longtip', f'gap_px F{r+2}:'),
                             ('sliver', f'unknown: neck F{r+2}'), ('veil', f'unknown: paper F{r+2}'),
                             ('glint', f'unknown: glint F{r+2}')]:
            path = tmp/(mode+'.mp4')
            sp.run(media_command('-i', video, *mutate(b, mode), '-video_track_timescale', '60000',
                                 '-movie_timescale', '60000', path), check=True)
            row, other, after, edited = scan(b, path)
            changes = [i for i, (a, z) in enumerate(zip(stamps, other, strict=True)) if a != z]
            require(changes == (list(range(r, r+5)) if mode == 'thread' else [r+2]), str(changes))
            require(row.get('reason', '').startswith(prefix), str(row))
            row['changed_frames'] = changes
            if mode == 'thread':
                isolate(r, row, base, edited, before, after)
                comparison(tmp/'comparison.jpg', r, before, after, base)
            else:
                require_rejection(b, path, missing, prefix)
                if mode == 'longtip':
                    expected = {key: [r+2] if key == 'gap_px' else [] for key in LIMITS}
                    require(row['misses'] == expected, str(row))
                    row.update(gap_px=int(edited[r+2, 5]), bodies=int(edited[r+2, 4]))
                else:
                    require(row.get('unknown_frames') == [r+2], str(row))
            report[mode] = row
            print('Inkfall:', mode, row['reason'], flush=True)
        alt = checked(dict(b, release=316-r))
        alternate = tmp/'alternate.mp4'
        render(alt, alternate)
        good = verify(alt, alternate, tmp/'alternate.jpg')
        rejected = challenge(alt, alternate)
        wrong = require_rejection(b, alternate, missing, 'bodies F150:')
        report['alternate'] = dict(release=alt['release'], media_sha256=sha(alternate),
                                   measurements=good['picture']['measurements'],
                                   negative_control=rejected, rejected_under_original=wrong)
        report['comparison_sha256'] = sha(tmp/'comparison.jpg')
        report['alternate_sheet_sha256'] = sha(tmp/'alternate.jpg')
        write_receipt(tmp/'paired.json', report)
        audit('inkfall', ROOT/'build', True)
        require(sha(video) == original['media_sha256'], 'master changed')
        for item in ('comparison.jpg', 'alternate.jpg', 'paired.json'):
            (tmp/item).replace(folder/item)


if __name__ == '__main__':
    run(ROOT/'build/inkfall')
