"""Afterbeat: a dry, sample-free percussion quartet with choke-on-restrike."""

import numpy as np

from lab.core import RATE, SPF, require


def _strike(note):
    """Synthesize ten frames. Colour comes from vibrating skins and filtered air."""
    lane = note['lane']
    power = note['velocity'] / 127
    rng = np.random.default_rng(4200 + 4 * note['frame'] + lane)
    t = np.arange(10 * SPF) / RATE
    noise = rng.standard_normal(len(t))

    def low(size):
        window = np.hanning(size)
        return np.convolve(noise, window / window.sum(), mode='same')

    def band(short, long):
        x = low(short) - low(long)
        return x / x.std()

    def decay(seconds):
        return np.exp(-t / seconds)

    # The drumhead starts taut and relaxes. Its overtones aren't a harmonic series.
    def skin(hz, drop, tau, modes):
        clock = hz * t + drop * tau * (1 - decay(tau))
        return sum(gain * np.sin(2 * np.pi * ratio * clock) * decay(life)
                   for ratio, gain, life in modes)

    if lane == 0:  # Rounded kick with a little wooden beater and shell.
        sound = skin(55, 104 * power, .017, [(1, 1, .110), (2.04, .29, .052),
                                             (3.13, .14, .031), (5.4, .09, .017)])
        sound += .22 * band(17, 103) * decay(.013)
    elif lane == 1:  # Hand drum: palm noise and several open, unequal modes.
        sound = skin(146 + 5 * power, 30 * power, .019, [(1, .72, .099), (1.54, .7, .065),
                                                       (2.18, .42, .043), (3.36, .3, .026)])
        sound += .44 * band(23, 123) * decay(.026)
    elif lane == 2:  # Snare skin, two slightly staggered claps, then the wires.
        sound = skin(181, 82 * power, .011, [(1, .9, .061), (1.61, .4, .038)])
        snaps = sum(np.exp(-((t - at) / .0035) ** 2) for at in (.005, .016))
        sound += band(19, 87) * (.49 * snaps + .34 * decay(.054))
        sound += .25 * band(7, 19) * decay(.093)
    else:  # Seeds hitting the shaker wall in a short front and a softer return.
        edges = np.arange(0, .172, .002)
        grains = np.interp(t, edges, rng.uniform(.31, 1, len(edges)))
        sweep = decay(.069) + .17 * np.exp(-((t - .073) / .021) ** 2)
        sound = (.76 * band(11, 24) + .34 * band(23, 67)) * grains * sweep

    sound *= -np.expm1(-t / .0007)
    sound *= (.34, .245, .205, .137)[lane] * power / np.sqrt(np.mean(sound ** 2))
    angle = (np.pi / 4) * (1 + (-.20, -.12, .13, .34)[lane])
    stereo = sound[:, None] * (np.cos(angle), np.sin(angle))
    # Short cross-room reflections live inside the same gate as the direct sound.
    stereo[257:, 1] += .11 * sound[:-257]
    stereo[401:, 0] += .09 * sound[:-401]
    return .77 * np.tanh(1.36 * stereo)


