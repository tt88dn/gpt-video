---
name: reedcall
description: Animate a skater tapping two expanding ripples past reed bells. Use to separate the motion of an emitter, a wave in a known uniform current, and the first visible response of each receiver in a fixed overhead illustration.
---

# Reedcall

Let the skater leave the ripple behind. On the outward trip, flash its jewel violet. On the return, flash it blue. Give the two flowers permanent rose and gold hearts, then animate their collars and petals together. Keep the thin silver line above them. The audience should see **where the tap happened**, which flower opens first and whether the other one answers.

1. Install the [motion dependency](../../lab/motion/requirements.txt) alongside the base requirements. Run `python -m lab run reedcall`. Inspect the [decoded sheet](../../evidence/reedcall/sheet.jpg) and step through F52–84 in `build/reedcall/reedcall.mp4`. In still water the left flower lights at F57 and the right one at F71.
2. For a **new brief**, change `east_px_per_frame` from 0 to 1 in [the JSON](../../briefs/reedcall.json). Rerun. The right flower now answers first at F62. The centre should drift one pixel east per frame even when the skater turns west. Never infer the current from an animation under test.
3. Restore 0 and rerun. Use `python -m lab verify reedcall`, `python -m lab challenge reedcall` and `python -m tools.reedcall_pair`. Compare [the two views at F62](../../evidence/reedcall/comparison.jpg), then inspect `blink.mp4` at F79 and `late.mp4` at F177. An intact wave does not certify a flower's light.

The [gate](../../docs/complex-motion.md#reedcall-the-right-speed-the-wrong-reed) defines arrival at the silver **centreline**, not the first pale edge or a decorative wake. It needs both edges, the tap jewel and the exposed parts of both flowers. Reject ambiguous or overlapping pulses rather than guessing which one reached a reed. This profile does not model real water, hidden details, animal mechanics or sound.
