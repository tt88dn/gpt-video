"""Compare the two load plans, inspect decoded interventions and test the support edges."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import subprocess as sp
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from lab.__main__ import audit, write_receipt
from lab.cases import oakstep as gate
from lab.core import ROOT, checked, load, media_command, render, require, sha
from lab.quality import inspect_streams, verify
from lab.scenes import oakstep as art

TAGS = ['-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709',
        '-color_trc', 'bt709', '-color_range', 'tv']
TIME = ['-video_track_timescale', 60000, '-movie_timescale', 60000]
EDITS = dict(exchange=([113, 114, 115, 116, 117], 'outside support F113 (count: 5)'),
             flat=([11], 'wrong load F11 (count: 1)'),
             elbow=([115], 'limb geometry F115 (count: 1)'))


def frames(path, count=240):
    cmd = media_command('-threads', 2, '-i', path, '-pix_fmt', 'rgb24', '-fps_mode',
                        'passthrough', '-f', 'rawvideo', '-')
    with sp.Popen(cmd, stdout=sp.PIPE) as proc:
        try:
            for f in range(count):
                raw = proc.stdout.read(1920*1080*3)
                require(len(raw) == 1920*1080*3, f'short frame F{f}')
                yield np.frombuffer(raw, np.uint8).reshape(1080, 1920, 3)
            require(not proc.stdout.read(1) and proc.wait() == 0, 'decoder incomplete')
        finally:
            if proc.poll() is None:
                proc.kill()


def verdict(b, rows):
    try:
        gate.summarize(b, rows)
    except ValueError as exc:
        return str(exc)
    return 'pass'


def pips(rgb, point):
    """Count bright islands without the verifier's seal palette, templates or catalogue."""
    x, y = map(round, point)
    patch = rgb[y-28:y+29, x-28:x+29]
    v, u = np.ogrid[-28:29, -28:29]
    islands = (patch.min(axis=2) > 118) & (patch.mean(axis=2) > 189) & (u*u+v*v <= 28**2)
    n, _, stats, _ = gate.backend().connectedComponentsWithStats(islands.astype('uint8'))
    return sum(int(s[4] >= 18) for s in stats[1:n])


def moment(row, counts):
    """Moments around the two active edges, using quarter-unit endpoint loads."""
    contact = [x for lo, hi, y in row.soles if y+1 == row.floor for x in (lo, hi)]
    require(contact and sorted(counts) == [1, 5], 'no independent load reading')
    terms = [(8, row.pins[0][0])]
    for i, n in enumerate((1, 7)):
        terms += [(q, pt[0]) for q, pt in zip((5, 2, 1, 6, 4, 2), row.pins[n:n+6])]
        terms += [(2, edge) for edge in row.soles[i][:2]]
        terms += [(4*counts[i], row.cases[i][0])]
    require(sum(q for q, _ in terms) == 80, 'missing endpoint mass')
    return min(sum(q*(x-min(contact)) for q, x in terms),
               sum(q*(max(contact)-x) for q, x in terms))/80


def masked(rgb, f):
    """Exclude only the authorised patch plus a two-pixel chroma perimeter."""
    if f not in (11, 113, 114, 115, 116, 117):
        return rgb
    out = rgb.copy()
    for x, y in ([(604, 614), (1316, 614)] if f == 11 else [(558, 650), (1270, 578)]):
        out[y-50:y+50, x-50:x+50] = 0
    return out


