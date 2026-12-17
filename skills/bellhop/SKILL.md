---
name: bellhop
description: Stage a revolving two-bell duet and check which side each struck note belongs to, even when both ring together. Use for calibrated original stereo animation, not general audio separation.
---

# Bellhop

Give each enamel bell a distinct voice. Play coral's low D alone, then aqua's high A. Bring the hammers down together before the platform turns. Repeat the chord after they exchange places, then send them home. A closed eye or a burst of sparks is not proof of contact.

1. Install the base and [motion requirements](../../lab/motion/requirements.txt). From the repository root run `python -m lab run bellhop`. Inspect the [decoded sheet](../../evidence/bellhop/sheet.jpg) and play `build/bellhop/bellhop.mp4` in stereo.
2. At F56 look for the low bell on the left. Follow its pink stud through the crossing at F84. At F120 it should ring from the right while the high bell rings from the left. Step one frame either way and check the dark gap above each lime pad.
3. Set `listener` in the [brief](../../briefs/bellhop.json) to `backstage` for a listener facing the audience. Render again. The picture must stay put; reverse every sound direction, not just the second chord. Restore `audience` and rerun before comparing the reference evidence.
4. Run `python -m lab verify bellhop`, `python -m lab challenge bellhop` and `python -m tools.bellhop_pair`. Open the [comparison](../../evidence/bellhop/comparison.jpg) and [measurements](../../evidence/bellhop/paired.json). Check each struck tone against its own visible position, not the total channel levels.

Keep the camera fixed and the instruments apart at impact. Missing studs, an obscured hammer, a centred strike, an inseparable voice or an unmarked listening perspective means **not verified**. Recalibrate the [test](../../docs/complex-motion.md#bellhop-which-bell-rang-on-the-right) for other views, scores, instruments or mixes. This does not infer where a listener perceives sound.
