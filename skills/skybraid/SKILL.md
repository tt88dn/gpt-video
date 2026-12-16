---
name: skybraid
description: Stage an animated two-colour paper weave and verify which ribbon crosses on top. Use when motion and endpoints can be correct but a local layer swap would break the pattern.
---

# Skybraid

Hang the sun and moon in the two open loops of a paper mobile. Let the loops breathe in opposition. The four rosettes drift up and down while the entire weave sweeps sideways and back in five seconds. Keep the camera locked and give each colour a continuous core, with trim narrow enough not to obscure it.

1. Write the order from left to right **before** drawing. In [the brief](../../briefs/skybraid.json), set `first_over` to `jade` for jade, rose, jade or `rose` for the inverse. These are two valid designs, not permission to change order mid-shot.
2. In [the artwork](../../lab/scenes/skybraid.py), draw both paths and repaint only the necessary middle span. Leave four straight, individually readable arms around each crossing. Put the decorative stars on the bends, away from those arms. Keep all the flower centres in view.
3. Install the base and [motion requirements](../../lab/motion/requirements.txt). From the repository root run `python -m lab run skybraid`, `python -m lab verify skybraid` and `python -m tools.skybraid_pair`. Inspect the MP4, sheets and comparison under `build/skybraid/`.
4. Trace both colours across each crossing at F147, F150 and F153. In the failed version only the middle switches for five frames. In the valid alternative **all three** start reversed and stay that way. Check the ending, but never accept it as proof of the preceding order.
5. For new art, recalibrate the [observer](../../lab/cases/skybraid.py) and [paired controls](../../tools/skybraid_pair.py). Recover paths from visible edges on both sides before testing which colour continues. A covered arm, ambiguous overlap or missing rosette blocks approval. Never complete a path from the requested timing.

See [measurement and limits](../../docs/complex-motion.md#skybraid-which-ribbon-is-on-top). This tests the visible order in a particular flat illustration, not real textile tension, hidden surfaces, perspective or arbitrary knots.
