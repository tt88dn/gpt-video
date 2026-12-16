---
name: seedling
description: Design a wordless two-try story in cut paper. Use when a missed contact, visible adjustment and successful contact must be understood without captions or audio.
---

# Seedling · A second try

Use from the Render Skill Lab repository. Open `briefs/seedling.json` and `lab/scenes/seedling.py`. Run `python -m lab run seedling` after changing timing or staging. Inspect `build/seedling/sheet.jpg` and watch the MP4 muted.

## Direct the attempt

Give the two attempts different targets, not just different timings. At the miss, leave a puddle where the drop landed; keep the planter's mouth turned down. Transfer attention with the cloud's gaze before moving its body. Let the cloud clear the growth area before the large silhouette arrives. On a small screen the result must not depend on recognizing a tiny facial change.

Use frame numbers, zero-based. Adjust `miss` from 67–100 and `hit` from 125 frames after the miss through 260. Leave at least 15 frames from the hit to the start of the petal animation, and start by 307. The first measurable area of red appears slightly later than the mathematical start. Shift `miss_x` within 355–680 or `hit_x` within 1040–1235. Keep 7–14 petals. These bounds refer to this particular set.

## Reject the false win

Check the two eight-row landing strips on the frame before contact and the contact frame. Check the petal region for an early result and for disappearance during the final hold. If a new palette breaks colour isolation, use a new mask and prove that one occluded frame still fails. Rewatch the hit with and without the cloud visible; a correct pixel trace does not establish a child's interpretation.
