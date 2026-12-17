---
name: pearlwake
description: Stage and check a single oblique collision between two equal painted counters. Use for a locked overhead table when swapping whole velocities can look plausible but would add a sideways impulse. Not for spin, friction, perspective or live footage.
---

# Pearlwake

Let two koi skim across the table, meet on the gold rosette and peel away. Set the pair just off a head-on course. Keep each painted rim, central jewel and all four table studs readable through the impact. Save the ripple for the instant of contact; never use it to locate the collision.

1. Set the [brief](../../briefs/pearlwake.json) first. Start with equal masses and a perfectly elastic rebound. To soften it, change only `restitution` to `0.5`. The two jewels keep their own sideways velocities in **both** versions.
2. Install both requirements files from the README. Run `python -m lab run pearlwake`, `python -m lab verify pearlwake` and `python -m lab challenge pearlwake`. Look at the release at full resolution and watch it in motion when available.
3. Restore `1.0`, rerun, then use `python -m tools.pearlwake_pair`. Compare the [three exits](../../evidence/pearlwake/comparison.jpg). In the bad swap, both counters take a flatter path than in the elastic version. The gap between them never gives the error away.
4. Read the [decoded checks](../../docs/complex-motion.md#pearlwake-a-sideways-kick). Reject a sideways impulse, incorrect normal rebound or a single faulty step. A hidden identity, shaky table, unresolved contact or missing dependency blocks approval. Do not snap a near miss into a collision.
5. Recalibrate before changing the scale, painted edges or palette. This test assumes integer-grid centres, linear travel on either side of one sampled impact and a fixed, square-pixel view. It cannot recover an impact hidden between exposures.
