---
name: silverloop
description: Draw a silver shuttle around a pair of buttons and check the order of closed loops, even when both turn counts are zero. Use for sampled planar paths around two visible fixed centres, not for judging knots or hidden thread.
---

# Silverloop

Keep the two button centres fixed, the gold tip visible, and the return notch halfway between them. Launch from rest. Let the trail shorten before each handoff. Use the notch to separate visits, not to infer their order.

1. Install the base and [motion requirements](../../lab/motion/requirements.txt). Run `python -m lab run silverloop`. In the local MP4, follow the gold dot past the outside edge of each button. Start with the rose button, visit jade next, then reverse each in the same order.
2. In [the brief](../../briefs/silverloop.json), change only `route` to `undo` and run again. Now the shuttle immediately unwinds the first loop before going to jade. Both endings and both net turn counts agree. The route must be chosen **before** verification.
3. Restore `interleave` and rerun. Use `python -m lab verify silverloop`, `python -m lab challenge silverloop` and `python -m tools.silverloop_pair`. Check [the second visit](../../evidence/silverloop/comparison.jpg) and step through F78–81. A local reversal can leave every crossing intact.
4. Read [the crossing and phase checks](../../docs/complex-motion.md#silverloop-zero-turns-two-routes). Never sort the letters. Cancel only neighbouring inverse visits. Do not connect a track across an obscured tip, ambiguous cut, unreliable anchor or unsupported sampling interval.

This silent, fixed-camera sample uses calibrated colours and a declared speed bound. Recalibrate for another shot. It tests the visible tip, not the shape of a thread, the wing tips or unsampled motion.
