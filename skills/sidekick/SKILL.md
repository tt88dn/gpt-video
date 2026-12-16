---
name: sidekick
description: Stage two illustrated friction discs that part for an independent solo and rejoin at a new phase. Check the visible gap, both spindles and both rim angles in a native 60 fps shot.
---

# Sidekick

Use this for a front-on, equal-radius pair with a sliding pivot. The left sun drives a right moon. Let the right spindle pull away, briefly turn with the sun instead of against it, and return without snapping the label back to its old orientation. Stars under the carriage reveal the gap.

## Set the shot

- Edit [the brief](../../briefs/sidekick.json). Set an even integer `travel_px` from 200 through 240 and an integer `solo_deg` from 150 through 210. These control the slide distance and the new index offset, respectively.
- Count from zero. Touch F0–72, part F73–227, touch again F228–299. Hold the carriage out from F108 through F192 while the disc turns independently. The two mint indices on each plate belong to one rigid disc, even during the solo.
- Keep the camera square to the deck. The pink spindles, mint indices and two contrasting running surfaces must stay in view. Recalibrate or return unknown if the view, radius, timing or colours change.

## Render and challenge

Install the [motion dependencies](../../lab/motion/requirements.txt) as well as the base requirements. From the repository root run:

```sh
python -m lab run sidekick
python -m lab verify sidekick
python -m tools.sidekick_pair
```

Inspect `build/sidekick/sidekick.mp4`, `sheet.jpg`, `comparison.jpg` and `paired.json`. At re-entry, check the visible edges before applying a phase lock. The first lock must not follow the right plate through its solo or be reinstated afterwards. Read the full [measurement contract](../../docs/complex-motion.md#sidekick-two-locks-and-a-solo). A gap too small to classify, missing feed or hidden reference blocks acceptance. This checks a specific printed animation, not real friction, sound, unseen contact or three-dimensional dynamics.
