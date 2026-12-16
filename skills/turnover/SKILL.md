---
name: turnover
description: Animate a hand-cranked stadium scoreboard and verify when each printed wheel advances and returns. Use for a mechanical carry or borrow where the final number and the distance each wheel travels can look correct despite a false score in between.
---

# Turnover

Start on 099. One forward crank turn brings up 100 and the stadium celebrates. Reverse it to erase the point. The viewer should see exactly when the score changes.

1. Choose the linkage **before** rendering. In the [brief](../../briefs/turnover.json), use `together` for locked wheels, or `cascade` for units, tens, then hundreds on the way up and the opposite order on the way down. The [drawing](../../lab/scenes/turnover.py) uses two printed faces per wheel. Retain legible numerals, paired side dashes, the two signs and an unobstructed pink crank pin.
2. Install both requirement files in the README. Run `python -m lab run turnover`, `python -m lab verify turnover` and `python -m lab challenge turnover`. Examine the generated MP4 and decoded sheet in `build/turnover/`. Watch the moving print against the gold pointers; do not treat a half-turned drum as a settled score.
3. With the supplied `together` brief, run `python -m tools.turnover_pair`. Compare F69 and the one-frame reverse change at F225. Check that the altered hundreds wheel still travels 560 px and reaches both stops. Inspect the [alternate](../../evidence/turnover/alternate.jpg) under its own contract; never choose a contract to fit a suspect video.
4. Reject a single mistimed wheel, wrong visible digit, crank slip or sign mismatch. A covered number, missing stamp or ambiguous crank is **unknown**, not correct. Repair the art or the observation, render again and recheck both directions.

Read the [gate](../../lab/cases/turnover.py) and [calibration notes](../../docs/complex-motion.md#turnover-when-does-the-score-change). This is a fixed-view check for three printed strips, not OCR for arbitrary fonts, hidden gearing, true cylinder angles, mechanics between frames or a general counter simulator.
