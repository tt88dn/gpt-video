---
name: upstage
description: Animate a miniature concert stage rising and returning on crossed painted struts. Check the two axes, centre button, pivot pins, sliding shoes and rails separately in decoded video.
---

# Upstage

Use this for a straight-on paper theatre with two visible crossing bars. Keep the moving joint in the shot. The audience should see how the stage carries the player up to the crescent and back.

1. Give the performer a rhythm of their own. Let the concertina breathe while the platform eases through its turn. Keep a different enamel colour on each bar and a clear margin around the four endpoints. Never use the button itself to locate the crossing.
2. Set `turn` in [the brief](../../briefs/upstage.json) to **150** for an even rise and fall, or **120** for a quicker entrance and a longer return. Keep the frame count, front view and visible rail sections. Recalibrate the [profile](../../lab/cases/upstage.py) before changing the drawing, camera or palette.
3. Read the deck edges, rail linings, round pins, square shoes and pink button separately. Fit both painted axes on both sides of the housing. Compare their intersection with the button on **each frame**, not just at the top. An obscured joint or missing stripe is unverified and blocks approval. See the [calibration and controls](../../docs/complex-motion.md#upstage-the-crossing-under-the-stage).

Install [base requirements](../../requirements.txt) and [motion requirements](../../lab/motion/requirements.txt), then run:

```sh
python -m lab run upstage
python -m lab verify upstage
python -m tools.upstage_pair
```

Inspect `build/upstage/comparison.jpg` and the alternate turn. Trace the two stripes past the face of the dial. A correct height and two correct lengths do not guarantee a centred button. This checks an illustrated motion, not real equipment, load, clearance, hidden geometry or sound.
