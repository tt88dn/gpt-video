"""Test a pitch error hidden by the fan's rim, axis and outer opening."""
import hashlib
from pathlib import Path
import subprocess as sp
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from lab.__main__ import audit, write_receipt
from lab.cases.fanlight import LIMITS, errors, geometry, measure, mutate, summarize
from lab.challenges import challenge
from lab.core import ROOT, checked, load, media_command, render, require, sha
from lab.quality import inspect_streams, verify

EDIT = list(range(148, 153))
WINDOW = list(range(147, 154))


def scan(b, video):
    inspect_streams(b, video)
    values, hashes, frames, missing = [], [], {}, {}
    cmd = media_command('-i', video, '-pix_fmt', 'rgb24', '-fps_mode', 'passthrough', '-f', 'rawvideo', '-')
    with sp.Popen(cmd, stdout=sp.PIPE) as decoder:
        try:
            for f in range(b['frames']):
                raw = decoder.stdout.read(1920*1080*3)
                require(len(raw) == 1920*1080*3, f'incomplete F{f}')
                hashes.append(hashlib.sha256(raw).digest())
                rgb = np.frombuffer(raw, np.uint8).reshape(1080, 1920, 3)
                if f in WINDOW or f == 0:
                    frames[f] = rgb
                try:
                    values.append(measure(f, b, rgb))
                except ValueError as exc:
                    require(str(exc).startswith('unknown:'), str(exc))
                    missing[f] = str(exc)
            require(not decoder.stdout.read(1) and decoder.wait() == 0, 'decode failed')
        finally:
            if decoder.poll() is None:
                decoder.kill()
    require(len(set(hashes)) == len(hashes), 'repeated picture')
    row = dict(media_sha256=sha(video), distinct_frames=len(set(hashes)),
               first_rgb_sha256=hashes[0].hex(), last_rgb_sha256=hashes[-1].hex())
    if missing:
        row.update(status='unknown', unknown_frames=list(missing), reason=next(iter(missing.values())))
        return row, hashes, frames, None
    p = np.asarray(values)
    err = errors(b, p)
    row.update(misses={k: np.flatnonzero(v > LIMITS[k]).tolist() for k, v in err.items()},
               maxima={k: round(float(v.max()), 6) for k, v in err.items()})
    try:
        summarize(b, p)
        row.update(status='pass')
    except ValueError as exc:
        require(not str(exc).startswith('unknown:'), str(exc))
        row.update(status='reject', reason=str(exc))
    return row, hashes, frames, p


def isolate(row, before, after, old, new):
    expected = {k: [] for k in LIMITS}
    for k in ('sector_deg', 'local_deg'):
        expected[k] = EDIT
    for k in ('sector_step_deg', 'local_step_deg', 'tip_step_px'):
        expected[k] = [148, 153]
    require(row['misses'] == expected, str(row['misses']))
    for f in EDIT:
        image = before[f].copy()
        shift = 4*(150-f)
        for src, dst in [(858+shift, 898+shift), (1024+shift, 984+shift)]:
            image[152:190, src:src+38] = before[f][148:186, dst:dst+38]
            image[148:186, dst:dst+38] = before[f][152:190, src:src+38]
        require(np.array_equal(image, after[f]), f'edit outside paired tiles F{f}')
    changed = np.any(old != new, axis=-1)
    require(np.flatnonzero(changed.any(axis=1)).tolist() == EDIT
            and np.all(changed[EDIT, 7:9]) and changed.sum() == 10, 'wrong stones moved')
    diff = new[EDIT, 7:9]-old[EDIT, 7:9]
    require(np.max(abs(diff-[[40, -4], [-40, -4]])) < 1e-8, 'tile centres moved unexpectedly')
    g, h = geometry(old), geometry(new)
    dr = float(np.max(abs(g['radius']-h['radius'])))
    dm = float(np.max(abs(g['mean']-h['mean'])))
    require(np.array_equal(g['opening'], h['opening']) and dr < .45 and dm < .001,
            'the envelope changed')
    bad = abs(g['sector']-h['sector']) > LIMITS['sector_deg']
    require(bad.sum() == 15 and np.all(bad[EDIT, 4:7]), 'wrong sectors')
    row.update(unchanged_tip_positions=int((~changed[:, 2:]).sum()), identical_openings=len(old),
               identical_pivots=len(old), identical_leaves=len(old), changed_tip_indices=[5, 6],
               changed_sector_indices=[4, 5, 6], exact_rgb_tile_permutations=len(EDIT),
               max_radius_change_px=round(dr, 6), max_mean_change_deg=round(dm, 6),
               window=WINDOW, original_centre_deg=g['sector'][WINDOW, 5].round(6).tolist(),
               pinched_centre_deg=h['sector'][WINDOW, 5].round(6).tolist())


