"""Can all the attacks line up even when both tracks drop the same six frames?"""
import json
from pathlib import Path
import subprocess as sp
import tempfile
import zlib

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from lab.__main__ import audit, write_receipt
from lab.cases.afterbeat import CENTRES, contacts, doubles, flashes, lamps, measure, mute
from lab.core import ROOT, SPF, load, media_command, require, sha
from lab.quality import inspect_streams
from lab.sound.afterbeat import check_attacks, check_audio


def damage(src, out, hits):
    # Take each unlit lens from the decoded opening frame. Retain the motion of the
    # striker and spring. The second audio encode can leave a little AAC pre-echo.
    lanes = sorted({hit['lane'] for hit in hits})
    labels = ''.join(f'[still{i}]' for i in lanes)
    graph = ['[0:v]split[base][intro]', f'[intro]trim=end_frame=1,split={len(lanes)}{labels}']
    base = 'base'
    for lane in lanes:
        x = CENTRES[lane][0] - 120
        windows = '+'.join(f"between(n,{h['frame']+4},{h['frame']+9})"
                           for h in hits if h['lane'] == lane)
        graph.append(f'[still{lane}]crop=240:92:{x}:764[off{lane}]')
        graph.append(f"[{base}][off{lane}]overlay={x}:764:enable='{windows}'[mix{lane}]")
        base = f'mix{lane}'
    sp.run(media_command('-i', src, '-filter_complex_threads', 3, '-filter_complex', ';'.join(graph),
                         '-map', f'[{base}]', '-map', '0:a', '-af', mute(hits),
                         '-c:v', 'libx264', '-threads', 3, '-preset', 'veryfast', '-qp', 0,
                         '-c:a', 'aac', '-b:a', '256k', '-video_track_timescale', 60000,
                         '-movie_timescale', 60000, out), check=True)


def trace(b, path, windows, capture):
    """Decode the entire file. Do not stop reading lamps after the first error."""
    inspect_streams(b, path)
    data = sp.check_output(media_command('-i', path, '-map', '0:a', '-f', 'f32le', '-'))
    pcm = np.frombuffer(data, '<f4').reshape(-1, 2)
    attacks = check_attacks(b, pcm)
    try:
        check_audio(b, pcm)
        audio_error = None
    except ValueError as exc:
        audio_error = str(exc)
    cmd = media_command('-i', path, '-map', '0:v', '-pix_fmt', 'rgb24',
                        '-fps_mode', 'passthrough', '-f', 'rawvideo', '-')
    states, other_pixels, errors, struck = [], [], [], []
    with sp.Popen(cmd, stdout=sp.PIPE) as proc:
        try:
            for f in range(b['frames']):
                raw = proc.stdout.read(1920 * 1080 * 3)
                require(len(raw) == 1920*1080*3, f'incomplete picture at F{f}')
                rgb = np.frombuffer(raw, np.uint8).reshape(1080, 1920, 3)
                states.append(lamps(rgb))
                struck.extend((f, lane) for lane in contacts(rgb))
                if f == capture:
                    still = Image.fromarray(rgb)
                try:
                    measure(f, b, rgb)
                except ValueError as exc:
                    errors.append(str(exc))
                # Mask only the deliberately edited lens plus four pixels for chroma upsampling.
                if f in windows:
                    x = CENTRES[windows[f]][0]
                    rgb = rgb.copy()
                    rgb[760:860, x-124:x+124] = 0
                other_pixels.append(zlib.crc32(rgb))
            require(not proc.stdout.read(1) and proc.wait() == 0, 'bad video length')
        finally:
            if proc.poll() is None:
                proc.kill()
    require(flashes(states) == struck == [(n['frame'], n['lane']) for n in b['notes']],
            'control changed a flash onset or a physical contact')
    return dict(states=states, strikes=len(struck), checksums=other_pixels, still=still, attacks=attacks, pcm=pcm,
                audio_error=audio_error, errors=errors)


def collapse_stereo(b, src, out):
    """The stream still advertises two channels after both are replaced by their mean."""
    graph = 'pan=stereo|FL=0.5*FL+0.5*FR|FR=0.5*FL+0.5*FR'
    sp.run(media_command('-i', src, '-c:v', 'copy', '-af', graph, '-c:a', 'aac', '-b:a',
                         '256k', '-video_track_timescale', 60000, '-movie_timescale', 60000, out),
           check=True)
    inspect_streams(b, out)
    raw = sp.check_output(media_command('-i', out, '-map', '0:a', '-f', 'f32le', '-'))
    pcm = np.frombuffer(raw, '<f4').reshape(-1, 2)
    matched = check_attacks(b, pcm)
    try:
        check_audio(b, pcm)
    except ValueError as exc:
        require(str(exc).startswith('stereo mismatch'), f'unrelated dual-mono failure: {exc}')
        return dict(audio=matched, rejected=str(exc), media_sha256=sha(out))
    raise ValueError('collapsed stereo accepted')


def level(pcm):
    return np.sqrt(np.mean(pcm.astype(float).reshape(-1, SPF, 2)**2, axis=(1, 2)))


