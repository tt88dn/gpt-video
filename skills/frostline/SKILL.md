---
name: frostline
description: Block two colour-coded skaters on a single overhead plane. Check for a missed crossing between displayed samples only when the source specifies linear travel and fixed circular footprints. Not for recovering motion from arbitrary footage.
---

# Frostline

Two skaters draw opposing loops around an ice flower. Look at the hats as well as the tracks: intersecting trails do not tell you whether both skaters passed the same point at the same time.

1. Confirm [the blocking contract](../../briefs/frostline.json) against the source. Keep one overhead camera, four violet inlays, two intact 35 px radius rings and the separate gold and violet hats. The frame samples are keyed to a whole-pixel lattice. The two positions in **each** interval share the same linear clock. Do not assert that rule from appearance alone.
2. Choose the vertical stagger at F119: 88 px for the close pass or 112 px for more room. Coral starts on the left and is on the right at F120. Leave room for a choice of passing height at F120. Changing the stagger needs fresh evidence.
3. Install the two requirements files in the README. Run `python -m lab run frostline`, `python -m lab verify frostline` and `python -m lab challenge frostline`. Review the silent clip at normal speed when possible; step from F119 to F120 and follow the two colours separately.
4. Restore the 88 px brief and rerun. Use `python -m tools.frostline_pair` to compare [the decoded crops and diagrams](../../evidence/frostline/comparison.jpg). The diagrams show a calculation, not extra decoded frames. The narrower faulty pass evades a midpoint check as well as a frame check.
5. Check [the method and limits](../../docs/complex-motion.md#frostline-between-two-frames). If a hat, edge or reference goes missing, recover a clean render. If a cut, depth change or another interpolation rule is possible, get the timing and geometry from the source; do not bridge the gap. This does not certify anatomy, real collisions or the paths of the trailing lights.
