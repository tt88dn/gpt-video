---
name: gullpost
description: Animate a map courier on a curved route with unevenly spaced stops. Use to check path length, crossing times and speed independently from a decoded movie, or to compare steady travel with a deliberate rhythm at each stop.
---

# Gullpost

Carry one letter from the post office to a lighthouse in the fictional Kite Isles. Give the journey one unmistakable subject, the red wax seal. The dashed channel ahead turns gold behind it. Keep the cartouche, land and compass fixed; the buoy flashes, whale and answering light must not drive the distance test.

## Choose the clock first

- Set `timing` in [the brief](../../briefs/gullpost.json) to `distance` for even travel or `bells` if each leg must take one sixth of the crossing. The second is not inherently wrong: the letter must then **accelerate** on the long fourth leg. The six intervals share 359 frame steps, not 360. Preserve fractional arrival times.
- Place five interior buoys between x = 210 and 1710 in strictly increasing order, separated by at least 92 pixels. The channel is the curve `x = 210 + 1500u`, `y = 740 - 385u - 200sin(2πu) + 53sin(4πu)`, for 0 ≤ u ≤ 1. Sample cumulative arc length, then invert distance to find a position. Equal x steps and equal waypoint durations are not substitutes.
- For a different chart, rebuild the route, label clearances and test geometry together. To add a deliberate pause or ramp, specify distance against frame time explicitly. Do not relax the speed window until the motion passes. A genuine stop also needs a reviewed hold policy.

## Verify the delivery

Run `python -m lab run gullpost` and `python -m lab audit gullpost --local`. Inspect the decoded sheet and six-second silent MP4. Check that the envelope stays legible through bends. The [verifier](../../lab/cases/gullpost.py) finds the wax rim across the full RGB frame and projects its centre onto independent one-pixel chords. It checks lateral error, distance at each frame, 12-frame pace and seven crossing times. It also challenges the clip by exchanging two pictures each second while retaining valid timestamps.

With the supplied distance brief, run `python -m tools.gullpost_pair`. Open `build/gullpost/comparison.jpg` and `paired.json`. The second encode changes only the clock. Its endpoints must agree within one pixel, yet the file must fail the distance brief and pass the bells brief. Keep the same framing and compare one **time**, not two shots taken at the same position. A second test moves the seal sideways for one frame: correct progress along the route must not excuse leaving it.

These checks measure chart pixels, not kilometres, navigation accuracy, visual appeal or the exact coverage of the gold ink. The colour and shape tests are specific to this artwork. A crossing or retraced route needs disambiguation before nearest-point projection is safe.
