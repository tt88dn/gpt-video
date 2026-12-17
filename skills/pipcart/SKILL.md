---
name: pipcart
description: Keep a miniature assembly coherent across hard cuts. Track a marked chassis, seated wheel and retainer through an inspection, a parts insert or a documented removal. For calibrated cut-paper edits, not equipment diagnosis.
---

# One trolley, six shots

Use a match cut to let a part snap into place. Leave enough of the same carriage visible to prove which toy received it. In the [brief](../../briefs/pipcart.json) the four enamel stones read red, mint, mint, red. A knock can sell the edit; it cannot establish the state.

1. Install the base and [motion requirements](../../lab/motion/requirements.txt). Run `python -m lab run pipcart` from the repository root. Open `build/pipcart/pipcart.mp4` and its sheet. This 4.8-second illustration has original stereo foley and no speech.
2. Compare the empty seat with the green wheel at F48. Only F96 adds the brass star button. Revisit the same mounting point during the next slider move; do not rely on the click or on the last shot alone.
3. Change `fourth_shot` from `inspect` to `insert` or `remove`. Both expose the hub from F144 through F191. For an exploded insert, park the wheel left and keep the chronological build intact. For removal, put the loose wheel right, reseat it at F192 and restore the button only at F224. Never use a passing end frame to infer which take was intended.
4. Restore `inspect` and rerun. Use `python -m lab verify pipcart`, `python -m lab challenge pipcart` and `python -m tools.pipcart_pair`. Check the [F114 comparison](../../evidence/pipcart/comparison.jpg) and [ledger](../../docs/complex-motion.md#pipcart-a-wheel-between-cuts). A hidden seat, mismatched unit, unreadable mode or missing anchor is not a pass.

Recalibrate if the slider, palette, identity, views or event list changes. These observations concern the named visible parts only. They do not certify a real mechanism, mechanical fit, off-camera actions or every ornament.
