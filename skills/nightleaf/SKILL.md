---
name: nightleaf
description: Animate a sliding paper forest and verify which parts of a printed owl show through its two windows. Use when a flat foreground mask must hide a known stationary silhouette without leaking, erasing or swapping visible details.
---

# Nightleaf

Two holes in a moving storybook page briefly frame one eye and a feathered wing. The owl stays on the page behind them. Its area and centre alone cannot tell whether its eye is in the right place.

1. In the [brief](../../briefs/nightleaf.json), choose a window `radius` of `62` or `78` pixels. Keep the owl warm, the hill cool and its straight edge and both inner rims distinct in cyan. The approved flat outline and pupil centres are independent of the [artwork](../../lab/scenes/nightleaf.py).
2. Install both requirement files from the README. Run `python -m lab run nightleaf`, `python -m lab verify nightleaf`, `python -m lab challenge nightleaf` and `python -m tools.nightleaf_pair`. Inspect the MP4, both decoded sheets, comparison and receipts under `build/nightleaf/`.
3. Check the uncovered bird at F0, the peek at F103, the covered page at F167 and the return at F260. The [gate](../../lab/cases/nightleaf.py) fits the slide from each decoded frame. Outside the boundary guard, reject coherent patches of bird on paper or paper on bird. Check exposed pupil ink separately. Do not complete a shape through the hill.
4. In the [paired check](../../tools/nightleaf_pair.py), confirm that moving the same amount of ink in opposite directions changes only F101 through F105. The wider opening must pass its own brief, not the smaller one. A broken edge, incomplete rim or unreadable patch is unknown, not a pass.

Read the [calibration notes](../../docs/complex-motion.md#nightleaf-which-side-of-the-paper). Full cover tests absence only. Boundary slivers may have no measurable interior. This does not check invisible anatomy, tiny flecks, every printed feature or arbitrary footage. Rebuild the stencil, colour ranges, guard and controls for different art, motion or delivery settings.
