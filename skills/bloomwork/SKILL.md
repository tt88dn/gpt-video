---
name: bloomwork
description: Animate two illustrated gears and test their relative phase, not just their speeds. Use for exposed decorative wheels with visible shafts and alternating teeth in a locked front view. Not a mechanical simulator or a general footage detector.
---

# Bloomwork

The two flowers wind in opposite directions. Both slow, turn together and unwind. The red stones identify which petals are turning; the dark line between the teeth tells a different story.

1. Set the turquoise wheel's `first_direction` to `clockwise` or `counterclockwise` in [the brief](../../briefs/bloomwork.json). Set `turn_frame` between 200 and 280. Give the 24-tooth wheel 450° of travel before the turn. The 18-tooth partner must move 600° in the other direction. Start with a tooth opposite a gap.
2. Install [the pinned OpenCV wheel](../../lab/motion/requirements.txt) in the lab environment. Run `python -m lab run bloomwork`, `python -m lab audit bloomwork --local` and `python -m tools.bloomwork_pair`. Inspect the MP4, the reversal and the matched crops in `build/bloomwork/comparison.jpg`. The comparison also renders a deliberately offset master and four local controls.
3. In the [gate](../../lab/cases/bloomwork.py), check the stones over a full revolution, both free tooth arcs, each individual pitch and both visible edges at the mesh. A correct speed ratio cannot catch a fixed phase slip. A full tooth of rotation can be invisible to the repeating rim but obvious at a stone. An obscured or duplicated stone blocks approval.
4. Correct the offending motion layer and regenerate the evidence. Do not turn off a local test because the other wheel, camera or background is moving.

For a new view, remeasure pivots, tooth count, palette, radial bands, angle targets, silhouette envelope and tolerances. Test a good reversal and an isolated wrong one. Follow the [complex-motion checklist](../../docs/complex-motion.md). This flat illustration does not establish hidden contact, physical clearances, torque, safety or arbitrary mechanical accuracy.
