"""Recover two depths and the occultation of the harbour light from decoded pixels."""
import numpy as np

from lab.core import require

FORMAT = (1920, 1080, 300, False)
EXTRA_INPUTS = ('tools/portico_pair.py',)


def validate(b):
    ratio = b.get('depth_ratio')
    require(type(ratio) is int and ratio in (1, 4),
            'choose a painted facade (1) or the staged loggia (4)')


def keyframes(b):
    return [0, 80, 95, 109, 157, 205, 220, 299]


def centre(mask, left, diameter, area, label, f):
    """Fit the outer rim by averaging chord midpoints, not the clock hands."""
    ys, xs = np.nonzero(mask)
    require(area[0] <= len(xs) <= area[1] and
            abs(np.ptp(xs) - diameter) <= 4 and abs(np.ptp(ys) - diameter) <= 4 and
            abs((ys.min()+ys.max())/2-35) < 1.8,
            f'{label} absent, displaced or ambiguous at F{f}')
    lo = np.argmax(mask, axis=1)
    hi = mask.shape[1]-1-np.argmax(mask[:, ::-1], axis=1)
    rows = mask.any(axis=1) & (hi-lo > 22)
    require(rows.sum() >= diameter-9, f'insufficient {label} rim at F{f}')
    return float(left+((lo+hi)[rows]/2).mean())


def measure(f, b, rgb):
    # Search the entire travel envelope; do not constrain the clock to the
    # expected slower path. It must still be measurable when the world is flat.
    r, g, blue = rgb[599:670, 440:1170].transpose(2, 0, 1)
    jade = (g > 202) & (r < 148) & (blue > 144) & (blue < 205)
    pier = centre(jade, 440, 64, (2100, 2530), 'medallion', f)
    r, g, blue = rgb[525:596, 700:1500].transpose(2, 0, 1)
    dial = (g > 180) & (blue > 215) & (r < 170)
    clock = centre(dial, 700, 56, (1900, 2420), 'clock', f)

    # Nine chords across the red lens. An empty band is meaningful only if
    # the two other landmarks predict that the lens is behind the stone.
    r, g, blue = rgb[452:461, 190:950].transpose(2, 0, 1)
    lens = (r > 212) & (g < 90) & (blue < 80)
    # Discard isolated codec flecks on the copper moulding; at least a
    # majority of these adjacent scan lines must agree on a glass column.
    xs = np.flatnonzero(lens.sum(axis=0) >= 5)
    return pier, clock, float(len(xs)), float(190+np.median(xs)) if len(xs) else None


def summarize(b, probes):
    require(len(probes) == b['frames'], 'incomplete camera pass')
    near, far, widths, _ = zip(*probes)
    ratio = b['depth_ratio']
    dn, df = near[0]-near[-1], far[0]-far[-1]
    near_error = max(abs(x-(1110-2*i)) for i, x in enumerate(near))
    require(near_error < 1 and min(x-y for x, y in zip(near, near[1:])) > 1.5,
            'foreground track missed')
    require(df > 0, 'clock failed to travel left')
    observed = dn/df
    require(abs(observed-ratio) < .04,
            f'depth mismatch: foreground tracked {dn:.2f} px, clock {df:.2f} px, '
            f'ratio {observed:.3f}:1 instead of {ratio}:1')
    far_error = max(abs(x-(1380-2*i/ratio)) for i, x in enumerate(far))
    require(far_error < 1 and min(x-y for x, y in zip(far, far[1:])) > .05,
            'clock trajectory missed between endpoints')

    errors, hidden, edges, centres = [], [], [0, 0], []
    for i, (x, y, width, mid) in enumerate(probes):
        # On one facade the centre of the red lens is 505 px left of the
        # clock. Subtract the nearer shaft's coverage from the 40 px lens.
        light = y-505
        left, right = light-20, light+20
        if light <= x:
            right = min(right, x-94)
        else:
            left = max(left, x+94)
        span = max(0, right-left)
        errors.append(abs(width-span))
        require(errors[-1] < 2.5 and not (abs(light-x) < 71 and width > 0),
                f'harbour light occlusion mismatch at F{i}: {width:.2f} vs {span:.2f} px')
        if span > 5:
            require(mid is not None and abs(mid-(right+left)/2) < 2,
                    f'harbour light on wrong side of pier at F{i}')
            centres.append(abs(mid-(right+left)/2))
        if not width:
            hidden.append(i)
        if 4 < width < 36:
            edges[int(light > x)] += 1
    if ratio == 4:
        require(len(hidden) >= 93 and hidden == list(range(hidden[0], hidden[-1]+1))
                and min(edges) >= 18, 'incomplete occultation or reveal')
    else:
        require(not hidden and sum(edges) == 0, 'unexpected occlusion on mural')
    return dict(
        landmark_pairs=len(probes), near_travel_px=round(dn, 4), far_travel_px=round(df, 4),
        expected_ratio=ratio, observed_ratio=round(observed, 5),
        relative_travel_px=round(dn-df, 4), max_near_path_error_px=round(near_error, 4),
        max_far_path_error_px=round(far_error, 4), lens_width_checks=len(widths),
        max_lens_width_error_px=round(max(errors), 4), max_lens_centre_error_px=round(max(centres), 4),
        fully_hidden_frames=len(hidden), fully_hidden_range=[hidden[0], hidden[-1]] if hidden else [],
        partial_entry_exit_frames=edges)


def fault(b):
    options = ['-c:v', 'libx264', '-threads', '3', '-preset', 'veryfast', '-qp', '0',
               '-pix_fmt', 'yuv420p', '-r', '60', '-fps_mode', 'cfr']
    if b['depth_ratio'] == 1:
        # A mural is supposed to be flat. Damage the light instead.
        hide = "drawbox=x=545:y=426:w=60:h=60:color=0x182639:t=fill:enable=eq(n\\,150)"
        return ('black out the painted light at F150', 'harbour light occlusion mismatch at F150:',
                ['-vf', hide]+options)
    # Translate the complete opening image cyclically, not two local patches.
    # Use an even shift so every YUV420 sample can survive this lossless pan.
    graph = ('[0:v]trim=end_frame=1,loop=loop=299:size=1:start=0,settb=1/60,setpts=N,'
             'split[a][b];[a][b]hstack,crop=1920:1080:2*n:0,settb=1/60,setpts=N,'
             'setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709')
    return ('pan a single painted plane left 2 px per frame', 'depth mismatch:',
            ['-filter_complex_threads', '3', '-filter_complex', graph]+options)
