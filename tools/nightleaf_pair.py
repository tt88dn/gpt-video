"""Nightleaf controls. No renderer calls in the measurement or swap paths."""
import hashlib
from pathlib import Path
import subprocess as sp
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from lab.__main__ import audit, write_receipt
from lab.cases.nightleaf import (H, LIMITS, W, X, Y, analyse, backend, mutate,
                                 observe, summarize)
from lab.challenges import challenge
from lab.core import ROOT, checked, load, media_command, render, require, sha
from lab.quality import inspect_streams, verify

EDIT = list(range(101, 106))
WINDOW = list(range(100, 107))
CONTROLS = {
    'swap': ('leak F101:', EDIT),
    'eye': ('pupil F103:', [103]),
    'loss': ('loss F103:', [103]),
    'leak': ('leak F167:', [167]),
    'edge': ('unknown: unreadable forest edge F103', [103]),
    'rim': ('unknown: interrupted or ambiguous cutout F103', [103]),
    'veil': ('unknown: unsupported or obscured ink F103', [103]),
}


def scan(b, path, keep):
    """Do not early-exit on a failure: hash and measure the whole sequence."""
    inspect_streams(b, path)
    stamps, probes, shots, boxes, unknown = [], [], {}, [], {}
    cmd = media_command('-i', path, '-pix_fmt', 'rgb24', '-fps_mode', 'passthrough',
                        '-f', 'rawvideo', '-')
    with sp.Popen(cmd, stdout=sp.PIPE) as sub:
        try:
            for f in range(b['frames']):
                raw = sub.stdout.read(1920*1080*3)
                require(len(raw) == 1920*1080*3, f'short decode F{f}')
                stamps.append(hashlib.sha256(raw).digest())
                rgb = np.frombuffer(raw, np.uint8).reshape(1080, 1920, 3)
                if f in keep:
                    shots[f] = rgb
                try:
                    probe, mask = observe(f, rgb)
                except ValueError as exc:
                    require(str(exc).startswith('unknown:'), str(exc))
                    unknown[f] = str(exc)
                else:
                    probes.append(probe)
                    boxes.append(backend().boundingRect(mask))
            require(not sub.stdout.read(1) and sub.wait() == 0, 'bad decode')
        finally:
            if sub.poll() is None:
                sub.kill()
    require(len(set(stamps)) == len(stamps), 'repeated RGB frame')
    row = dict(media_sha256=sha(path), unique_rgb_frames=len(stamps))
    if unknown:
        row.update(status='unknown', unknown_frames=list(unknown),
                   reason=next(iter(unknown.values())))
        return row, stamps, shots, None, None
    p = np.asarray(probes)
    try:
        summarize(b, p)
        row['status'] = 'pass'
    except ValueError as exc:
        require(not str(exc).startswith('unknown:'), str(exc))
        row.update(status='reject', reason=str(exc))
    errors = analyse(b, p)
    row.update(misses={k: np.flatnonzero(v > LIMITS[k]).tolist() for k, v in errors.items()},
               maxima={k: round(float(v.max()), 6) for k, v in errors.items()})
    return row, stamps, shots, p, boxes


def paired_trace(p, q):
    # Geometry, silhouette moments and all non-error counts are shared.
    cols = ['edge_x', 'upper_x', 'upper_y', 'upper_r', 'lower_x', 'lower_y', 'lower_r',
            'core', 'possible', 'nominal', 'area', 'm10', 'm01', 'left_eye', 'right_eye']
    errors = ['leak', 'loss', 'left_miss', 'right_miss']
    rows = []
    for a, z in zip(p, q, strict=True):
        rows.append(np.round(a[:7], 3).tolist() + a[9:17].astype(int).tolist()
                    + a[[7, 8, 17, 18]].astype(int).tolist()
                    + z[[7, 8, 17, 18]].astype(int).tolist())
    return dict(columns=cols+['good_'+k for k in errors]+['swap_'+k for k in errors],
                convention='Rows by frame from F0. Fits rounded to 0.001 screen px. '
                           'Counts in pixels. Moments use the ROI origin. No centroid at zero area.',
                roi_xywh=[X, Y, W, H], rows=rows)


def isolate(row, p, q, before, after, boxes, others):
    expected = {k: EDIT if k in ('leak', 'loss', 'pupil') else [] for k in LIMITS}
    require(row['misses'] == expected, 'wrong failure interval')
    require(np.array_equal(p[:, :7], q[:, :7]) and np.array_equal(p[:, 9:17], q[:, 9:17])
            and boxes == others, 'geometry, box, area or first moments changed')
    require((q[EDIT, 7:9] == 2*72**2).all(), 'not two complete wrong patches per side')
    squares = np.zeros((1080, 1920), bool)
    for x in (836, 1012):
        for y in (374, 562):
            squares[y:y+72, x:x+72] = True
    details = []
    for f in EDIT:
        require(np.array_equal(np.any(before[f] != after[f], axis=2), squares),
                f'wrong RGB support F{f}')
        a, z = (observe(f, shot[f])[1] for shot in (before, after))
        require(np.array_equal(a != z, squares[Y:Y+H, X:X+W]), f'not an ink swap F{f}')
        centroid = np.round(p[f, 13:15]/p[f, 12]+[X, Y], 4).tolist()
        details.append(dict(frame=f, area=int(p[f, 12]), centroid_xy=centroid,
                            bbox_xywh_in_roi=boxes[f], changed_rgb=int(squares.sum())))
    row.update(equal_edge_and_two_circles=len(p), equal_silhouette_boxes=len(p),
               equal_area_m10_m01=len(p), changed_outside_squares_px=0, same_for_both=details)


