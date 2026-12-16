---
name: inkfold
description: Animate a printed textile with two independently folding planar faces. Check print registration against visible seam markers, so a valid fold passes but ink drifting on the fabric fails.
---

# Inkfold

Use on a straight, legible crease with an unobstructed view of **both** faces. Start broad enough to see the whole design. Bring the left leaf in first, let the other catch up, then open out. Move the camera slowly across the crease. Keep the two carp's eyes and seals visible, away from the seam. The rail and tassels frame the action; neither supplies a calibration point.

1. In [the brief](../../briefs/inkfold.json), choose integer `fold_degrees` (36–46, peak left angle) and `travel_px` (96–160, horizontal crease travel). Use a fixed 300-frame, 60 Hz shot. Count from F0.
2. Place four gold studs and two violet knots **on each fabric panel**, not on the artwork. Keep the four outer points in a broad quadrilateral. Reserve both knots for checking the fit. Never use the fish to solve the camera or the fold.
3. Track the turquoise eye and pink seal of each fish in the inferred **material** coordinates of its own leaf. Check the largest error on each frame, never a combined average. If a mark disappears or its local plane cannot be established, withhold approval.

Install the [base](../../requirements.txt) and [motion](../../lab/motion/requirements.txt) dependencies, then run:

```sh
python -m lab run inkfold
python -m lab verify inkfold
python -m tools.inkfold_pair
```

Compare the views in `build/inkfold/comparison.jpg` at F150. The four-point average can stay put even though the prints have moved apart. Use [the acceptance rules](../../docs/complex-motion.md#inkfold-check-the-cloth-before-the-ink) to interpret the reports.

These positions do not certify the rest of the artwork, text, colour fidelity, or arbitrary fabric deformation. For a draped or wrinkled surface, stop and choose a different calibration model.
