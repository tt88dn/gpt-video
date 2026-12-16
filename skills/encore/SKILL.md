---
name: encore
description: Block and verify a held torso direction in a silent, cut-paper stage gesture. Use when a smooth motion still lands in the wrong pose, not for judging anatomical or medical correctness.
---

# Encore

Let the dancer present the star. Stage a readable silhouette first, then decide **which direction belongs to which beat** before viewing the output. The arms rise, a star travels above the fingertips and the dancer leans away again. Hold the upper body while the star crosses; neither the skirt nor a moving background proves the performer hit the mark.

1. In [the brief](../../briefs/encore.json), set the `hold` direction from −15° to +15° and the tolerance from 1° to 5°. Positive rotates from screen up towards screen right. Keep the inclusive F120–149 window for this staging. A different beat requires reblocking the lead-in, arm clearance, return and negative control.
2. Run from the repository root: `python -m lab run encore`, then `python -m lab audit encore --local`. Inspect the four-second MP4 and decoded contact sheet. Look for the tilt at the waist, hand/star clearance and the release as well as the pose itself.
3. Run `python -m lab.posture.encore`. The independent decoder tracks the mint brooch relative to the blue buckle. A lossless control rotates the upper silhouette gradually. It must miss the requested direction on **all 30 samples**, yet match a second, deliberately different direction on those very same decoded frames. The comparison checks the lower image and the approach and release independently.
4. Change only `angle_deg` from 0 to 15. The old receipt is stale and the original MP4 should fail the new target. Rebuild to see the intentional lean. Do not retune the tolerance to accept a faulty animation.

These are [projected phase checks](../../docs/posture.md), not balance or anatomy tests. Keep the camera fixed and both costume anchors visible. Unobservable anchors are not a match. The separate human-footage adapter is optional; this drawing does not require a model.