def compare(path, before, after, row, cover, join):
    page = Image.new('RGB', (1520, 1116), '#211937')
    pen = ImageDraw.Draw(page)
    milk, cyan, rose = '#ffefcb', '#7ee8e8', '#ffaf8d'

    def label(x, y, s, size, c=milk):
        pen.text((x, y), s, anchor='lt', font=ImageFont.load_default(size=size), fill=c,
                 stroke_width=int(size >= 40), stroke_fill=c)

    def tile(rgb, x, y, w, h):
        page.paste(Image.fromarray(rgb).resize((w, h), Image.Resampling.LANCZOS), (x, y))

    label(40, 36, 'Fanlight   /   Between the outer ribs', 50)
    label(40, 113, 'The two stones above the sun move inwards. All twelve still sit on the arc.', 30)
    for i, (rgb, verdict, shade, key) in enumerate(((before, 'PASS', cyan, 'original'),
                                                   (after, 'FAIL', rose, 'pinched'))):
        x = 40+i*480
        angle = row[key+'_centre_deg'][3]
        label(x, 184, f'{verdict}     F150     {angle:.2f} deg', 30, shade)
        tile(rgb[150][92:356, 768:1152], x, 241, 456, 314)
    label(1000, 184, 'Full opening    /    F150', 29)
    tile(before[150], 1000, 241, 480, 270)
    label(1000, 530, 'Both outer tips match exactly.', 24, cyan)
    label(40, 606, 'Altered middle sector    /    F153 recovers the spacing, but the incoming step still fails.', 28)
    for j, f in enumerate(WINDOW):
        x = 40+207*j
        tile(after[f][108:235, 815:1105], x, 664, 198, 87)
        label(x+5, 771, f'F{f}   {row["pinched_centre_deg"][j]:.2f} deg', 21, rose if f in EDIT else cyan)
    label(40, 866, 'UNKNOWN', 30, rose)
    label(40, 924, 'Twelve separate stones', 24)
    label(40, 961, 'must be visible.', 24)
    for x, rgb, caption in [(373, cover[112:222, 804:1116], 'F150   /   One covered'),
                            (945, join[174:284, 804:1116], 'F0   /   Two joined')]:
        tile(rgb, x, 841, 534, 188)
        label(x, 1053, caption, 23)
    page.save(path, quality=94, subsampling=0)


def reject(b, path, folder, prefix):
    try:
        verify(b, path, folder/'unexpected.jpg')
    except ValueError as exc:
        require(str(exc).startswith(prefix), f'wrong rejection: {exc}')
        return str(exc)
    raise ValueError('unexpected pass')


def run(folder):
    audit('fanlight', ROOT/'build', True)
    b = load('fanlight')
    video = folder/'fanlight.mp4'
    original, hashes, before, old = scan(b, video)
    require(original['status'] == 'pass', 'invalid input')
    result = dict(frame_index_origin=0, rib_index_origin=0, limits=LIMITS, original=original)
    with tempfile.TemporaryDirectory(dir=folder) as work:
        tmp = Path(work)
        for mode, expected, why in [('pinch', EDIT, 'sector_deg F148:'),
                                    ('cover', [150], 'unknown: tips F150'),
                                    ('join', [0], 'unknown: tips F0')]:
            path = tmp/(mode+'.mp4')
            sp.run(media_command('-i', video, *mutate(mode), '-video_track_timescale', '60000',
                                 '-movie_timescale', '60000', path), check=True)
            row, stamps, shots, probes = scan(b, path)
            changed = [f for f, (a, z) in enumerate(zip(hashes, stamps, strict=True)) if a != z]
            require(changed == expected, f'{mode}: {changed}')
            row.update(changed_frames=changed)
            require(row.get('reason', '').startswith(why), str(row))
            if mode == 'pinch':
                isolate(row, before, shots, old, probes)
                altered = shots
            else:
                require(reject(b, path, tmp, why) == row['reason'], mode)
                require(row['unknown_frames'] == expected, str(row))
                if mode == 'cover':
                    cover = shots[150]
                else:
                    join = shots[0]
            result[mode] = row
            print('Fanlight:', mode, row['reason'], flush=True)
        compare(tmp/'comparison.jpg', before, altered, result['pinch'], cover, join)
        other = checked(dict(b, spacing='paired' if b['spacing'] == 'even' else 'even'))
        alt = tmp/'alternate.mp4'
        render(other, alt)
        good = verify(other, alt, tmp/'alternate.jpg')
        result['alternate'] = dict(media_sha256=sha(alt), measurements=good['picture']['measurements'],
                                   rejected_under_original=reject(b, alt, tmp, 'sector_deg F0:'),
                                   negative_control=challenge(other, alt))
        result['comparison_sha256'] = sha(tmp/'comparison.jpg')
        result['alternate_sheet_sha256'] = sha(tmp/'alternate.jpg')
        write_receipt(tmp/'paired.json', result)
        audit('fanlight', ROOT/'build', True)
        require(sha(video) == original['media_sha256'], 'master changed')
        for name in ('alternate.jpg', 'comparison.jpg', 'paired.json'):
            (tmp/name).replace(folder/name)


if __name__ == '__main__':
    run(ROOT/'build/fanlight')
