"""Original, sample-free felt strings. All event times are integer video frames."""

from math import cos, pi, sin, sqrt

import numpy as np

RATE = 48_000
# Corresponding left/right of the six depicted flowers, not a piano keyboard.
_PAN = (-0.46, 0.44, -0.44, 0.42, -0.45, 0.37)


def _strike(time, hz, velocity, felt, seed):
    """Damped string modes with a short, filtered hammer transient."""
    power = velocity / 127
    tone = np.zeros_like(time)
    # The small initial stretch relaxes quickly; the two strings beat slowly.
    clock = time + 0.000085 * power * (1.0 - np.exp(-time / 0.018))
    for k, level in enumerate((1, .74, .53, .16, .29, .175, .13, .105, .064, .048, .028), 1):
        mode_hz = hz * k * sqrt(1.0 + (k * k - 1) * .000125)
        if mode_hz >= RATE * .45:
            break
        # Real strings lose high modes first. Softer felt rolls them off further.
        phase = 2 * pi * mode_hz * clock
        shape = np.sin(phase + .037 * k * k) * .58 + np.sin(phase * 1.00265 + .19 * k) * .42
        decay = 1.72 + .0021 * hz + (k - 1) * (0.64 + .09 * k)
        bright = np.exp(-(.03 + .11 * felt + .20 * (1 - power)) * (k - 1))
        bloom = 1 - (.54 / k) * np.exp(-time * 47)
        tone += level * bright * np.exp(-time * decay) * shape * bloom

    tone *= -np.expm1(-time / (.0011 + .0018 * felt))
    # Felt contact: band-pass a seeded excitation instead of adding a click.
    n = min(len(time), RATE // 14)
    rng = np.random.default_rng(seed)
    noise = rng.standard_normal(n + 80)
    smooth = lambda size: np.convolve(noise, np.hanning(size) * 2 / (size - 1), "same")[40:40+n]
    tap = smooth(17) - smooth(61)
    u = time[:n]
    tone[:n] += 1.75 * tap * np.exp(-u * 96) * (-np.expm1(-u * 1700))
    return tone * power ** 1.3 * (220 / hz) ** .16


def synth(brief):
    """Return a deterministic (samples, 2) float64 mix at 48 kHz."""
    fps = brief["fps"]
    if not isinstance(fps, int) or fps <= 0 or RATE % fps:
        raise ValueError("fps must divide 48000")
    step = RATE // fps
    length = brief["frames"] * step
    piano = np.zeros((length, 2))
    params = brief.get("sound", {})
    felt = float(params.get("felt", .62))
    width = float(params.get("width", .68))
    room = float(params.get("room", .20))
    tuning = float(params.get("tuning_hz", 440))
    if not (400 <= tuning <= 480 and all(0 <= v <= 1 for v in (felt, width, room))):
        raise ValueError("Use 400–480 Hz and felt, room, width between zero and one")
    if not brief["notes"]:
        raise ValueError("Resonance needs an audible phrase")
    prev = -1
    for ev in brief["notes"]:
        f, pitch, vel, lane = (ev[k] for k in ("frame", "midi", "velocity", "lane"))
        if (not all(type(v) is int for v in (f, pitch, vel, lane))
                or not (prev < f < brief["frames"] and 21 <= pitch <= 108
                        and 1 <= vel <= 127 and 0 <= lane < 6)):
            raise ValueError("Invalid or non-increasing piano event")
        prev = f
        pos = f * step
        count = min(length - pos, 2 * RATE)
        t = np.arange(count) / RATE
        hz = tuning * 2 ** ((pitch - 69) / 12)
        tone = _strike(t, hz, vel, felt, seed=1000 * f + pitch)
        tone *= np.minimum(1.0, (2.0 - t) * 20)
        angle = pi / 4 * (1 + width * _PAN[lane])
        piano[pos:pos + count] += tone[:, None] * (cos(angle), sin(angle))

    mix = piano.copy()
    for lag, weight in ((531, .49), (883, .34), (1395, -.28), (2061, .22),
                        (3071, .16), (3989, -.14), (5189, .1), (7133, .08)):
        mix[lag:] += piano[:-lag, ::-1] * (room * weight)
    # Diffuse room reflections, fixed seed to keep phase stable across runs.
    taps = RATE
    rt = np.arange(taps) / RATE
    env = np.maximum(0, 1.0 - np.exp((.028 - rt) * 60)) * np.exp(-rt * 5)
    nfft = 1 << (length + taps - 2).bit_length()
    source = np.fft.rfft(np.mean(piano, axis=1), n=nfft)
    for channel in (0, 1):
        kernel = np.random.default_rng(channel).standard_normal(taps) * env
        kernel /= np.sqrt(np.sum(kernel ** 2))
        mix[:, channel] += room * .78 * np.fft.irfft(source * np.fft.rfft(kernel, n=nfft), n=nfft)[:length]
    # Keep a final release; never trim a nonzero sample.
    fade = min(length, RATE // 3)
    mix[-fade:] *= np.cos(np.linspace(0, pi / 2, fade))[:, None] ** 2
    mix = np.tanh(mix * .52)
    return mix * (.64 / np.max(np.abs(mix)))


def _locate(template, samples, radius):
    """Find the best stereo match; normalize each candidate's local energy."""
    energy = np.r_[0., np.cumsum(np.sum(samples ** 2, axis=1))]
    windows = np.maximum(energy[len(template):] - energy[:-len(template)], 1e-18)
    dot = sum(np.correlate(x, y, mode="valid") for x, y in zip(samples.T, template.T))
    match = dot / np.sqrt(windows * max(np.sum(template ** 2), 1e-18))
    index = int(np.argmax(match))
    return index - radius, float(match[index])


def check_audio(brief, decoded):
    """Check one decoded copy of this sparse, monophonic fixture, not arbitrary music.

    Attack sync is a local PCM match against a regenerated master. Pitch is an
    independent dominant positive spectral change measured on the decoded mix.
    Use separated notes and leave at least 86 ms on both ends of each attack.
    """
    decoded = np.asarray(decoded, dtype=np.float64)
    master = synth(brief)
    if decoded.shape != master.shape or not np.isfinite(decoded).all():
        raise ValueError("Expected finite stereo PCM at 48 kHz and exact score length")
    peak = float(np.max(np.abs(decoded)))
    if peak > .97 or peak < .01:
        raise ValueError("Silent or overdriven decoded mix")

    step = RATE // brief["fps"]
    radius = 4 * step
    span = 4_128
    taper = np.hanning(span)
    nfft = 65_536
    tuning = float(brief.get("sound", {}).get("tuning_hz", 440))
    lags, matches, errors = [], [], []

    def spectrum(pcm):
        return np.abs(np.fft.rfft(pcm.mean(axis=1) * taper, n=nfft))

    for event in brief["notes"]:
        f = event["frame"]
        pos = f * step
        if pos < max(span, radius) or pos + span + radius > len(decoded):
            raise ValueError(f"Frame {f} lacks the margins for attack verification")
        lag, match = _locate(master[pos:pos + span], decoded[pos - radius:pos + span + radius], radius)
        if abs(lag) > step / 2 or match < .96:
            raise ValueError(f"Attack mismatch at frame {f}: lag={lag} samples, similarity={match:.4f}")
        lags.append(lag)
        matches.append(match)
        jump = spectrum(decoded[pos:pos + span]) - spectrum(decoded[pos - span:pos])
        observed = int(np.argmax(jump)) * RATE / nfft
        expected = tuning * 2 ** ((event["midi"] - 69) / 12)
        cents = 1200 * np.log2(max(observed, 1) / expected)
        if abs(cents) > 35:
            raise ValueError(f"Pitch mismatch at frame {f}: observed {observed:.1f} Hz")
        errors.append(float(abs(cents)))

    # The matched windows alone would miss damage between attacks or to the tail.
    rms_error = float(np.sqrt(np.mean((decoded - master) ** 2) / np.mean(master ** 2)))
    if rms_error > .15:
        raise ValueError(f"Whole-mix relative RMS error {rms_error:.3f} exceeds 0.15")
    return {
        "sample_rate_hz": RATE,
        "samples_per_channel": len(decoded),
        "attacks": len(lags),
        "local_lags_samples": lags,
        "max_abs_lag_samples": max(map(abs, lags)),
        "min_attack_similarity": round(min(matches), 6),
        "max_pitch_error_cents": round(max(errors), 2),
        "sample_peak": round(peak, 6),
        "relative_rms_error": round(rms_error, 6),
    }
