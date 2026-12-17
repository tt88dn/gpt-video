---
name: honeyfall
description: Animate a transfer of light between two nectar lamps and test whether the receiving lamp fills too soon. Use for an illustrated handoff where several unequal portions can be in flight at once, not fluid simulation.
---

# Honeyfall

Let the audience see the price of each glow. One lamp loses a portion, a pearl of the same area leaves the mint lip, and only the next lamp can take it back. Keep the dark glass, both mouths and each pearl in frame. Keep the white glints separate from the nectar. Keep the release and last airborne pictures distinct.

1. Install the base and [motion requirements](../../lab/motion/requirements.txt). Run `python -m lab run honeyfall`. In `build/honeyfall/honeyfall.mp4`, pause at F65. Three different sizes are in the air. The bottom lamp still holds its opening amount.
2. To shorten the fall, change only `flight_frames` in [the brief](../../briefs/honeyfall.json) from 48 to 32 and render again. The first pearl now arrives at F52, not F68. Keep all nine release cues fixed. Declare the clock before grading.
3. Restore 48 and rerun. Use `python -m lab verify honeyfall`, `python -m lab challenge honeyfall` and `python -m tools.honeyfall_pair`. Compare [the reservoirs](../../evidence/honeyfall/comparison.jpg) at the same exposure. Do not settle the account from the opening and closing pictures alone.
4. Check [the inventory and local handoffs](../../docs/complex-motion.md#honeyfall-what-is-still-in-the-air) separately. Preserve area, not just the number of circles. A missing contour, obscured mouth or ambiguous split blocks approval. Recalibrate before changing the palette, geometry, spacing or camera.

This is a silent 4.8-second study of projected area. It does not measure volume, fluid motion, or contact between sampled frames.
