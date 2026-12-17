---
name: silkmark
description: Animate an original mobile watch-strap personalizer and check whether the applied initial survives a flip, a pending change and an undo. For this registered mock-up, not live product or order verification.
---

# Follow the initial onto the lining

Use this when a product turns to reveal an option that can lag behind its control. Keep the outside desirable in its own right: the brass buckle frames a woven flower. On the reverse, the letter occupies the same space as the flower. The six enamel studs make it possible to follow the insert without using the letter to find it.

1. Install the [motion requirements](../../lab/motion/requirements.txt) alongside the base requirements. From the repository root, run `python -m lab run silkmark`. Open `build/silkmark/silkmark.mp4`. The shot is silent, 1080 × 1920, five seconds at 60 fps. Read left to right: selected disk, applied letter, check or waiting dots. Then compare the lining.
2. Try a slow update: change `apply_b` from 45 to 104 and `apply_a` from 200 to 210 in the [brief](../../briefs/silkmark.json). Render again. At F98 the old A should remain visible: the selection says B but the applied badge still shows A and three dots. Do not replace a pending letter early.
3. Restore 45 and 200, rerun and use `python -m tools.silkmark_pair`. At F98 the [middle row](../../evidence/silkmark/comparison.jpg) is now wrong: B is already applied, but the lining says A. Check the small braid separately. It is not a substitute for reading the large letter.
4. Require the [registration and state checks](../../docs/complex-motion.md#silkmark-which-letter-is-on-the-strap). Missing hardware, failed holdouts, unusable angle or an unreadable cell blocks a required reveal. The hidden side is never graded. Do not infer it from a later frame.
5. Recalibrate the positions, alphabet, colours and timings before changing product or view. This illustrates a planar inlay, not arbitrary OCR, flexible leather, a backing service or a purchase.
