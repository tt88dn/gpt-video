---
name: lanternwheel
description: Animate paired sliding lanterns on a spinning toy and check the signed angular steps against their visible radii. Use for a calibrated overhead free or motor-driven carousel, not for estimating torque from arbitrary footage.
---

# Lanternwheel

Give the audience two ways to see a change in speed. Mark the outer dial with stationary ticks. Hang a scarlet globe beside a violet pin and an ice globe beside a lime pin. Keep the little amber key on just one flank of the violet arm. It distinguishes a reflection from a genuine reversal.

1. Install the base and [motion requirements](../../lab/motion/requirements.txt). Run `python -m lab run lanternwheel`. Play `build/lanternwheel/lanternwheel.mp4`. Compare the [decoded frames](../../evidence/lanternwheel/sheet.jpg) at F0, F94, F120 and F239. The lamps close in, the arm gains speed, then both changes unwind. The shaft never reverses.
2. Change only `drive` in the [brief](../../briefs/lanternwheel.json) to `motor`. Rerun. Both trips take two turns, but now the tick spacing per exposure stays even. To test the other direction separately, set `drive` back to `free` and `turns_clockwise` to −2. Do not mirror the picture. These are different briefs; do not change a brief to excuse a bad delivery.
3. Restore `free` and 2 turns. Rerun, then use `python -m lab verify lanternwheel`, `python -m lab challenge lanternwheel` and `python -m tools.lanternwheel_pair`. Check the [comparison](../../evidence/lanternwheel/comparison.jpg) and [paired readings](../../evidence/lanternwheel/paired.json). Step through F120–123 of `swap.mp4`. A short backward step can hide inside a correct total.

Use the [gate](../../docs/complex-motion.md#lanternwheel-two-turns-two-clocks) only with a known drive, equal point masses, the specified hub inertia, an uninterrupted overhead view and a trusted upper bound on angular travel between exposures. Missing identity or sampling evidence blocks approval. This is an illustrated timing test, not a machine assessment.
