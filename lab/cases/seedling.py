"""Decoded probes and fault injection for seedling."""
from lab.core import require

FORMAT = (1920, 1080, 420, False)


def validate(brief):
    keys = ('miss', 'hit', 'bloom', 'miss_x', 'hit_x', 'petals')
    require(all(type(brief[k]) is int for k in keys), 'use integer story coordinates')
    require(67 <= brief['miss'] <= 100 and brief['miss'] + 125 <= brief['hit'] <= 260
            and brief['hit'] + 15 <= brief['bloom'] <= 307, 'story timing leaves no recovery')
    require(355 <= brief['miss_x'] <= 680 and 1040 <= brief['hit_x'] <= 1235
            and 7 <= brief['petals'] <= 14, 'keep flight paths and bloom in the set')


def measure(frame, b, rgb):
    # Inspect two *different* landing strips. No planter-colour leakage into petal ROI.
    for tag, x, y in [('miss', b['miss_x'], 925), ('hit', b['hit_x'], 754)]:
        if frame in (b[tag]-1, b[tag]):
            r,g,blue = rgb[y-5:y+3, x-22:x+23].transpose(2,0,1)
            wet = ((r < 70) & (g > 79) & (blue > 150)).sum()
            require(bool(wet > 22) == (frame == b[tag]), f'{tag} contact error at F{frame}: {wet}')
    x = b['hit_x'] + 72
    r,g,blue = rgb[287:714, x-197:x+205].transpose(2,0,1)
    area = int(((r > 197) & (g < 112) & (blue < 95)).sum())
    if frame <= b['bloom']:
        require(area < 50, f'premature bloom at F{frame}')
    if frame >= b['bloom']+49:
        require(area > 14_000, f'flower vanishes at F{frame}: {area}')
    return area


def keyframes(b):
    return [0, b['miss']-12, b['miss']+10, b['hit']-20, b['bloom']+24, b['frames']-1]


def summarize(b, probes):
    first = next(i for i,area in enumerate(probes) if area >= 50)
    return dict(miss_frame=b['miss'], hit_frame=b['hit'], first_detected_bloom=first,
                   retained_petals_min_px=min(probes[b['bloom']+49:]))


def fault(b):
    f = b['bloom'] + 55
    roi = f"x={b['hit_x']-132}:y=255:w=450:h=477"
    why, fault = 'flower vanishes', 'occlude bloom for one frame'
    # Decode/filter/re-encode so the checker cannot see authoring state.
    draw = f"drawbox={roi}:color=0x303030:t=fill:enable=eq(n\\,{f})"
    args = ['-vf', draw, '-c:v', 'libx264', '-crf', '15', '-preset', 'veryfast',
            '-threads', '3', '-pix_fmt', 'yuv420p']

    return fault, why, args
