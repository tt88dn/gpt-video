---
name: sunstride
description: Animate a side-view runner against scrolling scenery and test planted contact separately from toe roll and flight. Use for stylized sports diagrams where the camera can hide foot sliding.
---

# Sunstride · Give the shoe a place to land

Make the contact visible. Put evenly spaced mint diamonds along the track, then let a runner cross them against a slowly moving coastal sunrise. Keep the track edge straight and the coloured pads on each sole visible. The distant hills and water supply depth; they are not registration points.

## Plan the step

Work in frames. Alternate legs every 24 frames. Let the front sole stay flat through phase 10, lift the heel through phase 16 and leave both shoes clear on phases 17–23. Match the horizontal speed of the incoming toe to the lane at touchdown. Let the hips rise, arms counter-swing and hair follow a little later. These are timing choices for a drawing, not running instructions.

Edit [the brief](../../briefs/sunstride.json) using whole numbers:

- Set `step_px` to 360–408 to change spacing and track speed together.
- Set `framing_px` to 180–280 for the runner's total rightward travel in the frame.
- Set `roll_deg` to 34–44 for the angle at lift-off. Try 36 instead of 40 without changing the lane.

Run `python -m lab run sunstride`. Inspect `build/sunstride/sunstride.mp4` at speed and step through a full 48-frame cycle. Compare near and far legs, especially the passing silhouettes, the last pivot and the first frame in the air.

## Test a moving contact

1. Find the centre of a ground diamond in **decoded pixels**. When the target changes, subtract one world step before comparing its screen travel. Check all intervals, including the switches.
2. Measure the shoe independently. Its aqua and lime pad centres define the forward axis. Project 13 pixels from the lime centre along the downward normal to find the toe pivot. Measuring the lime centre alone will report a false slide as the heel rises.
3. For each support frame, compare that pivot with the diamond's horizontal position and the surface 33 pixels above its centre (nominal row 862). Allow less than 1.6 pixels on either axis in this 1080p fixture. Matching velocities alone would miss a fixed offset. For flight, measure both shoes' clearance instead of locking either one to a target.
4. Run `python -m lab challenge sunstride`. In the temporary encode the shoe slides out and back over nine support frames. The lane keeps moving, and the start and end of that stance look right. The [profile](../../lab/cases/sunstride.py) must identify the intervening frames and the peak, not just a decoder error.

These tests assume visible pads, a rigid sole, one flat lane and a level side view. A perspective turn, deforming sole or occluded pad needs a different measurement. Neither a passing test nor this stylized pose sequence measures human form, safety or athletic performance.
