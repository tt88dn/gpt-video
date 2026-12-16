---
name: orbitcup
description: Animate a ranked data explainer and test whether every colour, emblem and score follows the right category through a reorder. Use for short moving dot plots, not a statistical model or footage analysis.
---

# Orbit Cup · The paint belongs to the team

Decide what the audience should compare before animating the leaderboard. If row order is already doing the sorting, positions alone cannot tell the viewer which team overtook which. Pair each colour with a different silhouette and keep a fixed legend. Give the score its own axis: here the emblem centre denotes the point total, **not** the trailing edge of the number plate. Use a fixed, labelled scale across both observations.

## Stage the pass

Run `python -m lab run orbitcup` at the repository root. In [this fictional competition](../../briefs/orbitcup.json), show the opening table, count from the initial to the final score, then exchange rows after the leaders are far enough apart. During counting the row is a lane, not a live rank. During sorting the score is fixed. The clock still moves while the final table rests. The intermediate values are editorial interpolation between synthetic observations, not acquired samples.

- Each team has two whole scores from 10 through 99. Open in descending Sun, Moon, Ring order; close in Moon, Sun, Ring order. No team loses points. Keep the two leaders at least 19 points apart when passing: 266 px at this scale clears a full plate plus padding.
- Set `update` and `reorder` as inclusive endpoint frames on a 60 Hz clock. Give the count 110–160 frame steps starting at F24–66, wait at least 8 frames, then take 60–100 steps to sort. Finish by F310. Try changing Ring's closing score from 51 to 56. The original proof and video should no longer certify the new brief.
- For other teams, ranges or a live sort, redesign the emblems, axis, routes and detector together. Do not silently normalize real values to fit the plot. Label any real source and units explicitly; this fixture accepts synthetic data only.

## Check the moving middle

Inspect `build/orbitcup/sheet.jpg` and the decoded MP4, including the exact pass. [The checker](../../lab/cases/orbitcup.py) locates the coloured rim in both directions, then independently tests the emblem, its legend key, the rim colour, both score digits and all six axis labels every frame. Position tolerance is 1.6 px; displayed totals are rounded to the nearest point. Test a deliberate failure with `python -m lab challenge orbitcup`: swapping the two leaders' inks after they cross must fail even though their digits, motion and first and last identities are still correct.

These tests check selected visible features of these three custom symbols and readouts. They do not interpret arbitrary text, prove comprehension, validate underlying data or certify an accessible colour scheme. Review labels, ordering and contrast on the actual intended display.
