---
name: tideprint
description: Compose a kinetic two-line title whose words must be seen together. Check overlapping exposure in the decoded edit rather than trusting per-word durations. Use for short typographic reveals, not subtitles or general OCR.
---

# Tideprint · One phrase, one reading window

Give a short message a silent beat in which both lines are intact at once. Decide which word leads and what motion can continue after the lettering settles. In this travel poster the landscape parts, the two presses arrive from opposite edges, and the boat and birds keep moving while the words rest. The scene closes on the same shore, later in the sunset.

## Time the press

Run `python -m lab run tideprint` from the repository root. Inspect `build/tideprint/tideprint.mp4` at full size and at a small phone size. The eight bespoke outlines in [the scene](../../lab/scenes/tideprint.py) use no fonts. Keep the two masks separate so one row cannot paint over the other.

In [the brief](../../briefs/tideprint.json), each arrival is the last letter settling, not the first hint of ink. At 60 fps, set the upper arrival to F44–58, the lower to F74–90, stagger to 3–6 frames per letter, and dwell to 124–136 frames before the first letter leaves. Preserve at least 90 planned frames of shared dwell: upper arrival + dwell − lower arrival. Try delaying the lower arrival from 83 to 89 and check which interval shrinks. For a different phrase, redesign the letter cuts, spacing and negative-space probes together; a text substitution alone cannot certify new typography.

## Verify the phrase, not just the parts

Check the first and last moment both lines have intact strokes and open counters. [The fixture](../../lab/cases/tideprint.py) samples 9 × 9 pixel patches in the delivered frames. Each stroke needs 90% face ink and each counter or open area at most 10%. Intersect the two resulting timelines, then measure the **longest uninterrupted run**. Do not add disconnected fragments. Require 120 frames for each word and 90 together, with a six-frame allowance around each nominal settled boundary for the easing shoulders. These are editorial targets for this layout, not reading-speed research.

Run `python -m lab challenge tideprint` to delay the lower strip by 128 frames in a temporary encode. The two separate durations should pass and the shared window should fail. This is a registration and exposure test, not OCR, a full glyph comparison, or a claim that a viewer understood the phrase. Review copy, contrast, motion and reading order in context; recheck crops when changing the display surface.
