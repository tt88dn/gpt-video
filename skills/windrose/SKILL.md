---
name: windrose
description: Animate a paper kite turning above tea terraces. Check a flower against the projected centre of a marked flat design, not the average of its four corners. Use when an ornament should stick to a known plane through a change of perspective.
---

# Windrose

A red diamond banks one way, turns face on, then banks the other way. The pale flower must stay printed on the kite. On a turn, the near half looks bigger. Moving the flower halfway between the left and right tips makes it slide.

1. In the [brief](../../briefs/windrose.json), set `flower` to `centre` at the crossing of the two spars, or `low` for 26 paper units below it. Keep the four colours in clockwise order, the two yellow tacks visible and the turquoise flower distinct from the rim. See the [art](../../lab/scenes/windrose.py).
2. Install the root requirements and [pinned OpenCV wheel](../../lab/motion/requirements.txt). Run `python -m lab run windrose`, `python -m lab verify windrose` and `python -m tools.windrose_pair`. Inspect the MP4, comparison, both sheets and JSON in `build/windrose/`.
3. At F0 and F150, even a shortcut can put the flower at the correct centre. Check both banks at F75 and F225. Map the four studs back to the flat diamond; do not include the flower or tacks in the fit. Use the two tacks to test the map before checking the flower. Reject one bad frame or a broken step, including the loop seam.
4. In the [paired check](../../tools/windrose_pair.py), follow the mistaken print from F72 to F78. It must fail for five frames with unchanged studs. A missing stud or flower, unreliable perspective or conflicting tack is unknown, not permission to interpolate. The intentionally low print must pass only its own contract.

See the [profile](../../lab/cases/windrose.py) and [calibration notes](../../docs/complex-motion.md#windrose-the-centre-is-not-the-average). This gate is for a marked, flat drawing, not bent fabric. Recalibrate landmark sizes, tolerances, valid views and fault crops for another shot. Inspect the unmeasured tail and landscape visually.
