---
name: mothglass
description: Animate a ray crossing two parallel faces and verify its signed lateral shift in decoded frames. Use for a fixed side view of a turning clear tile when a parallel exit direction could hide the wrong bend.
---

# Mothglass

Frame a night flower on the left and a moth at the far spark. Use gold, ivory and rose for the three painted sections of a single ray. Keep both turquoise edges visible. The colours identify the sections; they do not represent a spectrum.

1. Install the base and [motion requirements](../../lab/motion/requirements.txt). From the repository root run `python -m lab run mothglass`. Play `build/mothglass/mothglass.mp4` and inspect the [decoded sheet](../../evidence/mothglass/sheet.jpg).
2. At F0 and F120 all three sections line up. These frames can expose a gap, **not** identify the material. At F60 the spark travels down, at F180 it travels up. Follow each join as the cyan edges swing. Both outside sections stay horizontal.
3. Change `index_ratio` in the [brief](../../briefs/mothglass.json) from 1.5 to 1.25, the ratio of the inside index to the outside index. Rerun. The spark moves less, not in reverse. Keep the same medium outside both faces. Never tune the declared value to a damaged file.
4. Restore 1.5 and rerun. Use `python -m lab verify mothglass`, `python -m lab challenge mothglass` and `python -m tools.mothglass_pair`. Compare the [three paths](../../evidence/mothglass/comparison.jpg) and [measurements](../../evidence/mothglass/paired.json). Step through F119–121 of the drop control.

The [gate](../../docs/complex-motion.md#mothglass-which-way-does-the-spark-move) needs the calibrated inks, face lengths, dial, spark and view. Reject unsupported or obscured evidence. This checks a side-on drawing, not three-dimensional optics or the identity of real glass.