def scan(path, b, name):
    inspect_streams(b, path)
    rows, hashes, outside, views = [], [], [], {}
    residuals, misses = [], []
    for f, rgb in enumerate(frames(path)):
        r = gate.measure(f, b, rgb)
        require(not r.missing, f'{name} missing {r.missing} F{f}')
        rows.append(r)
        digest = sha256(rgb).digest()
        hashes.append(digest)
        rest = masked(rgb, f)
        outside.append(digest if rest is rgb else sha256(rest).digest())
        if f in (11, 115):
            views[f] = Image.fromarray(rgb)
        if any(a <= f <= z for a, z in gate.HOLDS):
            counts = [pips(rgb, pt) for pt in r.cases]
            d = moment(r, counts)
            residuals.append(abs(d-gate.projection(r, b)[-1]))
            if d < -5:
                misses.append(f)
    require(max(residuals) < 1e-9, 'mass model and pip moments disagree')
    require(not any(a == z for a, z in zip(hashes, hashes[1:])), 'adjacent repeat')
    wanted = EDITS[name][1] if name in EDITS else 'pass'
    status = verdict(b, rows)
    require(status == wanted, f'{name}: {status}')
    metrics = gate.assess(b, rows) if name != 'elbow' else {}
    require(misses == metrics.get('outside', []), 'incorrect edge test')
    samples = {}
    for f in (11, 115):
        r = rows[f]
        x, left, right, margin = gate.projection(r, b)
        samples[str(f)] = dict(centre_px=round(x, 4), support=[left, right],
                               margin_px=round(margin, 4), marks=r.marks,
                               gaps=[r.floor-y-1 for _, _, y in r.soles])
    result = dict(sha256=sha(path), bytes=path.stat().st_size, manifest=b['manifest'],
                  outcome=status, samples=samples, readings=len(rows),
                  measured=metrics, pip_moments=len(residuals),
                  outside_by_moment=misses, moment_agreement_px_below=1e-9,
                  decoded_rgb_sha256=sha256(b''.join(hashes)).hexdigest())
    return result, rows, hashes, outside, views


def proof_of_edit(name, original, changed):
    altered = [i for i, (a, z) in enumerate(zip(original[2], changed[2])) if a != z]
    require(EDITS[name][0] == altered, f'wrong edit window: {altered}')
    result = dict(changed_frames=altered, identical_other_frames=240-len(altered))
    a, z = original[1], changed[1]
    if name == 'elbow':
        require(all(r._replace(pins=s.pins) == s and r.pins[:2]+r.pins[3:] ==
                    s.pins[:2]+s.pins[3:] for r, s in zip(a, z)), 'unrelated joint changed')
        result['peak_link_error_px'] = round(gate.geometry(z[115])[1], 5)
        return result
    require(original[3] == changed[3], 'unrelated RGB changed')
    require(all(r._replace(marks=s.marks) == s for r, s in zip(a, z)), 'pose changed')
    require([i for i in range(240) if a[i].marks != z[i].marks] == altered, 'bad badges')
    result.update(identical_geometry_frames=240, matching_surrounding_rgb=240,
                  masked_sequence_sha256=sha256(b''.join(original[3])).hexdigest())
    return result


def interventions(b):
    original = art.draw(115, b)
    yield 'untouched', 'pass', original
    for key, x, y, radius in [('head', 893, 186, 14), ('hip', 865, 642, 12),
                              ('knee', 1097, 638, 7), ('ankle', 848, 896, 10),
                              ('wrist', 558, 508, 8), ('spur', 515, 541, 9),
                              ('rim', 659, 650, 11), ('seal', 558, 650, 25),
                              ('one_pip', 545, 637, 5), ('sole', 833, 942, 4),
                              ('floor', 867, 955, 6)]:
        pic = original.copy()
        ImageDraw.Draw(pic).rectangle((x-radius, y-radius, x+radius, y+radius), '#1d2432')
        yield 'mask_'+key, 'unknown:', pic
    points = art.pose(115, b)
    for side in 'lr':
        for start, part in [(0, 'arm'), (1, 'forearm'), (3, 'thigh'), (4, 'shin')]:
            a, z = points[side][start:start+2]
            x, y = (round((u+v)/2) for u, v in zip(a, z))
            pic = original.copy()
            ImageDraw.Draw(pic).rectangle((x-5, y-5, x+5, y+5), '#152131')
            yield 'mask_'+side+'_'+part, 'unknown: wooden link', pic
    for key, rect in [('joint', (880, 173, 907, 200)), ('label', (510, 602, 606, 698))]:
        pic = original.copy()
        pic.paste(original.crop(rect), (372, 365))
        yield 'duplicate_'+key, 'unknown:', pic
    pic = original.copy()
    pic.paste(original.crop((330, 142, 1530, 950)), (333, 142))
    yield 'unsteady', 'unknown: unsteady hold', pic
    for key, px in [('inside', 924), ('unknown', 936), ('outside', 948), ('air', 848)]:
        points = art.pose(115, b)
        side = points['l']
        ankle = px, 893 if key == 'air' else 896
        points['l'] = (*side[:4], art.hinge(side[3], ankle, 134, 1), ankle)
        p = art.Paint(art.valley().copy())
        art.train(p, 115)
        art.platform(p)
        art.porter(p, points, -1)
        yield 'stance_'+key, key, p.finish()


