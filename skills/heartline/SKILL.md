---
name: heartline
description: Animate stitched patches on a moving hoop. Verify when each drawn stitch appears, persists or incorrectly crosses a specified cut, independently of the needle path. Illustration only.
---

# Heartline

A stitch is a change in the fabric, not just a visit from the needle. In this six-second, 1920 × 1080 silent illustration, each sleeping patch opens its eyes when the gold outline closes. A ring of four turquoise studs stays in view while the cloth moves.

1. Mark presses, lifts, cuts and travel separately. Each outline takes eleven presses but only **ten** stitches. Leave the cut between the hearts unsewn. This is a choice for this shot, not a rule about every jump. In [the brief](../../briefs/heartline.json), change `return_at` from 185 to 203 for a longer crossing and shorter ending.
2. Keep the silver shaft and its glass foot readable against the work. Purple means pressed; pink means lifted. Use the [drawing](../../lab/scenes/heartline.py) to stage each lift high enough to uncover the short seams. Draw thread on the arrival press, not when the foot leaves its previous point. Do not hide the final result under an effect.
3. From the repository root install the base and [motion requirements](../../lab/motion/requirements.txt). Run `python -m lab run heartline`, `python -m lab verify heartline` and `python -m tools.heartline_pair`. Inspect the MP4, both decoded sheets and the comparison under `build/heartline/`.
4. Check F133, F159, the return contact and the right outline. The needle must rise, hop and land **without** creating a connecting line. On the first horizontal seam of the right heart, look for premature thread. The [paired tests](../../tools/heartline_pair.py) keep the movement and final picture fixed. Do not approve a hidden stud, missing foot or uncertain contact.
5. For new artwork, rebuild the [independent chart](../../lab/cases/heartline.py), sample positions, palette tests and negative controls. The four studs determine translation, not deformation or perspective. See [what the test can see](../../docs/complex-motion.md#heartline-when-the-thread-appears).

This is an animated paper illustration. It does not produce machine files or verify real embroidery.
