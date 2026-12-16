---
name: seaglass
description: Draw a rocking, half-full round bottle and test its waterline against a separately observed horizon. Use for flat, deliberately level liquid effects with camera roll, not for sloshing or physical fluid simulation.
---

# Seaglass

Send a tiny whale to sea in a corked flask aboard a paper boat. Give the sailor a trailing scarf and let the waves cover the keel, never the glass. The visual trick is that the horizon and the whale’s sea stay parallel even as the boat rocks.

1. Separate the **screen**, **world** and **flask** frames. Roll the sky and waterline together, then add the rocking angle only to the hull and bottle. The round window is half full, so the level crosses its centre. For a stronger leftward bank set `bank_deg` to `-4` instead of `4` in [the brief](../../briefs/seaglass.json).
2. In [the drawing](../../lab/scenes/seaglass.py), reserve a clean band on either side of the liquid edge. Keep the horizon readable on **both** sides of the frame and leave the neck seal exposed. Let the surface turn against the glass, not against the screen.
3. Install the [motion dependency](../../lab/motion/requirements.txt) alongside the base requirements. Run `python -m lab run seaglass`, `python -m lab verify seaglass`, then `python -m tools.seaglass_pair`. Inspect the MP4 and matched comparison in `build/seaglass/`. Watch F147–153. The faulty surface follows the cork for five frames; the amount of water still looks right.
4. For new art, refit the [observer](../../lab/cases/seaglass.py) and redesign the [control](../../tools/seaglass_pair.py) for the new angles and framing. Never infer a missing reference from camera commands. Reject an unmeasurable horizon, bottle or surface.

[Limits and measurements](../../docs/complex-motion.md#seaglass-a-sea-inside-a-sea). This is a stylized quasi-static effect. A tilted line is not itself an error. Do not apply the diameter rule to another fill level or infer real volume, refraction or fluid dynamics.
