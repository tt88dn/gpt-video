---
name: daybeam
description: Animate a two-link illustrated desk lamp over a flowering plant. Test the bend side, motion and painted links independently in decoded footage, even when both ends and lengths agree. Use for a flat view with three visible pivots.
---

# Daybeam

A night lamp reaches across the sill. The flower opens in its light, then curls back into a bud. The blue base travels too: a fixed screen position is not a useful test for this shot.

1. Choose `above` or `below` for `elbow` in the [brief](../../briefs/daybeam.json). The blue and green centres set the baseline. The pink centre must stay on the chosen side as the links open to their widest pose at F150 and close again. Keep the seam from F299 back to F0 smooth.
2. Keep three enamel colours and two unbroken inlays legible in the [artwork](../../lab/scenes/daybeam.py). Do not derive a missing elbow from the other two points. Two different pictures have the same reach and both link lengths.
3. Install the root requirements and [pinned OpenCV wheel](../../lab/motion/requirements.txt). Run `python -m lab run daybeam`, `python -m lab verify daybeam` and `python -m tools.daybeam_pair`. Review the MP4, sheets, comparison and JSON in `build/daybeam/`. Inspect the five reflected poses and the first recovered frame: the pose at F153 is right but the incoming step is wrong.
4. The [profile](../../lab/cases/daybeam.py) fits the mint and orange stripes without using the pivots. Check both against their own ends, not just against each other. Require the alternate assembly to pass its own brief and fail the original. An obscured stripe, hidden elbow or nearly straight pose must block approval as unknown.
5. For another illustration, recalibrate colours, frame bounds, stripe width and the [control crops](../../tools/daybeam_pair.py) as a set. Retest the two valid assemblies and each defect. Do not inherit this receipt or its pixel tolerances.

[Method and limits](../../docs/complex-motion.md#daybeam-two-ways-to-reach-the-same-flower). This is a silent, front-facing drawing, not a physical mechanism test. Petals and lighting are for visual review.
