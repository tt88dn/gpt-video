---
name: highwire
description: Stage a front-facing character swapping its support from one shoe to the other. Check a weighted visual cue against the planted sole, separately from the leap and the contact timeline.
---

# Highwire

Use this for a clean, straight-on balance act with a rolling prop. The cat's eyes follow the change of side. Its arms carry the rail; the tail sweeps while the boots change roles. Keep a patch of sky behind the ball and a continuous gold line under both shoes.

## Direct the action

- Edit [the brief](../../briefs/highwire.json). Set integer `ball_offset_px` from 212 to 250 for the nominal distance from the centre of the rail, and `jump_px` from 96 to 120 for the lift at the apex.
- Count from zero. Show the first balance through F83, compress, then leave the floor after F120. Roll the star across the rail during the jump. Land at F180, absorb the landing and hold the other side from F216 through F299.
- Establish the visible markers and design weights **before** testing. Here the nose, buckle and ball count 1:2:2. In a hold, keep their weighted horizontal mean at least 12 pixels inside the flat part of the supporting sole. Do not count a raised shoe or project the same rule onto a leap.

## Check the delivery

Install both [base](../../requirements.txt) and [motion](../../lab/motion/requirements.txt) dependencies, then run from the repository root:

```sh
python -m lab run highwire
python -m lab verify highwire
python -m tools.highwire_pair
```

Open `build/highwire/highwire.mp4` and the matching `comparison.jpg`. At F58 compare the vertical line with the **left** mint sole. At F180 look for space under the right shoe. Inspect `paired.json` to see what remained identical. See the [measurement contract](../../docs/complex-motion.md#highwire-one-shoe-at-a-time) for thresholds, rejected edits and unknown evidence.

Never approve a missing sole as a jump. Missing markers, uncertain ground or uncalibrated views block approval. This checks a drawing against a compositional rule, not an animal's actual centre of mass, physical stability, force, depth or skill at balancing.
