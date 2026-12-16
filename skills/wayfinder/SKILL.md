---
name: wayfinder
description: Animate a moving magnifier over a drifting illustrated map. Verify the optical centre and several landmarks independently so a stale insert cannot pass just because it has the right scale.
---

# Wayfinder

Use this for a flat chart sliding under a circular magnifier, not for a camera zoom over a single layer.

1. Draw the chart once at the higher sampling density. Give the viewer a path to follow: from the striped beacon, across the pines, to the small island marked with a cross. Keep four outer compass jewels beyond the glass and the three coloured stops within it. Let the chart drift while the lens changes direction relative to the chart.
2. Set `power` in [the brief](../../briefs/wayfinder.json) to **2.0** for close inspection or **1.6** to keep more sea in view. Sample the original print under the current lens centre and enlarge about that point. Do not enlarge about the screen centre, stretch the rim or carry a cached view along with the handle.
3. Decode every frame. Locate the turquoise bezel and recover the map origin from the four blue jewels before measuring the triangle of stops. Test its three side lengths **and** all three absolute positions. A partial rim, missing stop or conflicting reference blocks review. See [geometry and tolerances](../../docs/complex-motion.md#wayfinder-the-moving-magnifier).

Install the [base requirements](../../requirements.txt) and [motion requirements](../../lab/motion/requirements.txt). Run from the repository root:

```sh
python -m lab run wayfinder
python -m lab verify wayfinder
python -m tools.wayfinder_pair
```

Inspect `build/wayfinder/comparison.jpg`. The second view shows the same islands at the same power, but from eight frames earlier. Check the complementary power under its own brief too. This calibration is for a translating fictional print at the supplied size and palette, not refractive glass, perspective or real-world optical accuracy.
