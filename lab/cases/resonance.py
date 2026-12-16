"""Decoded probes and fault injection for resonance."""
from lab.core import require, SPF

FORMAT = (1080, 1920, 480, True)


def validate(brief):
    notes = brief['notes']
    require(2 <= len(notes) <= 28, 'invalid note count')
    prev = -20
    for note in notes:
        f, lane, pitch, vel = [note[key] for key in ('frame', 'lane', 'midi', 'velocity')]
        require(all(type(v) is int for v in (f, lane, pitch, vel)), 'integer notes required')
        require(6 <= f <= 420 and f-prev >= 16, 'attack spacing/tail out of range')
        require(0 <= lane <= 5 and pitch == [50,57,62,65,69,74][lane] and 45 <= vel <= 122,
                'lane, pitch or velocity out of range')
        prev = f


def measure(frame, b, rgb):
    # Fixed art-space coordinates are specified independently of the renderer.
    centers = ((290,1510),(777,1300),(301,1010),(767,810),(296,568),(742,328))
    active = {n['lane']: n for n in b['notes'] if 0 <= frame-n['frame'] < 8}
    max_error = 0
    for lane,(x,y) in enumerate(centers):
        r,g,_ = rgb[y-6:y+7,x-6:x+7].mean(axis=(0,1))
        require(bool(r>194) == (lane in active), f'wrong lotus state at F{frame} lane {lane}')
        if lane in active:
            err = abs(g - (104 + .92*active[lane]['velocity']))
            require(err <= 9, f'wrong lotus intensity at F{frame} lane {lane}: {g:.1f}')
            max_error = max(max_error, float(err))
    return max_error


def keyframes(b):
    notes = b['notes']
    return sorted({0, *(notes[round(i*(len(notes)-1)/3)]['frame'] for i in range(4)), b['frames']-1})


def summarize(b, probes):
    return dict(lane_frame_states=6*len(probes), attacks=len(b['notes']),
                   max_intensity_error=round(max(probes),3))


def fault(b):
    fault = 'delay only audio by 4 frames'
    why = 'Attack mismatch'
    args = ['-c:v', 'copy', '-af', f"adelay={4*SPF}S:all=1,atrim=end_sample={b['frames']*SPF}",
            '-c:a', 'aac', '-b:a', '256k']

    return fault, why, args
