---
name: yolkdrop
description: Animate a bouncing jelly toy using paired front and profile elevations. Use to test an axis-aligned ellipsoid's volume, contact and timing through squash and stretch. Not a reconstruction method for general footage.
---

# Yolkdrop

Give the toy a face on one plate and a single eye and wing on the other. The audience sees a chick; the two plates have different jobs. The front shows how it lands and the profile reveals whether the body secretly inflates.

1. Use the [brief](../../briefs/yolkdrop.json) only with simultaneous orthographic views of **one** aligned ellipsoid at unit scale. Preserve its three rest radii, the four pink rail screws per plate, the clocks and the straight platform. Do not guess the missing depth of an arbitrary mesh.
2. Time three rebounds at F40, F120 and F200. Set the middle vertical radius with `squash_height`: **82** for the original or **65** for a deeper squash. Let the width and depth share the expansion unequally. Leave every edge readable against the glass.
3. Install both requirements files listed in the README. Run `python -m lab run yolkdrop`, `python -m lab verify yolkdrop` and `python -m lab challenge yolkdrop`. Review the two silhouettes at contact and on release. Play the silent result for rhythm when possible.
4. Restore 82, rerun and use `python -m tools.yolkdrop_pair`. In the [decoded comparison](../../evidence/yolkdrop/comparison.jpg), read the second column. The enlarged profile on the second row is the only warning in that frame. The shorter, wider chick on the last row follows a different approved brief.
5. A missing clock, broken outline or ambiguous volume estimate blocks approval. Recover the source camera, correspondence and scale instead of extrapolating a hidden contour. Check [the measurement limits](../../docs/complex-motion.md#yolkdrop-the-missing-radius) before adapting the artwork.
