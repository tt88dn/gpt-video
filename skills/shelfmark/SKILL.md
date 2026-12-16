---
name: shelfmark
description: Make a short mock UI walkthrough in which a visible pointer triggers a pending state and a separate confirmation. Use for instructional animations that must catch a result shown before the click.
---

# Shelfmark · Let the click earn its result

Show how to save one animated print in **Inkwhisk**, a fictional catalogue. Keep the "MOCK APP" label on screen throughout. This exercise makes no service call and saves nothing to an account.

## Compose one action

Give the animated print its own space. Let the cat breathe and blink on the left; keep the target and counter still on the right. Use a yellow arrow over the violet button. Shrink the arrow and turn it pink on press, and visibly depress the button. Put the tip well away from the lettering.

On release, replace the plus with an hourglass. Let a bar fill under "Adding..." while the shelf count **stays zero**. Change to a check mark and a count of one together. Lead the eye to the new count with the departing arrow. Keep the cues legible without colour or narration.

## Retiming

Edit [the brief](../../briefs/shelfmark.json) with whole numbers at 60 fps:

| Field | Range | Meaning |
|---|---|---|
| `press` | 84–132 | First depressed frame |
| `hold` | 8–18 | Number of depressed frames |
| `pending` | 48–90 | Frames from release up to, but not including, confirmation |
| `landing_x` | 1580–1680 | Horizontal position of the arrow tip in pixels |

Run `python -m lab run shelfmark` with a FreeType-enabled Pillow build. Inspect `build/shelfmark/shelfmark.mp4` and its decoded sheet. Compare F119, F120, F132, F203 and F204 in the supplied timing. Try setting `pending` to 60: confirmation should move from F204 to F192 without moving the click.

## Check the decoded interaction

- Locate the arrow by its fill and silhouette. Measure the button bounds from the image, not from the intended landing coordinate. Require a 30 px safe inset through the last hover frame, every pressed frame and release. Check the 8 px depression separately.
- Distinguish the plus, hourglass and check by their strokes as well as the button colour. Require the progress bar to advance throughout pending. Read the shelf numeral independently: the dark zero has a hole, the light one has a flag and stem.
- Run `python -m lab challenge shelfmark`. The temporary copy borrows the **real final badge** for the twelve frames just before the press. It then returns to zero. The button sequence and final result are correct. Checking only the final screenshot, button or duration would miss the false confirmation.
- For another layout, retune the [profile](../../lab/cases/shelfmark.py) to its actual contours and type. Review a new negative control and rerender before reusing any receipt.

The detector recognises this drawn pointer, three action symbols and two specific numerals. It does not read all copy, infer genuine application events, test a backend or establish that viewers understand the instructions.
