---
name: starwake
description: Build and verify two comet trails with three brightness-coded echo ages on a fixed celestial chart. Use to distinguish an intentional longer afterglow from a brief age exchange that preserves total light.
---

# Starwake

Each comet leaves three tiny hourglasses. Against the sun the comet turns clockwise; against the moon it turns the other way. The brightest hourglass is the most recent.

1. Lock `afterglow` in the [brief](../../briefs/starwake.json) **before** animating. Use `short` for 12, 24 and 36 frames, or `long` for 16, 32 and 48. Each stamp must wait until the head has left a visible record. Do not invent positions before F0.
2. Preserve the white heads, gold and blue collars and three neutral hourglass tones when changing the [printed chart](../../lab/scenes/starwake.py). Keep a dark space around each glyph. Head positions and stamps must remain independently readable; different orbits need new visibility and separation tests.
3. Install the base and motion requirements in the README. Run `python -m lab run starwake`, `python -m lab verify starwake` and `python -m lab challenge starwake`. Inspect the decoded sheet and silent MP4 in `build/starwake/`. At F120 follow the sun trail backwards: each hourglass should get dimmer.
4. With the stock brief, run `python -m tools.starwake_pair`. Compare the [decoded crops](../../evidence/starwake/comparison.jpg). Read the **position** against that dial’s preceding head observations first, then check the **brightness**. Reject one wrong age even if every position is right. Treat missing, premature, ambiguous or duplicate evidence as unverified.

See the [profile](../../lab/cases/starwake.py) and [measurement notes](../../docs/complex-motion.md#starwake-how-old-is-the-light) for the exact warm-up windows and controls. This checks a graphic delay effect, not physical exposure or celestial mechanics.
