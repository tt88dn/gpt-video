---
name: cadenza
description: Stage and test an illustrated cellist changing strings on a bow reversal. Use when the pose, hand, bow and visible order at a crossing must agree despite a tilting instrument.
---

# Cadenza

Treat the crossing like a tiny score. The bow goes over one blue string and under the other. A good arm silhouette cannot identify which one.

1. Set `change` in [the score](../../briefs/cadenza.json) to 60, 120 or 180 before rendering. The hair is visible across the left blue string until that frame, then across the right one. Keep the green end caps, blue inlays, rose clasps and both blue strings clear. The upright reversal is always F120.
2. Install both requirements files in the README. Run `python -m lab run cadenza`, `python -m lab verify cadenza` and `python -m lab challenge cadenza`. Review the silent MP4 and decoded sheet at the three reversals. Look for a moving elbow while the wrist turns back, a grip that stays on the frog and one unbroken white crossing.
3. Restore F120 and rerun. Use `python -m tools.cadenza_pair` to test the later score, a displaced sleeve, a single wrong crossing, lost observations and a second compression. Compare the [crops](../../evidence/cadenza/comparison.jpg) at the same frame. A changed brief needs new evidence.
4. Recalibrate [the observer](../../lab/cases/cadenza.py) if the [costume, scale, camera or drawing](../../lab/scenes/cadenza.py) changes. Do not fill a covered joint from the score.

[Method and limits](../../docs/complex-motion.md#cadenza-one-stroke-two-strings). The over-under pattern is an illustration convention. It does not prove contact in depth, correct playing technique, the sound produced or a person's anatomy.
