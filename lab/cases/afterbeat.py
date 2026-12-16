"""Read each tin-toy lamp from the delivered picture, independently of the drawing."""
from collections import Counter

from lab.core import SPF, require

FORMAT = (1920, 1080, 352, True)
EXTRA_INPUTS = ('tools/afterbeat_pair.py',)
CENTRES = ((336, 810), (752, 810), (1168, 810), (1584, 810))


def doubles(b):
    """Second strokes whose predecessor still has an outstanding release."""
    return [right for left, right in zip(b['notes'], b['notes'][1:])
            if right['frame'] - left['frame'] == 6]


def validate(b):
    notes = b.get('notes')
    require(isinstance(notes, list) and notes, 'need an ordered percussion score')
    prev, just_doubled = None, False
    for event in notes:
        require(isinstance(event, dict) and set(event) == {'frame', 'lane', 'velocity'}
                and all(type(v) is int for v in event.values()), 'use integer frame, lane, velocity')
        frame, lane = event['frame'], event['lane']
        require(6 <= frame <= 336 and lane in range(4) and 65 <= event['velocity'] <= 123,
                'strike or release outside the fixture')
        if prev:
            gap = frame - prev['frame']
            require(gap >= 12 or (gap == 6 and lane == prev['lane'] and not just_doubled),
                    'use isolated six-frame doubles on one pad or leave at least twelve frames')
            just_doubled = gap == 6
        prev = event
    require(len({event['lane'] for event in notes}) == 4 and doubles(b),
            'exercise all four pads and at least one double')


def keyframes(b):
    pair = doubles(b)[len(doubles(b))//2]['frame']
    # Follow a double through the earlier hit's obsolete release and the real one.
    return sorted({0, pair-6, pair-1, pair, pair+4, pair+9, pair+10, b['frames']-1})


def lamps(rgb):
    states = []
    for x, y in CENTRES:
        red, green, _ = rgb[y-12:y+13, x-12:x+13].mean(axis=(0, 1))
        states.append('off' if red < 150 else 'flash' if green >= 200 else 'body')
    return tuple(states)


def contacts(rgb):
    # At impact the dark felt sole lies against the light drum skin, just above y=710.
    return tuple(i for i, (x, _) in enumerate(CENTRES) if rgb[706:709, x-8:x+9, 0].mean() < 95)


def measure(f, b, rgb):
    states = lamps(rgb)
    struck = contacts(rgb)
    require(struck == tuple(n['lane'] for n in b['notes'] if n['frame'] == f),
            f'felt contact mismatch at F{f}: {struck}')
    for lane, got in enumerate(states):
        age = min((f-note['frame'] for note in b['notes']
                   if note['lane'] == lane and note['frame'] <= f), default=10)
        expected = 'off' if age >= 10 else 'body' if age >= 2 else 'flash'
        require(got == expected,
                f'lamp mismatch at F{f} (lane {lane}): expected {expected}, got {got}')
    return states, struck


def flashes(states):
    """Count distinct starts, not just the number of bright frames."""
    return [(i, lane) for i, row in enumerate(states) for lane, state in enumerate(row)
            if state == 'flash' and (i == 0 or states[i-1][lane] != 'flash')]


def summarize(b, probes):
    states, impacts = zip(*probes)
    observed = flashes(states)
    require(observed == [(n['frame'], n['lane']) for n in b['notes']], 'flash sequence mismatch')
    counts = Counter(s for row in states for s in row)
    return dict(lamp_frames=sum(counts.values()), starts=len(observed), doubles=len(doubles(b)),
                felt_contacts=sum(map(len, impacts)), contact_checks=len(impacts)*len(CENTRES),
                flash_frames=counts['flash'], body_frames=counts['body'], off_frames=counts['off'])


def mute(notes):
    """Cut only the six frames stolen by each outdated release, at sample boundaries."""
    intervals = [f"between(n,{(n['frame']+4)*SPF},{(n['frame']+10)*SPF-1})" for n in notes]
    return "aeval='if(" + '+'.join(intervals) + ",0,val(ch))':c=same"


def fault(b):
    second = doubles(b)[0]
    f, lane = second['frame'], second['lane']
    return (f'stale release: silence F{f+4} through F{f+9} after the double on lane {lane}',
            f'body mismatch at F{f+4} (lane {lane}, age 4)',
            ['-c:v', 'copy', '-af', mute([second]), '-c:a', 'aac', '-b:a', '256k'])
