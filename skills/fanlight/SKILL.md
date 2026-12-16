---
name: fanlight
description: Animate a painted folding fan that turns and travels. Verify individual rib tips, nonuniform sectors and incoming motion on decoded frames, even if the outer ribs and total opening agree. Use for flat, front-facing radial props with visible tip details.
---

# Fanlight

Two cranes cross a miniature sunset as a fan opens. At the widest pose, look at the two turquoise stones above the sun. Moving both towards the middle spoils the design without changing the silhouette.

1. Set `spacing` in the [brief](../../briefs/fanlight.json) before rendering. Use `even` for eleven equal steps or `paired` for alternating narrow and wide folds around a regular middle. The pivot travels, the roll changes sign and the opening reverses at F150. Keep the movement periodic through F299 to F0.
2. Give every [rib](../../lab/scenes/fanlight.py) a separate stone at the rim. Reserve pink for the pivot and green for a short leaf that turns with it. Do not measure roll from the same tips being tested. Check the narrowest pose first. If stones touch, change the drawing or framing rather than guessing their centres.
3. Install the repository requirements and the [OpenCV pin](../../lab/motion/requirements.txt). Run `python -m lab run fanlight`, `python -m lab verify fanlight` and `python -m tools.fanlight_pair`. Review the MP4, decoded sheets, comparison and measurements under `build/fanlight/`. The altered clip should recover its positions at F153 but still fail the step into that frame.
4. The [gate](../../lab/cases/fanlight.py) checks every radius, adjacent sector, roll-relative angle and incoming step. A cover or a bridge between stones must return unknown, not a pass. Recalibrate the colour ranges, separations, tolerances and [control patches](../../tools/fanlight_pair.py) together when adapting the artwork.

[Measurement and scope](../../docs/complex-motion.md#fanlight-between-the-outer-ribs). This silent study measures ordered visible endpoints, not textile physics, hidden rib continuity or identities across a crossing.
