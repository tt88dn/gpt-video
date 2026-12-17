---
name: sunlatch
description: Animate a clockwork greenhouse and verify a two-stop latch against a single-threshold switch. Use for a fixed-view illustration where a familiar input must lead to different outputs depending on the last excursion.
---

# Sunlatch

Make the same reading tell two stories. On the way up, pause the viewer's attention on the gold stop. On the way down, let them notice the roof stays open well beyond it. The green bolt snaps; the glass takes twelve exposures to follow. Leave both stops, the pointer's inlay, the bright roof lip and the fixed sill exposed.

1. Install the base and [motion requirements](../../lab/motion/requirements.txt). Run `python -m lab run sunlatch` and open `build/sunlatch/sunlatch.mp4`. Step between F19 and F68 in this silent 4.8-second shot. Both read about +29°. Only the return should reveal the full strip of sky.
2. Change `controller` in [the brief](../../briefs/sunlatch.json) from `two-stop` to `midpoint`. Keep both stops: the alternative switch reads their midpoint, not either end. Render again. Both visits now show the open roof. Never choose a rule after looking at which one passes.
3. Restore `two-stop` and rerun. Use `python -m lab verify sunlatch`, `python -m lab challenge sunlatch` and `python -m tools.sunlatch_pair`. Compare [the two visits](../../evidence/sunlatch/comparison.jpg), then check the one-frame faults at F26 and F52. A bolt can be wrong without moving the roof and vice versa.
4. In the [history check](../../docs/complex-motion.md#sunlatch-one-reading-two-roof-heights), discard certainty after a hidden excursion. Do not reconstruct the pointer from the latch or infer a missing initial rest from the first roof position. A clear observation beyond a stop can settle the latch before it settles the twelve-frame lift.

Recalibrate the dial, exposure spacing, colours and response before changing the illustration. This tests visible state and travel in a fixed projection, not actual greenhouse operation, safety or hidden mechanics.
