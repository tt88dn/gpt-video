---
name: fireside
description: Stage a two-character prop exchange and check visible hand support through the handoff. Use for illustrated passes of a cup, tray or similar shared object where good individual poses can hide a floating or sliding prop.
---

# Fireside

A cold visitor reaches for hot cocoa. The giver waits until both mittens are underneath, then withdraws. The steam becomes a heart only after the visitor has the cup. Keep the yellow and lilac palms distinct, expose the red tray lip and let both characters move with it. A stationary meet in the middle would not test whether the hands travel together.

1. Set the first receiver contact (`take`, 113–130) and last giver contact (`let_go`, 170–187) in [the brief](../../briefs/fireside.json). Frames are zero-based, both boundaries inclusive. The first solo carry, shared lift and final solo carry span 182, 108 and 182 horizontal pixels. Review the frame on either side of each change. Retiming a hand requires retiming the supported prop too.
2. Run `python -m lab run fireside`, `python -m lab audit fireside --local` and `python -m tools.fireside_pair`. Inspect the movie and the matched crops in `build/fireside/comparison.jpg`. If a palm floats, correct its height or the contact clock. If the tray slides sideways, correct the local attachment offset. Neither is fixed by smoothing the elbow.
3. In the [decoded gate](../../lab/cases/fireside.py), read each shoulder and elbow patch, then estimate the wrist from the visible mitten. Check sleeve lengths and motion separately from the prop. Locate the cup motif and tray independently. Across 41 columns per supporting palm, require the lip and mitten edges within 2 px and the signed lateral anchor within 1.5 px. The free hand must clear the lip. Missing evidence at a required contact fails the check; do not infer a hidden grip.
4. The [control run](../../tools/fireside_pair.py) lifts the cup and tray 40 px, then tests an independent 20 px slide. The latter keeps the palms at tray height. Both edits cover F146–153. Compare the decoded YUV samples outside the patch exactly, not just the pose score. Change the expected ownership by one frame to check the timing gate as well.

For another prop, revise the [art](../../lab/scenes/fireside.py), hand offsets, clearances, colour masks and control patch. Recalibrate after encoding. Mark real occlusions as unknown and add another view or a separate rig check. These are shot-specific 2-D silhouette and sleeve tests, not proof of hidden fingers, force balance, 3-D grasp or anatomical correctness.