def compare(good, bad, windows):
    require(not good['errors'] and not good['audio_error'], 'reference failed on fresh decode')
    require(good['checksums'] == bad['checksums'], 'picture changed outside lens crop')
    first = min(windows)
    require((bad['audio_error'] or '').startswith(
            f'body mismatch at F{first} (lane {windows[first]}, age 4)'), 'wrong audio rejection')
    changed = [(f, lane, a, b) for f, pair in enumerate(zip(good['states'], bad['states']))
               for lane, (a, b) in enumerate(zip(*pair)) if a != b]
    require(changed == [(f, lane, 'body', 'off') for f, lane in windows.items()]
            and len(bad['errors']) == len(windows), 'wrong lamp rejection set')
    a, b = level(good['pcm']), level(bad['pcm'])
    # Count only large drops in audible frames, allowing AAC leakage near an edit.
    lost = np.flatnonzero((a >= .003) & (b < .35 * a)).tolist()
    require(lost == list(windows), 'wrong sound rejection set')
    return dict(reference_audio=good['attacks'], damaged_audio=bad['attacks'],
                matching_lamp_starts=len(flashes(bad['states'])), matching_felt_hits=bad['strikes'],
                lamp_rejection=bad['errors'][0], audio_rejection=bad['audio_error'],
                lost_lamp_body_frames=len(changed), lost_sound_body_frames=len(lost),
                largest_remaining_rms_fraction=round(float(max(b[lost]/a[lost])), 6),
                unchanged_outside_lens_frames=len(good['checksums']))


def card(rows, hit, path):
    """Matched decoded crops and full-scale stereo waveforms, never synthesized plots."""
    f, lane = hit['frame'], hit['lane']
    x = CENTRES[lane][0]
    canvas = Image.new('RGB', (1360, 1330), '#101935')
    pen = ImageDraw.Draw(canvas)
    cream, dim = '#fff1d9', '#b6c6de'

    def label(x, y, word, size=25, colour=cream, anchor='lt'):
        pen.text((x, y), word, font=ImageFont.load_default(size=size), fill=colour, anchor=anchor)

    label(40, 31, 'AFTERBEAT    /    Two strikes, one stale release', 40)
    label(1320, 40, '60 fps   /   48 kHz', 23, dim, 'rt')
    label(40, 99, f'Pad {lane+1} fires at F{f-6} and F{f}. The old timer expires at F{f+4}. '
                  f'The new hit owns the lamp and sound until F{f+10}.', 24, dim)
    for i, (row, title, accent) in enumerate(zip(
            rows, ['A    /    Correct release', 'B    /    Interrupted by the first hit'],
            ['#74ead8', '#ff9872'])):
        top = 170 + 555*i
        label(40, top, title, 31, accent)
        label(1320, top+6, f"F{f+4}   /   {row['attacks']['attacks']} audio attacks, "
              f"{len(flashes(row['states']))} light attacks", 23, dim, 'rt')
        # The complete performer on the left, with the same crop in both rows.
        tile = row['still'].crop((x-208, 28, x+208, 988)).resize((208, 480), Image.Resampling.LANCZOS)
        canvas.paste(tile, (40, top+50))
        lens = row['still'].crop((x-154, 753, x+154, 867))
        canvas.paste(lens, (297, top+64))
        delta = row['pcm'][(f+4)*SPF:(f+10)*SPF].astype(float)
        rms = np.mean(delta**2)**.5
        label(636, top+90, f"Lens: {'LIT' if row['states'][f+4][lane] == 'body' else 'OFF'}", 31, accent)
        label(636, top+138, f'Tail RMS: {rms:.6f}    /    frames {f+4} to {f+9}', 23, dim)
        # Twenty frames at identical gain. Both channels contribute to each vertical envelope.
        signal = row['pcm'][(f-8)*SPF:(f+12)*SPF].reshape(1000, -1)
        a, y = 308, top+330
        pen.rectangle((a, y-122, a+999, y+122), fill='#0a1027')
        pen.rectangle((a+600, y-122, a+899, y+122), fill='#342b45')
        pen.line((a, y, a+999, y), '#56647b')
        for j, val in enumerate(signal):
            pen.line((a+j, y-130*float(val.max()), a+j, y-130*float(val.min())), accent)
        for k, name in [(2, 'Hit 1'), (8, 'Hit 2'), (12, 'Old timer'), (18, 'Release')]:
            xx = a + k*50
            pen.line((xx, y-122, xx, y+122), cream, 1)
            label(xx, y+139, f'{name}   F{f-8+k}', 20, anchor='mt')
    label(40, 1285, 'Shaded interval: six frames (100 ms). Both rows use the same waveform scale and decoded MP4 samples.', 23, dim)
    canvas.save(path, quality=93, subsampling=0)


def run(folder):
    b = load('afterbeat')
    audit('afterbeat', folder.parent, media=True)
    hits = doubles(b)
    windows = {hit['frame']+k: hit['lane'] for hit in hits for k in range(4, 10)}
    hit = hits[len(hits)//2]
    src, out, sheet = (folder/name for name in ('afterbeat.mp4', 'stale.mp4', 'comparison.jpg'))
    proof = json.loads((folder/'proof.json').read_text())
    with tempfile.TemporaryDirectory(dir=folder) as scratch:
        damaged = Path(scratch)/'stale.mp4'
        damage(src, damaged, hits)
        rows = [trace(b, p, windows, hit['frame']+4) for p in (src, damaged)]
        summary = compare(*rows, windows)
        summary['dual_mono'] = collapse_stereo(b, src, Path(scratch)/'mono.mp4')
        require(sha(src) == proof['media_sha256'], 'source changed during comparison')
        card(rows, hit, sheet)
        damaged.replace(out)
    return dict(**summary, original_sha256=sha(src), damaged_sha256=sha(out),
                comparison_sha256=sha(sheet), comparison_frame=hit['frame']+4,
                lost_ranges_inclusive=[[n['frame']+4, n['frame']+9] for n in hits])


if __name__ == '__main__':
    base = ROOT/'build/afterbeat'
    paired = run(base)
    write_receipt(base/'paired.json', paired)
    print(json.dumps(paired, indent=2, allow_nan=False))
