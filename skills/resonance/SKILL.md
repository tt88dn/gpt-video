---
name: resonance
description: Turn a short monophonic phrase into a six-lane water-garden animation, with visible note attacks, velocity-sensitive petals and decoded timing checks. Use for procedural music studies rather than arbitrary song transcription.
---

# Resonance · The water garden

Start with `briefs/resonance.json` in Render Skill Lab and run `python -m lab run resonance` from the repository root. The scene and synthesized score share one clock. No font, sample library, network service or external footage is required.

## Direct the phrase

- Establish the two swimming carp and the six blossoms before the first attack. In this study, the first and last notes open the same lower-left blossom. The returning motif climbs to the upper right before descending; that path, rather than a title card, marks the climax.
- Assign pitches to an ascending set of six seats. The supplied example uses MIDI 50, 57, 62, 65, 69 and 74 for lanes 0 through 5. Low is **bottom**; stereo follows **horizontal position**, alternating left and right. If moving flowers, adjust both `CENTERS` in `lab/scenes/resonance.py`, the independent measurement coordinates in `lab/cases/resonance.py` and the pan positions in `lab/sound/resonance.py`.
- Keep contact immediate, expansion delayed and release longer than the beat. Velocity controls core brightness, petal reach and the spread of the wakes. The fish swim underneath, never in front of a lit stamen. A quiet tail lets the final rings recede without another attack.

## Adapt and verify

Change the ordered integer `frame`, `midi`, `velocity` and `lane` entries together. Stay at 1080 × 1920 and 60 fps for this fixture: frame *f* starts at sample *800f* of 48 kHz stereo. Keep attacks at least 16 frames apart at velocities 45–122, allow six lead-in frames and about a second after the final note. The single-note pitch test is not designed for chords, overlapping attacks or arbitrary performances.

Inspect the **decoded** clip. For each blossom, measure the 13 × 13 RGB square centered on its stamen. Mean red must exceed 194 only for the eight frames beginning at the assigned onset; mean green during this interval should track `104 + 0.92 × velocity` within codec tolerance. Compare the full lane-time map, not just the number of lit frames: a one-frame shift or a lane swap can preserve that count. Check decoded audio against the same event list. Then watch a soft strike, the crest and the release at phone size. A correct core signal does not prove that every petal reads well or that a viewer likes the music.
