---
name: inkfall
description: Animate a drop separating from a moving glass tip and test the visible join, air gap and free flight. Use for flat side-view ink or water illustrations with a clear contrasting background.
---

# Inkfall

Two swallows follow a bead of ink above a paper boat. The image to protect is the first sliver of sky between the bead and the pen. A convincing silhouette can still be attached.

1. Frame the [scene](../../lab/scenes/inkfall.py) so the red lip, blue glint and paper between them stay visible. Give the ink a solid core. Keep the two birds outside that corridor. The shot ends above the paper, not at impact.
2. Set integer `release` in [the brief](../../briefs/inkfall.json) to `150` or `166`. This is the first free frame, counted from zero at 60 Hz. The second choice delays both the lift and the fall. Decide before testing. Do not move the target to fit a late render.
3. Install the base requirements and [pinned OpenCV](../../lab/motion/requirements.txt). Run `python -m lab run inkfall`, `python -m lab verify inkfall` and `python -m tools.inkfall_pair`. Inspect the MP4, both sheets and the seven-frame strip in `build/inkfall/`. Check the little fleck inside the faulty bead as well as its neck.
4. The [observer](../../lab/cases/inkfall.py) measures the two anchors, component count, neck width, gap, area and motion. Require every frame. A missing glint, an obscured gap or a thread below the four-pixel floor blocks review. Recalibrate the masks, limits and [paired edits](../../tools/inkfall_pair.py) together if the framing or palette changes.

[Method and limits](../../docs/complex-motion.md#inkfall-the-last-thread). This silent optical test measures visible ink, not volume, fluid dynamics or motion between samples.
