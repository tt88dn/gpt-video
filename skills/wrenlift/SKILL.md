---
name: wrenlift
description: Animate a bird riding a rotating oval and check real projected support across a visible flat face or narrow probe. Use for front-view toy mechanisms where a correct spin and correct endpoints can hide an intersection.
---

# Wrenlift

Keep the seat level and show the whole mint rim. One clockwise revolution raises the bird twice. The rose stone marks the rotating end. The little blue slider points at the place where the red shoe should touch, not at the pivot.

1. Install the base and [motion requirements](../../lab/motion/requirements.txt). Run `python -m lab run wrenlift` at the repository root. Inspect the [decoded sheet](../../evidence/wrenlift/sheet.jpg) and play `build/wrenlift/wrenlift.mp4`.
2. Look at F0, F24, F60 and F90. The contact leaves the middle, travels almost 108 px left and returns before crossing right. The rising shoulder, not a vertical line through the axle, carries the broad shoe. At F32 a wide shoe driven only by the middle would cut deep into the rim.
3. Change `follower` in the [brief](../../briefs/wrenlift.json) from `flat` to `probe` and render again. Keep the red tip 24 px wide. It rests on the highest point **inside its own footprint**, often at a corner. Neither the global high point nor the exact middle is a general substitute. The probe and the brief must agree.
4. Restore `flat`, rerun, then use `python -m lab verify wrenlift`, `python -m lab challenge wrenlift` and `python -m tools.wrenlift_pair`. Compare the [three contacts](../../evidence/wrenlift/comparison.jpg) and [measurements](../../evidence/wrenlift/paired.json). Step across F59–61 in the raised copy to see the single lifted frame.

Keep both inks legible even through an overlap. An occluded shoulder, cropped edge, uncertain width, missing mark or tilted view cannot prove the contact. Recalibrate the [gate](../../docs/complex-motion.md#wrenlift-where-does-the-shoe-rest) for new colours, shapes, dimensions or views. This is a 2D illustration check, not an assessment of forces, hidden depth or machinery safety.
