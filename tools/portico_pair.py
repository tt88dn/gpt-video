"""Verify the flattened control byte-for-byte and replay it under a mural brief."""
import json
from pathlib import Path
import subprocess as sp
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from lab.challenges import damage
from lab.core import ROOT, checked, load, media_command, require, sha
from lab.quality import verify


def compare_pan(source, control, count):
    """Check each decoded Y, U and V sample against a cyclic shift of source F0."""
    size = 1920*1080
    first = sp.check_output(media_command('-i', source, '-frames:v', '1', '-pix_fmt', 'yuv420p',
                                          '-f', 'rawvideo', '-'))
    require(len(first) == size*3//2, 'missing source first frame')
    reference = np.frombuffer(first, dtype=np.uint8)
    command = media_command('-i', control, '-pix_fmt', 'yuv420p', '-fps_mode', 'passthrough',
                            '-f', 'rawvideo', '-')
    with sp.Popen(command, stdout=sp.PIPE) as proc:
        try:
            for f in range(count):
                frame = proc.stdout.read(len(first))
                require(len(frame) == len(first), 'short pan')
                pixels = np.frombuffer(frame, dtype=np.uint8)
                # U and V have half the resolution; stack their rows.
                for section, w, d in [(slice(size), 1920, 2*f), (slice(size, None), 960, f)]:
                    wrapped = np.roll(reference[section].reshape(-1, w), -d, axis=1)
                    require(np.array_equal(wrapped.ravel(), pixels[section]),
                            f'non-rigid shift at F{f}')
            require(not proc.stdout.read(1) and proc.wait() == 0, 'pan length mismatch')
        finally:
            if proc.poll() is None:
                proc.kill()
    return count*len(first)


def rejection(b, path, tmp, prefix):
    try:
        verify(b, path, tmp/'rejected.jpg')
    except ValueError as exc:
        require(str(exc).startswith(prefix), f'unexpected error: {exc}')
        return str(exc)
    raise ValueError('defect accepted')


def plate(original, flat, out):
    page = Image.new('RGB', (1200, 1104), '#0d2031')
    pen = ImageDraw.Draw(page)

    def caption(x, y, words, size, ink='#ffe5b9'):
        pen.text((x, y), words, font=ImageFont.load_default(size=size), fill=ink)

    caption(36, 20, 'PORTICO   /   Same track, different depth', 35)
    caption(945, 29, 'F157   /   2.62 s', 23, '#ffbb6f')
    for i, path in enumerate([original, flat]):
        raw = sp.check_output(media_command('-i', path, '-vf', r'select=eq(n\,157)',
                                            '-frames:v', '1', '-pix_fmt', 'rgb24',
                                            '-f', 'rawvideo', '-'))
        image = Image.frombytes('RGB', (1920, 1080), raw)
        y = 85+i*505
        page.paste(image.crop((190, 160, 1694, 720)).resize((1128, 420),
                                                            Image.Resampling.LANCZOS), (36, y))
        if i == 0:
            caption(36, y+432, '4:1   /   LOGGIA', 26, '#83f0c0')
            caption(316, y+433, 'The pier hides the red lens. The clock stays to the right.', 24)
        else:
            caption(36, y+432, '1:1   /   MURAL', 26, '#ffad76')
            caption(316, y+433, 'Both landmarks slide together. The lens never disappears.', 24)
    page.save(out, quality=91, subsampling=0)


def run(folder):
    b = load('portico')
    require(b['depth_ratio'] == 4, 'restore the loggia before comparing the pair')
    mural = checked(dict(b, depth_ratio=1))
    source, sheet = folder/'portico.mp4', folder/'comparison.jpg'
    with tempfile.TemporaryDirectory(dir=folder) as work:
        tmp = Path(work)
        original = verify(b, source, tmp/'original.jpg')
        control = tmp/'pan.mp4'
        _, why = damage(b, source, control)
        digest = sha(control)
        reason = rejection(b, control, tmp, why)
        result = verify(mural, control, tmp/'mural.jpg')
        samples = compare_pan(source, control, b['frames'])
        require(sha(control) == digest, 'flat file replaced between tests')
        # Challenge compositing order even when both travel paths are correct.
        leak = tmp/'leak.mp4'
        sp.run(media_command('-i', source, '-vf',
                             r'drawbox=x=786:y=442:w=28:h=28:color=0xff3322:t=fill:enable=eq(n\,157)',
                             '-c:v', 'libx264', '-preset', 'veryfast', '-threads', '3', '-qp', '0',
                             '-video_track_timescale', '60000', '-movie_timescale', '60000', leak),
               check=True)
        leak_reason = rejection(b, leak, tmp, 'harbour light occlusion mismatch at F157:')
        plate(source, control, sheet)
        return dict(original_sha256=sha(source), original=original['picture'],
                    flat_sha256=digest, flat_as_loggia=reason, flat_as_mural=result['picture'],
                    cyclic_shift_yuv_samples_matched=samples, comparison_sha256=sha(sheet),
                    occlusion_leak_sha256=sha(leak), occlusion_leak_rejected=leak_reason)


if __name__ == '__main__':
    print(json.dumps(run(ROOT/'build/portico'), indent=2, sort_keys=True, allow_nan=False))
