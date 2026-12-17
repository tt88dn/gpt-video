---
name: oakstep
description: Stage and verify a toy porter lifting one shoe under unequal loads. Use to check measured grips, labelled parcels and a static support interval in a fixed planar illustration, not to assess a person's balance or safety.
---

# Oakstep

Give both cases the same outer shape. Put five cream dots on a round ruby seal and one on an iris diamond. The audience should be able to spot the heavier case without reading a caption. Keep the soles, handle ends and joint pins visible. Let the passing train move behind the held pose.

1. Install the base and [motion requirements](../../lab/motion/requirements.txt). Run `python -m lab run oakstep`. Step through F23, F61, F82, F115, F149 and F211. The lighter side rises; the other sole stays on the blue line.
2. Set `manifest` in [the brief](../../briefs/oakstep.json) to `east` for a genuine mirrored load plan. Run again. The ruby case and supporting foot must **both** change sides. Do not infer the requested plan from what appears on screen.
3. Restore `west`, rerun, then use `python -m lab verify oakstep`, `python -m lab challenge oakstep` and `python -m tools.oakstep_pair`. Compare [F115](../../evidence/oakstep/comparison.jpg) with the two-foot control. A mistaken seal can be a load error without being a balance error.
4. Read the [mass model and limits](../../docs/complex-motion.md#oakstep-which-shoe-carries-the-load). Count the lifted shoe in the mass, never in the support. Only score a declared stationary window after checking its observed stillness. Report transfers separately. A missing grip, hidden pivot, unclear contact or marginal projection blocks approval.

The shot is silent. A pass covers this toy's visible 2D landmarks and the specified mass model, not actual parcel contents, friction, depth, dynamic stability or human biomechanics.
