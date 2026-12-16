---
name: umbra
description: Stage a two-colour shadow play and verify which moving light cast each silhouette. Detect swapped shadow colours, local contour damage and unobservable sources even during partial overlap.
---

# Umbra

Use when a moving cutout and **two independently visible lights** must tell a coherent story on a flat screen. The Moon Hare bounds across a warm paper stage. The lamps glide together, two shadows become one dark knot, then the colours pull apart again.

1. Set the left lamp to `rose` or `jade` in [the brief](../../briefs/umbra.json). Give `nearest` the minimum horizontal distance from either lamp to the centre (84–120 px). Set `travel` to half the hare's horizontal journey (80–126 px). Both are integers. Keep both lamps, the opaque cutout and the receiving area independently readable.
2. Draw at 60 Hz for five seconds. Give the cutout an asymmetric profile so a mirrored or clipped ear is visible. Keep decorative foil inside its contour. In this parallel-plane layout a ray from lamp L through cutout point P reaches the paper at `P + 0.75 (P − L)`. Blocking **rose** leaves **jade**. Where both projections meet, use violet; keep some unshared colour for each shadow.
3. Recover the lights, opaque outline and two colour masks from decoded frames. Compare each projected outline to its own shadow. Inspect the ears as well as the shared patch. A missing reference or unreadable colour is **unknown**, not a predicted position. [Measurement and limits](../../docs/complex-motion.md#umbra-one-hare-two-shadows).

Install the [base](../../requirements.txt) and [motion](../../lab/motion/requirements.txt) requirements. From the repository root:

```sh
python -m lab run umbra
python -m lab verify umbra
python -m tools.umbra_pair
```

See `build/umbra/comparison.jpg`. The upper pair has identical luma but only one correct colour assignment. The lower pair shows why even a good whole-mask score can miss a damaged ear.

These checks assume two hard lights, a fixed view, a registered flat receiver and this palette. They cannot certify real lighting, penumbrae, transparency, arbitrary cutouts or animal anatomy.
