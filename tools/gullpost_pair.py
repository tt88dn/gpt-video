"""Render a second clock, then compare the two decoded crossings at three seconds."""
import json
from math import dist
from pathlib import Path
import subprocess as sp
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from lab.__main__ import audit, write_receipt
from lab.cases.gullpost import inspect_path, measure, project, reference
from lab.core import ROOT, checked, load, media_command, render, require, sha
from lab.quality import verify


def trace(b, path):
    # Read actual centres again so that the comparison cannot come from a
    # theoretical position exported by the animation code.
    command = media_command('-i', path, '-map', '0:v:0', '-pix_fmt', 'rgb24',
                            '-fps_mode', 'passthrough', '-f', 'rawvideo', '-')
    points, still = [], None
    with sp.Popen(command, stdout=sp.PIPE) as process:
        try:
            for i in range(b['frames']):
                raw = process.stdout.read(1920*1080*3)
                require(len(raw) == 1920*1080*3, f'partial frame at F{i}')
                rgb = np.frombuffer(raw, np.uint8).reshape(1080, 1920, 3)
                points.append(measure(i, b, rgb))
                if i == 180:
                    still = Image.fromarray(rgb)
            require(not process.stdout.read(1) and process.wait() == 0, 'decode length mismatch')
        finally:
            if process.poll() is None:
                process.kill()
    observed, _, _, _ = inspect_path(b, points)
    return points, observed, still


def comparison(images, positions, length, out):
    card = Image.new('RGB', (1152, 1470), '#0a2031')
    pen = ImageDraw.Draw(card)

    def title(x, y, text, size, color='#ffebc4'):
        pen.text((x, y), text, font=ImageFont.load_default(size=size), fill=color)

    title(32, 19, 'GULLPOST    /    Where is the letter?', 36)
    title(881, 25, 'F180    /    3.00 s', 26, '#fbbd58')
    for i, (image, along, mode, color) in enumerate(zip(
            images, positions, ['A   /   BY DISTANCE', 'B   /   EQUAL TIME PER LEG'],
            ['#8be1c3', '#ffb86b'])):
        top = 78+i*689
        card.paste(image.resize((1088, 612), Image.Resampling.LANCZOS), (32, top))
        title(32, top+16+612, mode, 25, color)
        title(525, top+16+612, f'{along:.1f} of {length:.1f} px     /     {100*along/length:.1f}% of the route', 25)
    card.save(out, quality=92, subsampling=0)


def lateral_control(b, source, temp):
    # At F180 the tangent runs almost diagonally. A 6 px right, 6 px up
    # displacement changes the cross-track error without spoiling the clock.
    shifted = temp/'lateral.mp4'
    graph = (r'[0:v]split=2[base][copy];[copy]crop=120:120:902:490[seal];'
             r'[base][seal]overlay=908:484:enable=eq(n\,180)')
    sp.run(media_command('-i', source, '-filter_complex_threads', '3', '-filter_complex', graph,
                         '-c:v', 'libx264', '-preset', 'veryfast', '-threads', '3', '-qp', '0',
                         '-video_track_timescale', '60000', '-movie_timescale', '60000', shifted),
           check=True)
    try:
        verify(b, shifted, temp/'lateral.jpg')
    except ValueError as exc:
        reason = str(exc)
        require(reason.startswith('off route at F180:'), f'wrong rejection: {exc}')
    else:
        raise ValueError('lateral slip accepted')
    raw = sp.check_output(media_command('-i', shifted, '-vf', r'select=eq(n\,180)',
                                        '-frames:v', '1', '-pix_fmt', 'rgb24', '-f', 'rawvideo', '-'))
    rgb = np.frombuffer(raw, np.uint8).reshape(1080, 1920, 3)
    along, side = project(measure(180, b, rgb))
    delta = abs(along-reference()[-1][-1]*180/359)
    require(delta < 1.2 and side > 8, 'lateral control did not isolate geometry')
    return dict(rejected=reason, sha256=sha(shifted), phase_error_px=round(float(delta), 4),
                lateral_error_px=round(side, 4))


def run(folder):
    b = load('gullpost')
    require(b['timing'] == 'distance', 'restore the distance brief before comparing')
    audit('gullpost', folder.parent, media=True)
    original, second = folder/'gullpost.mp4', folder/'bells.mp4'
    reviewed = json.loads((folder/'proof.json').read_text())
    alternate = checked(dict(b, timing='bells'))
    render(alternate, second)
    digest = sha(second)
    with tempfile.TemporaryDirectory(dir=folder) as scratch:
        temp = Path(scratch)
        valid = verify(alternate, second, temp/'alternate.jpg')
        sideways = lateral_control(b, original, temp)
        try:
            verify(b, second, temp/'wrong.jpg')
        except ValueError as exc:
            reason = str(exc)
            require(reason.startswith('route phase mismatch at F'), f'wrong rejection: {exc}')
        else:
            raise ValueError('equal-time control matched a distance crossing')

    pos_a, a, still_a = trace(b, original)
    pos_b, c, still_b = trace(b, second)
    require(sha(original) == reviewed['media_sha256'] and sha(second) == digest,
            'a file changed during comparison')
    endpoints = [dist(pos_a[index], pos_b[index]) for index in (0, -1)]
    require(max(endpoints) < 1, 'start or end changed between clocks')
    gap = abs(a-c)
    total = reviewed['picture']['measurements']['route_px']
    filename = folder/'comparison.jpg'
    comparison([still_a, still_b], [a[180], c[180]], total, filename)
    return dict(original_sha256=sha(original), bells_sha256=digest,
                comparison_sha256=sha(filename), bells_as_distance=reason,
                bells_as_bells=valid['picture'], observed_endpoint_difference_px=endpoints,
                lateral_control=sideways,
                max_observed_gap_px=round(float(gap.max()), 4), max_gap_frame=int(gap.argmax()),
                comparison_frame=180, measured_distance_at_frame_px=round(float(a[180]), 4),
                measured_bells_at_frame_px=round(float(c[180]), 4),
                comparison_gap_px=round(float(gap[180]), 4))


if __name__ == '__main__':
    base = ROOT/'build/gullpost'
    result = run(base)
    write_receipt(base/'paired.json', result)
    print(json.dumps(result, sort_keys=True, indent=2, allow_nan=False))
