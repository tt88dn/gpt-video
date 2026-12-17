"""Honeyfall: two clocks, a premature fill, a missed credit and local interventions."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import subprocess as sp
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from lab.__main__ import audit, write_receipt
from lab.cases import honeyfall as gate
from lab.challenges import damage
from lab.core import ROOT, checked, load, media_command, render, require, sha
from lab.quality import inspect_streams, verify
from lab.scenes.honeyfall import draw, nectar, pearl

TAGS = ['-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709',
        '-color_trc', 'bt709', '-color_range', 'tv', '-video_track_timescale', '60000',
        '-movie_timescale', '60000']


def frames(path, count=288, native=False):
    size = 1920*1080*3//(2 if native else 1)
    command = media_command('-threads', 2, '-i', path, '-pix_fmt', 'yuv420p' if native else 'rgb24',
                            '-fps_mode', 'passthrough', '-f', 'rawvideo', '-')
    with sp.Popen(command, stdout=sp.PIPE) as proc:
        try:
            for f in range(count):
                data = proc.stdout.read(size)
                require(len(data) == size, f'incomplete sample F{f}')
                pixels = np.frombuffer(data, np.uint8)
                if native:
                    yield pixels[:1920*1080].reshape(1920, 1080)
                else:
                    yield pixels.reshape(1920, 1080, 3)
            require(not proc.stdout.read(1) and proc.wait() == 0, 'incorrect sample count')
        finally:
            if proc.poll() is None:
                proc.kill()


def luma(path, rows):
    """Cross-check by bright scan lines. No RGB masks or circle fitting. Never repairs them."""
    tank, air, residual = [], [], []
    for f, y in enumerate(frames(path, native=True)):
        a, z = [int(np.count_nonzero(y[j:j+320, 340:740] > 125)) for j in (228, 1372)]
        tank.extend([abs(a-rows[f].donor), abs(z-rows[f].receiver)])
        lane = y[640:1280, 410:670] > 129
        bands = gate.spans(np.flatnonzero(lane.sum(axis=1) > 8).tolist())
        counts = [int(lane[u:v+1].sum()) for u, v in bands if v-u >= 44]
        for area, drop in zip(counts, rows[f].flight, strict=True):
            require(abs(area-400*drop.size) < 180, f'luma size class F{f}')
            air.append(abs(area-drop.area))
        residual.append(abs(a+z+sum(counts)-128000))
    require(max(tank) <= 9 and max(air) <= 160, 'readers disagree')
    return dict(frames=len(rows), individual_drops=len(air), tank_reads=len(tank),
                max_difference_px2=dict(chamber=max(tank), drop=max(air)),
                inventory_over_1000_px2=gate.spans([i for i, v in enumerate(residual) if v > 1000]))


def outcome(b, rows):
    try:
        gate.summarize(b, rows)
    except ValueError as exc:
        return str(exc)
    return 'pass'


def scan(path, b):
    inspect_streams(b, path)
    rows, complete, outside, pics = [], [], [], {}
    for f, rgb in enumerate(frames(path)):
        rows.append(gate.measure(f, b, rgb))
        complete.append(sha256(rgb).digest())
        # Both tanks have even, 4:2:0-aligned edges. Mask the receiver alone.
        h = sha256(rgb[:1372])
        h.update(rgb[1372:1692, :340].tobytes())
        h.update(rgb[1372:1692, 740:].tobytes())
        h.update(rgb[1692:])
        outside.append(h.digest())
        if f in (0, 65, 68, 88, 89, 90, 287):
            pics[f] = Image.fromarray(rgb)
    result = gate.assess(b, rows)
    require(not any(result['unknown'].values()), f'unreadable {path.name}: {result["unknown"]}')
    checked_luma = luma(path, rows)
    issues = {k: gate.spans(v) for k, v in result.pop('errors').items() if v}
    require(checked_luma['inventory_over_1000_px2'] == issues.get('inventory_px2', []),
            'independent inventory discrepancy')
    result.pop('unknown')
    ledger = {str(f): dict(donor=r.donor, receiver=r.receiver, drops=[d.area for d in r.flight],
                           total=r.donor+r.receiver+sum(d.area for d in r.flight))
              for f, r in enumerate(rows) if f in pics}
    report = dict(sha256=sha(path), bytes=path.stat().st_size, errors=issues,
                  outcome=outcome(b, rows), independent_luma=checked_luma,
                  ledger_px2=ledger, **result)
    return report, rows, pics, complete, outside


def interventions(b):
    """One picture at a time, inserted at F65 into the verified observation sequence."""
    base = draw(65, b)
    yield 'original', 'pass', base
    for label, x, y, r in [('upper_liquid', 592, 406, 8), ('lower_liquid', 401, 1673, 5),
                           ('upper_glass', 502, 278, 5), ('lower_glass', 664, 1528, 6),
                           ('upper_mouth', 560, 635, 5), ('lower_mouth', 538, 1285, 4),
                           ('small_centre', 492, 933, 4), ('large_centre', 546, 733, 4),
                           ('medium_edge', 595, 1187, 19), ('whole_small', 492, 933, 47)]:
        pic = base.copy()
        ImageDraw.Draw(pic).rectangle((x-r, y-r, x+r, y+r), '#030613')
        yield 'cover_'+label, 'unknown:', pic
    pic = base.copy()
    ImageDraw.Draw(pic).line((545, 745, 492, 945), '#ff9b36', 13)
    yield 'merged', 'unknown:', pic
    pic = base.copy()
    pic.paste(pearl(14), (581-130, 921-130), pearl(14))
    yield 'duplicate_size', 'unknown:', pic
    pic = base.copy()
    ImageDraw.Draw(pic).ellipse((619, 965, 648, 994), '#fffffc')
    yield 'loose_white_glint', 'pass', pic
    pic = base.copy()
    ImageDraw.Draw(pic).ellipse((619, 965, 648, 994), '#ffa724')
    yield 'unclassified_orange', 'unknown:', pic
    pic = base.copy()
    pic.paste(nectar(65, 184, 0), (340, 228))
    pic.paste(nectar(65, 58, np.pi), (340, 1372))
    yield 'balanced_wrong_tanks', 'donor_px2', pic
    pic = base.copy()
    pic.paste(nectar(65, 43, np.pi), (340, 1372))
    yield 'one_row_lost', 'inventory_px2', pic
    for label, x, size, want in [('drift', 502, 14, 'path_px'),
                                 ('wrong_size', 492, 26, 'unknown:'),
                                 ('clipped', 405, 14, 'unknown:')]:
        pic = base.copy()
        ImageDraw.Draw(pic).rectangle((444, 884, 540, 982), '#203967')
        pic.paste(pearl(size), (x-130, 933-130), pearl(size))
        yield label, want, pic
    pic = base.copy()
    for y in (733, 1188):
        ImageDraw.Draw(pic).rectangle((469, y-76, 625, y+76), '#203967')
    for y, size in [(733, 26), (1188, 38)]:
        pic.paste(pearl(size), (546-130, y-130), pearl(size))
    yield 'size_order_swap', 'path_px', pic


def strip(b, rows, tmp):
    out = tmp/'strip.mp4'
    vf = 'scale=out_color_matrix=bt709:out_range=tv,setsar=1,format=yuv420p'
    cmd = media_command('-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s:v', '1080x1920', '-r', 60,
                        '-i', '-', '-vf', vf, '-c:v', 'libx264', '-threads', 2, '-preset',
                        'veryfast', '-crf', 16, *TAGS, out)
    names = []
    with sp.Popen(cmd, stdin=sp.PIPE) as proc:
        try:
            for label, reason, pic in interventions(b):
                names.append((label, reason))
                proc.stdin.write(pic.tobytes())
        finally:
            proc.stdin.close()
        require(proc.wait() == 0, 'control strip encoding failed')
    tests = {}
    for (label, reason), rgb in zip(names, frames(out, len(names)), strict=True):
        trial = rows.copy()
        trial[65] = gate.measure(65, b, rgb)
        verdict = outcome(b, trial)
        require(verdict.startswith(reason), f'{label}: expected {reason}, saw {verdict}')
        tests[label] = verdict
        if label in ('size_order_swap', 'balanced_wrong_tanks'):
            result = gate.assess(b, trial)
            require(not result['errors']['inventory_px2'], 'balanced control lost inventory')
    return dict(frame=65, sha256=sha(out), results=tests)


def miss(path, out):
    vf = ("split[base][copy];[copy]trim=start_frame=88:end_frame=89,setpts=PTS-STARTPTS,"
          "crop=400:320:340:1372[prior];[base][prior]overlay=340:1372:enable='eq(n,89)'")
    sp.run(media_command('-i', path, '-vf', vf, '-c:v', 'libx264', '-threads', 2,
                         '-preset', 'veryfast', '-qp', 0, *TAGS, out), check=True)


def transfer(b, path, tmp):
    out = tmp/(path.stem+'-transfer.mp4')
    sp.run(media_command('-i', path, '-c:v', 'libx264', '-threads', 2, '-preset', 'veryfast',
                         '-crf', 24, *TAGS, out), check=True)
    inspect_streams(b, out)
    rows = [gate.measure(f, b, rgb) for f, rgb in enumerate(frames(out))]
    info = gate.assess(b, rows)
    return dict(sha256=sha(out), outcome=outcome(b, rows),
                unknown={k: gate.spans(v) for k, v in info['unknown'].items() if v},
                errors={k: gate.spans(v) for k, v in info['errors'].items() if v})


def try_file(b, path, tmp, expected):
    try:
        verify(b, path, tmp/(path.stem+str(b['flight_frames'])+'-sheet.jpg'))
    except ValueError as exc:
        require(str(exc) == expected, f'wrong reason: {exc}')
        return str(exc)
    require(expected == 'pass', 'unexpected approval')
    return 'pass'


def board(path, data):
    """Pictures in the top row come from the same instant, not a restaged drawing."""
    img = Image.new('RGB', (1600, 1450), '#151730')
    p = ImageDraw.Draw(img)
    white, honey, mint, pink = '#fff4d8', '#ffc567', '#79f1d3', '#ff967e'
    ink = '#23294a'
    def label(x, y, text, n, c=white, anchor='la'):
        p.text((x, y), text, fill=c, font=ImageFont.load_default(size=n), anchor=anchor)
    def crop(key, f, box, size, pos):
        view = data[key][2][f].crop(box)
        img.paste(view.resize(size, Image.Resampling.LANCZOS), pos)
    label(46, 31, 'Honeyfall    /    Where are the three drops?', 49)
    label(48, 105, 'F65     Nine releases in the shot. The first drop has not landed yet.', 29, honey)
    for x, key, title, c in [(43, 'normal', 'Credit on landing', mint),
                              (547, 'early', 'Credit on release', pink)]:
        p.rounded_rectangle((x, 181, x+475, 1128), radius=18, fill=ink)
        label(x+18, 193, title, 33, c)
        crop(key, 65, (0, 0, 1080, 1920), (441, 784), (x+17, 257))
        n = data[key][0]['ledger_px2']['65']['receiver']
        label(x+17, 1058, f'Lower lamp: {n:,} sq px', 28)
    p.rounded_rectangle((1050, 181, 1557, 1128), radius=18, fill=ink)
    label(1075, 200, 'The visible inventory', 33, honey)
    label(1075, 260, 'Projected area in square pixels', 24)
    for i, (title, key) in enumerate([('Upper lamp', 'donor'), ('In the air', 'drops'),
                                       ('Lower lamp', 'receiver'), ('Total', 'total')]):
        y = 391+i*65
        label(1075, y, title, 23, white)
        for k, x, c in [('normal', 1390, mint), ('early', 1532, pink)]:
            value = data[k][0]['ledger_px2']['65'][key]
            if key == 'drops':
                value = sum(value)
            label(x, y, f'{value:,}', 25, c if i > 1 else white, 'ra')
    label(1390, 326, 'On arrival', 22, mint, 'ra')
    label(1532, 326, 'Too early', 22, pink, 'ra')
    for y in (369, 567, 665):
        p.line((1075, y, 1532, y), '#67738e', 2)
    label(1075, 715, 'Opening budget: 128,000 sq px', 27, honey)
    for i, text in enumerate(('The droplets follow identical paths.',
                              'In the second shot the lower lamp',
                              'already includes all three portions.',
                              'Both endings are correct.')):
        label(1075, 785+i*45, text, 25)
    label(1075, 1010, '244 frames over budget', 30, pink)
    label(1075, 1067, 'F20 to F263, inclusive', 24)
    label(43, 1160, 'F89   /   One late credit', 33, honey)
    for x, k, c, word in [(43, 'normal', mint, 'On time'), (825, 'miss', pink, 'One frame late')]:
        crop(k, 89, (290, 1530, 790, 1730), (440, 176), (x, 1235))
        label(x+461, 1266, word, 28, c)
        value = data[k][0]['ledger_px2']['89']['receiver']
        label(x+461, 1320, f'{value:,} sq px', 26)
    img.resize((1472, 1334), Image.Resampling.LANCZOS).save(path, quality=89, subsampling=0)


def main():
    b = load('honeyfall')
    require(b['flight_frames'] == 48, 'restore the 48-frame flight')
    quick = checked(dict(b, flight_frames=32))
    root = ROOT/'build/honeyfall'
    audit('honeyfall', ROOT/'build', True)
    with tempfile.TemporaryDirectory(dir=root) as work:
        tmp = Path(work)
        paths = {k: tmp/(k+'.mp4') for k in ('early', 'miss', 'fast')}
        source = paths['normal'] = root/'honeyfall.mp4'
        with ThreadPoolExecutor(3) as pool:
            speed = pool.submit(render, quick, paths['fast'])
            bad = pool.submit(damage, b, source, paths['early'])
            miss(source, paths['miss'])
            speed.result()
            _, reason = bad.result()
        print('Measuring both clocks and both interventions.', flush=True)
        with ThreadPoolExecutor(3) as pool:
            jobs = {k: pool.submit(scan, path, quick if k == 'fast' else b)
                    for k, path in paths.items()}
            data = {k: v.result() for k, v in jobs.items()}
        normal, early, missed = data['normal'], data['early'], data['miss']
        reports = {k: v[0] for k, v in data.items()}
        gate.summarize(b, normal[1])
        gate.summarize(quick, data['fast'][1])
        change = {}
        for k, pair, expected in [('early', early, [[20, 263]]), ('miss', missed, [[89, 89]])]:
            changed = gate.spans([f for f in range(288) if pair[3][f] != normal[3][f]])
            require(pair[4] == normal[4] and changed == expected, 'unexpected RGB changes')
            require(all(r.flight == s.flight and r.donor == s.donor
                        for r, s in zip(normal[1], pair[1], strict=True)), 'unexpected track change')
            fail = reports[k]['errors']
            require(fail['inventory_px2'] == expected and fail['receiver_px2'] == expected
                    and set(fail) == {'inventory_px2', 'receiver_px2', 'landing_px2'},
                    'incorrect isolated errors')
            change[k] = dict(changed_rgb_frames=changed, identical_outside_receiver=288,
                             identical_drop_observations=432)
        require(reports['miss']['errors']['landing_px2'] == [[89, 90]], 'missing recovery')
        board(tmp/'comparison.jpg', data)
        print('Checking alternate clock, visibility losses and second-generation encodes.', flush=True)
        with ThreadPoolExecutor(3) as pool:
            reread = {label: pool.submit(try_file, plan, paths[k], tmp, outcome0)
                      for label, plan, k, outcome0 in [
                          ('early', b, 'early', reason),
                          ('miss', b, 'miss', 'inventory_px2 F89 (count: 1)'),
                          ('fast', quick, 'fast', 'pass'),
                          ('normal_as_fast', quick, 'normal', 'duration F20 (count: 9)'),
                          ('fast_as_normal', b, 'fast', 'duration F20 (count: 9)')]}
            others = {k: pool.submit(transfer, plan, paths[k], tmp)
                      for k, plan in [('normal', b), ('fast', quick)]}
            isolated = strip(b, normal[1], tmp)
            files = {key: job.result() for key, job in reread.items()}
            transfers = {k: job.result() for k, job in others.items()}
        result = dict(case='honeyfall', proof_sha256=sha(root/'proof.json'),
                      comparison_sha256=sha(tmp/'comparison.jpg'), deliveries=reports,
                      endpoint_rgb_sha256=[normal[3][f].hex() for f in (0, 287)],
                      substitutions=change, rechecked=files, isolated=isolated, crf24=transfers)
        audit('honeyfall', ROOT/'build', True)
        write_receipt(tmp/'paired.json', result)
        for name in ('early.mp4', 'miss.mp4', 'fast.mp4', 'comparison.jpg', 'paired.json'):
            (tmp/name).replace(root/name)
    print('Honeyfall: both clocks pass. Early credit and the one-frame loss are rejected.')


if __name__ == '__main__':
    main()
