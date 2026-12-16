---
name: larkspur
description: Animate and check a broad nib crossing its own signature. Use for a fixed, marked page where a moving pen can hide ink, revisit a line or leave a stroke ahead of contact.
---

# Larkspur

Write a looped monogram in two strokes. Let the viewer see the gold nib lift before the crossbar. The little piston retracts and turns green during the hop; the ink stays on the page. A later reveal under the barrel is not necessarily a new stroke.

1. Choose the [brief](../../briefs/larkspur.json) before rendering. The high bar starts at F226 on row 560. The low bar starts at F222 on row 604. Both move left for 54 steps. Keep the working page bright, the two circular cues separate and their colour and spacing consistent.
2. Install both requirements files from the README. Run `python -m lab run larkspur`, `python -m lab verify larkspur` and `python -m lab challenge larkspur`. Inspect the silent MP4 and sheet in `build/larkspur/`. Watch the upper loop, the lower loop, the unmarked hop and both crossings.
3. Restore the high brief, rerun it and run `python -m tools.larkspur_pair`. In the [matched crops](../../evidence/larkspur/comparison.jpg), look left of the nib and behind the shoulder at F247. At F254 the ink below the nib was already on the page. Reject an early appearance, a late reveal or a single erased patch even when the area and ending agree.
4. If the [artwork](../../lab/scenes/larkspur.py) changes, recalibrate the [observer](../../lab/cases/larkspur.py), including the brush footprint, barrel cover and two thresholds. Never fill a missing marker from the expected path.

[Method and limits](../../docs/complex-motion.md#larkspur-first-visible-ink). A visible piston is a graphic convention, not proof of physical contact or the time of deposition behind an opaque pen.