def compare(path, before, after, spots, report):
    paper, ink, red, teal = '#fff0cb', '#242044', '#a6253e', '#036553'
    page = Image.new('RGB', (1584, 1152), paper)
    pen = ImageDraw.Draw(page)

    def label(x, y, text, size, color=ink):
        pen.text((x, y), text, font=ImageFont.load_default(size=size), fill=color,
                 stroke_width=int(size > 40), stroke_fill=color, anchor='lt')

    def paste(rgb, x, y, width, height):
        page.paste(Image.fromarray(rgb).resize((width, height), Image.Resampling.LANCZOS), (x, y))

    label(40, 31, 'Nightleaf   /   Which side of the paper?', 48)
    same = report['swap']['same_for_both'][2]
    x, y = same['centroid_xy']
    label(41, 106, f'F103    Both images: {same["area"]:,} warm pixels. Same centre ({x:.2f}, {y:.2f}).', 30)
    for i, (title, rgb, color) in enumerate([
            ('F0   /   Printed owl', before[0], ink),
            ('F103   /   Correct reveal', before[103], teal),
            ('F103   /   Swapped ink', after[103], red)]):
        left = 40 + i*508
        label(left, 176, title, 28, color)
        paste(rgb[232:736, 708:1212], left, 222, 488, 488)
    loss = int(report['swap']['maxima']['loss'])
    label(40, 744, f'F101 to F105    {loss:,} pixels vanish from the windows. Just as many appear on the hill.', 28)
    for j, (title, crop, color) in enumerate([
            ('Exposed eye', before[103][324:496, 786:958], teal),
            ('Wrong pupil', spots['eye'][324:496, 786:958], red),
            ('Broken rim', spots['rim'][324:496, 786:958], red),
            ('Full cover', before[167][324:496, 786:958], teal),
            ('Ink leak', spots['leak'][324:496, 786:958], red)]):
        left = 40 + j*306
        paste(crop, left, 814, 276, 276)
        label(left, 1106, title, 24, color)
    page.save(path, quality=93, subsampling=0)


def reject(b, path, tmp, why):
    try:
        verify(b, path, tmp/'unexpected.jpg')
    except ValueError as exc:
        require(str(exc).startswith(why), f'wrong rejection: {exc}')
        return str(exc)
    raise ValueError('unexpected pass')


def run(folder):
    audit('nightleaf', ROOT/'build', True)
    b = load('nightleaf')
    video = folder/'nightleaf.mp4'
    first, hashes, before, p, boxes = scan(b, video, [0, 167]+WINDOW)
    require(first['status'] == 'pass', 'bad baseline')
    report = dict(frame_index_origin=0, radius=b['radius'], original=first, limits=LIMITS)
    spots = {}
    with tempfile.TemporaryDirectory(dir=folder) as work:
        tmp = Path(work)
        for mode, (why, edits) in CONTROLS.items():
            path = tmp/(mode+'.mp4')
            sp.run(media_command('-i', video, *mutate(b, mode), '-video_track_timescale', '60000',
                                 '-movie_timescale', '60000', path), check=True)
            row, stamps, shots, q, others = scan(b, path, edits)
            changes = [i for i, (a, z) in enumerate(zip(hashes, stamps, strict=True)) if a != z]
            require(changes == edits, f'{mode}: wrong RGB changes: {changes}')
            row['changed_frames'] = changes
            require(row.get('reason', '').startswith(why), str(row))
            if mode == 'swap':
                isolate(row, p, q, before, shots, boxes, others)
                report['trace'] = paired_trace(p, q)
                after = shots
            elif mode == 'eye':
                require(np.array_equal(p[:, :17], q[:, :17]) and boxes == others,
                        'not a pupil-only control')
                row['unchanged_silhouette_counts_and_moments'] = True
            elif mode in ('loss', 'leak'):
                require(row['misses'][mode] == edits and row['maxima'][mode] == 144,
                        f'{mode}: wrong patch')
            else:
                require(row['unknown_frames'] == edits, str(row))
            if mode in ('eye', 'rim', 'leak'):
                spots[mode] = shots[edits[0]]
            report[mode] = row
            print('Nightleaf:', mode, row['reason'], flush=True)
        compare(tmp/'comparison.jpg', before, after, spots, report)
        other = checked(dict(b, radius=78 if b['radius'] == 62 else 62))
        alternate = tmp/'alternate.mp4'
        render(other, alternate)
        good = verify(other, alternate, tmp/'alternate.jpg')
        report['alternate'] = dict(media_sha256=sha(alternate),
                                   measurements=good['picture']['measurements'],
                                   rejected_under_original=reject(b, alternate, tmp, 'radius_px F0:'),
                                   negative_control=challenge(other, alternate))
        report['comparison_sha256'] = sha(tmp/'comparison.jpg')
        report['alternate_sheet_sha256'] = sha(tmp/'alternate.jpg')
        write_receipt(tmp/'paired.json', report)
        audit('nightleaf', ROOT/'build', True)
        require(sha(video) == first['media_sha256'], 'master changed')
        for name in ('alternate.jpg', 'comparison.jpg', 'paired.json'):
            (tmp/name).replace(folder/name)
    print('Nightleaf: paired controls and alternate approved', flush=True)


if __name__ == '__main__':
    run(ROOT/'build/nightleaf')
