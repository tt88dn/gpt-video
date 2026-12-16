---
name: footlights
description: Design and verify two independently routed satin cords in a flat paper theatre. Use when opposite counterweight errors can cancel, leaving a convincing curtain rise and an unchanged combined length.
---

# Footlights

Open two velvet drops onto a sunset harbour. Let the boat cross during the pause. The copper and jade pendants are not decorations: each must account for the length of its own visible cord.

1. Choose a layout in the [brief](../../briefs/footlights.json) **before** rendering. The house has equal upper turns but unequal return spans. The tour changes both turn radii and both pendants. It is not a tolerance switch.
2. Keep the fixed view, the two coloured wings, the upper clasp and guide, the travelling wheel, the pendant and both white hems readable. When changing the [stage](../../lab/scenes/footlights.py), keep every satin band continuous, including both half-turns. Do not fill a missing turn from its hub position. Check the visible spokes against the rise and return; a correctly shaped wheel can turn the wrong way.
3. Install both requirements files in the README. Run `python -m lab run footlights`, `python -m lab verify footlights` and `python -m lab challenge footlights`. Inspect the silent MP4 and sheet in `build/footlights/`. Check both hems through the rise, pause and return.
4. With the house brief restored, run `python -m tools.footlights_pair`. At F67 compare the [two outside pendants](../../evidence/footlights/comparison.jpg). Add the three **separate** spans and the two verified turns for each wing. Never average the wings. One incorrect frame rejects the file. A broken, branched or unreadable route blocks approval.

See [measurement notes](../../docs/complex-motion.md#footlights-two-curtains-two-cords) and the [decoded profile](../../lab/cases/footlights.py). These are orthographic graphic lengths, not instructions for equipment or a test of force, friction, capacity or safety.
