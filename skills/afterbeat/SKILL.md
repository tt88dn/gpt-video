---
name: afterbeat
description: Animate a four-pad percussion machine and test repeated hits against decoded sound, light and felt contact. Use when the next hit must own its entire release even if an earlier timer fires.
---

# Afterbeat · A double is not one long note

Give each tin bird a voice, left to right: kick, hand drum, snare with claps, shaker. Let the other players look towards the next stroke. A long wind-up fits a single hit; a close double needs a short rebound so the felt reaches the drum **twice**. Show two white flashes, with amber in between. No title card or count-in is needed.

## Play the score

Start with [the brief](../../briefs/afterbeat.json). Run from the repository root:

```sh
python -m lab run afterbeat
python -m tools.afterbeat_pair
python -m lab audit afterbeat --local
```

Open `build/afterbeat/afterbeat.mp4`, then compare `stale.mp4` and `comparison.jpg`. In the supplied 120 BPM swing, listen to the kick at F168 and F174. The first stroke would switch off at F178. The second owns F174–183, **including F178**. Leave the lamp amber and the drum audible through F183. At F184 both must be off.

## Edit and retest

- Change integer `frame`, `lane` (0–3) and `velocity` (65–123) together. Use all four pads between F6 and F336. Leave at least 12 frames between strokes except for a six-frame double on the same pad. Include at least one double; no triples or chords. This timing leaves a measurable gap after each release.
- Work at 1920 × 1080, 60 fps. Each frame maps to 800 stereo samples at 48 kHz. The 352-frame cut contains exactly 275 AAC blocks per channel. Fade the outgoing voice **before** a restrike. Do not let a queued note-off or room reflection outlive its owner.
- At each onset check the black felt sole against the skin, not only the illumination. Read the front lens: two frames of white, eight of amber, then dark unless replaced. If changing the layout or palette, recalibrate the four regions in [the independent verifier](../../lab/cases/afterbeat.py) and the off-state crops in [the control](../../tools/afterbeat_pair.py).
- Check every scheduled attack, every remaining body frame and each gap on **decoded AAC**. Waveform similarity alone accepts a very quiet copy; compare level as well. Check the signed left-minus-right signal for each strike: the two channels can collapse to dual mono without losing a single attack. Confirm that both MP4s retain the same strike schedule while the bad one loses six frames after each double. Do not accept a failed decode or a different onset as evidence of a release fault.

The lamp test reads the lens centre, not its whole rim. Felt contact is a visible pose test, not a collision simulation. The audio test matches this synthesized score; it does not transcribe arbitrary percussion. Replay the clip with and without sound to judge whether the rebounds and musical accents read together.