def strip(b, rows, tmp):
    dest = tmp/'strip.mp4'
    labels = []
    cmd = media_command('-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1920x1080', '-r', 60,
                        '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,setsar=1,format=yuv420p',
                        '-c:v', 'libx264', '-threads', 2, '-preset', 'veryfast', '-crf', 16,
                        *TAGS, *TIME, dest)
    with sp.Popen(cmd, stdin=sp.PIPE) as proc:
        try:
            for key, target, image in interventions(b):
                labels.append((key, target))
                proc.stdin.write(image.tobytes())
        finally:
            proc.stdin.close()
        require(proc.wait() == 0, 'failed to encode controls')
    report = {}
    for (key, target), rgb in zip(labels, frames(dest, len(labels)), strict=True):
        row = gate.measure(115, b, rgb)
        if key.startswith('stance_'):
            # These four are independent spatial probes, not approved timelines.
            require(not row.missing, f'{key}: {row.missing}')
            err = gate.geometry(row)
            require(all(a <= z for a, z in zip(err, (1, 1, 2.25, 1.8))), f'{key}: {err}')
            if target == 'air':
                trial = rows.copy()
                trial[115] = row
                out = verdict(b, trial)
                require(out == 'unknown: contact F115', out)
                report[key] = out
            else:
                x, low, high, margin = gate.projection(row, b)
                category = gate.margin_class(margin)
                require(category == target, f'{key}: {category} {margin}')
                report[key] = dict(margin_px=round(margin, 4), centre_px=round(x, 4),
                                   support=[low, high], result=category)
            continue
        trial = rows.copy()
        trial[115] = row
        result = verdict(b, trial)
        require(result.startswith(target), f'{key}: expected {target}, got {result}')
        report[key] = result
    return dict(frame=115, sha256=sha(dest), checks=report)


def transfer(path, b, tmp):
    out = tmp/(path.stem+'-small.mp4')
    sp.run(media_command('-i', path, '-c:v', 'libx264', '-threads', 2, '-preset', 'veryfast',
                         '-crf', 24, *TAGS, *TIME, out), check=True)
    inspect_streams(b, out)
    rows = [gate.measure(f, b, rgb) for f, rgb in enumerate(frames(out))]
    missing = [r.frame for r in rows if r.missing]
    return dict(sha256=sha(out), missing=missing, outcome=verdict(b, rows))


def check_file(b, path, tmp, wanted):
    try:
        verify(b, path, tmp/(path.stem+'-'+b['manifest']+'.jpg'))
    except ValueError as exc:
        require(str(exc) == wanted, f'{path.stem}: {exc}')
        return str(exc)
    require(wanted == 'pass', 'wrong file accepted')
    return 'pass'


def filters(b):
    return dict(exchange=gate.swap(b, 113, 117), flat=gate.swap(b, 11, 11, flat=True),
                elbow=("split=2[base][el];[el]crop=52:52:682:476[patch];"
                       "[base][patch]overlay=690:476:enable='eq(n,115)'"))