def synth(brief):
    """One voice at a time: taper the outgoing voice before a retrigger, not after."""
    notes = brief['notes']
    mix = np.zeros((brief['frames'] * SPF, 2))
    fade = np.cos(np.linspace(0, np.pi / 2, RATE // 200)) ** 2
    for i, note in enumerate(notes):
        start = note['frame']
        next_hit = notes[i + 1]['frame'] if i + 1 < len(notes) else brief['frames']
        end = min(start + 10, next_hit)
        wave = _strike(note)[:(end - start) * SPF]
        wave[-len(fade):] *= fade[:, None]
        mix[start * SPF:end * SPF] = wave
    return mix


def _stats(ref, got):
    """Measure both shape and scale: a nearly silent copy still correlates."""
    base = float(np.mean(ref ** 2) ** .5)
    rms = float(np.mean(got ** 2) ** .5)
    similarity = float(np.mean(ref * got)) / max(base * rms, 1e-15)
    return similarity, rms / max(base, 1e-15), rms


def _attacks(brief, pcm, master):
    require(pcm.shape == master.shape and np.isfinite(pcm).all(), 'invalid stereo PCM')
    lags, scores = [], []
    for note in brief['notes']:
        f = note['frame']
        start = f * SPF
        ref = master[start:start + 2 * SPF]
        area = pcm[start - SPF:start + 3 * SPF]
        dot = sum(np.correlate(x, y, 'valid') for x, y in zip(area.T, ref.T))
        energy = np.r_[0., np.cumsum(np.sum(area ** 2, axis=1))]
        scale = np.maximum(energy[len(ref):] - energy[:-len(ref)], 1e-15)
        lag = int(np.argmax(dot / np.sqrt(scale))) - SPF
        require(abs(lag) <= 24, f'attack mismatch at F{f}: {lag} samples late or early')
        lags.append(lag)
        for j in (start, start + SPF):
            score, gain, _ = _stats(master[j:j+SPF], pcm[j:j+SPF])
            require(score >= .90 and .70 <= gain <= 1.30,
                    f'attack mismatch at F{j // SPF}: similarity={score:.3f}, gain={gain:.3f}')
            scores.append(score)
    return dict(attacks=len(lags), attack_frames=len(scores), max_abs_lag_samples=max(map(abs, lags)),
                min_attack_similarity=round(min(scores), 6))


def check_attacks(brief, pcm):
    """Only match scheduled attacks. This deliberately cannot certify their releases."""
    return _attacks(brief, np.asarray(pcm, dtype=np.float64), synth(brief))


def _stereo(brief, pcm, master):
    """The fixture's panned hits should retain signed L−R, not dual mono."""
    scores, gains = [], []
    side = pcm[:, 0] - pcm[:, 1]
    guide = master[:, 0] - master[:, 1]
    for note in brief['notes']:
        f = note['frame']
        # By F+6 a double may already belong to a different strike.
        cut = slice(f * SPF, (f + 6) * SPF)
        score, gain, _ = _stats(guide[cut], side[cut])
        require(score >= .80 and .65 <= gain <= 1.35,
                f'stereo mismatch at F{f} (lane {note["lane"]}): '
                f'L-R similarity={score:.3f}, gain={gain:.3f}')
        scores.append(score)
        gains.append(gain)
    return dict(stereo_hits=len(scores), min_side_similarity=round(min(scores), 6),
                min_side_gain=round(min(gains), 6), max_side_gain=round(max(gains), 6))


def check_audio(brief, pcm):
    """Match attacks, body, silent releases and the fixture's stereo placement."""
    pcm = np.asarray(pcm, dtype=np.float64)
    master = synth(brief)
    result = _attacks(brief, pcm, master)
    # Latest hit owns each frame. A stale note-off must not kill its replacement.
    owners = {n['frame'] + age: (n['lane'], age) for n in brief['notes'] for age in range(10)}
    body, quiet = [], []
    for f, block in enumerate(pcm.reshape(-1, SPF, 2)):
        if f not in owners:
            rms = float(np.mean(block ** 2) ** .5)
            # AAC can smear a little attack energy into the preceding frame.
            limit = .006 if f + 1 in owners else .003
            require(rms < limit, f'release mismatch at F{f}: silent-frame RMS {rms:.5f}')
            quiet.append(rms)
            continue
        lane, age = owners[f]
        if age >= 2:
            score, gain, rms = _stats(master[f * SPF:(f + 1) * SPF], block)
            require(score >= .90 and .70 <= gain <= 1.30 and rms >= .003,
                    f'body mismatch at F{f} (lane {lane}, age {age}): '
                    f'similarity={score:.3f}, gain={gain:.3f}, RMS={rms:.5f}')
            body.append((score, gain, rms))
    peak = float(np.abs(pcm).max())
    require(peak < .97, 'overdriven decoded percussion')
    scores, gains, rms_values = zip(*body)
    result.update(_stereo(brief, pcm, master))
    return dict(result, sample_rate_hz=RATE, samples_per_channel=len(pcm),
                sample_peak=round(peak, 6), body_frames=len(body), silent_frames=len(quiet),
                min_body_similarity=round(min(scores), 6), min_body_gain=round(min(gains), 6),
                max_body_gain=round(max(gains), 6), min_body_rms=round(min(rms_values), 6),
                max_silent_rms=round(max(quiet), 6))
