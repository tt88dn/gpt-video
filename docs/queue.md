# Next studies

The following are hypotheses, **not completed renders**. Each needs original source, a short rendered sample, an independent decoded measurement and a rejected negative control. For complex motion, use the [library and evidence checklist](complex-motion.md). A missing observation is not a passing observation.

| Problem | Candidate test | Plausible silent failure |
|---|---|---|
| Folded textile registration | Track independent seams and stitches on two flat cloth facets. Rectify each facet with an OpenCV homography and check held-out landmarks before measuring the printed shapes. | Opposite print slips can leave the global centroid unchanged. An intentional fold should pass; a hidden glyph should return unknown. |

After the queue is exhausted, first identify an untested failure mode, then propose a new study. Keep research links out of the verified list until local tests pass.
