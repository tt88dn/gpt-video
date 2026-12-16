---
name: glasshouse
description: Build a hidden-object answer reveal on one locked illustration. Use when a solution must preserve the puzzle exactly, expose clues in numbered order, and distinguish changed artwork from a misplaced answer ring after encoding.
---

# Glasshouse

The cat is a spectator, not a clue. Put six distinct silhouettes around it and repeat them in a separate picture key. Let the viewer pause on the clean plate. Keep the timer, heading and list highlights outside the plate. The supplied seven seconds demonstrate the reveal; they are not a timed challenge.

1. Freeze one original illustration. Review each named centre against the opening image before authoring cues. Keep that reference separate from the answer track. Lock camera, crop, colours, props and shadows. Do not draw the solution again or ease a ring across the wrong clue.
2. In [the brief](../../briefs/glasshouse.json), choose an integer `first_ring` from 140 to 210 and a frame `spacing` from 16 to 34. This leaves time to inspect all six answers. Frame numbers start at zero. For the supplied timing, compare F179 with F180 and F329 with F330. Existing rings must remain visible.
3. Run `python -m lab run glasshouse`, `python -m lab audit glasshouse --local`, then `python -m tools.glasshouse_pair`. Inspect the MP4, contact sheet and `build/glasshouse/comparison.jpg`. The [paired check](../../tools/glasshouse_pair.py) tracks the sidebar playhead and six highlight changes, then compares every source RGB pixel outside the nonzero stamp alpha, including ring interiors. A second test closes the cat's eye with every marker fixed. A third moves the letter's ring 80 px left while preserving the art. Each faulty file must still pass the *other* gate.
4. In the [decoded test](../../lab/cases/glasshouse.py), read the opening colour swatches, fit rim edges, sample the circular contour away from the badge and identify the numeral. Each rim must enclose only its named centre within 2 px of registration. Check every reveal onset and every later hold. Exclude only observed rails and tabs with a small codec margin, never entire object boxes. Compare pooled 4 × 4 cells to decoded F0 both globally and in 20 × 20 tiles. This is a lossy comparison, not RGB equality.
5. To change artwork, re-author the [plate](../../lab/scenes/glasshouse.py), cue list and independent reference locations. Review icons, small details, duplicate silhouettes, swatches, search windows and negative controls. Calibrate error limits on a clean encode before challenging them. Keep the tighter exact source check. If the art moves, fix the plate; if the ring misses, fix the cue. Do not widen the mask to hide a miss.

The palette, numeral templates and compression limits belong to this fixture. Swatches and image differences are not general object recognition. Tiny, masked or spatially cancelling encoded changes can escape the pooled test. This is not print certification.
