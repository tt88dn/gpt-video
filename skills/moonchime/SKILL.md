---
name: moonchime
description: Stage a seamless oscillating loop and verify the subject's signed velocity across playback wrap. Use for pendulums, mechanical mobiles or swinging ornaments where matching endpoint poses can hide a stumble. This is not a generic frame-rate test.
---

# Moonchime

Watch the ruby, not the whole clock. The small turquoise planet circles once while the pendulum swings twice. Its continued movement can hide a stuck ruby from an ordinary duplicate-frame test.

1. Choose the join in [the brief](../../briefs/moonchime.json) **before** rendering. A `crossing` carries the stone right through the bottom of its arc. A `turn` lets it lose speed and reverse on the right. Start a quarter of a swing later for the turn; do not reverse a strip of frames. Use half-open playback: F299 is one step before F0, not an extra copy of F0.
2. Run `python -m lab run moonchime`, `python -m lab audit moonchime --local` and `python -m tools.moonchime_pair`. Play the MP4 twice without a player pause, then inspect the four rows in `build/moonchime/comparison.jpg`. The comparison command also renders the alternate join. Its last row is an intended change of direction, not an error.
3. In the [decoded check](../../lab/cases/moonchime.py), recover the centre from opposite edges of the red stone, ignoring its glint. Test all 300 two-dimensional steps, including F299 to F0, against a 674 px arm with 0.85 rad amplitude and a 150-frame period. Check the eleven steps from F294 to the next F5 closely. A correct distance or unsigned speed does not establish direction. Missing or ambiguous evidence fails the test.
4. The [paired run](../../tools/moonchime_pair.py) first swaps two lower plates on opposite sides of the cut. Both endpoint images and the join step still match. It then repeats the opening lower plate one frame early, leaving the upper planet in motion. Compare both with the unmodified turn. Fix a bad join by correcting sample ownership or the phase of the arc, not by crossfading over the error.

For a new design, change the [drawing](../../lab/scenes/moonchime.py), pivot, period and visible contour together. Calibrate thresholds on compressed good and bad examples. The rigid arm uses an authored sinusoidal rhythm, not a physical simulation. This test follows one visible landmark. It does not assess an occluded bob, every moving object, audio, player buffering or arbitrary live action.
