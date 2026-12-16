---
name: tintango
description: Animate two translucent stage paddles crossing a moving checkerboard. Verify which gel is in front from the decoded mixture, even if all the outlines and uncovered colours are right. Use for local source-over order faults in flat motion graphics.
---

# Tintango

Let the eye follow the colour, not a label. Two frames glide past each other on a velvet stage. Where they overlap, the checker still moves but takes on the front gel's tint.

1. Set `front` to `coral` or `lagoon` in the [brief](../../briefs/tintango.json) before rendering. In the [artwork](../../lab/scenes/tintango.py), keep both gels at 60% opacity, both checker tones visible throughout the crossing, the four opaque side lamps and clear strokes along each frame.
2. Install the base and motion requirements from the README. Run `python -m lab run tintango`, `python -m lab verify tintango` and `python -m lab challenge tintango`. Inspect the new video and sheet under `build/tintango/`. Follow the same moving square through a bare area, one gel and both gels. Check both crossings.
3. With the stock coral brief, run `python -m tools.tintango_pair`. Compare the [two approved orders](../../evidence/tintango/comparison.jpg) and the small patch on F73–77. Look for the one-frame swap on the return at F225. A correct mean colour does not clear an island of reversed pixels.
4. Reject any reversed sample. Mark an obscured reference, missing rim, poor colour separation, thin interior or unresolved mixture **not verified**. Do not assign the closest order or infer a hidden edge. Restore the evidence and rerun the [gate](../../lab/cases/tintango.py) after any edit.

Read the [measurement notes](../../docs/complex-motion.md#tintango-which-gel-is-in-front) before changing the palette, opacity, sampling grid or colour pipeline. This checks flat code-value compositing on this stage, not optical transmission or arbitrary footage.
