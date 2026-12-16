---
name: stillwater
description: Animate an illustrated bird over a flat mirror lake and verify the reflection against a moving camera. Use for a translating front view with a visible waterline, distinct eyes and readable wing silhouettes. Not an automatic tracker for real water or perspective shots.
---

# Stillwater

Let the orange sunbird cross the blue lake in two flights. Its eye pauses between them, but the wings keep beating. The camera continues to pan and tilt through the hover. Move both halves of the scene with that camera, not with separate clocks.

1. In [the brief](../../briefs/stillwater.json), set the first arc's extra rise to 62–100 pixels and the second launch to F152–182. Keep the contrasting eyes, both shore jewels and the unbroken line visible.
2. Install the [pinned motion dependency](../../lab/motion/requirements.txt). Run `python -m lab run stillwater`, `python -m lab verify stillwater` and `python -m tools.stillwater_pair`. Check the decoded sheet, MP4 and matched eye and wing crops in `build/stillwater/`.
3. Recover the camera and mirror axis from the image. Compare the flight to its brief, then fold the reflected eye and plumage about the **measured** axis. Never shift the lower bird to improve overlap. Test lag only while the eye travels. During the hover, the wing must still match.
4. Reject even a single stale wing. If an eye, the waterline, calibration or the required library is missing, report **unverified**. Correct the affected layer and rerun all controls. See [the measurements and limits](../../docs/complex-motion.md#stillwater-a-two-frame-echo).

A pass tests the visible relationship, not the anatomy of flight, every feather's independent path, real optics or hidden motion. For a different camera, palette, scale or water treatment, recalibrate both [the gate](../../lab/cases/stillwater.py) and its [controls](../../tools/stillwater_pair.py) before judging the result.
