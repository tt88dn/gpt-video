---
name: crosslight
description: Animate a rack focus between two moving subjects. Check each subject's decoded edge spread against its own focus curve so a convincing overall blur cannot hide a misplaced transfer.
---

# Crosslight

Use when the audience should **look from one moving subject to another** without a cut. Give the two subjects different colours and matching high-contrast details. In this alpine crossing the coral cabin leads; its tiny window stars soften as the jade cabin's stars emerge. Let the two cars keep moving through the deliberately soft middle.

1. Edit [the brief](../../briefs/crosslight.json). Set `first` to `coral` or `jade`; set `cross_at` to a frame from 138 to 162 and `half_pull` to 54–74 frames. Use integers, counting from F0. The shot lasts 300 frames at 60 Hz.
2. Hold the early and late focus states long enough to see the handoff. Blur premultiplied colour and alpha together. Keep each lamp distinct from the windows used to check sharpness. Avoid camera motion or other blur that would contaminate those measurements.
3. Track each cabin **from its lamp**, then read both inside edges of the glass. Check every stripe against that cabin's target, not a whole-frame sharpness score. Both cabins should be equally soft at the crossing. A missing lamp or unreadable stripe blocks approval.

Install the [base](../../requirements.txt) and [motion](../../lab/motion/requirements.txt) dependencies, then run:

```sh
python -m lab run crosslight
python -m lab verify crosslight
python -m tools.crosslight_pair
```

Compare the first two columns of `build/crosslight/comparison.jpg`: the same glass detail appears on different cars. The last column is a valid midpoint, not a failed focus lock. See the [measurement rules](../../docs/complex-motion.md#crosslight-which-cabin-is-in-focus).

This is a check for authored Gaussian softness on two visible, calibrated edges per subject. It does not recover physical depth of field, prove that every feature is sharp, or predict audience attention. Recalibrate for different geometry, contrast, lenses or motion blur.
