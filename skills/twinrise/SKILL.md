---
name: twinrise
description: Stage two paper balloons in a side-by-side stereoscope. Check the signed position of each balloon relative to a visible frame, and catch an accidental eye swap that leaves the midpoint and apparent size intact. Use for registered stereo graphics with distinct, visible emblems.
---

# Twinrise

A star and a ring ride the same dawn wind in opposite directions. Let the balloons cross horizontally at F150. The brass frame and the small white screws are the reference for both views.

1. Set `star` to `near` or `far` in the [brief](../../briefs/twinrise.json) **before** the render. Positive left-minus-right disparity means near here. The ring stays at −16 px. Keep the white emblems, crown, side studs and basket inlays legible against the dark paper in the [artwork](../../lab/scenes/twinrise.py).
2. Install both sets of requirements in the README. Run `python -m lab run twinrise`, `python -m lab verify twinrise` and `python -m lab challenge twinrise`. Inspect the silent MP4 and decoded sheet under `build/twinrise/`. Each half is a separate 960 × 1080 picture, not an independent Full HD stream.
3. With the stock near brief, run `python -m tools.twinrise_pair`. In the [comparison](../../evidence/twinrise/comparison.jpg), read the star relative to the same dashed line in both crops. Its centre moves from right of the line to left in one view and the opposite way in the other. This reversal is valid throughout a far brief, not for five frames of a near one.
4. Reject a single incorrect offset. Treat a hidden screw, missing stud, incompatible registration, duplicated or covered emblem as **unknown**, never as a best guess. Rebuild the [gate](../../lab/cases/twinrise.py) and controls if the camera model, artwork or trajectories change.

Read the [measurement notes](../../docs/complex-motion.md#twinrise-which-side-of-the-frame). The test measures graphic offsets, not real-world distance, viewer comfort or arbitrary stereo footage.
