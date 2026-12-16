---
name: slipstream
description: Build a fixed-station express-train graphic and verify that each light panel scans in the direction implied by its own moving carriage. Use for stylized row timing, not for rolling-shutter estimation from arbitrary footage.
---

# Slipstream

Stage two trains on stacked bridges. The coral express heads right and the turquoise one heads left. At the crossing, the stripes should lean opposite ways **even though both panels use the same readout**.

1. Set `readout` to `top-first` or `bottom-first` in the [brief](../../briefs/slipstream.json) before rendering. Keep the four station lights fixed, and give each carriage two equally spaced lamps and a white stripe on a dark panel. Change the [scenery](../../lab/scenes/slipstream.py) without adding lookalike lights to the measurement bands.
2. Install the base and motion requirements in the README. Run `python -m lab run slipstream`, `python -m lab verify slipstream` and `python -m lab challenge slipstream`. Inspect the decoded sheet and silent MP4 in `build/slipstream/`. Read the lamps across frames, then read the stripe across rows. Do not use the stripe to infer travel.
3. With the original top-first brief, run `python -m tools.slipstream_pair`. At F150 in the [comparison](../../evidence/slipstream/comparison.jpg), only the upper slope changes in the bad edit. Both slopes change in the valid alternate. Reject one wrong frame even when the panel area, width and centre stay correct.
4. If a carriage stops, the camera shifts, the lamps disagree or any required row is hidden, leave the result **not verified**. Rebuild the [profile](../../lab/cases/slipstream.py) and controls rather than relaxing the tolerances for a different scan law, layout or moving camera.

The [measurement notes](../../docs/complex-motion.md#slipstream-which-row-came-first) describe an exaggerated light-panel effect. No physical camera readout time or real train speed is inferred.
