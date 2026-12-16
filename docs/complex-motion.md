# Check the moving parts, not just the file

A correct frame rate, a plausible pose or a passing average cannot clear a broken interaction. Apply this checklist whenever independent parts can hide one another's mistakes.

1. **Define the shot.** Inventory moving bodies, joints, surfaces and contacts. Specify timing, direction, intentional reversals, holds, occlusions and camera motion. Decide which parts must remain visible and how far they may deviate in the delivered picture.
2. **Research the method.** Compare applicable open-source options using primary documentation and licenses, including separate weights or data. Record the choice, tested version and limits. Use it inside the actual verification path on the exported media, not just in the renderer or a demonstration. If no suitable method can be validated, mark that property **unverified**.
3. **Observe independently.** Read each required part in every relevant decoded frame. Check local geometry and the relation between parts, not just global motion. Use the rig for construction checks; do not substitute predicted positions for missing pixels. Missing dependencies, ambiguous identity, unreliable coverage or occlusion block approval.
4. **Try to fool it.** Keep a valid difficult example and corrupt one property at a time. Preserve unrelated motion. Confirm the expected failure, its interval and what did not change. Include a visibility loss and a legitimate change of direction or contact state. One out-of-limit frame fails. Unknown is not a pass.
5. **Show the evidence.** Inspect matched decoded frames and playback when available. Record counts, worst deviations, limits, tool versions, hashes and scope. After any material edit, rerun the test through its entry point. Report separately what was measured, reviewed visually or not observed.

## Bloomwork: two flower wheels

[Skill](../skills/bloomwork/SKILL.md) · [Profile](../lab/cases/bloomwork.py) · [Decoded sheet](../evidence/bloomwork/sheet.jpg) · [Control results](../evidence/bloomwork/paired.json)

The wheels start tooth to gap, turn more than once and reverse together at F240. The free arcs tell us **when** the teeth arrive. The shared edge tells us **what actually appeared** where they meet.

- The two red stones give unambiguous angles over a full turn. OpenCV [connected components, contours and ellipse fitting](https://docs.opencv.org/4.13.0/d3/dc0/group__imgproc__shape.html) isolate each stone and ignore its interior highlight. Check the radius, expected angle and signed angular step separately.
- OpenCV [remap](https://docs.opencv.org/4.13.0/da/d54/group__imgproc__transform.html) samples five radii at 96 angular samples per pitch. The phase of the repeating enamel comes from the Fourier component at each tooth count, excluding four pitches near the mesh. In turns, `24 × turquoise + 18 × gold` must equal a whole number plus 0.5. Test the wrapped residual against **0.008 pitch**, register each ring to its stone and check all 42 individual tooth signals. A whole-pitch error evades the repeating pattern but not the stone.
- Independently, a three-pixel horizontal [opening](https://docs.opencv.org/4.13.0/d4/d86/group__imgproc__filter.html) removes isolated colour specks. At 144 rows per frame, read both visible edges. Compare their radii to an approximate tooth silhouette derived from the measured stone angles. Enforce the **8 px** radial limit and **3–50 px** horizontal gap bounds. These are calibrated pixel limits for this artwork, **not** physical clearances or proof of hidden geometry.

| Decoded test | What stayed correct | Result |
|---|---|---|
| Original, 360 frames | Both wheels turn and unwind | Pass; worst mesh error 0.001486 pitch |
| Gold wheel starts 10° ahead | Both angular step errors remain below 0.35° per frame | Phase fails all 360 frames |
| Advance the exposed gold rim only, F92–96 | Both body crops and the contact crop | Five phase misses |
| Advance only the contact patch, F92–96 | Both body crops and free-arc phase | Five local profile misses |
| Advance the gold centre, F92–96 | Contact crop and free-arc phase | Five angle misses |
| Cover the gold stone, F94 | Turquoise body and contact crops | Unknown; approval blocked |

Run `python -m lab run bloomwork` and `python -m tools.bloomwork_pair` after installing [the pinned dependency](../lab/motion/requirements.txt). The latter writes `build/bloomwork/comparison.jpg` and matches SHA-256 hashes of selected RGB crops. Both pivots and the camera stay fixed. This gate is not calibrated for disengagement, an oblique camera or a different palette.

**Method choice.** [SciPy's coordinate mapper](https://docs.scipy.org/doc/scipy/reference/generated/scipy.ndimage.map_coordinates.html) ([BSD license](https://github.com/scipy/scipy/blob/v1.17.0/LICENSE.txt)) could resample the arcs. OpenCV also supplies contour fitting and component statistics in the same headless package. Tested with [opencv-python-headless 4.13.0.92](https://pypi.org/project/opencv-python-headless/4.13.0.92/) and [OpenCV 4.13.0, Apache-2.0](https://github.com/opencv/opencv/blob/4.13.0/LICENSE). The packaging scripts are MIT; the wheel carries separate third-party terms, including FFmpeg. No wheel, model or external artwork is bundled.
