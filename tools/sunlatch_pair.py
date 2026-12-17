"""Match both control laws, single-part substitutions and a hidden excursion in H.264."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from math import atan2, degrees
from pathlib import Path
import subprocess as sp
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from lab.__main__ import audit, write_receipt
from lab.cases import sunlatch as gate
from lab.challenges import damage
from lab.core import ROOT, checked, load, media_command, render, require, sha
from lab.quality import inspect_streams, verify
from lab.scenes.sunlatch import draw

TAGS = ['-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709',
        '-color_trc', 'bt709', '-color_range', 'tv', '-video_track_timescale', '60000',
        '-movie_timescale', '60000']
SWITCH = [8, 80, 152, 224]
ROOF = [848, 70, 964, 452]
BOLT = [310, 714, 312, 112]


def frames(path, count=288, planar=False):
    size = 1920*1080*3//(2 if planar else 1)
    command = media_command('-threads', 2, '-i', path, '-pix_fmt', 'yuv420p' if planar else 'rgb24',
                            '-fps_mode', 'passthrough', '-f', 'rawvideo', '-')
    with sp.Popen(command, stdout=sp.PIPE) as p:
        try:
            for f in range(count):
                data = p.stdout.read(size)
                require(len(data) == size, f'incomplete sample F{f}')
                rgb = np.frombuffer(data, np.uint8)
                yield rgb if planar else rgb.reshape(1080, 1920, 3)
            require(not p.stdout.read(1) and p.wait() == 0, 'incorrect sample count')
        finally:
            if p.poll() is None:
                p.kill()


def direct(path, rows, b):
    """An independent YUV pass: chroma centroids, luma spans and last-extreme lookup."""
    n = 1920*1080
    angles, positions = [], []
    for f, data in enumerate(frames(path, planar=True)):
        y = data[:n].reshape(1080, 1920)
        u, v = data[n:].reshape(2, 540, 960)
        U, V = u[126:349, 89:377], v[126:349, 89:377]
        def point(mask):
            j, i = np.nonzero(mask)
            require(i.size > 125 and np.ptp(i) < 30 and np.ptp(j) < 30, f'chroma mark F{f}')
            return np.array([i.mean(), j.mean()])
        hub = point((V > 199) & (U > 104))
        def azimuth(mask):
            dx, dy = point(mask)-hub
            return degrees(atan2(dx, -dy))
        readings = [azimuth((U > 183) & (V < 133)), azimuth((V < 53) & (U > 135)),
                    azimuth((U < 48) & (V > 133) & (V < 161))]
        angles.append(readings)
        left, right = [np.median(y[760:780, x-10:x+10]) for x in (367, 565)]
        require(min(left, right) < 100 < 175 < max(left, right)
                and bool(right > left) == rows[f].latch, f'bolt luma F{f}')
        bright = (y[344:510, 1016:1644] > 219).sum(axis=1) > 610
        lip = np.flatnonzero(bright)+344
        require(9 <= lip.size <= 12 and np.diff(lip).max() == 1, f'white lip F{f}')
        # The dark rose sill has high Cr even when a coloured rail touches it.
        lower = np.flatnonzero(((v[241:262, 508:822] > 153) &
                               (u[241:262, 508:822] > 128)).sum(axis=1) > 300)
        require(lower.size >= 4, f'fixed sill F{f}')
        positions.append(int((lower[0]+241)*2-lip[-1]-1))
    deviation = np.max(abs(np.asarray(angles)-np.asarray([r[2:5] for r in rows])), axis=0)
    require(max(deviation) < .45, 'angle disagreement')
    require(positions == [r.opening for r in rows], 'luma height disagreement')
    pointer, low, high = np.asarray(angles).T
    if b['controller'] == 'midpoint':
        low = high = (low+high)/2
    last_open = np.maximum.accumulate(np.where(pointer > high, np.arange(288), -1))
    last_close = np.maximum.accumulate(np.where(pointer < low, np.arange(288), -1))
    states = last_open > last_close
    positions_ref = np.convolve(states, np.convolve([3]*6, [1]*7))[:288]
    return dict(max_delta_needle_low_high_deg=deviation.tolist(), frames=len(rows),
                latch_misses=np.flatnonzero(states != [r.latch for r in rows]).tolist(),
                roof_misses=np.flatnonzero(positions_ref != positions).tolist())


def scan(path, b, cross):
    inspect_streams(b, path)
    rows, pictures, digests, dial = [], {}, [], []
    for f, rgb in enumerate(frames(path)):
        rows.append(gate.measure(f, b, rgb))
        digests.append(sha256(rgb).digest())
        dial.append(sha256(rgb[254:702, 174:758].tobytes()).digest())
        if f in (0, 19, 26, 52, 68, 91, 287):
            pictures[f] = rgb.copy()
    info = gate.assess(b, rows)
    require(not any(info['unknown'].values()), f'lost evidence in {path.name}: {info["unknown"]}')
    native = direct(path, rows, b)
    require(native['latch_misses'] == info['errors']['latch']
            and native['roof_misses'] == info['errors']['opening_px'], 'different history')
    visits = {str(f): dict(angle_deg=rows[f].needle, latch=rows[f].latch, opening=rows[f].opening)
              for f in (19, 26, 52, 68, 91)}
    report = dict(sha256=sha(path), bytes=path.stat().st_size, visits=visits,
                  independent_yuv=native, **info)
    if cross:
        gate.summarize(cross, rows)
        report['also_passes'] = cross['controller']
    return report, rows, pictures, digests, dial


def mutate(source, out, vf, extra=None):
    sources = ['-i', source]
    if extra:
        sources += ['-i', extra]
    sp.run(media_command(*sources, '-filter_complex', vf, '-c:v', 'libx264', '-threads', 2,
                         '-preset', 'veryfast', '-qp', 0, *TAGS, out), check=True)


def substitute(source, other, out):
    """Only replace the two pieces of the picture when they should diverge."""
    def windows(n):
        return '+'.join(f'between(n,{a},{a+n-1})' for a in SWITCH)
    vf = ("[1:v]split[a][b];[a]crop=964:452:848:70[roof];[b]crop=312:112:310:714[bolt];"
          f"[0:v][roof]overlay=848:70:enable='{windows(23)}'[house];"
          f"[house][bolt]overlay=310:714:enable='{windows(12)}'")
    mutate(source, out, vf, other)


def late(source, out):
    vf = ("[0:v]split[base][seed];[seed]trim=start_frame=25:end_frame=26,"
          "setpts=PTS-STARTPTS,crop=964:452:848:70[old];"
          "[base][old]overlay=848:70:enable='eq(n,26)'")
    mutate(source, out, vf)


def local(base, change, f, box):
    changed = [k for k in range(288) if base[3][k] != change[3][k]]
    require(changed == [f], 'unexpected changed frames')
    x, y, w, h = box
    mask = np.any(base[2][f] != change[2][f], axis=2)
    count = int(mask.sum())
    require(count and mask[y:y+h, x:x+w].sum() == count, 'changed pixel outside crop')
    change[0]['diff'] = dict(changed_rgb_frames=changed, pixels=count, box_xywh=box,
                             retained_pixels=int(mask.size-count))


def reject(b, path, tmp, reason):
    try:
        verify(b, path, tmp/(path.stem+'-reject.jpg'))
    except ValueError as exc:
        require(str(exc).startswith(reason), f'unexpected failure: {exc}')
        return str(exc)
    raise ValueError('unexpected approval: '+path.stem)


def exposures(b):
    """Independent rendered pictures dropped back into a complete observation record."""
    yield 'intact', 19, 'pass', draw(19, b)
    yield 'early', 19, 'latch', draw(19, b, latch=True)
    yield 'late_lift', 26, 'opening_px', draw(26, b, height=63)
    yield 'moved_needle', 19, 'needle_deg', draw(19, b, angle=34)
    yield 'moved_upper', 19, 'stops_deg', draw(19, b, stops=(-30, 26))
    yield 'moved_lower', 91, 'stops_deg', draw(91, b, stops=(-26, 30))
    for name, f, a in [('upper', 19, 30), ('lower', 91, -30), ('near', 19, 29.75)]:
        yield name+'_edge', f, 'unknown: history', draw(f, b, angle=a)
    for key, f, x, y, r in [('pivot', 0, 466, 612, 12), ('lower', 91, 313, 347, 9),
                             ('upper', 19, 619, 347, 9), ('pointer', 68, 581, 404, 8),
                             ('shaft', 68, 530, 496, 10), ('latch', 68, 565, 770, 9),
                             ('crown', 68, 1330, 155, 9), ('white_edge', 68, 1315, 374, 5),
                             ('air', 68, 1233, 410, 3), ('sill', 68, 1432, 510, 6)]:
        img = draw(f, b)
        ImageDraw.Draw(img).rectangle((x-r, y-r, x+r, y+r), '#132e42')
        yield 'cover_'+key, f, 'unknown:', img
    for label, f, x, y, r, tx, ty in [
            ('pivot', 68, 466, 612, 28, 347, 556), ('bolt', 68, 565, 770, 37, 367, 770),
            ('needle', 68, 581, 404, 23, 374, 448), ('low', 68, 313, 347, 22, 262, 458),
            ('high', 68, 619, 347, 22, 682, 489), ('crown', 68, 1330, 155, 24, 1444, 250)]:
        img = draw(f, b)
        img.paste(img.crop((x-r, y-r, x+r, y+r)), (tx-r, ty-r))
        yield 'duplicate_'+label, f, 'unknown:', img


def isolated(b, rows, tmp):
    out = tmp/'strip.mp4'
    vf = ('scale=out_color_matrix=bt709:out_range=tv,setsar=1,format=yuv420p,'
          'setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709')
    command = media_command('-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s:v', '1920x1080',
                            '-r', 60, '-i', 'pipe:0', '-vf', vf, '-c:v', 'libx264',
                            '-threads', 3, '-preset', 'veryfast', '-crf', 16, *TAGS, out)
    names = []
    with sp.Popen(command, stdin=sp.PIPE) as p:
        try:
            for key, f, reason, img in exposures(b):
                names.append((key, f, reason))
                p.stdin.write(img.tobytes())
        finally:
            p.stdin.close()
        require(p.wait() == 0, 'cannot encode strip')
    results = {}
    for (key, f, reason), rgb in zip(names, frames(out, len(names)), strict=True):
        trial = rows.copy()
        trial[f] = gate.measure(f, b, rgb)
        actual = 'pass'
        try:
            gate.summarize(b, trial)
        except ValueError as exc:
            actual = str(exc)
        require(actual.startswith(reason), f'{key} expected {reason}, got {actual}')
        results[key] = dict(frame=f, outcome=actual)
    return dict(sha256=sha(out), results=results)


def mask_run(b, path, tmp, base, name, start, end, box):
    x, y, w, h = box
    out = tmp/(name+'.mp4')
    mutate(path, out, f"drawbox={x}:{y}:{w}:{h}:black:fill:enable='between(n,{start},{end})'")
    rows, changed = [], []
    for f, rgb in enumerate(frames(out)):
        rows.append(gate.measure(f, b, rgb))
        if sha256(rgb).digest() != base[3][f]:
            changed.append(f)
    require(changed == list(range(start, end+1)), 'mask escaped the declared time')
    info = gate.assess(b, rows)
    require(not any(info['errors'].values()), 'a mask should not fabricate a contradiction')
    why = reject(b, out, tmp, 'unknown:')
    unknown = {k: gate.spans([f in v for f in range(288)])
               for k, v in info['unknown'].items() if v}
    if name == 'excursion':
        require(unknown == {'needle': [(20, 67)], 'history': [(20, 91)], 'travel': [(20, 102)]},
                f'lost uncertainty after a hidden high: {unknown}')
    if name == 'stop':
        require(unknown == {'lower': [(80, 80)], 'history': [(80, 91)], 'travel': [(80, 102)]},
                f'used a hidden stop: {unknown}')
    if name == 'sill':
        require(unknown == {'opening': [(68, 68)]}, 'roof cannot replace a hidden sill')
    return dict(sha256=sha(out), changed_rgb_interval=[start, end], box_xywh=box,
                rejection=why, unknown_intervals=unknown)


def transfer(b, path, tmp):
    out = tmp/(path.stem+'-transfer.mp4')
    sp.run(media_command('-i', path, '-c:v', 'libx264', '-threads', 3, '-preset', 'veryfast',
                         '-crf', 24, *TAGS, out), check=True)
    inspect_streams(b, out)
    rows = [gate.measure(f, b, rgb) for f, rgb in enumerate(frames(out))]
    info = gate.assess(b, rows)
    result = 'pass'
    try:
        gate.summarize(b, rows)
    except ValueError as exc:
        result = str(exc)
    return dict(sha256=sha(out), outcome=result,
                unknown={k: v for k, v in info['unknown'].items() if v},
                errors={k: v for k, v in info['errors'].items() if v})


def board(out, pairs):
    bg, deep, pale = '#102c39', '#193f4d', '#fff3c9'
    mint, gold, coral = '#89e7bf', '#ffd26d', '#ff9680'
    canvas = Image.new('RGB', (1600, 1580), bg)
    p = ImageDraw.Draw(canvas)
    def text(x, y, s, size, colour=pale, anchor='la'):
        p.text((x, y), s, fill=colour, anchor=anchor, font=ImageFont.load_default(size=size))
    def crop(k, frame, rect, size, x, y):
        photo = Image.fromarray(pairs[k][2][frame]).crop(rect)
        canvas.paste(photo.resize(size, Image.Resampling.LANCZOS), (x, y))
    text(54, 32, 'Sunlatch    /    One reading, two roof heights', 48)
    text(56, 102, 'The dial reads +29 degrees both times. Which stop did the pointer visit last?', 28, mint)
    for x, f, caption in [(50, 19, 'F19    /    On the way up'), (818, 68, 'F68    /    On the way down')]:
        text(x, 173, caption, 31, gold)
        for i, (label, k) in enumerate([('Two stops', 'latch'), ('Midpoint switch', 'switch')]):
            y = 228+442*i
            p.rounded_rectangle((x, y, x+730, y+409), radius=18, fill=deep)
            crop(k, f, (60, 50, 1860, 975), (700, 360), x+15, y+10)
            row = pairs[k][1][f]
            text(x+18, y+377, label, 22)
            text(x+708, y+377, f'{"Open" if row.latch else "Closed"}    /    {row.opening} px',
                 22, coral if i and f == 19 else mint, 'ra')
    text(53, 1114, 'Each bolt is open for 144 of 288 frames. They disagree on 48.', 33)
    text(54, 1171, 'Each roof reaches full lift for 122 frames. The heights differ on 92 frames.', 25, mint)
    for x, file, f, title, rect, labels in [
            (50, 'lag', 26, 'F26    /    A late roof', (1138, 289, 1522, 529), ('81 px', '63 px')),
            (818, 'bolt', 52, 'F52    /    A bolt slips back', (274, 650, 658, 890), ('Open', 'Closed'))]:
        p.rounded_rectangle((x, 1240, x+730, 1540), radius=16, fill=deep)
        text(x+20, 1257, title, 27, gold)
        for j, k in enumerate(('latch', file)):
            left = x+25+j*350
            crop(k, f, rect, (318, 198), left, 1296)
            text(left+159, 1504, labels[j], 22, coral if j else mint, 'ma')
    canvas.resize((1440, 1422), Image.Resampling.LANCZOS).save(out, quality=88, subsampling=0)


def main():
    b = load('sunlatch')
    require(b['controller'] == 'two-stop', 'restore the two-stop controller')
    alt = checked(dict(b, controller='midpoint'))
    root = ROOT/'build/sunlatch'
    audit('sunlatch', ROOT/'build', True)
    with tempfile.TemporaryDirectory(dir=root) as work:
        tmp = Path(work)
        paths = {k: tmp/(k+'.mp4') for k in ('switch', 'bolt', 'lag')}
        paths['latch'] = root/'sunlatch.mp4'
        mid = tmp/'independent.mp4'
        with ThreadPoolExecutor(3) as pool:
            switched = pool.submit(render, alt, mid)
            dropped = pool.submit(damage, b, paths['latch'], paths['bolt'])
            late(paths['latch'], paths['lag'])
            _, why = dropped.result()
            switched.result()
        substitute(paths['latch'], mid, paths['switch'])
        print('Four deliveries ready. Reading the output in RGB and YUV.', flush=True)
        pairs = {}
        with ThreadPoolExecutor(3) as pool:
            jobs = {k: pool.submit(scan, path, b, alt if k == 'switch' else None)
                    for k, path in paths.items()}
            for k, job in jobs.items():
                pairs[k] = job.result()
                print('Measured '+k, flush=True)
        base, other = pairs['latch'], pairs['switch']
        gate.summarize(b, base[1])
        reports = {k: v[0] for k, v in pairs.items()}
        mismatch = [f for u in SWITCH for f in range(u, u+12)]
        travel = [f for u in SWITCH for f in range(u, u+23)]
        require([i for i in range(288) if base[3][i] != other[3][i]] == travel
                and base[4] == other[4], 'switch edits changed the input or the wrong frames')
        require(base[0]['open_frames'] == other[0]['open_frames'] == 144
                and base[0]['integrated_height_px_frames'] == other[0]['integrated_height_px_frames'] == 18144
                and sorted(r.opening for r in base[1]) == sorted(r.opening for r in other[1]),
                'incorrect total dwell')
        require(base[1][19].latch is False and base[1][68].latch is True and
                abs(base[1][19].needle-base[1][68].needle) < .2, 'same-reading pair lost')
        for k, expected in [('switch', dict(latch=mismatch, opening_px=travel)),
                            ('lag', dict(opening_px=[26], local_drive=[26])),
                            ('bolt', dict(latch=[52], local_drive=list(range(52, 64))))]:
            got = {name: v for name, v in reports[k]['errors'].items() if v}
            require(got == expected, f'unexpected {k} evidence: {got}')
        local(base, pairs['lag'], 26, ROOF)
        local(base, pairs['bolt'], 52, BOLT)
        board(tmp/'comparison.jpg', pairs)
        result = dict(case='sunlatch', proof_sha256=sha(root/'proof.json'), deliveries=reports,
                      comparison_sha256=sha(tmp/'comparison.jpg'), independent_yuv_frames=1152,
                      identical_driver_frames=288, identical_height_histogram=True,
                      identical_rgb_endpoint_sha256=[base[3][i].hex() for i in (0, 287)],
                      independent_midpoint_sha256=sha(mid),
                      isolated=isolated(b, base[1], tmp))
        print('Comparing both contracts and blocked views.', flush=True)
        with ThreadPoolExecutor(3) as pool:
            tasks = {k: pool.submit(reject, b, paths[k], tmp, reason) for k, reason in [
                ('switch', 'opening_px F8 (count: 92)'), ('bolt', why), ('lag', 'opening_px F26 (count: 1)')]}
            alt_checks = {k: pool.submit(verify, alt, path, tmp/(k+'.jpg'))
                          for k, path in [('direct', mid), ('switch', paths['switch'])]}
            wrong = pool.submit(reject, alt, paths['latch'], tmp, 'opening_px F8 (count: 92)')
            masks = {k: pool.submit(mask_run, b, paths['latch'], tmp, base, k, f, end, rect)
                     for k, f, end, rect in [('excursion', 20, 67, (548, 376, 160, 158)),
                                             ('stop', 80, 80, (304, 338, 18, 18)),
                                             ('sill', 68, 68, (1418, 506, 14, 12))]}
            transfers = {k: pool.submit(transfer, plan, paths[k], tmp)
                         for k, plan in [('latch', b), ('switch', alt)]}
            for k, job in tasks.items():
                reports[k]['rejected_as_two_stop'] = job.result()
            result['midpoint'] = {k: job.result()['picture']['measurements'] for k, job in alt_checks.items()}
            result['two_stop_as_midpoint'] = wrong.result()
            result['masked'] = {k: job.result() for k, job in masks.items()}
            result['crf24'] = {k: job.result() for k, job in transfers.items()}
        audit('sunlatch', ROOT/'build', True)
        write_receipt(tmp/'paired.json', result)
        for name in ('switch.mp4', 'bolt.mp4', 'lag.mp4', 'comparison.jpg', 'paired.json'):
            (tmp/name).replace(root/name)
    print('Sunlatch: both laws pass only their own brief. A hidden excursion stays unresolved.')


if __name__ == '__main__':
    main()