def board(path, data):
    img = Image.new('RGB', (1580, 1600), '#151a32')
    p = ImageDraw.Draw(img)
    ivory, gold, mint, red = '#fff3d0', '#ffc376', '#78f8c7', '#ff847f'
    def title(x, y, words, size=26, colour=ivory):
        p.text((x, y), words, font=ImageFont.load_default(size=size), fill=colour)
    title(42, 25, 'Oakstep    /    Which shoe carries the load?', 50)
    title(45, 99, 'Five dots weigh five units. One dot weighs one. Both cases have the same dimensions.', 27, gold)
    for j, (key, f, heading, line) in enumerate([
            ('west', 115, 'West   /   original', mint),
            ('exchange', 115, 'West   /   seals exchanged', red),
            ('east', 115, 'East   /   declared mirror plan', mint),
            ('flat', 11, 'West   /   wrong load, two shoes down', gold)]):
        x, y = 44+766*(j % 2), 164+668*(j//2)
        sample = data[key][0]['samples'][str(f)]
        title(x, y, heading, 29, line)
        title(x+639, y+2, 'F'+str(f), 24)
        left, right = sample['support']
        photo = data[key][4][f].crop((336, 72, 1584, 1008))
        img.paste(photo.resize((720, 540), Image.Resampling.LANCZOS), (x, y+48))
        def u(v):
            return x+round((v-336)*720/1248)
        centre = u(sample['centre_px'])
        foot = y+48+round((950-72)*720/1248)
        for q in range(foot-179, foot-1, 14):
            p.line((centre, q, centre, q+7), '#17192d', 7)
            p.line((centre, q, centre, q+7), line, 3)
        p.line((u(left), foot+1, u(right), foot+1), '#111827', 14)
        p.line((u(left), foot+1, u(right), foot+1), ivory, 7)
        p.ellipse((centre-10, foot-10, centre+10, foot+10), line, outline='#13182f', width=3)
        margin = sample['margin_px']
        title(x, y+604, f"Centre {sample['centre_px']:.1f}     Sole span {left} to {right}", 24)
        title(x+490, y+604, f"{abs(margin):.1f} px "+('inside' if margin > 0 else 'outside'), 24, line)
    title(44, 1516, 'White bar: measured support.    Dotted line: projected centre.    The raised shoe adds mass, not support.',
          26, gold)
    img.save(path, quality=90, subsampling=0)


def main():
    b = load('oakstep')
    require(b['manifest'] == 'west', 'restore the west plan')
    east = checked(dict(b, manifest='east'))
    root = ROOT/'build/oakstep'
    audit('oakstep', ROOT/'build', True)
    with tempfile.TemporaryDirectory(dir=root) as work, ThreadPoolExecutor(3) as pool:
        tmp = Path(work)
        paths = dict(west=root/'oakstep.mp4', east=tmp/'east.mp4',
                     **{key: tmp/(key+'.mp4') for key in EDITS})
        jobs = [pool.submit(render, east, paths['east'])]
        for key, vf in filters(b).items():
            jobs.append(pool.submit(sp.run, media_command('-i', paths['west'], *gate.encode(vf),
                                                         *TIME, paths[key]), check=True))
        for job in jobs:
            job.result()
        print('Checking decoded geometry, pip counts and active support edges.', flush=True)
        jobs = {k: pool.submit(scan, v, east if k == 'east' else b, k) for k, v in paths.items()}
        data = {k: job.result() for k, job in jobs.items()}
        changes = {k: proof_of_edit(k, data['west'], data[k]) for k in EDITS}
        board(tmp/'comparison.jpg', data)
        checks = {k: pool.submit(check_file, east if k == 'east' else b, paths[k], tmp,
                                 EDITS[k][1] if k in EDITS else 'pass') for k in ('east', *EDITS)}
        transfers = {k: pool.submit(transfer, paths[k], east if k == 'east' else b, tmp)
                     for k in ('west', 'east', 'exchange')}
        tests = strip(b, data['west'][1], tmp)
        restored = {k: job.result() for k, job in checks.items()}
        for key, plan in [('west', east), ('east', b)]:
            reason = verdict(plan, data[key][1])
            require(reason == 'wrong stance F82 (count: 68)', 'wrong plan accepted')
            restored[key+'_opposite_manifest'] = reason
        copies = {k: job.result() for k, job in transfers.items()}
        require(copies['exchange']['outcome'] != 'pass', 'lossy transfer hid the wrong parcel')
        audit('oakstep', ROOT/'build', True)
        result = dict(case='oakstep', proof_sha256=sha(root/'proof.json'),
                      comparison_sha256=sha(tmp/'comparison.jpg'),
                      deliveries={k: v[0] for k, v in data.items()}, controls=changes,
                      rechecked=restored, interventions=tests, crf24=copies)
        write_receipt(tmp/'paired.json', result)
        for name in ('east.mp4', 'exchange.mp4', 'flat.mp4', 'elbow.mp4',
                     'comparison.jpg', 'paired.json'):
            (tmp/name).replace(root/name)
    print('Oakstep: two load plans verified. Both seal edits and the shifted elbow rejected.')


if __name__ == '__main__':
    main()
