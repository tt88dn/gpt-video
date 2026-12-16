"""Opt-in, camera-relative torso direction during ONE authored shot phase."""
from math import isfinite


def number(x):
    return type(x) in (int, float) and isfinite(x)


def validate(phase, frames):
    keys = {'first','last','angle_deg','tolerance_deg'}
    if not isinstance(phase,dict) or set(phase) != keys:
        raise ValueError('Supply one inclusive frame range, target and tolerance.')
    start,end = phase['first'],phase['last']
    if not (type(start) is type(end) is int and 0 <= start <= end < frames):
        raise ValueError('Invalid phase frame range.')
    target,limit = phase['angle_deg'],phase['tolerance_deg']
    if not (number(target) and -180 <= target <= 180 and number(limit) and 0 <= limit < 180):
        raise ValueError('Invalid direction or tolerance in degrees.')


def evaluate(angles, phase):
    """One angle per frame, clockwise from screen up. None withholds observation."""
    validate(phase,len(angles))
    start,end = phase['first'],phase['last']
    errors,unknown,misses = {},[],[]
    for f in range(start,end+1):
        obs = angles[f]
        if not number(obs) or not -180 <= obs <= 180:
            unknown.append(f)
            continue
        residual = abs((obs-phase['angle_deg']+180)%360-180)
        errors[f] = residual
        if residual > phase['tolerance_deg']:
            misses.append(f)
    # Never erase known misses just because other samples are unavailable.
    return dict(status='MISS' if misses else 'UNKNOWN' if unknown else 'MATCH',
                phase=dict(phase), observed=len(errors), unknown_frames=unknown,
                missed_frames=misses,
                peak_error_deg=round(max(errors.values()),4) if errors else None)
