---
name: overtone
description: Animate a visible standing wave between two moving bridges and check its signed profile after encoding. Use for slow-motion, single-mode string illustrations with translation, not concert footage or sound synthesis.
---

# Overtone

A single luminous thread joins two peacocks on a carved zither. The moon and sun bracket the midpoint. In the second mode, **when one arch rises the other must dip**. A pair of equally high arches is still wrong.

1. Give each bridge two visible stones and leave the space between the birds dark. Keep a visible core through the halo, especially at the two attachments and the centre. Translate the [instrument](../../lab/scenes/overtone.py) as a unit. No roll, zoom, cuts or covered bridge stones.
2. In [the brief](../../briefs/overtone.json) choose integer `mode: 2` for two opposing lobes with a fixed centre, or `mode: 1` for one arch whose centre moves. These are idealized modes, not a typical pluck. Show 40 or 80 frames per cycle respectively. Changing the sampling rate or drawing closer to a crossing needs fresh calibration.
3. With the base requirements and [OpenCV](../../lab/motion/requirements.txt) installed, run `python -m lab run overtone`, `python -m lab verify overtone`, then `python -m tools.overtone_pair`. Open the MP4 and comparison in `build/overtone/`. Look from F147 through F153. The wrong half changes sides for five frames without changing its distance from rest.
4. The [observer](../../lab/cases/overtone.py) reads the stones before the string. Never replace a lost attachment or hidden column with the planned curve. Test both the direction and magnitude of every visible column. Only allow a flat strand at explicit zero crossings. Test the [negative control](../../tools/overtone_pair.py) against the new framing before trusting a different drawing.

[Limits and controls](../../docs/complex-motion.md#overtone-the-sign-of-a-string). This silent optical study measures relative motion in the delivered pictures. It cannot determine tension, pitch, inter-frame vibration or how a real instrument sounds.
