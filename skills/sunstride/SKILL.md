---
name: sunstride
description: Animate a side-view runner and reject a bad body pose even when the feet are planted correctly. Use for a stylized tracking shot with an articulated human, visible garment details and separate pose, cadence and foot-contact checks.
---

# Sunstride · Check the runner, not just the shoes

Follow a runner past a coastal sunrise. The hair trails the motion, the arms change lead, and the lane moves under a nearly stationary camera subject. Keep the earbud, visor, patches on the sleeve and knee, watch face, belt clasp and sole pads visible. They are the measurements; a moving background is not evidence of a moving body.

## Block the motion

1. Start from the [48-phase CC0 jog guide](../../lab/posture/jog.json), not a single sine wave copied onto every joint. Transfer its timing for pelvic rise, shoulder rotation, arm swing and leg drive. Retarget the amplitudes to this drawing. See [source and reduction](../../docs/posture.md).
2. Set the hips before positioning the rib cage. Keep the neck visible and the line of the visor stable. Drive each elbow against the knee on the same side, rotate the forearm separately and leave room for the hand to pass the belt. Check both sides of the rig before overlapping the silhouettes.
3. Alternate near and far support every 24 frames. Stay flat through phase 10, raise the heel through 16, then clear both shoes on 17–23. Solve the two leg segments between the moving hip and ankle. Follow the forward knee branch through the recovery fold. Match the horizontal lane velocity at lift-off and touchdown.
4. Vary [the brief](../../briefs/sunstride.json) in whole pixels or degrees. Try changing only `lean_px` from 30 to 36. It controls the rib cage's forward offset from the belt (24–36), not a tilt in degrees. Set `step_px` to 360–408 for lane spacing, `framing_px` to 180–280 for the tracking move, or `roll_deg` to 34–44 for the sole angle at lift-off.

## Render and try to break it

From the repository root:

```sh
python -m lab run sunstride
python -m lab audit sunstride --local
python -m lab challenge sunstride
python -m lab.posture.slide
```

Open `build/sunstride/sunstride.mp4` at speed and step through a full 48-frame cycle. Compare front and rear limb silhouettes, especially where the wrists pass or the knees cross. Inspect both sides of the loop boundary. Keep these tests independent:

- **Before drawing:** check each side's segment lengths, elbow and wrist directions, thigh timing, knee branch, shoulder turn, head and pelvic positions. This includes the far side even when it will be hidden.
- **After decoding:** measure the eight near-side observations on every frame. Remove the tracking move, then measure head, trunk, arm and leg vectors against the phase guide. Check the far elbow and knee only during specified visibility windows. The [profile](../../lab/posture/drawn.py) rejects an unexpectedly missing or ambiguous patch. It never fills a missing mark with a predicted point.
- **Contact:** find the track diamond independently. Project 13 pixels from the lime centre along the sole's downward normal to recover the toe pivot. Require less than 1.6 pixels of support error per axis; distinguish roll from slide, flying feet from contact and camera translation from lane travel.
- **Faults:** the default challenge bends only the upper image for nine frames, leaving the shoes in place. It must fail the pose checks, not decoding or contact. The separate slide command shifts only a shoe. It must fail contact even though the start and end of the stance agree.

These are shot-specific drawing constraints, not running instructions or a measure of anatomical correctness. A costume change, camera turn or altered occlusion pattern requires new anchors and review. For one real person in a continuous shot use the [separate optional human screen](../../docs/posture.md#single-person-footage); do not substitute it for the rig.
