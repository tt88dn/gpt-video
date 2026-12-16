---
name: aperture
description: Animate a mechanical product reveal with an independently moving virtual camera and actuator. Measure optical axis drift and travel after decoding rather than mistaking a camera push for a product action.
---

# Aperture · Two kinds of movement

Start with `briefs/aperture.json` and `lab/scenes/aperture.py` in Render Skill Lab. Run `python -m lab run aperture`. Inspect `build/aperture/sheet.jpg` and the MP4. No soundtrack is expected.

## Stage the reveal

Keep the housing legible at both ends of the move. Lay out the rim, ticks and aperture around one local origin. Build adjacent blades from the same endpoints. Show an opening, short hold and return; the virtual camera continues moving through the hold so apparent screen size alone is ambiguous.

Set `open_at` to frame 8–95 and `close_at` at least 115 frames later but no later than 245. Use 6–12 blades and a horizontal `sweep` of 140–315 pixels. The first 94 frames of actuator travel belong to opening, the last 98 to closing. Preserve the separation between the shutter button and the housing.

## Check in the right space

In the decoded lens region, isolate the turquoise opening and measure its centroid. Compare that point with the projected axis, not a fixed screen location. Convert area to the circumradius of a regular polygon with the selected blade count, then divide by camera scale. Reject missing openings, drift of 2 screen pixels or more, or radius error of 4 product pixels or more. Those tolerances include the dark outline and codec filtering. They are not mechanical tolerances for a real camera. Validate the mask on highlights before accepting a new finish.
