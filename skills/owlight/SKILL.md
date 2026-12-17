---
name: owlight
description: Stage a painted puppet following two lights and check the separate sight line of each pupil as its head banks. For registered illustrative faces, not human gaze estimation.
---

# Direct both painted eyes

Let one insect lead, then hand attention to the other. The pendant on the chest shows which light the owl follows. Bank the wooden mask but keep the pendant facing the audience. The two eyes share a target, not an origin: a nearby light subtends a different angle at each eye.

1. Install the base and [motion requirements](../../lab/motion/requirements.txt). From the repository root run `python -m lab run owlight`. Inspect `build/owlight/owlight.mp4`, a silent four-second landscape shot at 1920 × 1080, 60 fps.
2. Start on honey. At F108, begin changing the pendant to mint. Ease the two displacements in the face plane over 24 intervals. At F132, both pupils must follow mint. Set `turn` to 156 in the [brief](../../briefs/owlight.json) and render again: looking left at F144 is now correct. Keep the cue and both eyes together.
3. Restore 108 and rerun. Use `python -m lab verify owlight`, `python -m lab challenge owlight` and `python -m tools.owlight_pair`. Compare [both sets of pupils](../../evidence/owlight/comparison.jpg) at F60. Opposite errors can hide in their average.
4. Use [the decoded sight-line checks](../../docs/complex-motion.md#owlight-two-eyes-one-lantern). Require four corner rivets plus crown and chin, both lanterns, pendant, eye whites and pupils. A covered eye or uncertain target is not a pass. Recalibrate the plane, colours, trajectories and tolerances for new art. These marks do not establish depth, attention or anatomy.
