---
name: starstitch
description: Animate a tactile stop-motion puppet under a continuous camera move and detect a missed local pose despite distinct video frames. Use when deliberate exposure holds must survive a smooth pan or push.
---

# Starstitch · Separate the camera clock from the puppet clock

Plan what changes **on each exposure**, not just on each output frame. Let the fox wind up, lift the wand and release one star at the top of each sweep. Make the gesture readable without the sparkle. Let the travelling lens reveal the constellation as it grows. Keep the dyed fibres on the cloth and do not regenerate grain to simulate movement.

## Make an exposure sheet

Run `python -m lab run starstitch`. Look at the three buttons in `build/starstitch/starstitch.mp4`. The two shoulder fasteners move together as the shot tightens; the blue cuff fastener moves relative to that pair in steps. A camera sampled only when the puppet changes is a different effect, not this shot.

In [the brief](../../briefs/starstitch.json) use `hold` of 4 for 15 poses per second or 3 for 20. Keep 60 camera samples per second. The 30 ordered sleeve angles repeat; adjacent angles including the wrap must differ by at least two degrees, between −16° and 65°. Keep the lift from index 9 to 10 at 8–13° and the release at index 15 at the highest angle, at least 62°. Try moving index 10 from 38° to 40°. Change the camera separately: a sweep of 110–146 pixels and a 10–16 percentage-point push leave the pins visible.

## Inspect the decoded result

1. Register the cuff to two fixed points on the same material plane. In [this profile](../../lab/cases/starstitch.py), complex division removes image translation, uniform scale and in-plane roll. A strongly tilted plane needs more anchors and a projective fit. Do not reuse the thresholds blindly.
2. Compare local movement on intentional holds and on required changes. In this fixture a three-pixel threshold sits between codec noise and a two-degree step at the 196-pixel arm radius. Check the angle itself too: a wrong pose can still move enough. Separately check the optical path against the expected pins and the measured travel over rolling four-frame windows.
3. Run `python -m lab challenge starstitch`. A temporary re-encode imports the preceding outer sleeve over one whole exposure while the shoulders and camera continue. Checking only for duplicate full frames misses this fault. Confirm which boundary failed and which frames use the old angle.

The test observes the buttons, not every seam, facial expression or star. It establishes neither a physical stop-motion shoot nor audience comprehension. Review the silhouettes, blink, texture stability and release timing in context.
