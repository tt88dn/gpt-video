---
name: robinpress
description: Animate a toy letterpress that transfers a coloured bird stamp twice. Use to test left-right reversals, contact timing and print registration in a fixed flat cutaway with labelled ink marks. Not for arbitrary printing footage or machinery.
---

# Robinpress

Let a bird fly across three windows without ever leaving the paper. Give it a violet eye, a green breast jewel and a pink tail. Keep the marks distinct and away from a straight line. The two round windows show unrolled artwork, not the roller surface in perspective.

1. Start with the [brief](../../briefs/robinpress.json). The left roller carries the original. The middle roller must be blank through F69, the paper through F165. Show each impact as a pair of shoes closing, the image changing while the shoes touch, then the cart withdrawing.
2. Keep the four turquoise registration pins fixed to each face. A pink tab above the left side of the design means front. To view the final sheet through the back, change **only** the last entry of `faces` to `"back"`. The tab and bird should both change sides. Never choose a view after seeing the print.
3. Install both dependencies in the README. Run `python -m lab run robinpress`, `python -m lab verify robinpress` and `python -m lab challenge robinpress`. Inspect each change at full resolution and watch the motion when available. Sign is not a substitute for correct position, scale or timing.
4. Restore three front views, run again, then use `python -m tools.robinpress_pair`. Compare the [three proof sheets](../../evidence/robinpress/comparison.jpg). The middle and last birds face the same way. Only one is permitted to do so.
5. Block approval on a missing or ambiguous dot, lost registration, obscured contact or uncertain viewing side. Recalibrate the [decoded gate](../../docs/complex-motion.md#robinpress-which-way-should-the-bird-face) before changing artwork, axes or timing.
