---
name: glowplay
description: Stage a single-lamp paper puppet with two perforated fingertips. Match the observed crescent, star and cuff to their own projections on a registered screen. Use for calibrated split-view illustrations, not ordinary footage or soft shadows.
---

# Glowplay

Keep the little glove visible when its shadow takes over the scene. A viewer should be able to point to the crescent and follow it across the theatre without reading a legend.

1. Confirm the [two elevations](../../briefs/glowplay.json) represent the same instant and share one front-facing scale. Keep the glove 180 units from the paper. The mint lamp rides behind it, 180 or 360 units from the glove. Its horizontal motion makes the shadow slide against the waving fingers.
2. Pick the moon ear on the **glove**, left or right. The other ear gets the star. Cut both through the material, not just into its paint. Keep the cuff opening, both upper arcs, side edges and corner studs readable. The ears settle level at the middle beat while the lamp keeps moving.
3. Install the two requirements files listed in the README. Run `python -m lab run glowplay`, `python -m lab verify glowplay` and `python -m lab challenge glowplay`. Check the glove, then the image on the screen, particularly F117 through F123. Review the silent result in motion when possible.
4. Restore the original left moon at 180 units and rerun before `python -m tools.glowplay_pair`. Compare [the projected cutouts](../../evidence/glowplay/comparison.jpg). Changing the glove and the lamp distance together is valid under the revised brief. Changing only the shadow's identity is not.
5. If two lamps are visible, a punch merges or a corner disappears, recover the source view rather than guessing from the wrist. See the [measured limits](../../docs/complex-motion.md#glowplay-a-moon-and-a-star). These checks cannot determine depth, lamp count outside the image or three-dimensional anatomy from one silhouette.
