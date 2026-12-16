---
name: portico
description: Stage and test architectural parallax in a constant-speed side track. Use to distinguish a moving foreground from a flat pan, verify a landmark passing behind a pier, or intentionally animate a one-plane mural.
---

# Portico

Frame two arches over the harbour. Give the viewer something to follow: the red light on the left tower slips behind a stone pier and returns in the other opening. The jade medallion belongs to the pier; the blue clock and the light belong to the distant waterfront. Keep the clock and the medallion readable even while the light is gone.

1. Choose the intended projection in [the brief](../../briefs/portico.json) **before** looking at the result. Use `depth_ratio: 4` for this loggia or `1` for a camera passing a painted wall. The first sample is F0. Across 299 intervals the near plane moves left 598 px and the other travels 598 divided by the chosen ratio. Do not accumulate rounded subpixel advances.
2. Run `python -m lab run portico` and `python -m lab audit portico --local`. Inspect the five-second silent MP4 and the decoded sheet. Look for a clean handoff at each edge of the pier. A full-frame checksum or two correct endpoints do not establish depth.
3. The [picture test](../../lab/cases/portico.py) estimates both rim centres from pixels. It checks the entire path, then predicts the visible cross-section of the red lens from the two measured positions, the shaft half-width (94 px) and the lens offset from the clock (505 px left). A missing rim is unknown evidence, not permission to skip a frame.
4. With the original brief run `python -m tools.portico_pair`. Inspect `build/portico/comparison.jpg`. The test pans the complete decoded opening frame at the correct foreground speed and compares every shifted YUV sample. The same encoded control must fail the loggia and pass the mural. A second fault puts red glass in front of the pier for one frame without moving either tracked rim.
5. To reblock the shot, revise the art, search envelopes, distances, visibility windows and controls together. Verify the new sheet before replacing evidence. For a deliberate mural, the negative control removes the painted light rather than demanding parallax.

This is a two-plane illustration with a fixed view direction and horizontal translation, not a 3D reconstruction. Do not apply the ratio to rotating cameras, zooms, independent actors, equal-depth objects or a locked camera. The colour masks and pixel tolerances are specific to this palette and delivery size.
