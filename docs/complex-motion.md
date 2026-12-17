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

## Stillwater: a two-frame echo

[Skill](../skills/stillwater/SKILL.md) · [Decoded comparison](../evidence/stillwater/comparison.jpg) · [Profile](../lab/cases/stillwater.py) · [Measured controls](../evidence/stillwater/paired.json)

When the bird hovers, a frozen reflection can have the correct **position** but the wrong **pose**. Test the two separately. This illustration uses a flat, horizontal mirror and a translating camera. Both the bird and the camera change position. The reflection must use the bird's current pose in the camera's current coordinates.

1. Recover the horizontal camera offset from the two purple lamp bases, 1,500 px apart. Read the four-row waterline across twelve 80 px sections between them. Both bases must agree with the line. Reject a camera path error over 0.75 px. Missing, duplicate or inconsistent references are **unknown**, not estimated from the brief.
2. Read both green eyes independently. Subtract the measured camera transform before checking the upper eye against the two flight arcs (1.25 px). If the first row below the mirror is `L`, reflected pixel row `y` folds to `2L − 1 − y`. Limit the Euclidean eye mismatch to **0.95 px** per frame.
3. Fold the warm foreground masks about that axis without aligning their eyes. Measure the fraction of disagreeing pixels in their union (one minus intersection over union), first in the wing band and then across the full silhouette. Limit each to **2.8%** per frame. The wing band is the 230-column slice from 274 to 45 pixels left of the upper eye, inclusive. Any above-limit sample blocks the shot.
4. In the moving interval F64–87 only, compare world-space eye tracks over integer lags from −4 to +4 frames. Require a unique match below 1 px RMS, at least 3 px better than the next candidate. This diagnoses the control, not a correction: **never** resynchronise before grading. An unmoving eye cannot establish lag.

| Test on decoded H.264 | Deliberately preserved | Result |
|---|---|---|
| Original, 300 frames | Hover F124–166, wings still beating | Peak eye error 0.438 px; peak wing mismatch 1.302% |
| Reflection delayed two frames in F64–87 | Upper crop, camera and both endpoint frames | All 24 miss. Best lag +2 (0.195 px RMS), versus 12.686 px at zero |
| F136 reflected feather patch from F134 | Upper crop, lower eye crop, current camera translation | Eye passes. Wing mismatch 15.12% on just F136 |
| Lower eye covered or waterline interrupted at F74 | Upper crop | Each independently returns unknown on F74 |
| New 72 px rise and second launch at F180 | Longer intentional hover, F124–180 | All 300 pass the new brief, not the original |

Run `python -m lab run stillwater`, then `python -m tools.stillwater_pair`. The latter verifies RGB hashes of the top 480 rows in all 300 frames and, for the isolated feather fault, an 80 × 102 crop around the F136 reflected eye. Both lag controls translate the old patch into the current camera rather than shifting the whole shot. The optional edit is a separate render; its figures are in [the review](../evidence/stillwater/review.json).

**Method choice.** [SciPy ndimage.label](https://docs.scipy.org/doc/scipy/reference/generated/scipy.ndimage.label.html) ([BSD](https://github.com/scipy/scipy/blob/v1.17.0/LICENSE.txt)) can group foreground components. The existing [OpenCV wheel](https://pypi.org/project/opencv-python-headless/4.13.0.92/) also provides [colour masks, flips, XOR and union](https://docs.opencv.org/4.13.0/d2/de8/group__core__array.html) and [component centroids with area checks](https://docs.opencv.org/4.13.0/d3/dc0/group__imgproc__shape.html). The actual `run` and `verify` path requires the pinned 4.13.0.92 headless package with [Apache-2.0 OpenCV 4.13.0](https://github.com/opencv/opencv/blob/4.13.0/LICENSE); packaging scripts are MIT, bundled third-party terms separate. SciPy is an alternative, not a tested dependency. No model, binary or external artwork is redistributed.

These thresholds belong to this artwork, palette and delivery. A matching pair could still share an incorrect wing pose. The test does not infer hidden parts, physical bird anatomy, refraction, real waves, camera roll or perspective.

## Sidekick: two locks and a solo

[Skill](../skills/sidekick/SKILL.md) · [Profile](../lab/cases/sidekick.py) · [Matched pictures](../evidence/sidekick/comparison.jpg) · [Decoded measurements](../evidence/sidekick/paired.json)

The sun never stops turning. The moon slides away, turns on its own and returns. Unlike Bloomwork's toothed wheels, these have **smooth running surfaces**: the old angular reference need not survive a separation. Here the solo changes the intended offset by 180°. Keeping the old reference would flag all 72 good frames after the return. Fitting a new reference from the first frame back could instead excuse a real slip.

1. **Find the pivot and two indices on each disc.** Read the two pink spindles, then assign four mint lenses by the observed centre and orbit. Check both orbit radii (123 and 244 px, within 0.9 px) and the label's absolute angle and angular step (within 0.4° and 0.48° per frame). Check the sliding pivot against the specified path within 0.95 px. This does not require the free disc to follow the sun.
2. **Look at the edges before grading the lock.** Each of 48 rows through the meeting point must contain a solid run at least nine pixels wide in each running band. On every row, compare the visible facing boundaries with the two 320 px circular profiles (3.25 px limit). Correct each gap for the curvature of the two discs; take its median over those rows. Require absolute gap ≤3 px and absolute centre-spacing error ≤1.5 px for contact. For separation, the gap and excess spacing must both be ≥5 px and agree within 3.25 px. A missing, conflicting or borderline reading is **unknown**. No inferred contact from a timeline alone.
3. **Use the right reference.** The measured contact state must match the brief at every frame. Clockwise rim angles should sum to 180° on F0–72, with no inter-disc lock on F73–227. During this free interval the carriage pauses and the moon briefly reverses. Starting at F228 the sum must equal 180° plus the requested solo offset, modulo 360°. Allow 0.42° error on either lock. Throughout the shot each rim must also remain within 0.50° of its own label.
4. **Check what did not change.** The [paired test](../tools/sidekick_pair.py) hashes the decoded driver crop in every version, plus the circular moon label at each slipped frame. The reference MP4 has 145 contact and 155 separated frames. Its peak lock error is 0.057°. The worst absolute gap in contact is 0.71 px or less; the smallest free gap is over 9.9 px.

| H.264 control | Why a simpler test misses it | Result |
|---|---|---|
| Shift the entire moon 12 px right on F228 | Both recorded angles are correct | One missing contact |
| Delay only the outer moon print by 12 frames over F245–250 | Both labels, both pivots and visible contact remain correct | All six frames fail the new lock by about 24° |
| Cover the spindle or interrupt the running edge on F245 | The other disc remains legible | Unknown in each test |
| Edit the solo to 155° and travel to 206 px | A fixed phase rule would reject the return again | Passes the edited brief; wrong for the original |

**Method choice.** [SciPy component labelling](https://docs.scipy.org/doc/scipy/reference/generated/scipy.ndimage.label.html) ([BSD-3-Clause](https://github.com/scipy/scipy/blob/v1.17.0/LICENSE.txt)) is an alternative. The existing [OpenCV headless package](https://pypi.org/project/opencv-python-headless/4.13.0.92/) already provides [colour masks](https://docs.opencv.org/4.13.0/d2/de8/group__core__array.html), [component statistics and centroids](https://docs.opencv.org/4.13.0/d3/dc0/group__imgproc__shape.html) and [erosion](https://docs.opencv.org/4.13.0/d4/d86/group__imgproc__filter.html) for the row coverage check. Both `run` and `verify` require 4.13.0.92 ([OpenCV 4.13.0, Apache-2.0](https://github.com/opencv/opencv/blob/4.13.0/LICENSE); [packaging, MIT](https://github.com/opencv/opencv-python/blob/4.x/LICENSE.txt); bundled dependencies have separate terms). No new binary dependency, trained model or artwork is distributed.

These pixel tolerances are specific to the supplied straight-on illustration. The comparison tests visibly indexed rotations and edge continuity, not every printed detail, physical torque, true traction, hidden geometry, gear teeth or sound.

## Highwire: one shoe at a time

[Skill](../skills/highwire/SKILL.md) · [Profile](../lab/cases/highwire.py) · [Decoded comparison](../evidence/highwire/comparison.jpg) · [Paired results](../evidence/highwire/paired.json)

A cat can stand perfectly upright with the ball over the wrong foot. The left shoe touches the stage in F0–120, neither shoe in F121–179 and the right shoe in F180–299. Left and right refer to the **picture**. The first and last 84 frames are balances. The bend, jump and recovery are a separate transfer. A single rule for all 300 frames either rejects the intentional flight or excuses a missing landing.

1. **Measure contact first.** Read the top edge of the yellow stage lip over 640 columns. Expect one continuous run in each column and at most one pixel of variation. Recover two mint sole components and trim three columns of rounding from either end. Measure the bottom row against the observed stage. A gap within ±2 px is contact; ≥5 px is free. Anything between, over-penetration, unresolved identity or missing evidence returns **unknown**. Verify both shoe paths within 1.8 px on both axes and the exact contact schedule above.
2. **Read the load separately.** Identify the pink nose, purple buckle and blue rosette by colour, area and shape. Sample the surrounding red-and-cream ring at 180 angles to reject a detached blue dot. Confirm the rail is present and supports the ball at the specified height (74 px to its gold stripe, within 2 px). The nose must follow its horizontal cue within 1.2 px and align with the buckle within 1.5 px.
3. **Apply a shot-specific direction.** On F0–83 and F216–299, compute `(nose_x + 2 × buckle_x + 2 × ball_x) / 5`. This is a **visual proxy**, not a physical mass estimate. Require at least 12 px of room to each side of the flat part of the **planted** sole. The raised shoe contributes nothing. For F84–215 instead, test the ball's specified relative roll within 2 px. Every frame still needs both visible soles. No missing shoe is treated as flight.
4. **Check the boundaries.** In [the paired test](../tools/highwire_pair.py) the wrong ball sits above the raised shoe. A simple span including both shoes accepts all nine bad frames. The actual supporting interval at F58 is x = 730–845. The dashed line in the comparison shows the projection, not the cat's spine.

| Decoded test | What remains correct | Result |
|---|---|---|
| Reference | 121 left contacts, 59 airborne frames, 120 right contacts | 168 held frames pass; minimum margin 48.825 px |
| Mirror the upper ball lane on F54–62 | All 300 lower crops, including both soles and the upright torso, are byte-identical | Nine misses. F58 goes from 53.0 px inside to 139.4 px outside |
| Raise the right boot at F180 | All 300 upper crops are identical | One missing contact, 12 px above the stage |
| Cover the nose or split the supporting sole at F237 | The other landmark remains readable | Each control independently returns unknown |
| Edit the offset to 212 px and lift to 96 px | Same support changes with a different arc | Passes that brief with 37.622 px minimum margin; fails the original |

**Method choice.** [SciPy's centre-of-mass function](https://docs.scipy.org/doc/scipy/reference/generated/scipy.ndimage.center_of_mass.html) ([BSD-3-Clause](https://github.com/scipy/scipy/blob/v1.17.0/LICENSE.txt)) can locate the centre of a labelled region but does not identify the supporting shoe. The existing [OpenCV wheel](https://pypi.org/project/opencv-python-headless/4.13.0.92/) provides [connected components, areas, boxes and centroids](https://docs.opencv.org/4.13.0/d3/dc0/group__imgproc__shape.html) together. Both `run` and `verify` use that pinned headless build and require [OpenCV 4.13.0, Apache-2.0](https://github.com/opencv/opencv/blob/4.13.0/LICENSE). Packaging scripts are MIT; bundled dependencies have separate terms. SciPy is an alternative, not a runtime dependency. No trained model, external artwork or binary is distributed.

The coefficients, colour regions, camera and thresholds belong to this illustration. The check does not infer missing parts, grade the dynamics of a real leap, measure three-dimensional balance or certify an animal's posture. Even a pass here cannot prove that every moving feature is correct.

## Inkfold: check the cloth before the ink

[Skill](../skills/inkfold/SKILL.md) · [Profile](../lab/cases/inkfold.py) · [Decoded comparison](../evidence/inkfold/comparison.jpg) · [Measurements](../evidence/inkfold/paired.json) · [Second fold](../evidence/inkfold/review.json)

The orange carp narrows before the turquoise one. That is intentional: the two leaves of the curtain turn at different times as the crease travels 132 screen pixels. A single transform for the whole image would flatten the wrong surface. An average of the four print marks misses two equal and opposite errors.

1. **Find the fabric.** Read eight gold corner studs and four violet knots from the decoded image. Use separate colour masks and [connected components](https://docs.opencv.org/4.13.0/d3/dc0/group__imgproc__shape.html). Check count, size, shape and ordering. Compare each observed stud with the brief's projected path (maximum **1.25 px**). The expected path never replaces a missing observation.
2. **Fit two planes.** For each leaf, use only its four observed studs to solve a [perspective transform](https://docs.opencv.org/4.13.0/da/d54/group__imgproc__transform.html) back to the 640 × 760 design grid. Require a convex quadrilateral over 133,000 px², a normalised condition number below 3 and positive corner denominators above 0.70. Each of the two unused violet knots must land within **2.1 grid units** of its own reference. A bad fit, unreadable knot or ambiguous face means **unknown**.
3. **Now read the ink.** Map each eye and pink seal through its leaf's measured transform. Require every individual distance to be at most **2 grid units**. The four print marks never help fit the cloth. Missing print evidence blocks approval even when the knots agree.

| Decoded test | What remains true | Result |
|---|---|---|
| 44° left fold and return, 300 frames | Left top stud span changes from about 529 to 339 px; right spans 383–523 px | 600 valid planes. Worst corner error 0.72744 px; knots 0.56753 units; print 0.59590 units |
| Move the left and right print regions outward by 12 px each, F148–152 | No change in four-mark screen mean, top, bottom or centre strip across all 300 frames | Reject exactly those five frames. All 20 shifted marks miss by 15.39482–20.38544 units |
| Hide a printed eye at F150 | Both leaves still have complete trim | Unknown at F150 |
| Hide one violet knot, then separately shift it by 8 px at F150 | All four corner studs on that leaf still match | Unknown at F150 in each control |
| Change the left peak to 36° and travel to 96 px | Same design, shallower fold | Passes the edited brief (maximum 0.57382 print units); misses the original corner path by 21.363 px at F0 |

Run `python -m lab run inkfold`, `python -m lab verify inkfold` and `python -m tools.inkfold_pair`. The [paired check](../tools/inkfold_pair.py) decodes the original and four encoded controls. The slip moves two bounded interior patches, including their local weave. It checks the changed frames and hashes fixed RGB crops above row 310, from row 770 down and in the middle 60 columns. In the rectified F150 crops the bad left eye is 18.47 units left of its target; the right one is 15.54 units right. The comparison ticks show the intended positions.

**Method choice.** [scikit-image's ProjectiveTransform](https://scikit-image.org/docs/stable/api/skimage.transform.html#skimage.transform.ProjectiveTransform) ([BSD-3-Clause and additional terms](https://github.com/scikit-image/scikit-image/blob/v0.26.0/LICENSE.txt)) is an alternative for rectification, not an installed requirement for this case. The already pinned [opencv-python-headless 4.13.0.92](https://pypi.org/project/opencv-python-headless/4.13.0.92/) supplies both component measurements and the transforms. The normal render and verification paths use it on the exported MP4. [OpenCV 4.13.0](https://github.com/opencv/opencv/blob/4.13.0/LICENSE) is Apache-2.0; packaging scripts are MIT and bundled dependencies have separate terms. No binaries, weights or external artwork are included.

The tests cover four coloured marks on two distinct, visible planar leaves. They do not check every pixel, simulate cloth stress, validate concealed artwork or recover a continuously curved surface. A different palette, viewpoint or weave needs a new calibration and controls.

## Crosslight: which cabin is in focus?

[Skill](../skills/crosslight/SKILL.md) · [Profile](../lab/cases/crosslight.py) · [Decoded comparison](../evidence/crosslight/comparison.jpg) · [Matched measurements](../evidence/crosslight/paired.json) · [Reverse pull](../evidence/crosslight/review.json)

The coral cabin descends as the jade cabin climbs. Look at the tiny stars in the windows. They disappear on one car and reappear on the other. For a moment **neither** car should be crisp. A checker that always insists on one sharp subject would reject the intended handoff.

1. **Locate the cabins without using the glass.** Segment the cyan and pink lamps separately in the decoded RGB image. Require one unambiguous [connected component](https://docs.opencv.org/4.13.0/d3/dc0/group__imgproc__shape.html) of the expected size, shape and fill for each. The centre of each cabin is 113 px above its observed lamp. Reject a path error over **1.25 px**. Never put a missing lamp back on its expected path.
2. **Read two edges per cabin.** At each inner window edge, read three adjacent 20-row bands, each 57 px wide, from dark to light. Check row agreement, plateau levels, monotonicity within tolerance, the centre position and unique threshold crossings. Interpolate the 10–90%, 15–85%, 20–80% and 25–75% spans. For a step blurred with a Gaussian, each width is sigma times the corresponding normal quantile distance (2.5631 for the first span). Divide by that distance and average the four estimates **within** each stripe. An unreadable or ambiguous stripe is **unknown**.
3. **Check the scale.** A separate synthetic ladder uses ten Gaussian widths from 0.95 to 8 px at five quarter-pixel offsets from −0.5 to +0.5 px. Require every phase's recovered widths to increase and every absolute error to stay below **0.25 px**. The largest error here was **0.16565 px**. This calibration uses quantised synthetic steps, not a second encode. The five full delivery renders exercise the measurement after compression.
4. **Respect the direction and timing.** Compare each stripe to its own cabin's target throughout the smooth pull from F84 to F216. The two targets run in opposite directions between 0.95 and 8 px. Block any stripe error over **0.65 px** or cabin mean error over **0.40 px**. At F150 the targets meet at 4.475 px: additionally require the two observed means to differ by no more than **0.25 px**. These are tolerances for this artwork and codec, not camera specifications.

| Decoded test | What the weak check sees | Result |
|---|---|---|
| Coral first, 300 frames | Both cars soften at F150 | Pass. Worst path error 0.94141 px, stripe 0.50340 px, cabin mean 0.33515 px. Midpoint gap 0.03716 px |
| Exchange just the glass at F48–52 | Same 600 lamp centres, identical combined inset Laplacian energy, aggregate mean changes by at most 0.001244 px | Reject exactly those five frames. All 60 affected profiles miss by 6.91893–7.40378 px |
| Hide the coral lamp at F150 | The glass remains visible | Unknown at F150 |
| Cover a single edge band at F150 | Both lamps remain visible | Unknown at F150 |
| Jade first, midpoint F138, half-pull 54 frames | Same track geometry, different emphasis | Passes its own brief, rejects the default direction at F0 with a 7.174 px stripe error |

**Why four spans?** A single 10–90% reading falsely blocked an edited render: at F234, the jade cabin mean missed by 0.419 px with the handoff at F162 and a 54-frame half-pull. The four-span measurement reduced that file’s worst mean error to 0.38542 px, below the **unchanged 0.40 px limit**. The original and all four combinations of timing endpoints passed. See [the regression](../tests/test_crosslight.py) for a synthetic tail-plateau test.

Run `python -m lab run crosslight`, `python -m lab verify crosslight` and `python -m tools.crosslight_pair`. The [paired check](../tools/crosslight_pair.py) compares every decoded frame against the original and checks the exact changed interval. During the exchange, SHA-256 hashes of the two **352 × 170 px interiors** trade places. Their summed squared Laplacian is identical, including 6,166,657 at F50. These measurements exclude an 8 px border around each splice. They describe the two window interiors, **not** equality of every pixel in the image.

**Method choice.** [SciPy's one-dimensional Gaussian filter](https://docs.scipy.org/doc/scipy/reference/generated/scipy.ndimage.gaussian_filter1d.html) ([BSD-3-Clause and other included terms](https://github.com/scipy/scipy/blob/v1.17.0/LICENSE.txt)) could generate the calibration steps. The already pinned [opencv-python-headless 4.13.0.92](https://pypi.org/project/opencv-python-headless/4.13.0.92/) provides the [filters](https://docs.opencv.org/4.13.0/d4/d86/group__imgproc__filter.html), lamp components and colour conversion used here. It runs in the verifier, not just the artist. [OpenCV 4.13.0](https://github.com/opencv/opencv/blob/4.13.0/LICENSE) is Apache-2.0; the [packaging scripts](https://github.com/opencv/opencv-python/blob/4.x/LICENSE.txt) are MIT. Bundled third-party software has separate terms. SciPy is an alternative, not a dependency. No binaries, models or external art are distributed.

This is a stylised rack focus, not a physical lens simulation or a measurement of viewer attention. The gate does not recover depth from arbitrary footage or certify every cabin feature. A new palette, viewpoint, moving background, motion blur or obscured glass calls for new calibration and controls.

## Umbra: one hare, two shadows

[Skill](../skills/umbra/SKILL.md) · [Profile](../lab/cases/umbra.py) · [Decoded comparison](../evidence/umbra/comparison.jpg) · [Paired controls](../evidence/umbra/paired.json)

At F150, imagine a straight line from the rose lamp through the hare’s nose. The rose light cannot reach that part of the paper. The **jade** light can. When both paths are blocked, the paper goes violet. That shared patch is intentional. Exchanging the two colours moves neither outline in a monochrome image.

1. **Read the sources.** Use OpenCV [connected components and exterior contours](https://docs.opencv.org/4.13.0/d3/dc0/group__imgproc__shape.html) on each decoded RGB frame. Identify the two coloured lamp jewels separately, not by left and right. Recover the dark hare’s outer contour and fill its foil decoration. Check component count, dimensions and area. Compare the lamp centres to their paths within **0.9 px** and the opaque cutout centroid to its calibrated path within **0.5 px**. No missing observations are interpolated.
2. **Project what is visible.** The lamp, cutout and paper planes are parallel at relative depths 0, 4 and 7. A ray from L through P reaches the paper at `1.75 P − 0.75 L`. Use [warpAffine](https://docs.opencv.org/4.13.0/da/d54/group__imgproc__transform.html) with the observed lamp centres and the observed cutout mask, not the expected path or an image from the drawing routine. Recover the two shadows separately from the lower part of the picture. Count the shared region toward both, and require at least **16,500 unshared pixels of each colour**. Insufficient colour separation, an ambiguous anchor or an unrecognisable overlap core blocks approval.
3. **Check the whole and the edges.** For each light, divide intersection by union (IoU). Require **at least 96.5%** on every frame. The shared mask must differ by at most **1,400 pixels** from the predicted intersection. Separately compare each mask to a [dilation](https://docs.opencv.org/4.13.0/d4/d86/group__imgproc__filter.html) of the other using a 9 × 9 ellipse. Permit at most **8 unmatched pixels** beyond that envelope in both directions combined. This last test catches an ear defect too small to fail the whole-shape check.
4. **Validate separation and overlap.** Require distinct silhouettes at the start and end and a substantial overlap at F150. The baseline had at least 1,000 shared pixels in **163 frames**. Its largest shared area was **28,164 pixels at F153**, not F150: the hare also tilts, and the lamp heights change. Do not require the overlap maximum to coincide with the closest horizontal spacing.

| Decoded control | What stayed plausible | Result |
|---|---|---|
| Original, 300 frames | Both shadows meet, then separate | Pass. Lowest per-light IoU: rose 97.37%, jade 97.63%. No pixels outside the contour envelope |
| Reverse the strong red-difference chroma on the paper at F148–152 | Every native luma sample in the five frames and all 900 measured anchors match | Reject exactly those five frames. Neither shadow reaches 31% IoU there |
| Clip one upper ear at F150 | Both whole-mask scores still exceed 97% | Reject only F150: 138 unmatched pixels on one silhouette |
| Cover one lamp, cover the cutout, or neutralise the colour difference in separate files | The rest of the shot is intact | Three unknowns, each at F150 only |
| Jade on the left, nearest 84 px, travel 80 px | An intentional change of layout and trajectory | Passes its own brief and rejects the original at F0 |

**Why read the native plane?** The [comparison tool](../tools/umbra_pair.py) checks the exact affected interval by decoded RGB frame hashes. It also extracts the 8-bit Y plane before RGB conversion: all **10,368,000** luma samples of F148–152 agree byte for byte. Thresholding at code 166 in the screen crop gives identical binary masks, including 92,070 occupied pixels at F150. Luma equality does not mean the RGB pictures match.

**Calibration.** At the minimum lamp spacing, 4:2:0 edge mixing contaminated the violet colour test three pixels inside a newly forming overlap. Two legal edits falsely blocked at F68 and F80. Measure the violet core with a five-pixel inset instead. The geometric checks still score the entire outline, not an eroded version. The original and all four combinations of travel and separation endpoints passed after this correction. See the [render records](../evidence/umbra/review.json) and [regressions](../tests/test_umbra.py).

**Method choice.** [SciPy’s affine transform](https://docs.scipy.org/doc/scipy/reference/generated/scipy.ndimage.affine_transform.html) ([BSD-3-Clause plus bundled terms](https://github.com/scipy/scipy/blob/main/LICENSE.txt)) can resample a mask. The pinned [opencv-python-headless 4.13.0.92](https://pypi.org/project/opencv-python-headless/4.13.0.92/) supplies contour recovery, affine projection and morphology in the same verifier. [OpenCV 4.13.0](https://github.com/opencv/opencv/blob/4.13.0/LICENSE) uses Apache-2.0. The Python packaging scripts are MIT; bundled libraries have their own terms. No binary, model, third-party image or SciPy dependency is added.

Run `python -m lab run umbra`, `python -m lab verify umbra` and `python -m tools.umbra_pair`. This is a fixed, flat illustration with two hard point lights, not a photometric simulation, an animal-motion model or a claim about hidden geometry. For a new palette, scale, lens, soft source, translucent paper or changing depth, recalibrate or mark the property unverified.

## Wayfinder: the moving magnifier

[Skill](../skills/wayfinder/SKILL.md) · [Decoded pair](../evidence/wayfinder/comparison.jpg) · [Profile](../lab/cases/wayfinder.py) · [Measurements](../evidence/wayfinder/paired.json)

A printed map slides under a moving lens. The lighthouse, pine grove and final island must not just get bigger: they have to appear under the **current** patch of glass. A triangle can have three perfect sides while the whole triangle is in the wrong place.

1. **Read the print.** In four disjoint search areas, locate the blue jewels on the compass stars. Subtract their chart coordinates (all four combinations of ±540 and ±296 px) from their measured centres. If any proposed map origin lies 0.95 px or more from the mean, the registration is unknown. Otherwise their mean gives map origin `M`. Check each jewel against its independent path with a 0.55 px limit.
2. **Read the glass separately.** Fit an ellipse to the outer turquoise contour. Require both diameters to lie in 670–677 px and sample the band at radius 332 px in 1,440 directions. A partial arc may still produce a plausible fit, so the circumference must also be present. Check the measured centre `C` against its scheduled path within 0.25 px. The two path tests are separate from the projection test.
3. **Read the three stops.** Colour components identify the star, diamond and cross without choosing whichever point is nearest the expected location. Check size, occupancy and an interior ring of 64 samples. The fixed coordinates of the three printed stops are `(-56, -27)`, `(45, -40)` and `(13, 54)` in chart pixels. These are reference geometry, not observations generated from a frame number.
4. **Check power and placement.** Divide each observed side length by its printed length. All three ratios must match the requested power `k` within 0.0075. Separately project each chart point `P` to `C + k × (M + P − C)`. A single two-dimensional miss above 0.95 px fails. Never fit a translation to the interior first: that would make the stale insert look current.

The [paired tool](../tools/wayfinder_pair.py) cuts an earlier view from the **encoded master**, centres it on the current lens and leaves the exterior alone. The 4:2:0 crop origins round to even pixels. It compares the decoded 372 × 372 centre patches byte for byte with their sources, confirms that no pixel beyond radius 295 changed, and locates the exact damaged interval by full-frame RGB hashes. The small ticks in the enlarged detail are added only after measurement.

| Decoded test | Kept intact | Result |
|---|---|---|
| [2× chart](../evidence/wayfinder/sheet.jpg), 300 frames | Four blue jewels, one rim and three coloured stops per frame | Pass. Worst stop error 0.648 px, maximum power error 0.00413. |
| [1.6× chart](../evidence/wayfinder/alternate.jpg), same motion | Full triangle and both reversals | Pass at 1.6×, worst stop error 0.524 px. Reject under 2× from F0. |
| F140–144 inside F148–152 | 1,500 measured exterior references, all 15 source side lengths and 691,920 decoded source pixels | Reject exactly five frames. Largest stop error per affected frame: 51.51–53.60 px. No power misses. |
| Cover the rim, one blue jewel or the star, separately | All other frames in each control | Unknown at F150 only in all three files. |

**Calibration.** The diamond has a pale centre. A 60% minimum coloured fill in its bounding box rejected a valid sample at F28 in a development encode. The smaller 1.6× print fell to 58.6%. The profile allows 55% while separately checking a complete coloured ring and limiting component area, aspect and count. The [regressions](../tests/test_wayfinder.py) move the exterior references without moving the islands, displace the bezel independently, duplicate a stop and translate an entire triangle by only about one pixel.

**Method choice.** [OpenCV’s connected components, contours and ellipse fitting](https://docs.opencv.org/4.13.0/d3/dc0/group__imgproc__shape.html) provide both position and coverage tests from decoded RGB. [Scikit-image’s CircleModel](https://scikit-image.org/docs/stable/api/skimage.measure.html#skimage.measure.CircleModel) ([BSD and other notices](https://scikit-image.org/docs/stable/license.html)) could fit a circular rim. The existing OpenCV dependency also exposes both ellipse axes and per-colour component statistics without a second install. Tested with [opencv-python-headless 4.13.0.92](https://pypi.org/project/opencv-python-headless/4.13.0.92/); [OpenCV 4.13.0 is Apache-2.0](https://github.com/opencv/opencv/blob/4.13.0/LICENSE). Packaging scripts are MIT, bundled libraries carry separate terms. No package, weights or external assets are redistributed here.

Run `python -m lab run wayfinder`, `python -m lab verify wayfinder` and `python -m tools.wayfinder_pair`. This gate checks the marked stops on one translating illustration. It does not inspect every coastline, prove the handle’s motion, recover perspective or calibrate a real lens. New print geometry, rotation, partial visibility or a changed palette requires new calibration.

## Upstage: the crossing under the stage

[Skill](../skills/upstage/SKILL.md) · [Profile](../lab/cases/upstage.py) · [Decoded comparison](../evidence/upstage/comparison.jpg) · [Control results](../evidence/upstage/paired.json)

The paper rabbit keeps playing as the stage slows, turns and descends. The two lime pins stay fixed **on their respective decks**, not in the picture. The cyan shoes slide left on the way up and right on the way down. A test of the four endpoints alone cannot see a loose centre rivet.

1. **Find the decks and rails.** Read 940 columns of each mint edge and three exposed stretches totalling 244 columns of each lilac channel. A five-pixel vertical [opening](https://docs.opencv.org/4.13.0/d4/d86/group__imgproc__filter.html) removes isolated colour specks. Every sampled column must have one intact run, 8–15 px high. Compare the two extremes of the measured midlines, not their average, with the prescribed height curve (1.05 px). Check each channel against its own measured deck edge, 43 px away (1.35 px).
2. **Read the four endpoints independently.** Use the coloured centres of the pins and shoes. Guard each component by size, area, uniqueness and 48 samples around its decoration. Test the pin positions relative to the moving and stationary edges (1.25 px), shoe heights and agreement in horizontal travel (1.3 px). Check both diagonal spans against 720 px (1.45 px). The measurements are in image pixels, not dimensions of a machine.
3. **Measure the ink before looking at the joint.** For each stripe, require two separate visible runs. Fit a line through their pixels using OpenCV `fitLine` with the L2 distance. Check three longitudinal tracks within each run at 3 px intervals and the perpendicular error at both endpoints (1.5 px). Solve the two fitted line equations for their intersection. Reject a button more than 1.45 px from it. A poor crossing angle, missing part or ambiguous reading is unknown. One bad or unknown frame blocks the shot.

| Decoded H.264 test | What stays the same | Result |
|---|---|---|
| Regular turn at F150 | Both shoes travel about 164 px | Pass; worst button error 0.645 px |
| Shift only the button 24 px right, F73–77 | Every endpoint, both lengths, both fitted axes and the stage height | Five misses; at F75 the offset rises from 0.29 to 23.77 px |
| Lower the middle of the upper rail by 4 px, F75 | Deck edge, endpoints, intersection and button | One rail miss |
| Cover a shoe, interrupt an orange stripe or cover the button, separately at F75 | The rest of the drawing is visible | Three separate unknown results at F75 |
| Turn at F120 instead of F150 | Same extent, faster rise, longer return | Pass under the edited brief; rejected against the original |

Run `python -m lab run upstage`, then `python -m tools.upstage_pair`. The [paired check](../tools/upstage_pair.py) compares full RGB hashes outside the fault intervals. Inside them it checks that no changed pixel escaped the target region and every non-target observation is identical. The [test suite](../tests/test_upstage.py) also shifts the orange stripe without moving the four endpoints. The fitted intersection must respond; an endpoint-only estimator would not.

**Method choice.** [scikit-image LineModelND](https://scikit-image.org/docs/stable/api/skimage.measure.html#skimage.measure.LineModelND) offers a total least squares fit ([BSD-3-Clause with listed exceptions](https://github.com/scikit-image/scikit-image/blob/main/LICENSE.txt)). The already pinned [OpenCV headless wheel](https://pypi.org/project/opencv-python-headless/4.13.0.92/) supplies [line fitting and connected component statistics](https://docs.opencv.org/4.13.0/d3/dc0/group__imgproc__shape.html) as well as morphology. Both render verification and standalone verification use 4.13.0.92 with [Apache-2.0 OpenCV 4.13.0](https://github.com/opencv/opencv/blob/4.13.0/LICENSE). Packaging scripts are MIT; bundled binaries have separate terms. No external model, wheel or artwork is distributed.

This is a front-view illustration with known colours and two allowed timing curves. The test measures the visible paint and button, not concealed surfaces, the gold trim, every point of the channel, the player's gestures, sound or real-world mechanical behaviour.

## Hedgerow: when the print stops

[Skill](../skills/hedgerow/SKILL.md) · [Profile](../lab/cases/hedgerow.py) · [Decoded comparison](../evidence/hedgerow/comparison.jpg) · [Control results](../evidence/hedgerow/paired.json)

A blue swallow and a pink rose travel to the right on a gold paper ribbon. The birds above it lean in, touch beaks and part. The strip is supposed to stop during the kiss, **F120–153 inclusive**. Stopping the ink while the paper should be moving is a different matter.

1. **Read the edges.** The two cream borders establish a fixed span. Check all 600 sampled columns of each border for one continuous run and both extreme midpoints against their targets (1.1 px). For each spool, [remap](https://docs.opencv.org/4.13.0/da/d54/group__imgproc__transform.html) the decoded colours along 1,440 rays, sampled every half pixel. A three-sample radial [opening](https://docs.opencv.org/4.13.0/d4/d86/group__imgproc__filter.html) removes isolated specks. Each ray must cross the turquoise piping exactly once, with 17–31 samples and no more than 3 px spread of outer edges around the circle. Only then average the observed radii. Locate one purple index per hub; check its solid centre and its 117 px orbit.
2. **Read the prints independently.** Isolate the swallow and the rose by colour and require a unique component of each. Search the exposed strip, not a window around a predicted point. Use OpenCV [normalised template correlation](https://docs.opencv.org/4.13.0/df/dfb/group__imgproc__object.html) against a binary silhouette of each print, with a score of at least 0.935 and a fully covered eroded core. Correct each measured centroid for its asymmetric design. The colour and shape tests catch a hidden, cropped or doubled motif. The repeating diamonds are not position references.
3. **Compare signed travel.** In this drawing, with travel `s` measured in image pixels, squared radii are `240² − 104s` and `176² + 104s`. The two fixed hub areas cancel when checking the change in total winding area. Test each radius (0.65 px), combined area (1,140 px²), both bead angles (0.36°) and both printed centres (1.12 px). The camera and pivots do not move; neither angle crosses the branch cut.
4. **Test every pairing, not the mean.** Under this design rule the radius changes linearly with angle, so signed travel is exactly `(r₁ + r₂) × (θ₂ − θ₁) / 2` with angles in radians. Use the measured rim and index on each reel. Check each print against each winding from the specified start (2 px) and between consecutive samples (2.05 px). Also compare each reel’s signed advance to the brief (1.65 px) and each print’s advance to the brief (1.35 px). Missing, ambiguous or out-of-limit evidence on a single required frame blocks approval.

| Decoded H.264 test | What stays correct | Result |
|---|---|---|
| Forward, 34-frame hold, return | The birds continue to move during the stop | Pass; the two printed centres move less than 0.07 px horizontally during the hold |
| Show the F67 print at F68–72 | All 600 angles, 600 radii and both borders | Five wrong positions. Six wrong steps: F73 catches up too fast |
| Hold only the right winding at F67 for F68–72 | Both angles, left winding and all 600 print readings | Five radius misses, four combined-area misses. The first deficit is below the area threshold |
| Cover the right rim or the rose separately at F72 | The other cues are still visible | Two unknown results, not inferred passes |
| Move 208 px instead of 256 px | Same stop and reversal times | Pass under the shorter brief, rejected under the original |

Run `python -m lab run hedgerow`, `python -m lab verify hedgerow` and `python -m tools.hedgerow_pair`. The [paired check](../tools/hedgerow_pair.py) tests full RGB hashes outside the changed frames and checks every changed pixel against the target region inside them. It also matches the entire printed tile to the source frame. The [regressions](../tests/test_hedgerow.py) include a single-print stop in reverse, a duplicate rose, a second rim and opposing sub-threshold errors that only fail when the parts are compared.

**Method choice.** [scikit-image](https://scikit-image.org/docs/stable/api/skimage.feature.html#skimage.feature.match_template) offers normalised correlation too ([BSD and additional notices](https://github.com/scikit-image/scikit-image/blob/main/LICENSE.txt)). OpenCV also supplies [connected component statistics](https://docs.opencv.org/4.13.0/d3/dc0/group__imgproc__shape.html), remapping and morphology in the existing dependency. Tested in the actual verifier with [opencv-python-headless 4.13.0.92](https://pypi.org/project/opencv-python-headless/4.13.0.92/), [OpenCV 4.13.0, Apache-2.0](https://github.com/opencv/opencv/blob/4.13.0/LICENSE). The packaging scripts are MIT; bundled libraries have separate terms. No binaries, model weights or external artwork are included.

**Calibration and scope.** Compression left occasional green specks from the fine winding lines. Raising the green and blue floors of the cyan mask and opening along each ray kept those specks out without closing holes in the rim. A rectangular winding substitution also disturbed background pixels in its corners; the final test confines the edit to an annulus. This is a fixed-plane, no-slip *illustration rule*. It does not measure real tension, hidden routing, material thickness, every decorative detail or the movements of the birds.

## Heartline: when the thread appears

[Skill](../skills/heartline/SKILL.md) · [Profile](../lab/cases/heartline.py) · [Decoded comparison](../evidence/heartline/comparison.jpg) · [Control results](../evidence/heartline/paired.json)

The red heart wakes up when its outline closes at F133. The foot stays pressed through F136. After the cut it lifts, crosses the gap, then presses the orange heart at F185. That first press leaves no connecting line. The first new segment belongs at F197, the short horizontal one at F209. Both hearts are awake at F305. Frame numbers start at zero.

**Why measure the cloth?** A needle can follow every cue while the artwork updates too soon. A screenshot of the ending cannot catch thread that has already disappeared. [Ink/Stitch's commands](https://inkstitch.org/docs/commands/) and [visualisation](https://inkstitch.org/docs/visualize/) distinguish trims and jumps. The drawing specifies a cut before this jump; do not apply a blank-gap rule to a different shot without its own thread plan. Ink/Stitch ([GPL-3.0](https://github.com/inkstitch/inkstitch)) was a reference for this distinction only. No source, assets, stitch data or machine files came from it.

1. **Find the hoop and the foot separately.** Use OpenCV [connected components](https://docs.opencv.org/4.13.0/d3/dc0/group__imgproc__shape.html) in fixed search regions on each decoded frame. Require four turquoise studs with intact cores at a 419 px radius, with at most 1.05 px spread in each axis of their four implied origins. Average those origins only after testing rigidity. Find one intact glass foot, a visible metallic shaft above it and an unambiguous pink or purple centre. Subtract the observed hoop origin from the observed foot position. Never use the planned path to fill a hole.
2. **Check both paths and their difference.** The camera is fixed. Screen errors may reach 0.95 px for the hoop and 1.25 px for the needle; the needle in material coordinates must stay within 1 px. The step-vector limits are 1.35 px for the hoop and 1.45 px for motion relative to the hoop, including takeoff and return. Check pressed versus lifted on every frame. No timing slack.
3. **Read 21 lines, including the one that should not exist.** [Remap](https://docs.opencv.org/4.13.0/da/d54/group__imgproc__transform.html) the independently specified chart onto the measured translation. Exclude 12 px at each end to avoid counting the knots. Sample 49 sites per line; a site counts as thread if at least two of three crosswise samples are gold. Exclude the narrow silhouette around the observed foot and shaft. Require at least 20 exposed sites on every line and reject blackouts rather than counting them as bare cloth.
4. **Test the entire history.** Each of 20 seams should have at most 4.5% thread before its arrival press and at least 95.5% from then on. The reserved lane between the hearts has a 1.5% maximum: a single gold site out of 49 is already too many. Apply each bound per line, per frame. The result is 7,200 seam states and 360 gap states. The original exposes at least 23 sites per line and 367,080 in total.

| Decoded test | What stays correct | Result |
|---|---|---|
| Cut and lift at F137, land at F185 | The hoop moves during the jump | Pass, 22 presses and 20 onsets |
| Gold across the gap for F157–161 | All 360 hoop positions, foot positions, press states and the last picture | Only the gap fails, on five frames |
| A short top seam flashes at F189–192, then returns on cue | The same motion, empty gap and final picture | Only the seam test fails, on four frames |
| Cover the foot or one stud at F159 | The other reference remains visible | Unknown in each case, not a pass |
| Delay the second landing to F203 | Same cut, longer lifted travel | Pass under its own brief, rejected under the first one |

Run `python -m lab run heartline`, `python -m lab verify heartline` and `python -m tools.heartline_pair`. The [paired check](../tools/heartline_pair.py) hashes every decoded frame, bounds the changed pixels inside the target strip and compares the whole needle crop on every damaged frame. It checks every unrelated measurement for equality. The [regressions](../tests/test_heartline.py) include a one-site bridge, lost thread after a press and opposite small errors that pass the two screen limits but fail in the cloth frame.

**Method and scope.** [SciPy coordinate sampling](https://docs.scipy.org/doc/scipy/reference/generated/scipy.ndimage.map_coordinates.html) ([license](https://github.com/scipy/scipy/blob/main/LICENSE.txt)) could sample a scalar mask. [OpenCV 4.13.0](https://github.com/opencv/opencv/blob/4.13.0/LICENSE) supplies both component statistics and direct three-channel sampling in the existing [4.13.0.92 wheel](https://pypi.org/project/opencv-python-headless/4.13.0.92/). OpenCV is Apache-2.0; the wrapper is MIT and bundled dependencies carry separate notices. No weights or binaries are included. The first low lift left as few as seven exposed sites on the short seams. Raising it from 12 to 24 px improved the view rather than accepting those frames. This checks a rigid translating illustration with known colours and selected visible corridors, not the unseen thread beneath the foot, arbitrary off-chart lines, fabric distortion or real stitching.

## Skybraid: which ribbon is on top?

[Skill](../skills/skybraid/SKILL.md) · [Profile](../lab/cases/skybraid.py) · [Decoded comparison](../evidence/skybraid/comparison.jpg) · [Control results](../evidence/skybraid/paired.json)

The paper sun stays to the left of the moon. The two loops change height while the mobile drifts right, then left, then home. A valid braid keeps jade, rose and jade on top from left to right, even at the two turns. The [second design](../evidence/skybraid/alternate.jpg) starts with rose instead. Nothing in the geometry alone tells these designs apart.

1. **Leave out the overlap.** In three separate search windows take rows 418–457 and 622–661. A horizontal 45 px [opening](https://docs.opencv.org/4.13.0/d4/d86/group__imgproc__filter.html) removes little decorative fragments. On every row require one contiguous core of each colour, 70–80 px wide, with both edges visible. Do not bridge a missing span. Intersect two [least-squares lines](https://docs.opencv.org/4.13.0/d3/dc0/group__imgproc__shape.html) through the observed edge midpoints, not through a predicted crossing. Across the three crossings this reads 3,600 exposed spans of 40 rows each.
2. **Follow the colours through the withheld region.** [Remap](https://docs.opencv.org/4.13.0/da/d54/group__imgproc__transform.html) 33 one-pixel-spaced lanes along each fitted diagonal, 163 sites per lane. Exactly one ribbon must run uninterrupted. The other must disappear and reappear once in every lane. Within 30 horizontal pixels of the upper axis its colour must be replaced by the upper colour; beyond 62 px its own colour must be present. The transition band accommodates ink, gilding and trim. A single centre swatch proves none of this.
3. **Check geometry too.** The permitted crossing error is 0.85 px, with at most 0.005 error in horizontal slope per vertical pixel and 1.15 px maximum horizontal residual per row. Find all four purple flower centres separately with [connected components](https://docs.opencv.org/4.13.0/d3/dc0/group__imgproc__shape.html). Each endpoint may miss by at most 1 px. Check each crossing and terminal step vector within 1.1 px. On the original, the worst crossing and terminal errors were 0.479 and 0.431 px.
4. **Change one overlap.** The [paired test](../tools/skybraid_pair.py) reflects the opposite-order left crossing vertically to match the slopes in the middle. It copies only the central diamond for F148–152 and encodes losslessly in the original pixel format. Compare all 300 decoded RGB hashes, then bound every changed pixel against the *measured* intersection. The largest sum of absolute x and y offsets is 65.5 px. All four arms, the other two crossings and all endpoints lie outside the edit.

| Decoded test | What stays correct | Result |
|---|---|---|
| Jade first | Three crossings through both changes of direction | Pass, 900 orders and 1,200 endpoints |
| Jade over rose only at the middle, F148–152 | All 900 positions, 1,800 slopes, 1,200 endpoints and the ending | Only order fails, exactly five frames |
| Hide the upper-right arm at F150 | Middle overlap still visible | Unknown: insufficient free span |
| Cover the middle overlap at F150 | All four adjacent arms still visible | Unknown: cannot identify the upper ribbon |
| Rose first for the entire shot | Same planned paths, all three roles reversed | Pass under its own brief; three errors at F0 under the first brief |

Run `python -m lab run skybraid`, `python -m lab verify skybraid` and `python -m tools.skybraid_pair`. In the bottom row of the comparison, the wrong crossing lasts 83.3 ms. The [regressions](../tests/test_skybraid.py) remove evidence from each arm in turn and disrupt the overlap without touching its centre pixel. Another test shifts four rows of a single arm by 2 px. Its fitted slope and intersection still pass, but the local residual reaches 1.80 px.

**Method and scope.** [scikit-image LineModelND](https://scikit-image.org/docs/stable/api/skimage.measure.html#skimage.measure.LineModelND) ([licences](https://scikit-image.org/docs/stable/license.html)) also supports orthogonal fitting. The existing [OpenCV 4.13.0.92 headless package](https://pypi.org/project/opencv-python-headless/4.13.0.92/) combines fitting, morphology, component statistics and RGB sampling in the same dependency. [OpenCV 4.13.0 is Apache-2.0](https://opencv.org/license/); the package scripts are MIT and the bundled components have separate terms. No weights, wheels or outside artwork are distributed. The test covers the exposed straight arms, sampled cores and flower centres of this fixed-camera illustration. It does not recover hidden surfaces, assess fabric tension, grade every curved edge or validate arbitrary knots or footage.

## Seaglass: a sea inside a sea

[Skill](../skills/seaglass/SKILL.md) · [Profile](../lab/cases/seaglass.py) · [Matched frames](../evidence/seaglass/comparison.jpg) · [Paired results](../evidence/seaglass/paired.json)

Look at the outside sea before judging the one inside the flask. **Level in the world is not necessarily horizontal on the screen.** A bird rides the cork while the hull rocks twice in five seconds. Both horizons roll with the camera. The neck turns a further ±16° relative to the distant sea. This is an intentional quasi-static rule for a flat drawing, not a prediction of liquid behaviour on an accelerating boat.

1. **Read the far sea.** Look for the gold seam above blue water in 200 columns on each side (x = 52–251 and 1668–1867). Require both banks of observations; one missing column blocks approval. A single colour dropout within the seam thickness is tolerated for chroma ringing. Fit one line to the 400 midpoints. Check its centre height (0.9 px), maximum vertical residual (1.1 px) and camera roll error (0.08°).
2. **Measure the flask itself.** Fit an ellipse to the cobalt rim. Test the centre path (0.8 px), both radii (206 ± 1.45 px) and coverage 4 px inside the fitted contour at 1,440 evenly spaced angles. Read the single magenta neck seal from its own component. It should be 252 ± 0.95 px from the centre. Compare its bearing from upright **minus measured roll** to the prescribed rocking angle within 0.21°.
3. **Measure two different things inside the glass.** First count dark pixels (OpenCV RGB to grey, below 144) within a 181 px radius inset. Snap the measured horizontal centre to the nearest pixel boundary for a symmetric count. The whale, bubbles and stars were drawn on their respective sides of this threshold. Require 50% ± 0.34 percentage points; this is projected fill, not liquid volume. Then find a single bright-to-dark transition in each of 335 central columns, with sky above and blue below. Interpolate the threshold crossing before fitting. Check the centre offset (0.85 px), worst vertical residual (0.65 px) and angle relative to the **observed horizon** (0.25°). No missing line is replaced by a command from the brief.
4. **Check the incoming steps.** Bound changes in centre error by 0.85 px, neck orientation error by 0.30° and relative waterline error by 0.30° per frame. An individual failure blocks the shot. The first good frame after a fault may still have a bad incoming step.

| Decoded test | What the observer found |
|---|---|
| [Gentle bank](../evidence/seaglass/sheet.jpg), 300 frames | Water/sea error ≤0.09425°, measured fill 49.791108–50.061209%. A screen-horizontal rule with the same 0.25° threshold would reject 292 good frames. |
| Lock the surface to the cork, F148–152 | All five miss the angle check, peaking at 15.9774°. Step errors at F148 and F153. Every rim, seal, horizon and measured fill area is unchanged. |
| Cover the waterline or only the left horizon at F150 | Each independently returns unknown on that frame, not a pass or a tilt estimate. |
| [Steeper bank](../evidence/seaglass/alternate.jpg), 300 frames | A roll approaching −12° passes its own brief (peak water/sea error 0.083036°) and rejects the same lock. The gentle-bank brief rejects this camera move. |

Run `python -m lab run seaglass` and `python -m tools.seaglass_pair`. Around F150 the cork top and sea have nearly opposite screen slopes. The control mirrors only a 376 × 72 px strip through the diameter, inside the rim. The [paired check](../tools/seaglass_pair.py) verifies the result against the measured neck, compares every decoded frame hash, bounds changed pixels and requires identical per-frame flask, fill and horizon measurements. Those five frames emulate one specific mistake. A different tilt, framing or noncircular window needs its own control.

**Method choice.** [SciPy component labelling](https://docs.scipy.org/doc/scipy/reference/generated/scipy.ndimage.label.html) ([BSD](https://github.com/scipy/scipy/blob/v1.17.0/LICENSE.txt)) could isolate a coloured seal. [OpenCV masks](https://docs.opencv.org/4.13.0/d2/de8/group__core__array.html) plus [connected components, contour extraction, ellipse and line fits](https://docs.opencv.org/4.13.0/d3/dc0/group__imgproc__shape.html) also recover the geometry in one existing dependency. The actual verifier uses [opencv-python-headless 4.13.0.92](https://pypi.org/project/opencv-python-headless/4.13.0.92/) with [OpenCV 4.13.0, Apache-2.0](https://github.com/opencv/opencv/blob/4.13.0/LICENSE); packaging scripts are MIT and third-party binaries carry separate terms. No binary, model, weights or outside art is distributed. SciPy is an alternative, not a tested dependency.

These measurements apply to the visible, colour-separated features in this shot. They do not grade the bird, whale, folds, wave motion, unseen edges, transparent materials, real vessels, slosh, perspective or arbitrary camera moves.

## Overtone: the sign of a string

[Skill](../skills/overtone/SKILL.md) · [Profile](../lab/cases/overtone.py) · [Matched frames](../evidence/overtone/comparison.jpg) · [Paired results](../evidence/overtone/paired.json)

Look at the moon and the sun. Halfway between them the blue string seems to stand still, even as the peacocks drift across the screen. Now check the two arches. At F150, the left quarter is **136 px above** the rest line. The right quarter should be **135.5 px below** it. In the wrong picture both quarters are above the line. Their distances from rest are identical in the two pictures.

**What the drawing represents.** In a [fixed-end string mode](https://phys.unsw.edu.au/~jw/strings.html), mode two has a centre node and two lobes with opposite signs. Mode one instead has its largest excursion at the centre. The camera translation and 136 px peak are illustrative. This is a silent, slowed view of a single mode, not an ordinary pluck or a claim to resolve concert pitch with a 60 fps camera. At 60 samples per second the displayed cycles take 40 frames (1.5 Hz) or 80 frames (0.75 Hz). Higher underlying rates can alias to the same pictures.

1. **Find the bridges.** Read exactly two rose stones on each bridge. Check their size, filled cores, horizontal agreement and 108 px vertical separation. The socket is 40 px inward from the midpoint of each pair. Measure the horizontal rest line from both pairs, rounding its height to half a pixel. Require the bridge paths within 0.7 px and their incoming steps within 0.75 px. The drawing translates but never rotates. A hidden stone is unknown.
2. **Read the entire string.** In a strip around that *observed* line, find 1,200 consecutive columns with a bright green band and a blue-green core. Allow a single dark pixel in the band for codec ringing, never a lost column. Check width (7–12 px, or 4–12 in the outermost two columns at each end). Compare the two horizontal boundaries to the sockets within 0.7 px and the two terminal column midpoints to rest within 1.55 px. Read the signed band midpoint in every column, positive downward.
3. **Test the signs before averaging across time.** For each quarter and the centre, average the two columns straddling the site. Require opposite quarter signs for mode two and matching signs for mode one. A magnitude below 4 px at a required signed site means unknown. The centre is also a signed site for mode one. Only the scheduled crossings, every 20 or 40 frames starting at F0, permit a flat string. Require actual observations in *all* columns, each within 1 px of rest there. Elsewhere the smallest observed second-mode quarter is 21 px from rest.
4. **Check the shape as well.** At horizontal fraction `u` the reference is `136 sin(m π u) sin(2π m f / 80)` for mode `m` and frame `f`. Limit the centre error to 1 px, and both signed and absolute errors to 1.5 px in every column. Limit incoming quarter-step errors to 1.6 px. Checking the sign pair alone would miss an upside-down string or damage between the measured sites.

| Decoded H.264 test | Result |
|---|---|
| [Second mode](../evidence/overtone/sheet.jpg) | 600 bridges, 285 signed pairs and 15 flat crossings pass. Peak node error 0.5 px and peak profile error 1.338358 px. |
| Mirror the right arch across rest at F148–152 | Five sign and signed-shape failures. Step failures F148–153, including the recovery. Every measured absolute displacement, bridge, centre, endpoint and left half matches. |
| Cover the centre, cover a bridge stone, or insert the actual F0 crossing at F150 | Three separate unknown results at F150. A genuine flat frame at the wrong time is not an exemption. |
| [Fundamental](../evidence/overtone/alternate.jpg) | Same-side quarters and a moving centre pass its own brief. The second-mode brief rejects it at F1. Mirroring the right side also fails its own sign rule. |

Run `python -m lab run overtone`, `python -m lab verify overtone` and `python -m tools.overtone_pair`. The [paired check](../tools/overtone_pair.py) compares hashes of all decoded frames. As the string reverses direction at F150, the measured rest line rounds to row boundary 540 throughout the five-frame intervention. The reflection reverses rows in a 596 × 320 px patch, leaving two columns clear at the node and right attachment. Every reflected RGB pixel must match, with no changes outside the patch. The [regressions](../tests/test_overtone.py) also cover a missing column, a duplicate stone, a local kink, a global phase inversion and short step errors that pass individual frame limits.

**Method choice.** [SciPy labelling](https://docs.scipy.org/doc/scipy/reference/generated/scipy.ndimage.label.html) ([BSD licence](https://github.com/scipy/scipy/blob/v1.17.0/LICENSE.txt)) is a possible component finder. The installed [OpenCV colour masks](https://docs.opencv.org/4.13.0/d2/de8/group__core__array.html) and [connected-component statistics](https://docs.opencv.org/4.13.0/d3/dc0/group__imgproc__shape.html) locate both the stone centres and their areas and support the ridge scan without a second dependency. The verifier requires [opencv-python-headless 4.13.0.92](https://pypi.org/project/opencv-python-headless/4.13.0.92/) with [OpenCV 4.13.0, Apache-2.0](https://github.com/opencv/opencv/blob/4.13.0/LICENSE). Packaging scripts are MIT; bundled libraries carry separate terms. No wheel, trained model or outside artwork is distributed. This test does not assess unseen contact, the bird artwork, perspective, other palettes, vibration between samples or the physics of real strings.

## Inkfall: the last thread

[Skill](../skills/inkfall/SKILL.md) · [Profile](../lab/cases/inkfall.py) · [Matched release](../evidence/inkfall/comparison.jpg) · [Measured controls](../evidence/inkfall/paired.json)

**Count connected bodies before trusting their combined area.** In this side view, a navy bead grows under a glass pen. The tip stops briefly before lifting away. Two swallows fly on either side of a clear paper corridor. The camera stays still. At F150, sky should separate the two pieces of ink. The bead then stretches and settles as it accelerates toward the boat. The shot stops short of impact.

1. Find the coral lip and the cyan glint independently in every decoded frame. Check component dimensions, area and solid centres. Start the ink crop 19 px below the observed lip centre. Compare the two paths and their frame-to-frame steps against the brief only **after** reading the picture.
2. Select dark ink in the 350 px central strip (red channel at most 124). Label **four-connected** components. The ink at the cut under the lip and the ink containing the glint must account for all bodies. Require the same relation after a four-column by three-row erosion and with an eight-connected, looser red threshold of 171. A diagonal touch, a faint strand or a connection thinner than four pixels is not reliable evidence.
3. While joined, read the narrowest occupied row width above the glint. Once separate, measure the empty rows between the bottom of the upper body and the top of the bead. Require at least four rows and check for pale paper across the corridor between the anchors, excluding one edge row on either side. A coloured cover can conceal the gap even if two components are still counted.
4. Check timing, gap, neck width, both anchor paths, their steps, area and outer bounds on every frame. The gap limit is 1.5 px. The 230 px² area tolerance allows for rasterizing an ellipse and a tapered tip. The matched control is much stricter: **exactly equal measured areas**. Its two 8 × 16 px edits must also account for every changed RGB pixel.

| Decoded test | What stayed intact | Result |
|---|---|---|
| Original | 300 lip and glint pairs; narrowest visible neck 8 px | 150 attached and 150 free frames. Gap error at most 1.267 px. |
| 8 px thread and a pale fleck inside the bead, F150–154 | All 300 areas, bounding boxes and anchor pairs. Exactly 128 ink pixels added and 128 removed per altered frame. | One body instead of two for 83.33 ms. First detached frame F155. |
| Extend only the tip, F152 | Two separate bodies and both anchors | Gap 10 px instead of 16 px. Only the gap test fails. |
| Separate F152 edits: a 2 px thread, a rose cover over the gap or a missing blue glint | 299 unchanged frames each | Unknown for each, not a clean release. |
| Intentionally later release | Same rules, 166 attached and 134 free frames | Pass with release set to F166. Fails the original timing at F150 and catches its own five-frame delay at F166. |

Run `python -m lab run inkfall`, `python -m lab verify inkfall` and `python -m tools.inkfall_pair`. In the [paired tool](../tools/inkfall_pair.py), the lossless control re-encode preserves all decoded RGB outside the edits. The unmodified file is an ordinary H.264 encode. Only the dark area in the crop is measured. The paper, ink colours and viewing angle are part of the test. An occluder indistinguishable from the paper cannot be detected. This does not assess unseen connections, fluid properties, the birds, impacts or motion between samples.

**Method choice.** [SciPy label](https://docs.scipy.org/doc/scipy/reference/generated/scipy.ndimage.label.html) ([BSD terms](https://github.com/scipy/scipy/blob/v1.17.0/LICENSE.txt)) also supports different neighbourhoods. The existing OpenCV dependency supplies [both connectivity rules, component areas, boxes and centroids](https://docs.opencv.org/4.13.0/d3/dc0/group__imgproc__shape.html) and [erosion](https://docs.opencv.org/4.13.0/d4/d86/group__imgproc__filter.html). The verifier uses [opencv-python-headless 4.13.0.92](https://pypi.org/project/opencv-python-headless/4.13.0.92/) and [OpenCV 4.13.0, Apache-2.0](https://github.com/opencv/opencv/blob/4.13.0/LICENSE). Packaging scripts are MIT; wheel components such as FFmpeg have their own terms. No external art, wheels, datasets or weights are included.

## Fanlight: between the outer ribs

[Skill](../skills/fanlight/SKILL.md) · [Decoded comparison](../evidence/fanlight/comparison.jpg) · [Profile](../lab/cases/fanlight.py) · [Measured controls](../evidence/fanlight/paired.json)

**Twelve tips on a circle do not prove eleven correct folds.** The camera stays still. A fan moves across the frame, rolls by up to 9.5° each way and opens from 44° to 165° before folding back. The short green leaf tells us which way the fan points. Estimating that direction from the outer stones would make the roll check depend on the very tips being tested.

1. On every decoded frame, find the pink pivot, green leaf and twelve turquoise stones without consulting the brief. Require separate, filled components of the expected size. Cross-check the area and the solid central disk, not just a coloured bounding box. Missing, joined or ambiguous evidence means **unknown**. Do not invent a centre for an occluded tip.
2. Recover clockwise bearings from screen up about the measured pivot. This front-facing shot keeps them inside ±95° and more than 2.6° apart. Sort left to right by bearing. Measure each tip's distance from the pivot, its angle relative to the green leaf, the eleven adjacent angular gaps, both edge bearings, their total spread and the arithmetic mean bearing. The independent targets use a 640 px tip radius and a 164 px leaf radius.
3. Compare all observations and incoming steps with the chosen motion. Include F299 to F0. Limit sector error to 0.14°, its step error to 0.18°, tip radius error to 0.92 px and screen-space tip step error to 1.25 px. [Full limits and worst frames](../evidence/fanlight/proof.json) are tied to this scale and palette. The turning point is not a hold: translation and roll continue around F150.
4. The [paired test](../tools/fanlight_pair.py) swaps two 38 × 38 px tiles with adjacent patches of the plain rim. Follow the moving stones with the swap windows: stationary crops leave gold slivers behind at the ends of the interval. Each stone moves 40 px inward and 4 px up. Reconstruct the two swaps directly on the decoded original and require an exact RGB match to every edited frame, plus matching hashes for the other 295. No redrawing or averaging can excuse a stray pixel.

| Decoded test | What stayed right | Result |
|---|---|---|
| Even spacing | All 300 frames, including the loop join | Pass. Worst sector error 0.066° across 3,300 sectors. |
| Move just tips 5 and 6, F148–152 (zero-based) | 3,590 of 3,600 tip positions unchanged; all pivots, roll leaves and total openings identical | Sectors 4, 5 and 6 fail. At F150 the middle gap drops from 14.99° to 7.79°. The steps into F148 and F153 fail. |
| Cover one stone at F150 or join two at F0 | 299 unchanged pictures in each control | Unknown on the edited frame, not a geometry verdict. |
| Deliberately paired folds | Keep the centre and outermost gaps regular. Vary intervening gaps by ±20%, mirrored about the centre. | Pass under the paired brief. Rejected at F0 under the even brief. The paired version still rejects its own five-frame pinch. |

Run `python -m lab run fanlight`, `python -m lab verify fanlight` and `python -m tools.fanlight_pair`. Inspect the two sheets and the strip across F147–153. The two edited radii change by at most 0.298 px and the mean bearing by less than 0.0003°. Both stay within tolerance, not mathematically identical. At F153 the pose is right again but the intervening step is not. The [regressions](../tests/test_fanlight.py) also exercise a single bad radius, a moving leaf, a broken loop step and equal angular slips that cancel exactly. A separate numeric test injects 336 individual ±0.22° errors across all twelve tips, seven times and both patterns. These are not 336 additional renders. The gate observes ordered tip stones, not every point along a rib. It cannot establish identity after a crossing, hidden geometry, textile behaviour, the tassel, the crane print or motion between samples.

**Method choice.** [SciPy label](https://docs.scipy.org/doc/scipy/reference/generated/scipy.ndimage.label.html) ([BSD licence](https://github.com/scipy/scipy/blob/v1.17.0/LICENSE.txt)) can also identify connected regions. The existing OpenCV dependency provides [contours, bounding boxes, eight-connected labels, pixel areas and centroids](https://docs.opencv.org/4.13.0/d3/dc0/group__imgproc__shape.html) in one package. The verifier uses [opencv-python-headless 4.13.0.92](https://pypi.org/project/opencv-python-headless/4.13.0.92/) with [OpenCV 4.13.0, Apache-2.0](https://github.com/opencv/opencv/blob/4.13.0/LICENSE). Packaging scripts are MIT; wheel components have separate terms. No wheels, weights or third-party art are included.

## Daybeam: two ways to reach the same flower

[Skill](../skills/daybeam/SKILL.md) · [Profile](../lab/cases/daybeam.py) · [Comparison](../evidence/daybeam/comparison.jpg) · [Paired results](../evidence/daybeam/paired.json)

At F150 the lamp reaches across the sill and the flower opens under its shade. Imagine a line from the blue base to the green shade pivot. The pink elbow can sit about 141 pixels **above or below** that line without changing either length. The brief chooses the side; the pixels must prove it.

1. Label each of the three enamel colours in the decoded picture. Require one clear, round, solid centre per colour. Label both stripes separately. For each, fit a line through the midpoints of its interior columns, without using either pivot. Check the visible extent and an unbroken central strip. Check that each fitted axis passes within 1.25 px of both of its own pivots, with the stripe midpoint within 1.05 px of their midpoint.
2. Let B, E and S denote base, elbow and shade. In image coordinates, the signed height is `cross(S - B, E - B) / length(S - B)`, negative for the upper assembly. Withhold judgement if its magnitude falls below 35 px or the absolute cross product of the two unit stripe directions falls below 0.13. These are conservative limits for this drawing: both accepted versions clear 140 px at their shallowest.
3. Test both 480 px lengths (±1.10 px), all three paths and both axis angles (±0.20°). Subtract the expected **signed** step before measuring the size of the error. The limits are 1.25 px for a pivot step and 0.26° for an axis step, including the loop from F299 to F0. A single miss blocks the shot.

| Decoded test | What stayed right | Result |
|---|---|---|
| Original, 300 frames | 900 pivots and 600 fitted axes | Pass. Maximum length error 0.6982 px, maximum pivot-to-axis error 0.8446 px. |
| Reflect the centre panel about the pivot line at F148–152 | All 300 pairs of endpoint centres are identical. Neither length changes by more than 0.023 px. Both stripes still align with their pivots. | The pink centre moves from 140.68 px above the line to 140.70 px below it at F150. Five wrong poses and two wrong incoming steps: F148 and F153. |
| Move the mint bar patch down 4 px at F150 | All 900 pivot readings and both axis directions | The axis misses its endpoints. The midpoint check fails too. |
| Separate F150 controls: cover the pink centre, interrupt either stripe or extend to a 20 px bend | All 299 other frames, per control | Four unknowns. The shallow example retains all five visible features. |
| Author the lower assembly for the whole loop | Same base and shade paths, same two lengths | Pass under its own brief. It fails the upper brief at F0 and rejects its own five-frame flip. |

The [regression](../tests/test_daybeam.py) substitutes one ideal pose from the other assembly at each possible frame, in both directions. All 600 numeric substitutions must fail on their own frame and on both incoming steps, even at the loop boundary. These are not 600 additional renders.

**Method choice.** A [probabilistic Hough transform](https://docs.opencv.org/4.13.0/d9/db0/tutorial_hough_lines.html) could find long edge segments. Here each stripe has two parallel edges and a bright surround. OpenCV [component statistics and line fitting](https://docs.opencv.org/4.13.0/d3/dc0/group__imgproc__shape.html) let us identify each colour and give each interior column one vote. The [pinned wheel](https://pypi.org/project/opencv-python-headless/4.13.0.92/) uses [OpenCV 4.13.0, Apache-2.0](https://github.com/opencv/opencv/blob/4.13.0/LICENSE). Its packaging scripts are MIT; bundled dependencies have separate terms. No wheels, weights or external assets are included.

Run `python -m lab run daybeam`, `python -m lab verify daybeam` and `python -m tools.daybeam_pair`. The [paired check](../tools/daybeam_pair.py) requires an exact RGB reversal of the central panel and no changed pixels outside it. This is a test of visible art in a fixed frontal drawing, not of real machinery, materials, the light beam, the bloom, unseen surfaces or motion between frames.

## Windrose: the centre is not the average

[Skill](../skills/windrose/SKILL.md) · [Profile](../lab/cases/windrose.py) · [Decoded comparison](../evidence/windrose/comparison.jpg) · [Paired measurements](../evidence/windrose/paired.json)

The red kite turns above a tea garden. The two spars cross at the centre of the flat paper. In perspective, **that crossing still projects to the crossing of their images**. The average of the four ends generally does not. At F0 and F150 the kite faces the viewer: either method looks right. F75 and F225 put opposite sides nearer the viewer.

1. Read the blue, pink, green and purple stud caps clockwise. Find the two yellow tacks and the turquoise flower eye independently. Each colour has to produce the expected number of solid round cores in the calibrated picture region. The caps are drawn as circles on screen. The paper, not the cap diameter, supplies the perspective.
2. Fit only the four studs to a flat diamond with tips at `(0,−310), (310,0), (0,310), (−310,0)`. Reject a crossed, reflected or non-convex quadrilateral. Require signed area above 110,000 px², condition number below 2.4 after recentering and scaling by 310, and homogeneous denominators above 0.58 for all seven points. The screen mean is only a numerical origin here. Both tacks must land within 1.9 paper units of `(±177,0)`. An unsupported map is **unknown**, not a guess at the flower.
3. Check the flower within 1.65 paper units of its target. Independently check the paths of each corner (1.05 px) and the flower (1.10 px). Subtract each intended displacement vector before limiting the step error to 1.30 px. Include the loop seam. A single miss blocks approval.

| Test | What a shortcut sees | Result |
|---|---|---|
| Original, 300 frames | The eye lies within 0.13 px of the four-stud average in both head-on views but 27.35 px from it at F75. | Pass. The recovered flower never misses by more than 0.87 paper units. As a cross-check, the measured diagonals meet within 0.81 px of the eye. |
| Move the print to the nearest even-pixel approximation of the average, F73–77 | At F75 the eye is now only 0.65 px from the average. All 1,200 corner and 600 tack observations are identical. No RGB changes outside a 116 × 120 patch. | Five position failures. At F75 the flower moved 28 px left, about 40.55 units on the paper. Wrong incoming steps at F73 and F78. |
| Replace every measured flower position with the mean, without cutting in or out | All 300 step checks pass. | 291 flat-position misses. This is a numeric substitution on decoded observations, **not another render**. |
| Lower the print 26 units on the paper, not 26 px on the screen | A different, deliberate design. | Passes its own brief with under 1.00 unit of error. Fails the centred brief at F0 and catches its own shortcut at F73. |
| Four separate F75 controls: hide the pink stud, hide the flower, move one yellow tack down 8 px or turn the kite to 66° | The other 299 frames are unchanged in each file. | Unknown on F75. All seven coloured caps are still detected on the steep view. |

**Method choice.** An [affine transform](https://docs.opencv.org/4.13.0/da/d54/group__imgproc__transform.html) from three landmarks cannot account for the changing near-to-far scale. Intersecting the diagonals gives an independent check for the **centred** print only. OpenCV [component statistics](https://docs.opencv.org/4.13.0/d3/dc0/group__imgproc__shape.html), the [four-pair perspective transform](https://docs.opencv.org/4.13.0/da/d54/group__imgproc__transform.html) and [point projection](https://docs.opencv.org/4.13.0/d2/de8/group__core__array.html) handle both layouts in the normal verifier. [OpenCV 4.13.0](https://github.com/opencv/opencv/blob/4.13.0/LICENSE) is Apache-2.0; [the 4.13.0.92 headless wheel](https://pypi.org/project/opencv-python-headless/4.13.0.92/) has MIT packaging scripts and separate third-party terms. No binary or model is included.

Run `python -m lab run windrose`, `python -m lab verify windrose` and `python -m tools.windrose_pair`. Compare the matched crops in `build/windrose/comparison.jpg`. These limits apply to the illustrated plane and its marked points. They do not certify flexible fabric, every petal, the entire silhouette, flight physics, the tail or the viewer's response.

**Recompression limit.** A separate second encode of each matched file (libx264, two threads, fast preset, CRF 24, 4:2:0) left 35 original and 29 altered frames without complete landmark support. Neither copy passed. Do not transfer the master's receipt to a social-platform transcode. Decode and check that file separately.

## Nightleaf: which side of the paper?

[Skill](../skills/nightleaf/SKILL.md) · [Profile](../lab/cases/nightleaf.py) · [Matched crops](../evidence/nightleaf/comparison.jpg) · [300-frame trace](../evidence/nightleaf/paired.json)

An owl is printed on a stationary page. A sliding forest has two round windows. At F103, the upper window should show a pupil and the lower one part of a wing. Move the pupil right onto the forest and an equal patch of the wing left onto the forest. **The visible ink can have the right area, centre and bounding box while appearing on the wrong side of the paper.**

### What the reader can see

1. Recover the cyan leading edge and two closed rims from each decoded RGB frame. Require continuous support down the 490-row band, one substantial hole per rim, nearly circular inner contours and an unbroken annulus. Fit the inner contours and subtract 0.9 px from the fitted mean radius for the outside contour sample. No owl pixels enter the fit. Missing or ambiguous geometry is unknown.
2. Work in the 456 × 490 region starting at (732, 238). The top, bottom and trailing edges of the calibrated leaf never cross the owl. The open region is everything **left of the measured edge or inside either measured hole**. Intersect that region with an independently drawn reference stencil of the flat print. The reader does not call the renderer, use its alpha layer or predict a missing rim from the frame number.
3. Count warm ink (`R > 146` or `R − B > 42`) outside the possible region and missing ink inside the required region separately. Dilate or erode both inputs with a 9 × 9 ellipse for a four-pixel boundary guard. A 3 × 3 opening removes isolated compression speckles. Reject any remaining patch. Also check plum ink only inside exposed pupil cores, excluding the two highlight regions in each eye. Solid black or neutral obstructions are unsupported, not alternative owl colours.
4. Check the motion independently against the brief: start at x = 1216, pause at 656 from F96 to F110, reverse at 152 on F167, then return. Allow 1.15 px for the edge and circle centres, 0.70 px for radius and 1.25 px for the error in each incoming displacement, including the loop seam. The two radii are different contracts, not a tolerance range.

| Decoded test | Observation | Decision |
|---|---|---|
| 62 px windows, 300 frames | 300 edges and 600 circles. Worst errors: 1.000 px edge, 0.754 px centre, 0.448 px radius, 0.968 px edge step and 0.573 px centre step, rounded up. | Pass for the visible checks. Left and right pupils have exposed samples on 182 and 114 frames respectively. |
| Two [square swaps](https://ffmpeg.org/ffmpeg-filters.html#swaprect), F101–105 | The 72 × 72 patches shift 176 px in opposite directions. The measured slide, both circles, silhouette box, area and both first moments agree exactly in all 300 corresponding frames. At F103 the mask has 24,155 pixels and centroid (959.1445, 502.9331) in each file. | Reject all five frames: 10,368 pixels on opaque paper and 10,368 missing inside the windows per frame. No RGB pixel changes outside the four squares. |
| Separate 12 × 12 edits | Replace plum with gold at F103, replace visible bird with paper at F103, or add gold during full cover at F167. | Reject for 110 pupil pixels with unchanged silhouette counts, 144 missing pixels or 144 leaked pixels respectively. |
| Three separate F103 obstructions | Break the straight edge, interrupt a rim or black out the visible pupil. | Unknown on F103 only in each file. No interpolation. |
| 78 px windows on the same path | 37,823 warm pixels at F103. | Pass the wider brief. Fail the 62 px contract at F0 by the radius check. The wider version also rejects the swap at F101. |

**Coverage is not pose.** F147–198 have no possible visible owl in the smaller layout. The test requires zero warm pixels there; it cannot establish what the owl looks like behind the hill. F146, F199 and F200 have no certain interior but some possible support. These slivers are not positive observations. The guard, thin residuals, untested print details, the rest of the book and between-frame motion are outside the claim.

**Method choice.** [SciPy labelling](https://docs.scipy.org/doc/scipy/reference/generated/scipy.ndimage.label.html) ([BSD-3-Clause](https://github.com/scipy/scipy/blob/v1.17.0/LICENSE.txt)) could separate connected patches but would need additional contour and aperture fitting. The normal verifier uses OpenCV [components, contour hierarchy, ellipse fits and moments](https://docs.opencv.org/4.13.0/d3/dc0/group__imgproc__shape.html) and [mask operations](https://docs.opencv.org/4.13.0/d2/de8/group__core__array.html). [OpenCV 4.13.0](https://github.com/opencv/opencv/blob/4.13.0/LICENSE) is Apache-2.0. The [pinned 4.13.0.92 wheel](https://pypi.org/project/opencv-python-headless/4.13.0.92/) has MIT packaging and separate third-party terms. No weights, wheels or external artwork are included.

Unlike [Umbra](#umbra-one-hare-two-shadows), this is not a shadow projection. Unlike [Stillwater](#stillwater-a-two-frame-echo), no complete reflected twin is needed. Counting disconnected pieces as in [Inkfall](#inkfall-the-last-thread) would not say which patches should be visible. The decision comes from **where** ink is allowed at this measured opening.

Run `python -m lab run nightleaf`, `python -m lab verify nightleaf`, `python -m lab challenge nightleaf` and `python -m tools.nightleaf_pair`. The [regressions](../tests/test_nightleaf.py) also try smaller swaps, either pupil, unsupported observations and seam errors. Exact centroid equality is specific to the RGB mask: a separate, narrower HSV mask shifted by 0.156 px horizontally at F103. Re-encoding both files at CRF 24 left 15 frames in each without reliable cyan geometry. Neither second-generation file is approved.

## Turnover: when does the score change?

[Skill](../skills/turnover/SKILL.md) · [Gate](../lab/cases/turnover.py) · [Side-by-side crops](../evidence/turnover/comparison.jpg) · [300-frame trace](../evidence/turnover/paired.json)

A stadium counter shows 099. A turn of the crank adds one point, then the operator takes it back. At F69 a mistimed wheel can make the counter look like **199**. Reading only the final scores, or even the exact total travel of each wheel, misses it.

### Separate the observations

1. Fit the turquoise hub and pink pin in each decoded frame. Require a single clear component per colour, near-circular contours and intact rings inside the edges. Read each sign independently: the full-colour stroke cores and dark gaps distinguish a plus, a minus and an obstruction. Unwrap the measured angle clockwise from twelve o'clock. Allow 0.9 px for hub position and the 143 px throw, 0.28° for angle and 0.35° for angular step error, including the seam.
2. On **each** wheel measure the vertical positions of the red and green side dashes. Colour identifies the face; luma resolves all 14 rows of the stamp because chroma is subsampled. Require consistent readings from both sides and both complete marks where present. The mark centres start at 160 and 440 px from the top of the aperture and move up by the measured displacement.
3. The dashes do not say which number is printed. Compare the exposed navy shapes with separate block-letter templates for 0, 1 and 9, guarding two pixels at the ink boundaries. Require a unique match for a face whose centre is inside the aperture. A clipped neighbour can rule out a shape, but a sliver cannot establish an identity. At halfway both faces are in transit: do **not** report a settled score.
4. The approved crank angle at sample `f` is `180° × (1 − cos(πf/150))`. For each wheel, clip `t = 0.5 + (angle − midpoint)/72°` to [0,1]. The printed strip rises by `280 × (3t² − 2t³)` px. Check twice: require the intended rounded position and incoming step within 0.5 px, then check against the **measured crank** within 2 px before rounding. One missed sample fails. Do not fit the linkage after looking at the candidate.

| Decoded check | What survived | Result |
|---|---|---|
| Locked, midpoints 180° for all three wheels | 300 crank readings, 900 wheel readings. The first and last frames at or above half travel are F75 and F225 for each wheel. | Pass. Exact whole-pixel positions. Worst crank error 0.106° and coupling error 0.667 px, rounded up. |
| Advance only the hundreds by 12 frames on the forward stroke | The crank, the other wheels and all RGB pixels outside the left window are unchanged. Every wheel still travels 280 px up and 280 px down. | Reject F54–84, starting with a single pixel. Halfway arrives at F63, not F75. Peak error 228 px at F69. The step back into the correct path also fails at F85. |
| Advance only the units at F225 | Both end stops, total travel, crank and two other wheels remain correct. | Reject one frame: 118 px instead of 140. |
| Advance only the crank at F225 | Every wheel and printed digit still agrees. | Reject one angle by 3.73° and one coupling by 21.68 px. |
| Exchange the hundreds and tens print at F0 | The handle and all dashes still agree. | Reject two wrong digits. Cover a digit, hide a dash, hide the pin or paint the unlit minus sign grey in separate controls instead: **unknown** on F0 only. |
| Cascade, midpoints 200°, 180°, 160° from left to right | The same crank path. The first frames at or above halfway are F81, F75, F70. The last are F219, F225, F230. | Pass the stipulated stagger. Reject it under the locked brief at F66. Its own early-hundreds control fails at F60. |

**Method choice.** [SciPy correlation](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.correlate.html) ([BSD-3-Clause](https://github.com/scipy/scipy/blob/v1.17.0/LICENSE.txt)) could estimate a translation of a strip but would not identify a clipped numeral or recover the pivot by itself. The normal verifier uses OpenCV [components, contours and ellipse fitting](https://docs.opencv.org/4.13.0/d3/dc0/group__imgproc__shape.html) and [morphology](https://docs.opencv.org/4.13.0/d4/d86/group__imgproc__filter.html). [OpenCV 4.13.0](https://github.com/opencv/opencv/blob/4.13.0/LICENSE) is Apache-2.0. The [pinned 4.13.0.92 wheel](https://pypi.org/project/opencv-python-headless/4.13.0.92/) has MIT packaging scripts and separate third-party terms. No binary, weights or external artwork are bundled. The [paired runner](../tools/turnover_pair.py) uses [FFmpeg filters](https://ffmpeg.org/ffmpeg-filters.html) on the encoded master, not alternate instructions to the artist.

**Why the extra sign test?** A single red-channel sample accepted grey in place of an unlit minus sign. The revised check requires colour and shape. Erasing only the upright stroke of a plus or lighting both signs also blocks the reading.

**Limits.** This tests visible printed strips in a fixed view. It does not infer hidden gears, real cylinder rotation, invisible parts of the glyphs, details within the edge guard, the decorative lights or motion between samples. The gate is not general OCR. A separate second encode (libx264, fast, two threads, CRF 24, 4:2:0) left two uncertain stamp observations in each file: F75 and F225 in the original, F64 and F225 in the lead. The latter retained 30 directly observable wheel disagreements. Neither recompressed copy qualifies.

Run `python -m lab run turnover`, `python -m lab verify turnover`, `python -m lab challenge turnover` and `python -m tools.turnover_pair`. See the [regressions](../tests/test_turnover.py) for one-pixel errors on all three wheels, contradictory markers and deliberate ambiguity. The tests also exercise every integer displacement of both number strips: 562 raw tiles, separate from the decoded evidence.

## Tintango: which gel is in front?

[Skill](../skills/tintango/SKILL.md) · [Verifier](../lab/cases/tintango.py) · [Comparison](../evidence/tintango/comparison.jpg) · [Paired results](../evidence/tintango/paired.json)

At F75 the two paddles line up horizontally. A coral patch over a blue one should look warmer than the same two in reverse. Comparing masks alone cannot tell the two orders apart. The checker still shows through **both** gels, so this is not a foreground visibility or focus test.

1. **Read the instrument.** Each frame has four detached, opaque lamps: coral, lagoon and both checker colours. OpenCV [mean and standard deviation](https://docs.opencv.org/4.13.0/d2/de8/group__core__array.html) check their 50 × 50 px centres. Reject a noisy or covered patch as unobservable; do not use the palette from the drawing as a substitute. The measured samples must stay within seven code values of the approved palette. The two predicted orders must differ by more than 50 in at least one channel; the attenuated dark/light difference must exceed 26.
2. **Locate the mixture.** OpenCV [connected components](https://docs.opencv.org/4.13.0/d3/dc0/group__imgproc__shape.html) recover the two exposed side strokes of each paddle. Read two horizontal bars and check the straight cores outside their junctions. Infer the checker phase from two exposed strips. The measured integer rectangles and phase must follow the specified paths exactly. Only the measured boxes and phase define the colour samples. Exclude seams, studs and border fringes. On a 5 px lattice require at least 120 samples **per frame, per checker tone** in each of the bare, coral-only, lagoon-only and shared regions.
3. **Predict each pixel.** Use [source over](https://www.w3.org/TR/compositing-1/#simplealphacompositing) on an opaque board. For this artwork the [drawing](../lab/scenes/tintango.py) mixes 8-bit RGB **code values**, not linear radiance. With opacity 0.60 on each plane, the expected single colour is `0.60 × gel + 0.40 × board`. In the overlap it is `0.60 × front + 0.24 × rear + 0.16 × board`. Use the four measured lamp colours, not neighbouring pixels from the overlap. Allow 15 levels per channel on the bare or single regions and 10 in the overlap, including rounding and the [BT.709 limited-range encode](https://ffmpeg.org/ffmpeg-filters.html#scale). An opposite-order reading rejects the frame. A reading that matches neither, or missing evidence, is **not verified**.
4. **Check a local fault.** The [paired run](../tools/tintango_pair.py) converts the order difference, `0.36 × (rear − front)`, to a limited-range Y′CbCr offset. It changes one 48 × 48 px square in a lossless re-encode of the decoded planes. Check the entire decoded RGB exterior for equality and compare the altered square with an independently rendered opposite-order master. The overlay moves 6 px per frame while the checker moves 2 px. Never infer a reversal just because a patch has a different colour.

| Decoded observation | Decision |
|---|---|
| Coral and lagoon briefs, each 300 frames and 379,288 overlap samples | Both pass their own brief. Lagoon under the coral brief fails at F0. |
| F73–77, five frames, each with exactly 2,304 changed pixels | Reject 480 reversed samples. Maximum difference from the actual lagoon render inside the patch: 2 levels per channel. Entire overlap interior mean shifts by at most 1.8449, too small for a mean-only check. |
| F225 on the return | Reject 90 reversed samples on that frame only. |
| Half-strength change at F75, mean shift 0.91574 | Neither mixture fits. **Not verified**, not a vote for the closer colour. |
| Two 48 × 48 patches on opposite checker tones exchanged at F75, [supplemental check](../evidence/tintango/review.json) | The entire colour histogram is unchanged. The colours fit neither order at their new positions: **not verified**. |
| One covered side stroke or one obscured reference, separately at F75 | **Not verified** for each control. No substitution from the other frame or the brief. |

The current checker uses [opencv-python-headless 4.13.0.92](https://pypi.org/project/opencv-python-headless/4.13.0.92/) from the motion requirements. The package scripts are MIT; OpenCV 4.13.0 is [Apache-2.0](https://github.com/opencv/opencv/blob/4.13.0/LICENSE). No model or third-party imagery is involved. Component geometry and calibrated colours resolve this flat set more directly than generic motion tracking, which could agree even if the blend order changed.

This does not certify every pixel between samples, the excluded seams, unseen parts, physical filters, linear-light compositing, arbitrary transparency or other codecs. Recalibrate after a palette or pipeline change. A low-quality transcode may lose the rim or a colour reference; that is a loss of evidence, not a licence to widen the tolerance.

## Twinrise: which side of the frame?

[Skill](../skills/twinrise/SKILL.md) · [Decoded measurement](../lab/cases/twinrise.py) · [Matched crops](../evidence/twinrise/comparison.jpg) · [Control traces](../evidence/twinrise/paired.json)

The star passes directly above the ring at F150. Read the raw star centres in each 960 × 1080 panel and the left one is 8 px **left** of the right one. But the left brass frame is displaced 32 px farther left. Subtract the frames first: the star is actually **24 px right** of its partner. The wrong sign from raw coordinates persists for all 300 frames.

1. **Find the frame in each picture.** Use OpenCV 4.13.0 [HSV and inRange](https://docs.opencv.org/4.13.0/df/d9d/tutorial_py_colorspaces.html) with saturation at most 50 and value at least 180. Use [eight-connected components](https://docs.opencv.org/4.13.0/d3/dc0/group__imgproc__shape.html) to find bright square-bounded marks of at least 60 pixels. All four 15 × 15 screw heads must agree on one integer translation from the nominal corners at x = 49 or 911 and y = 50 or 1030. Allow up to 24 px horizontally and 12 vertically. Never use the other eye to replace a missing screw.
2. **Establish identity before comparing positions.** Require one solid-centred four-point star and one open ring per view. Check the span, area and central ink, then compare each 57 × 57 mask to an independent analytic shape. Allow at most 65 disagreeing pixels for the star and 35 for the ring. Their bounding-box centres anchor four separate white studs on each balloon. Side studs must be 200 px apart, crown and basket 273 px apart, all in their prescribed locations. This measures marked size, not every edge of the envelope.
3. **Check both coordinates.** For each ID measure the midpoint of its registered pair, vertical mismatch and [left-minus-right disparity](https://docs.opencv.org/4.13.0/dd/d53/tutorial_py_depthmap.html). A positive offset is called near in this illustration. Enforce the exact integer tracks, zero vertical mismatch and the declared signed offsets on every frame. Missing or conflicting evidence is **unknown**, not a pass.
4. **Exchange only one subject.** Use FFmpeg [swaprect](https://ffmpeg.org/ffmpeg-filters.html#swaprect) on two 440 × 384 registered windows whose upper-left corners are (244, 100) and (1236, 92). The windows contain the same sky and no other moving subject at these times. The [regression](../tests/test_twinrise.py) checks that this swap in the original artwork gives exactly the other brief. On the encoded controls, the [paired test](../tools/twinrise_pair.py) proves exact RGB permutation of those windows and equality everywhere else, including the entire ring balloon.

| Decoded test | Star, registered | Verdict |
|---|---|---|
| Near brief, 300 frames | +24 px | Pass |
| Far brief, 300 frames | −24 px | Pass as far; rejected as near at F0 |
| Near, exchanged F148–152 | −24 px for five frames only | Reject at F148 |
| Near, exchanged F185 | −24 px for one frame only | Reject at F185 |
| Cover a star, duplicate a ring or hide a screw, separately | No reliable result at F150 | All three unknown |

The ring remained at −16 px in both approved clips and both exchanges. Midpoints, unsigned disparities, stud spans and vertical alignment were unchanged. An independent [luma check](../evidence/twinrise/review.json) used the crowns instead of emblems and reproduced both intervals. The two briefs and both faults are different tests: a legitimate far rendering must not be rejected simply because it is far.

**Choice and limits.** [StereoSGBM](https://docs.opencv.org/4.13.0/d2/d85/classcv_1_1StereoSGBM.html) estimates dense disparity by matching image blocks. Smooth sky and repeated decoration are poor substitutes for knowing which emblem was actually present. This profile instead checks sparse, explicit matches with [opencv-python-headless 4.13.0.92](https://pypi.org/project/opencv-python-headless/4.13.0.92/) ([OpenCV Apache-2.0](https://github.com/opencv/opencv/blob/4.13.0/LICENSE), packaging scripts MIT; no learned weights). It does not calibrate a camera, rectify arbitrary geometry, certify the rest of the scene, infer metric depth or test binocular comfort. The two panels are intentionally misregistered to exercise the gate.

## Slipstream: which row came first?

[Skill](../skills/slipstream/SKILL.md) · [Profile](../lab/cases/slipstream.py) · [Comparison](../evidence/slipstream/comparison.jpg) · [All eight files](../evidence/slipstream/paired.json) · [Independent check](../evidence/slipstream/review.json)

The coral train travels right and the turquoise train travels left. Each carries a white light strip. The strip represents where the train was at successive **graphic** times. If the top row comes first, the lower rows point along the motion. If the bottom comes first, both slants reverse. An angle alone is insufficient: the same stripe can be correct on one vehicle and wrong on the other.

1. **Lock the reference.** Require all four 16 × 16 station lights at their surveyed pixel coordinates. The profile does not compensate for a pan. Independently locate each train by its two 12 × 12 lamps, 212 px apart, in its own lane. Do not use the stripe or a predicted trajectory as a substitute. The lamp midpoints must cross at x = 960 on F150 and remain symmetric. Coordinates use pixel boundaries.
2. **Observe velocity.** Check each presentation time against F/60. Measure centred differences of each lamp midpoint in px/frame, one-sided at F0 and F299. The two adjacent displacements must agree and each have magnitude 4. The signs must oppose. A stop, an inconsistent jump or missing data is **not verified**. A [regression](../tests/test_slipstream.py) reverses the observed travel while keeping the same stripe offsets: all 600 readout decisions must reverse, even at the identical crossing.
3. **Read every row.** OpenCV [connected components and line fitting](https://docs.opencv.org/4.13.0/d3/dc0/group__imgproc__shape.html) identify the lights and fit the 128 observed row midpoints with `fitLine` (L2). Isolate near-white components (each RGB channel ≥210, at least 32 pixels). In the panel, independently threshold grey >155 against dark ink. Require one contiguous 32 px run per row, clear guards, both middle rows on axis, a centred mean, and ≤0.50 px residual on **every** row. A bend that averages out is not accepted.
4. **Couple the observations.** With y increasing downwards, compare dx/dy with the measured velocity times +1/16 frame per row (top first) or −1/16 (bottom first). Allow 0.001 px/row fit error. Check the raster endpoints separately: ±16 px around the lamp midpoint, in order. No per-frame choice of brief. The rendered slopes were ±0.250150808 px/row. The largest fit error was 0.000150808 px/row and the largest row residual 0.384274663 px.

| Decoded delivery | Result |
|---|---|
| Top first, 300 frames | Pass. Upper +32 px, lower −32 px from first to last row. |
| Bottom first, 300 frames | Pass with its own brief. Both signs reversed. Fails the top-first brief on all 600 panels. |
| Upper panel rows flipped at F148–152 | Reject those five panels only. Velocity stays +4 px/frame; stripe goes from +32 to −32 px. |
| Lower panel rows flipped at F185 | Reject only F185. Velocity stays −4 px/frame; stripe goes from −32 to +32 px. |
| Stripe, carriage lamp or station anchor obscured separately | Three unknown results at F150. |
| Upper carriage held at its F132 position through F136 | F133–136 changed; F132–137 lack reliable upper velocity, including the jump back to the track. Lower carriage unchanged. |

The [paired runner](../tools/slipstream_pair.py) checks all decoded frames, including those after the first defect. The two row flips preserve every RGB pixel outside the 96 × 128 intervention and reverse the exact RGB row order inside. All 76,800 widths and 600 areas, lamp centres, stripe midpoints, unsigned slopes and fit errors stay equal. Every file has 300 distinct RGB frames. A separate test on the Y plane tracked the cabs rather than the lamps and found the same faulty windows.

**Choice and scope.** [Phase correlation](https://docs.opencv.org/4.13.0/d7/df3/group__imgproc__motion.html) estimates translation between two images. The station is static and the two trains move oppositely, so a single shift cannot serve both. Reuse [opencv-python-headless 4.13.0.92](https://pypi.org/project/opencv-python-headless/4.13.0.92/) ([OpenCV Apache-2.0](https://github.com/opencv/opencv/blob/4.13.0/LICENSE), packaging scripts MIT, no weights). This exaggerated strip spans eight frame intervals across its full height. Only the light panels use that scan effect. It does not model a physical sensor reading a whole frame, certify wheel dynamics, or recover camera exposure time from footage. A second CRF 24 encode lost required evidence on 18 frames of the master and 20 of the five-frame edit. Both transcodes were **not verified** from F1. Recheck legibility after distribution.

## Starwake: how old is the light?

[Skill](../skills/starwake/SKILL.md) · [Profile](../lab/cases/starwake.py) · [Decoded comparison](../evidence/starwake/comparison.jpg) · [Measurements](../evidence/starwake/paired.json) · [Independent check](../evidence/starwake/review.json)

Read the sun dial at F120. The white comet is at (500, 224). Its earlier positions at F108, F96 and F84 were (402, 240), (314, 284) and (244, 354). All three hourglasses are in the right places, even in the faulty picture. **Which position received the oldest light?** Neither a count nor a total brightness check can tell.

1. **Find two independent heads.** Split the fixed chart at x = 960. In each half use OpenCV [connected components](https://docs.opencv.org/4.13.0/d3/dc0/group__imgproc__shape.html) on a near-white mask. Require a single 36 × 36 core, 1,000–1,020 pixels with the middle 24 × 24 filled. Confirm the gold or blue collar using four separate chroma readings. Track the measured centre, not the renderer’s orbit. Check radius 314–318 px, step 4–11 px per frame and opposite signed turns.
2. **Find the hourglasses separately.** A neutral mask in OpenCV YCrCb (Y 70–228, both chroma channels 107–149) isolates the stamps. Check the exact 444-pixel hourglass in its 28 × 28 box, including the waist. No search near predicted positions. A torn glyph, duplicate, missing stamp or within-glyph standard deviation above 6 grey levels blocks approval.
3. **Match space before light.** For each stamp search only this dial’s measured history, ages 0–48 frames, clipped to the start of the shot. There must be exactly one observed centre within 1 px. Do not use rank to break a tie. Sites and ranks must each be distinct. With three sites due, require twice the triangle area of the three scheduled head positions to be at least 800 px², so the turn remains observable. No match, multiple matches or a flattened arc is **unknown**.
4. **Check the age code.** Classify mean grey as 208, 154 or 100, each ±9, and compare that role’s scheduled age to the position-derived age. No per-frame schedule selection. The ordinary brief uses 12, 24, 36 frames; the long brief uses 16, 32, 48. Even a single disagreement rejects. Tests include a middle stamp at age 25 instead of 24 with the correct brightness order.
5. **Account for startup.** A stamp of age T cannot be verified before FT. It must be absent on F0 through F(T−1), then present on every frame through F239. Thus the short clip has 144 unavailable slots and the long one 192 across two dials. None are counted as correct. Both heads are required from F0; later gaps are never filled from a formula.

| Decoded case | Result |
|---|---|
| Short | 480 heads, 1,296 observed echoes. Each dial contributes 228, 216 and 204. Maximum error 0 px. |
| Long | Same 480 head sites, 1,248 observed echoes. Each dial contributes 224, 208 and 192. Maximum error 0 px. Fails the short schedule at F12. Its own swapped control fails at F118. |
| Sun swap, F118–122 | Only those five frames have reversed ages: ten role errors. F120 retains exactly 97,130,889 summed native Y codes. |
| Moon swap, F167 | Two role errors, that frame only. Summed Y remains 97,244,363. |
| Covered, torn or extra hourglass; covered sun head | Four separate unknown results at F120. |
| Premature stamp or missing initial moon head | Unknown at F11 and F0 respectively. |

The [paired runner](../tools/starwake_pair.py) measures all 240 decoded frames in each of ten files, not just the first fault. Each swapped file exchanges two 32 × 32 patches exactly, verified against the entire decoded RGB frame and native Y plane at every affected index. Every other frame has the original RGB digest. The opposite dial, all 480 head positions, all 1,296 echo positions and the per-frame palette survive each swap. The Y sum is a statement about **code values**, not physical luminance. An independent Y-plane check recovered the same two faulty intervals using only 6 × 6 medians at historical head positions.

**Method choice and scope.** [SciPy linear assignment](https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.linear_sum_assignment.html) ([BSD](https://github.com/scipy/scipy/blob/v1.17.0/LICENSE.txt)) solves a cost-minimization problem. A minimum-cost assignment alone need not be unique. Here three sites are small enough to test every admissible age explicitly. The verification path actually uses [opencv-python-headless 4.13.0.92](https://pypi.org/project/opencv-python-headless/4.13.0.92/) ([OpenCV 4.13.0, Apache-2.0](https://github.com/opencv/opencv/blob/4.13.0/LICENSE); MIT packaging scripts; separate third-party terms). No models or binaries are bundled. The profile is specific to these chart colours, visible glyphs and stationary dials. It does not certify the entire decorative filament, moving cameras, real exposure or physical orbital motion.

**Transfer limit.** The supplied master and the five-frame fault were separately compressed again at CRF 24. Both became unverified at F1 because the sun head no longer met the visibility rule. Do not transfer the master’s pass to a platform copy.

## Footlights: two curtains, two cords

[Skill](../skills/footlights/SKILL.md) · [Profile](../lab/cases/footlights.py) · [Paired study](../tools/footlights_pair.py) · [Decoded comparison](../evidence/footlights/comparison.jpg) · [Trace](../evidence/footlights/paired.json)

The boat crosses the sunset while the two velvet curtains are open. At F67, both white hems sit at **y = 597** in all three examples. The fault is elsewhere: one pendant drops by the same distance that the other rises. Checking symmetry, the opening and closing frames, or the total length of white cord would miss it.

### What the reader observes

1. Read each wing separately, outside to inside. OpenCV [connected components and statistics](https://docs.opencv.org/4.13.0/d3/dc0/group__imgproc__shape.html) isolate a single white route and four differently sized enamel cores. Require both sides of the coloured settings to identify the wing. Outside the decorative border, the white threshold is OpenCV RGB-to-grey above 179 with every channel at least 148. Ignore isolated flecks smaller than four pixels, never a missing or extra pixel on a connected band.
2. Read the three eight-pixel-wide columns at y = 205. Check the entire exposed band from the fixed clasp to the travelling wheel, the second band from that wheel to the upper guide and the separate outer return from guide to pendant. Locate the two visible ends on the cord itself. Both must meet their observed settings. Check each curtain's white hem independently, 60 px below the travelling hub.
3. Check the visible turns, not just the centres. The straight columns must be symmetric about each corresponding hub. On each half-turn, use [OpenCV Cartesian-to-polar conversion](https://docs.opencv.org/4.13.0/d2/de8/group__core__array.html) at pixel centres. Require the calibrated half-ring area, complete coverage in 90 two-degree bins and every radial distance within the four-pixel half-width. Reject any unassigned branch. A missing strip, missing hub or uncertain wrap is **unknown**, not evidence of a straight or circular path.
4. With the two radii verified, each projected length is the three measured free spans plus **π × (upper radius + 60)** pixels. Within each layout the wrap term is fixed; compare the integer straight sum for each cord separately, with zero pixel tolerance on this raster. Never round a combined sum to decide. Require a 304 px rise, a pause throughout F95–144, a return, matching hems and no traveller step above 6 px. These checks constrain direction and range, not an exact easing curve.
5. Read the eight spokes separately from each cord. An angular Fourier component of the grey image inside the wheel gives the printed phase modulo 45°. For a rise of D pixels in the outside-to-inside view, the upper artwork turns by −2D / upper radius and the travelling artwork by D / 60 radians. Require harmonic magnitude at least 5 and a phase residual no greater than 2°. Low contrast is unknown. A full spoke pitch is visually indistinguishable in this pattern.

| Layout or change | Copper straight spans | Jade straight spans | Result |
|---|---:|---:|---|
| House, F67 | 353 + 369 + 570 = 1,292 | 353 + 369 + 594 = 1,316 | Pass; upper radii 50 / 50 px |
| Opposite offsets, F67 | 353 + 369 + 602 = 1,324 | 353 + 369 + 562 = 1,284 | Reject; +32 / −32 px throughout F65–69 |
| Tour, F67 | 353 + 369 + 618 = 1,340 | 353 + 369 + 546 = 1,268 | Pass only for the tour brief; upper radii 58 / 42 px |
| Return error, F189 | 431 + 447 + 390 = 1,268 | 431 + 447 + 462 = 1,340 | Reject; −24 / +24 px on this frame only |

In all four rows the combined straight sum is **2,608 px** and the four visible half-turns add **220π px**. The lengths are graphic centreline measurements. Each accepted 240-frame file supplies 480 route observations, 1,440 straight bands, 960 half-turns, 1,920 settings and 480 hems. The tour fails the house layout at F0. Its own five-frame challenge still fails at F65.

### Controls and limits

The paired runner decodes all frames even after a rejection. On both offset controls it checks the exact RGB translation of the two outside strips against the original and hashes every untouched frame. All 480 hems, all 480 travellers, all 960 inner and middle spans and both initial and final pictures are unchanged. A second reader on the native Y plane uses the lowest bright pixel of the lower turn and the first break below the top of the return strip, without finding the wheel or pendant cores. It agrees on all 480 position pairs in each of the two accepted clips and the two offset controls.

Each accepted layout checks **960 printed phases**. The largest observed residual was 0.9424° for the house and 0.9151° for the tour. A horizontal reflection of the copper guide's 72 × 72 px centre at F67 fails the phase test even though the cord is intact. The paired reader checks that the entire decoded frame equals exactly that reflection and that all 239 other frames match.

Eight further encodes alter F120 alone: obscure a guide, clasp, travelling hub or pendant; interrupt a free span; add a branch; cut part of a turn; or cover a hem. Each is unverified. A separate CRF 24 re-encode of the house and five-frame control loses reliable turn coverage at F5 in both, with 45 and 18 unreadable frames respectively. A receipt for the original does not extend to either copy.

**Method and scope.** [scikit-image region properties](https://scikit-image.org/docs/stable/api/skimage.measure.html) ([licences](https://github.com/scikit-image/scikit-image/blob/main/LICENSE.txt)) can measure labelled areas and boxes. Here OpenCV handles both the connected regions and the polar coverage test in the existing pinned environment. The actual gate loads [opencv-python-headless 4.13.0.92](https://pypi.org/project/opencv-python-headless/4.13.0.92/), [OpenCV 4.13.0, Apache-2.0](https://github.com/opencv/opencv/blob/4.13.0/LICENSE), with MIT packaging scripts and separate third-party terms. No external models or binaries are shipped. The profile assumes a fixed view, marked vertical spans and two visible semicircles per cord. It does not infer hidden geometry, identify a unique revolution count, or measure force, load capacity or equipment safety.

## Larkspur: first visible ink

[Skill](../skills/larkspur/SKILL.md) · [Profile](../lab/cases/larkspur.py) · [Matched crops](../evidence/larkspur/comparison.jpg) · [Decoded traces](../evidence/larkspur/paired.json)

A gold pen writes two loops, lifts, then draws a crossbar across two older lines. The final signature can be right even if ink races ahead of the nib. [Heartline](#heartline-when-the-thread-appears) checks discrete stitches against a chart. [Inkfall](#inkfall-the-last-thread) checks whether two bodies have separated. Neither answers when the **same paper pixel** first became visibly inked.

### What the observer can see

1. On all 300 RGB frames, form a dark mask on the working page, not the illustrated border. Require the same classification at both 90 and 100 on the 8-bit BT.709 luma estimate. Remove two independently located circular components: a 149-pixel violet tip and a 317-pixel piston. The piston must be red at (+42, −28) relative to the tip or green at (+60, −40). Contradictory colour and distance mean unknown. Require at least 8,550 samples of the calibrated barrel in the body band and reject ambiguous grey on the exposed page.
2. Check the loop guides, contact timing, steps up to 24 px and step changes up to 4 px per frame. Use the **observed** endpoints, not the artist's Bézier path, to sweep a slanted brush over the page. Sample each major-axis pixel, rounding ties toward positive infinity. Dilate the centre samples by the footprint `x² + 2xy + 4y² ≤ 484`. At each landing, stamp only the endpoint. Do not connect the two strokes.
3. Exclude the rigid pen silhouette from that frame's expected marks. Record the first observable exposure of each expected mark and independently record the first dark sample from the delivery. Test both the first dates and the entire exposed raster on every frame. A dark pixel where none belongs is premature. An absent pixel due for its first exposure is late. A missing mark that should have been visible again is erased. No pixel allowance. An old mark emerging from behind the pen is not another first appearance.
4. Require the first stroke fully revealed by the second landing and every mark revealed by the end. A second reader counts dark samples below 98 on native limited-range Y and subtracts both cue areas without locating their centres. It agreed with RGB on all 1,500 samples across both layouts, both swaps and the lift spill. The two area-preserving defects still pass that weaker test.

| Decoded observation | Result |
|---|---|
| High bar, contact F226–280 at y = 560 | 100,521 first exposures, 52,169 repeat exposures; 2,736 pixels of the bar already inked. The tip crosses old ink at F253–256 and F267–270. The last hidden mark appears at F285. |
| Low bar, contact F222–276 at y = 604 | 100,359 first exposures, 54,048 repeat exposures; 2,898 pixels already inked. Passes its own brief and fails the high brief at F222. Its swapped sample fails at F241. |
| F245–249, moving patches on the high bar | Exchange an 8 × 12 leading patch and a 10 × 4 patch just uncovered behind the shoulder for blank paper ahead. **136 ahead and 136 late on each frame**; 1,072 distinct first-exposure dates change. |
| F254 only, at the first crossing | An 8 × 10 patch first visible at F104–105 now vanishes. **80 ahead, 80 erased, zero late**. |
| F216 only, with the piston retracted | 192 extra dark pixels. The unmarked lift passes. |

The [paired runner](../tools/larkspur_pair.py) checks the exact RGB exchange on each changed frame and hashes the others. Both swaps retain all 300 tip positions, piston states and ink counts, including an identical final picture. Six F254 controls independently block approval: a hidden tip, missing piston, conflicting contact colour, threshold disagreement, grey cover or missing barrel. Re-encoding the master and swapped file at CRF 24 leaves 126 and 125 unreadable frames respectively, starting at F17. Neither copy inherits approval.

**Choice and limits.** [scikit-image region properties](https://scikit-image.org/docs/stable/api/skimage.measure.html) ([licences](https://github.com/scikit-image/scikit-image/blob/main/LICENSE.txt)) can measure labelled components. The installed [opencv-python-headless 4.13.0.92](https://pypi.org/project/opencv-python-headless/4.13.0.92/) already provides both [component statistics](https://docs.opencv.org/4.13.0/d3/dc0/group__imgproc__shape.html) and [dilation](https://docs.opencv.org/4.13.0/d4/d86/group__imgproc__filter.html) in the actual verification path. [OpenCV 4.13.0 is Apache-2.0](https://github.com/opencv/opencv/blob/4.13.0/LICENSE); packaging scripts are MIT and bundled components have separate terms. No external art, model or binary is distributed. This is a fixed-view illustration with a known nib, silhouette and pressure indicator. It cannot measure ink deposited out of sight, repainting in the same colour, actual force, or motion between frames.

## Cadenza: one stroke, two strings

[Skill](../skills/cadenza/SKILL.md) · [Decoded observer](../lab/cases/cadenza.py) · [Side by side](../evidence/cadenza/comparison.jpg) · [Measurements](../evidence/cadenza/paired.json)

The hand and the bow can reverse correctly relative to the instrument while the wrong blue string appears behind the white ribbon. Conversely, a perfect crossing says nothing about the arm reaching it. This seated cutout rocks through ±5.6° about a fixed endpin. The camera is locked. The two highlighted strings are in a drawn layer order, not a reconstruction of a real instrument.

1. **Follow the costume.** Isolate four rose stones by colour, connected area, aspect ratio and filled core. Require one close pair on the glove, the grip to the right of the wrist and the shoulder to the right of the elbow. Inspect three cloth patches on each sleeve segment. Check shoulder placement (1.1 px), the two projected lengths (181 and 152 px, ±1.25 px each), and the signed turn from upper arm to forearm (77° to 153°, exclusive). A mirrored elbow can keep both lengths.
2. **Register the instrument.** Fit one in-plane rotation and translation to three blue inlays, without scaling. Each must agree within 0.85 px. Compare the reconstructed endpin with its seat (1.7 px) and the tilt with the score (0.22°). Read both green ferrules, not the hand alone. In instrument coordinates check the 684 px span and the transverse positions (2.4 px), the stroke (1.5 px) and the wrist and ring offsets relative to the frog (1.15 px each). At F60, F120 and F180, require opposite signed travel over the six frames on either side, each greater than 3.5 px in magnitude. A few frames of subpixel movement do not establish the exact instant of zero speed.
3. **Read the crossing.** Resample the actual strings above and below the bow. Require two continuous runs on each of 24 rows, 6–11 px wide, centred within 1.5 px of local −16 and +16. Use the measured centres, not these targets, to test the layer order. Exactly one crossing must have visible cream hair, the other a cyan string. Check the central five rows of the ribbon between the end fittings, excluding the 7 px allowance either side of the foreground string. A broken ribbon, two identical answers or a covered cue are **unknown**. A clear but wrong choice rejects even one frame. The trace's last field is 0 for hair across the left string and 1 for hair across the right.
4. **Try both edits.** Run `python -m lab run cadenza` and `python -m tools.cadenza_pair`. The paired tool checks every decoded RGB frame against the source delivery, then independently reads two 3 × 3 cores on native Y in each fully observed file. These secondary samples use the authored tilt and endpin, not the RGB landmark solution. No inference through a missing reading.

| Decoded test | What stayed correct | Result |
|---|---|---|
| Standard F120 change | The arm bends through 87.367° to 140.275° | All 240 frames pass. Peak upper arm and forearm errors 0.590947 and 0.642437 px |
| Change at F180 instead | Same three reversals | Passes the late score; wrong string on F120–179 under the standard score |
| Trade two 24 × 24 patches at F120 | All arm landmarks, inlays, ferrules and the entire RGB histogram | Only F120 rejects. The hair stays visible on the left for one extra frame |
| Warp the elbow left in five steps | Hand, shoulder, ferrules, inlays and crossings | Both segment lengths fail on F58–62. The elbow moves 26 px at F60 |
| Hide one wrist, ring, inlay, tip, wire, crossing or ribbon patch; or put both strings on the same side | The rest of the shot | Each of nine controls blocks approval at F120 |

Both secondary CRF 24 encodes lose reliable blue inlays at F1, F5, F10, F111 and F239. The standard delivery becomes unverified. The full diagnostic scan of the exchanged version also retains the explicit F120 failure; missing data elsewhere cannot cancel a visible fault.

**Method choice.** [MediaPipe Pose Landmarker](https://developers.google.com/edge/mediapipe/solutions/vision/pose_landmarker?tab=Python) estimates human landmarks ([source license](https://github.com/google-ai-edge/mediapipe/blob/master/LICENSE), Apache-2.0; model terms separate). It has no bow or string landmarks and was not run on the cutout. OpenCV can inspect both the garment details and the tiny intersections. The required [headless wheel 4.13.0.92](https://pypi.org/project/opencv-python-headless/4.13.0.92/) supplies [components and centroids](https://docs.opencv.org/4.13.0/d3/dc0/group__imgproc__shape.html) and [geometric resampling](https://docs.opencv.org/4.13.0/da/d54/group__imgproc__transform.html) in the normal render and verify path. [OpenCV 4.13.0](https://github.com/opencv/opencv/blob/4.13.0/LICENSE) is Apache-2.0; the packaging scripts are MIT, bundled libraries have separate terms. No weights, wheels or third-party art are distributed.

These are local tests of a **visible bowing arm** and a two-string diagram. They do not check the far hand, seated lower body, hidden depth, bow pressure, real playing technique or sound. A gap behind the instrument is not observable. The palette and sampling tolerances are not portable to footage.

## Frostline: between two frames

[Skill](../skills/frostline/SKILL.md) · [Decoded comparison and calculated positions](../evidence/frostline/comparison.jpg) · [Profile](../lab/cases/frostline.py) · [Measurements](../evidence/frostline/paired.json)

Two luminous tracks cross on the ice. That alone is not a collision: the skaters could have reached the same place at different times. Conversely, even 240 perfectly separated pictures can hide a conflict in the blocking.

**Require a source rule.** The [brief](../briefs/frostline.json) defines a single overhead shot with no cuts, two 35 px radius disks and linear travel of their centres on the same clock between each pair of displayed samples. The integer samples are the keys. The curves used to arrange the keys and the decorative sparks behind the skaters do not set the motion between them. Do not apply this rule to arbitrary recordings, splines, jumps in depth, uncertain identities or a cut. Without a reliable declaration the interval is unverified. The MP4 itself cannot establish the rule.

**Recover the keys.** Check FFprobe timestamps against each exact fraction `f/60`. OpenCV searches a quarter-size copy for four amethyst diamonds and one candidate in each ring colour. At full resolution, require the four inlays on their fixed centres (under 0.55 px offset). Pair a gold hat with the coral ring and a violet hat with the mint ring. The hat centroid must be within 0.38 px of one integer position. Require the corresponding ring centroid within 0.78 px of that position, its entire 30.8–32.2 px core band present, and its 95th percentile radius in each octant within 33.3–36.5 px. See the profile for component and colour limits. This checks the visible artwork against the **declared** blocking radius, not the exact outline of every mitten. Losing one key invalidates both adjacent intervals. Coral goes from left to right between F119 and F120. The vertical stagger is scored at F119, not imposed on the F120 passing height.

**Check the whole interval.** Subtract mint from coral at the two ends to get relative vectors `r0` and `r1`. Set `v = r1 - r0`. The squared distance is a quadratic. Its minimum on the interval is at `t = clamp(-dot(r0,v) / dot(v,v), 0, 1)`; if v is zero, either endpoint suffices. Use the length of `r0 + t*v` before rounding. Below 69 px fails, above 71 px clears, and the entire band from 69 to 71 px is unverified. The 1 px guard is a conservative allowance for this whole-pixel artwork, not a physical accuracy claim. The [companion](../tools/frostline_pair.py) separately finds the roots at the nominal 70 px distance. It also checks which decoded pictures changed. Only F120 changes in each controlled edit.

| H.264 version | Nearest displayed centres | Halfway from F119 to F120 | Closest under the rule | Decision |
|---|---:|---:|---:|---|
| Original | 100.24 px | 88 px | 88 px | Clear by 18 px |
| Wider stagger, scored separately | 121.85 px | 112 px | 112 px | Clear by 42 px |
| Mirror the central crop at F120 | 100.24 px | 0 px | 0 px at F119.5 | Reject despite all 240 original sample distances |
| Move each skater 13 px inward at F120 | 78.41 px | 75 px | 72.39 px | Clear |
| Move each 15 px inward | 75.29 px | 73 px | 69.68 px | Unverified |
| Move each 16 px inward | 73.76 px | 72 px | 68.31 px at F119.725 | Reject; checking halfway would miss it |

Run `python -m lab run frostline`, then `python -m tools.frostline_pair`. A missing inlay, covered hat, broken ring, covered skater, wrong hat and duplicate skater each make F119–120 and F120–121 unknown. The CRF 24 copies of both the original and the mirror lose 167 readings each and are not approved. Re-render from the source; do not fill from the other track.

To challenge the clock while retaining the encoded pictures, run the following from the repository after rendering. The master has a 60,000 Hz track clock. The copy keeps the 60 fps average, duration and frame count but the second command must stop at F120:

```sh
ffmpeg -i build/frostline/frostline.mp4 -c:v copy \
  -bsf:v "setts=pts='if(eq(PTS,120000),PTS+10,PTS)'" \
  -video_track_timescale 60000 -movie_timescale 60000 build/frostline/shifted.mp4
python -m lab verify frostline --file build/frostline/shifted.mp4
```

**Method choice.** [SciPy label](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.ndimage.label.html) ([BSD-3-Clause](https://github.com/scipy/scipy/blob/v1.17.0/LICENSE.txt)) could group the masks. The existing [pinned headless wheel](https://pypi.org/project/opencv-python-headless/4.13.0.92/) provides both [colour selection](https://docs.opencv.org/4.13.0/d2/de8/group__core__array.html) and [component areas and centroids](https://docs.opencv.org/4.13.0/d3/dc0/group__imgproc__shape.html) through the real run and verify path. Tested with OpenCV 4.13.0 ([Apache-2.0](https://github.com/opencv/opencv/blob/4.13.0/LICENSE)); the packaging scripts use MIT and bundled components have separate terms. The interval calculation is local to this study. Compare the shared-time principle in [PostGIS closest approach](https://postgis.net/docs/ST_ClosestPointOfApproach.html); no database, extra library, weights or borrowed visual assets are used.

## Glowplay: a moon and a star

[Skill](../skills/glowplay/SKILL.md) · [Profile](../lab/cases/glowplay.py) · [Decoded comparison](../evidence/glowplay/comparison.jpg) · [Measured controls](../evidence/glowplay/paired.json)

The two views show the same beat. The smaller, painted glove has a hole through each fingertip. The larger, dark silhouette is one shadow. Unlike [Umbra](#umbra-one-hare-two-shadows), this test has **one** moving lamp and does not use coloured light to identify a projection. If both fingertips stay where they belong but the moon lights up in the wrong ear, an area check and a nearest-neighbour match both miss it.

1. **Register the two elevations.** Eight violet corner studs must be present, each within 0.58 px of its mount, with an intact central patch. Require one mint source on its rail. Its rounded centre must match the sinusoidal cue in every frame. The scale and relative depth of the parallel planes come from the source contract, not a guess from the shadow.
2. **Name the ear before measuring it.** Isolate illuminated holes on each board independently. The crescent is narrow with its weight on the left. The five-point star has a wide box and a central opening. The cuff has one smaller round opening. Use component area, dimensions, fill and local occupancy. Do not decide which ear is which by looking at the other board. The left moon becomes a right moon in the alternate.
3. **Measure the edge, not the cutout centroid.** The crescent is off centre by design. Use each punch to locate the surrounding cap, then fit its outer edge independently. Least squares on only a short crown proved unstable. Sample the crown **and both sides**, fit the circle by SVD and require the measured radius to be within 1.35 px of 45 times the view magnification. Each radial sample must be within 1.05 px of the mean. Any ambiguous punch, missing edge or invalid scale blocks approval.
4. **Use one raster convention.** A centre drawn at index `kx` on a grid supersampled by `k` appears at `x − (k−1)/(2k)` in the downsampled centre-index convention. Undo this offset on the glove (3×) and paper (2×), not on the native lamp. This correction is determined by construction, not by fitting the closest alignment to each pair.
5. **Project each identified tip.** Express the observed glove point P and lamp L relative to (370, 465). On the paper, the expected point is `(1296,664) + P + 180 × (P − L) / d`. At lamp distance d = 180 the scale is 2×. Moving the lamp back to d = 360 gives 1.5×. Allow **2 px** per ear and **1.6 px** for the cuff in every frame. Check the source pose at eight beats separately (1.5 px). A stationary glove with a mathematically accurate shadow is not the requested wave.

**Why OpenCV?** [SciPy labelling](https://docs.scipy.org/doc/scipy/reference/generated/scipy.ndimage.label.html) ([BSD-3-Clause](https://github.com/scipy/scipy/blob/v1.17.0/LICENSE.txt)) is an alternative for isolated holes. The existing [headless OpenCV package](https://pypi.org/project/opencv-python-headless/4.13.0.92/) provides [colour masks and an SVD solve](https://docs.opencv.org/4.13.0/d2/de8/group__core__array.html) as well as [component boxes, areas and centroids](https://docs.opencv.org/4.13.0/d3/dc0/group__imgproc__shape.html). The real verifier uses 4.13.0.92 and requires [OpenCV 4.13.0, Apache-2.0](https://github.com/opencv/opencv/blob/4.13.0/LICENSE); the [packaging scripts](https://github.com/opencv/opencv-python/blob/4.x/LICENSE.txt) are MIT. Wheel dependencies have their own terms. No binaries, trained weights, downloaded artwork or SciPy dependency are added here.

**What changed at F120?** Compare the [three decoded crops](../evidence/glowplay/comparison.jpg) or replay the [observations](../evidence/glowplay/paired.json) in frame order. Coordinates are in native pixels. The ink count uses red ≤ 143 inside the screen, not the exposed hole area.

| Decoded view | Moon error | Star error | Wrist error | Ink pixels | Decision |
|---|---:|---:|---:|---:|---|
| Left moon, 2× | 0.145 | 0.220 | 0.113 | 175,735 | Pass |
| Exchange on the paper alone | 304.056 | 303.897 | 0.113 | 175,735 | Reject both ears |
| Right moon, 1.5× | 0.172 | 0.132 | 0.126 | 98,821 | Pass against the alternate brief |
| Move only the projected cuff | 0.145 | 0.220 | 12.002 | 175,735 | Reject the wrist |

The exchanged file differs from the original only at F118–122. Each change is an exact exchange of two 112 × 112 luma patches: 10,368,000 native Y samples checked over five frames, 10,606 changed at F120. Both named tips fail on all five frames. Matching the tips in whichever order fits best never exceeds 1.058 px, even on the wrong file. All 240 glove, wrist and ink readings stay intact. The far lamp passes its own test and fails its own exchange. Checking that glove against the near glove's **ear order** instead fails every frame.

**Do not fill the gaps.** Hiding the lamp, corner stud, cuff, glove punch, paper punch or cap edge at F120 gives six separate unknowns. Two stars and a second source also leave no unique reading. A CRF 24 copy of the clean file loses F148, F184 and F238. It is not approved. The altered transfer loses five other readings but still contradicts both named projections at F118–122. The diagnostic scan keeps missing data separate from an observed error. Neither result estimates confidence for ordinary footage, real hands or an uncalibrated shadow.

## Yolkdrop: the missing radius

[Skill](../skills/yolkdrop/SKILL.md) · [Profile](../lab/cases/yolkdrop.py) · [Decoded comparison](../evidence/yolkdrop/comparison.jpg) · [Measured controls](../evidence/yolkdrop/paired.json)

One golden chick lands in two enamel instruments. On the turquoise board two eyes face the camera. On the purple board one eye and a wing face sideways. A good front view cannot establish how wide the chick is into the picture. The right board reveals that third radius.

1. **Register the two elevations.** The brief specifies a single axis-aligned ellipsoid, perpendicular orthographic views at one pixel per unit and rest radii of 154, 136 and 126. Require a uniquely observed 672 × 676 rectangle of pink screws on each board, a visible landing platform, both clock tips at the current frame and the view-specific pupil layout. Reject missing correspondence rather than estimating from whichever plate remains.
2. **Fit the outer edges on the decoded file.** Segment the orange body and make an independent ellipse fit to the midpoints of its silhouette's pixel edges. Require at least three points per angular sector across all 96 sectors, maximum distance to the nearest point on the axis-aligned ellipse below 2 px and matching outer bounds to within 1.1 px. The vertical centres and radii must agree between views to within 0.75 px. In the pilot, scaling a normalized residual by the major radius exaggerated errors at the crown of the deepest squash. The current check uses Euclidean nearest points instead.
3. **Measure volume and landing separately.** For one ellipsoid, the volume is four thirds π times the product of the three radii. Use the front width radius, the average of the matching height radii and the width radius from the profile; the gate does not predict depth from the brief. Test the product against rest: an absolute difference below 0.75% passes this check, 0.75–1.25% inclusive is unknown and above 1.25% rejects. On every frame check the front width, height, horizontal positions and clearances against the prescribed rebound to within 0.85 px. A sideways drift can keep volume, and a depth pop can keep landing and bounce.

**Why OpenCV?** [SciPy component labelling](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.ndimage.label.html) ([BSD-3-Clause](https://github.com/scipy/scipy/blob/v1.17.0/LICENSE.txt)) can separate masks, but the verifier also needs contour hierarchy, ellipse fitting and nearest points on the fitted ellipse. The actual decoded gate uses present, version-checked [opencv-python-headless 4.13.0.92](https://pypi.org/project/opencv-python-headless/4.13.0.92/) and its [shape analysis functions](https://docs.opencv.org/4.13.0/d3/dc0/group__imgproc__shape.html). [OpenCV 4.13.0](https://github.com/opencv/opencv/blob/4.13.0/LICENSE) is Apache-2.0; its [wheel build scripts](https://github.com/opencv/opencv-python/blob/4.x/LICENSE.txt) are MIT and any bundled dependencies have their own terms. This study ships original artwork as code and does not add wheels, trained weights or artwork downloads.

| F120 decoded version | Profile radius | Volume vs. rest | Result |
|---|---:|---:|---|
| Original | 153.44 px | −0.14% | Pass |
| Profile alone enlarged | 184.13 px | +19.82% | Reject F120 only |
| Deeper squash | 168.01 px | −0.16% | Pass under the alternate brief |
| Near the allowed limit | 154.99 px | +0.86% | Unknown |
| Profile shifted 6 px sideways | 153.44 px | −0.14% | Reject the bounce at F120 |

Run `python -m lab run yolkdrop`, `python -m lab verify yolkdrop`, `python -m lab challenge yolkdrop`, then `python -m tools.yolkdrop_pair`. Each native master has 240 distinct frames and exact sample times at 60 fps. The original and deeper squash stay within 0.201% and 0.238% of rest volume respectively; both reject their own profile enlargement. The altered original keeps the left half byte-identical on all 240 frames. Separately, a horizontal chord on native decoded luma at F120, using a threshold of 128 rather than fitted ellipse parameters, stays 418 px at the front and grows from 306 to 368 px in profile. A front-only gate would miss the pop. A separate [slice integration check](../evidence/yolkdrop/review.json) on 720 native frames, using luma and chroma instead of fitted axes, gives +19.86% at F120 and no other out-of-range frame.

**Missing evidence is not a pass.** The pair run checks twelve single-frame edits and two lossier transfers. Nine edits that hide a feature or create conflicting measurements are unknown at F120, and the separate borderline edit holds for review. The CRF 24 clean transfer loses the platform reading at F110, F111, F189 and F211 and is not approved. The faulty transfer loses those four plus F113 and F131 but still proves the contradiction at F120. Do not infer hidden volume by averaging readable frames. The two views test the declared ellipsoid under calibrated artwork constraints. Two silhouettes cannot establish the volume of an arbitrary body, certify a camera setup or prove a real physical impact.

## Robinpress: which way should the bird face?

[Skill](../skills/robinpress/SKILL.md) · [Decoded gate](../lab/cases/robinpress.py) · [Three views of F225](../evidence/robinpress/comparison.jpg) · [Paired measurements](../evidence/robinpress/paired.json)

Two contacts reverse the print twice. The bird starts facing right, appears on the middle roller facing left, then faces right again on the paper. But **a left-facing bird is correct if you are looking through the back of that sheet**. Look for the pink tab above it. The brief declares the viewing side in advance, and the tab must agree.

### How to check the transfer

1. Register all three moving windows in each decoded frame. Four turquoise pins must form a 340 × 284 px rectangle in the fixed upright view. Locate the pink tab separately, 54 px to the left (front) or right (back) of the centre. Do not use the shape of the bird to decide which side is visible.
2. Track the two pairs of coloured shoes independently of the ink. The shoes are 28 px wide with centres 250 px from their own plate centres. In the 4:2:0 image the coloured core can lose one pixel on each side at odd positions. Check its observed size and use the calibrated width with the measured centres. Require zero gap at F64–77 and F160–173 only. The middle and last windows must be blank until F70 and F166 respectively. Require all three dots on every printed surface thereafter.
3. Label the **violet eye, green breast, pink tail**, in that order. The original offsets from centre are (88, −32), (−18, 84) and (−70, −52) px. Reject uncertain components, any edge of 35 px or less, or an absolute area no greater than 0.065 times the longest edge squared. Do not sort by horizontal position. That would silently relabel the reflected bird.
4. Use OpenCV 4.13.0 [connected components and signed contour area](https://docs.opencv.org/4.13.0/d3/dc0/group__imgproc__shape.html) ([Apache-2.0](https://github.com/opencv/opencv/blob/4.13.0/LICENSE), [wheel pin](../lab/motion/requirements.txt)). The default unsigned area cannot distinguish a reflection. Set `oriented=True` on the ordered triangle. With y increasing downwards the original is positive. Negate the observed sign for a back view; the corrected signs must be +, −, +. Separately require at most 1.15 px of centroid error, edge-length error and per-mark error after normalising horizontal handedness. That last check catches a rotation without confusing it with a mirror.

The [4.13.0.92 wheel notice](https://pypi.org/project/opencv-python-headless/4.13.0.92/) distinguishes MIT packaging scripts from Apache-2.0 OpenCV and separately licensed binaries. The lab pins the dependency; it does not redistribute wheels, pretrained weights or third-party artwork.

The [paired tool](../tools/robinpress_pair.py) also reads the native Cb and Cr planes without converting to RGB. Three disjoint colour ranges, median dot coordinates and a direct determinant recover 484 triangles per file, without reusing the component fits. They flag just the same sign changes in the first-roller and paper faults. This independent check uses the same colour and timing assumptions.

| Decoded control | What a simpler test misses | Result |
|---|---|---|
| Front and back, 240 frames each | The back has negative paper area on screen (−10,224.568 px² at F225). | Both pass with their own tabs and briefs. |
| Reflect just the print on the paper, F225 | The centre error stays 0.3728 px and the largest edge error stays 0.3527 px. All earlier windows are unchanged. | Signed area changes from +10,234.572 to −10,234.572 px². Reject only F225. |
| Reflect the middle roller at F93–95 | The final paper looks fine. | Reject those three samples on the first transfer. |
| Open a 4 px gap at F70; separately print one frame early at F165 | A plausible print can arrive across a gap. Closed shoes alone do not authorise early ink. | Contact and chronology fail independently. |
| Shift the paper artwork 6 px, F225 | Correct sign and edge lengths. | Reject registration. |
| Hide a feature, duplicate a label, show the wrong tab or flatten the triangle | A guessed view or sign can turn absence into approval. | Twelve edits return unknown. |
| Re-encode front and fault with libx264, fast, CRF 24 | The shoe boundaries become uncertain at F203, F207, F209 and F211 in both. | Original unknown. The faulty copy still shows the wrong sign at F225 (−10,225.434 px²), so it is rejected. |

Run `python -m lab run robinpress` and `python -m tools.robinpress_pair` with the front-view brief. These toy cutaways display the flat artwork upright. They do not infer hidden roller geometry, arbitrary camera motion or ink behaviour. Passing the three marks does not prove that every feather, spoke or other unmeasured detail is correct.

## Pearlwake: a sideways kick

[Skill](../skills/pearlwake/SKILL.md) · [Three decoded exits](../evidence/pearlwake/comparison.jpg) · [Profile](../lab/cases/pearlwake.py) · [Observations and controls](../evidence/pearlwake/paired.json)

Can two counters exchange velocities on impact? Only in special cases. Here they meet at an angle. In the middle row of the comparison, the distance between them matches the original on **all 240 frames**. Their midpoint matches too. Neither observation tells us which way the gold-centred fish should leave.

**Fix the rules first.** The [brief](../briefs/pearlwake.json) specifies a locked overhead view, square pixels, two unit masses, radius √8000 px, straight free travel on either side of one instantaneous impact and no tangential friction. The centres sit on the integer grid. Velocities are in pixels per frame, not metres per second. We use the [oblique-impact construction from Oregon State](https://web.engr.oregonstate.edu/~mjb/cs491/Handouts/collision-physics.4pp.pdf#page=5): change the motion along the line of centres while retaining each body's component across it.

1. **Identify each counter on every decoded frame.** Find four violet studs and one rim and jewel per colour. Recheck full resolution after the quarter-scale search. Each stud must lie within 0.4 px of its fixed location. Require an unbroken rim core between radii 83.6 and 86.4 px. Round the jewel centroid only within 0.36 px of an integer centre and independently fit the rim contour within 0.30 px of that centre. Add 1 px to the mean fitted semiaxis for the inward bias of the thresholded edge. Require radius error below 0.5 px and axis difference below 0.8 px. These are palette-specific bounds.
2. **Find the impact before checking the beat.** Exactly one displayed gap must be at most 2 px by the specified radii. Require squared centre distance 32,000 on that sample and an absolute gap below 0.6 px by the two fitted radii. Otherwise do not assign a contact. Confirm at least nine intervals on each side, a closing and opening speed above 2 px/frame and relative tangential speed above 1 px/frame. F120 is the requested beat, not the search window.
3. **Resolve by identity.** Let `n` point from coral to jade and `t = (−ny, nx)` in screen coordinates, y down. With incoming velocities `a` and `b` and declared restitution `e`, the unit-mass impulse magnitude is `J = (1 + e) × dot(a − b, n) / 2`. Subtract J from the coral normal speed and add it to jade's. Check each resulting signed speed and each unchanged tangent separately to 0.20 px/frame. On the original, n is (0.894427, 0.447214); coral keeps −1.341641 and jade keeps +0.894427 along t.
4. **Do not average away a slip.** Estimate phase velocities with component medians, then check both components of every one of the 239 steps per puck against its phase. Also reconstruct each integer track from the contact and measured slopes: a single displaced sample fails. A second implementation uses the original YUV420 chroma planes alone to find both jewels. Long-baseline velocities and a 2D cross product with the centre vector check whether the impulse is parallel to that vector.

| Decoded control | What an easier test sees | Result |
|---|---|---|
| Elastic, e = 1 | Contact F120, fitted gap −0.026797 px | Pass. Velocities (5,1) and (−4,−1) leave as (−3,−3) and (4,3). |
| Swap the two complete velocities | Same 240 distances and midpoints, all 239 momenta (1,0), all 239 energies 21.5, correct normal impulse | Reject. Sideways changes of +2.236068 and −2.236068 px/frame. The independent cross products are +400 and −400 instead of zero. |
| Soft, e = 0.5 | Energy drops from 21.5 to 6.5 | Pass only on the soft brief. Normal impulse magnitude is 6.708204 instead of 8.944272. |
| Shift coral by (+2,−4) on F152–156 | Original incoming and outgoing medians, normal motion and endpoints | Reject. Tangential steps ending F152 and F157 miss by 4.472136 px/frame. Five positions are off. |
| Close but not touching, wider miss, or contact repeated at F121 | Both identities visible throughout | Unknown. There is no uniquely established on-grid impact. |
| Cover a stone, rim or stud, crop jade, duplicate coral, replace its jewel or shift the table | One affected frame, F120 | Unknown in all seven cases. No inferred positions. |

Run `python -m lab run pearlwake` and `python -m tools.pearlwake_pair`. In the original, soft, swap and nudge files the independent chroma read agrees on all 480 centres per file. The two fast CRF 24 transcodes leave only **173/240** and **228/240** readable frames respectively for the original and swap. Neither is approved. This test checks translational motion, not the decoration, rotation, hidden impacts, true material properties or arbitrary camera footage.

**Method choice.** [SciPy labelling](https://docs.scipy.org/doc/scipy/reference/generated/scipy.ndimage.label.html) ([BSD-3-Clause](https://github.com/scipy/scipy/blob/v1.17.0/LICENSE.txt)) can separate the jewels, but [OpenCV components, contours and ellipse fitting](https://docs.opencv.org/4.13.0/d3/dc0/group__imgproc__shape.html) also give an independent edge centre in the existing headless dependency. The decoded gate requires [opencv-python-headless 4.13.0.92](https://pypi.org/project/opencv-python-headless/4.13.0.92/) and [OpenCV 4.13.0, Apache-2.0](https://github.com/opencv/opencv/blob/4.13.0/LICENSE). Packaging scripts are MIT; bundled third-party components have their own terms. No wheel, weights or borrowed artwork are distributed.

## Silkmark: which letter is on the strap?

[Skill](../skills/silkmark/SKILL.md) · [Decoded comparison](../evidence/silkmark/comparison.jpg) · [Gate](../lab/cases/silkmark.py) · [Paired readings](../evidence/silkmark/paired.json)

The button can be right and the product wrong. [Shelfmark](../skills/shelfmark/SKILL.md) tests when a save becomes visible. [Windrose](../skills/windrose/SKILL.md) checks where a print sits on a moving plane. Here even a perfectly placed, correctly timed print can carry the **previous letter**. The illustrated strap is fictional. Nothing is selected or ordered on a live service.

1. **Read the interface before the product.** In each of 300 frames, identify both option letters and their filled rings, the separate applied letter and the check or three waiting dots. Test each channel against the brief. Select B at F24 and apply it at F45. Select A again at F175 and apply it at F200. The slow brief uses F104 and F210 instead. The previous initial stays on the lining until application. Never use the highlighted option alone to decide which stamp is due.
2. **Establish visibility before grading.** The exterior faces us on F0–58. Check its six pink studs, but record no lining. At F59–69 check the turning profile at five heights; do not count a letter as seen. All 230 frames from F70 to F299 require the six turquoise studs and both inscription channels. An unusable angle during this interval is unknown, not a shorter reveal.
3. **Test the plane without the lettering.** Require six separate enamel components. Order the four corner studs by row and side, demand a convex quadrilateral with signed area strictly between 42,000 and 116,000 px², and fit a projective map to a 298 × 360 unit rectangle. Bound the normalized condition number below 2.36. Neither midpoint stud enters the fit. Require each within 2.2 local units of its position and all six studs within 1.7 px of their camera paths. Only then rectify the visible insert from the four observed corners. On the standard render the largest errors were 0.667 units and 0.483 px.
4. **Read two separate patterns.** Resolve all 35 cells of the large woven initial and all eight stitches beneath it. Require at least 98% agreement in each sampled core. Check the dark interior and spill outside a four-unit boundary band, including joins between cells. A and B both fill 20 letter cells and four stitches. Four of the 35 positions differ, and six of the eight stitches differ. Grade each decoded pattern against the applied letter. The braid cannot vouch for the monogram.
5. **Keep the controls comparable.** The body pose repeats 120 frames later. The encoded challenge borrows only two small areas from F216–220 for F96–100, when B is already in effect. Compare decoded RGB hashes outside those rectangles with four pixels of chroma padding. The other 295 frames must match in full. The F45 commitment itself occurs while the lining is hidden, so it cannot supply a legitimate five-frame test of the visible initial.

| Control | What the gate sees |
|---|---|
| Standard, then slower application | Both pass. At F98 only the slow version still shows a valid A. It has a pending B and correctly retains A on the badge and strap. |
| Stale A on F96–100 | All five legible frames fail both inscriptions. The selector, applied badge, status and hardware still match. The two clips agree on all 9,890 cell classifications **with their own independent luma reads**, not with one another. |
| Change only the letter at F96 or the braid at F97 | The unchanged channel passes. The other channel alone fails. |
| Change both the badge and the lining to A at F98 | They agree with one another but disagree with the scripted application. |
| Undo too early; old B after undo | The badge changes at F175 instead of F200, or B reappears on the strap alone at F216. |
| Cover, double or bend a stud; hide a letter, stitch, button or icon; damage a stroke; substitute a steep angle | Missing or conflicting evidence blocks approval. Four matching corners cannot excuse the displaced midpoint at F76. |

Run `python -m lab run silkmark`, then `python -m tools.silkmark_pair`. The [paired tool](../tools/silkmark_pair.py) also checks 5 × 5 luma windows using a separate least-squares reference projection. This is a cross-check, not permission to substitute expected coordinates for occluded hardware. For the isolated controls, a lossless H.264 re-encode changes 22 different exposures. Decode them and replay one observation at a time against the unchanged trace, keeping the eight contradictions separate from the fourteen unknowns. This is one control reel, not 22 separately rendered films.

**Method choice.** The existing [headless 4.13.0.92 package](https://pypi.org/project/opencv-python-headless/4.13.0.92/) supplies [connected components and contour area](https://docs.opencv.org/4.13.0/d3/dc0/group__imgproc__shape.html), [four-point registration and perspective warping](https://docs.opencv.org/4.13.0/da/d54/group__imgproc__transform.html) in both `run` and `verify`. [OpenCV 4.13.0](https://github.com/opencv/opencv/blob/4.13.0/LICENSE) is Apache-2.0; packaging scripts are MIT and wheel dependencies have separate terms. [SciPy map_coordinates](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.ndimage.map_coordinates.html) ([BSD-3-Clause](https://github.com/scipy/scipy/blob/v1.17.0/LICENSE.txt)) could resample a provided coordinate grid but would still need a projective fit. It is not required or claimed as tested here. No model, font file, dependency or external product art is distributed.

The test is specific to this camera, palette, flat inlay, two block letters and visible status icons. It does not read arbitrary text, validate a back end, reconstruct hidden marks or prove the behaviour of real leather. Equal occupancy here means equal counts of filled design cells, not identical raw pixel histograms after compression.

## Owlight: two eyes, one lantern

[Skill](../skills/owlight/SKILL.md) · [Decoded comparison](../evidence/owlight/comparison.jpg) · [Profile](../lab/cases/owlight.py) · [Paired observations](../evidence/owlight/paired.json)

Follow the pendant, then look at **each** pupil. In the top right crop at F60 the left pupil has moved down 24 screen pixels and the right pupil up 24. The mean position of the two pupils barely changes. Neither eye is looking at the honey lantern any more.

1. **Locate the mask before measuring the eyes.** Identify six separate purple rivets on the moving head. Four corners define a 612 × 268 rectangle in the flat painting. The crown and chin do not participate in the fit. Require a convex quadrilateral, signed screen area strictly between 143,000 and 180,000 px² and a normalized transform condition number under 1.5. Check each held-out point within 1.5 painting units and each rivet against the camera trajectory within 1.25 px. The pendant is on the **body**, outside the head plane.
2. **Locate the two lights independently.** Each colour must have one complete core within 1.4 px of the prescribed path. Reject the measurement as ambiguous if their centre spacing is 132 px or less. Apply the measured inverse projection to both points: the drawing treats them as extensions of the same plane. Check the local distance to each socket and separation of the rays. No depth claim is made.
3. **Fit four contours.** In each rectified eye, fit the white field and the dark pupil separately. Check the centres, radii, circularity, surrounding white, blue pigment and the two glints. A black patch in the middle fooled an outline-only version. Missing pigment or a covered glint now blocks that observation even if the outer circle is unchanged.
4. **Use a separate origin per eye.** From each socket towards each lantern, form a vector of length 42. Blend those two vectors with `w = u²(3 − 2u)`, where `u` advances from zero to one across the 24 intervals of the handoff. Subtract the result from the observed socket-to-pupil displacement. In painting units the length of *each* residual must be below 2. From 2 through 3 is unknown; above 3 is wrong. Check the mint seam on the pendant independently to within 3 px of `round(112w)`. During a turn the pupil can pass close to the eye centre; direction alone would be unstable there.
5. **Try moving the turn.** With the original cue, F108–132 passes from honey to mint. The second brief uses F156–180. At F144 the second pair still points towards honey. Its pendant is gold. Changing the eyes alone or changing both eyes and pendant too late must fail the original brief.

| At F60, before the turn | Left error | Right error | Length of mean residual | Signed bearing errors |
|---|---:|---:|---:|---|
| Original | 0.30 | 0.31 | 0.30 | −0.06°, −0.15° |
| Opposite shifts | 24.25 | 23.74 | 0.33 | −34.64°, +20.36° |

Bearings are measured from the desired ray to the actual one with y down. The length of the average vector is **not** the average of the error lengths. In both files it stays below 0.48 throughout. A gate looking only at that average would miss all five bad exposures. Hashes confirm 235 untouched RGB frames and identical RGB outside the two replacement rectangles with a four-pixel chroma margin on F58–62. The sockets, pose, pendant and lanterns agree throughout.

The [paired tool](../tools/owlight_pair.py) also decodes the native luma plane. It uses dark-pixel boxes under 94 in the predicted eye regions and a separate six-point least-squares projection, not the fitted RGB contours. It flags exactly F58–62 for both eyes and nothing in either valid shot. Its 480 centres per file differ from the main method by at most 1.14 units. The secondary check shares camera assumptions and cannot rescue a hidden reference.

**Why this dependency?** [SciPy labelling](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.ndimage.label.html) ([BSD-3-Clause](https://raw.githubusercontent.com/scipy/scipy/v1.17.0/LICENSE.txt)) could isolate colour regions. [OpenCV components, contours and ellipse fitting](https://docs.opencv.org/4.13.0/d3/dc0/group__imgproc__shape.html) and [projective mapping](https://docs.opencv.org/4.13.0/da/d54/group__imgproc__transform.html) are already available together in the [pinned headless wheel](../lab/motion/requirements.txt). Both rendering and decoded verification use OpenCV. The gate checks [OpenCV 4.13.0, Apache-2.0](https://github.com/opencv/opencv/blob/4.13.0/LICENSE) and [opencv-python-headless 4.13.0.92](https://pypi.org/project/opencv-python-headless/4.13.0.92/). Packaging scripts are MIT; bundled components have their own terms. No wheel, model or borrowed artwork is distributed.

Run `python -m lab run owlight`, then `python -m tools.owlight_pair`. The separate 28-edit control reel supplies one decoded observation at a time for replay against the original strip, not 28 independent full-length productions. Six contradictions are isolated: left only at F58, right only at F59, pendant only at F62, both pupils at F63, late eyes at F140 and late eyes plus late pendant at F141. The remaining 22 edits cannot be verified, including a displaced chin rivet with all four corners intact, nearby lanterns at F54, borderline gaze at F60, black patches at F67 and F68, and the loss of either glint at F69 or F70.

Re-encoding the original at fast CRF 24 passes. The damaged transfer still has both eye conflicts on F58–62, but loses an unambiguous right socket at F223. The complete transfer is therefore **not verified**. The test is specific to these flat, fully visible painted features and this brief. It neither interprets a real animal's gaze nor proves where a person looked.

## Pipcart: a wheel between cuts

[Skill](../skills/pipcart/SKILL.md) · [Watch the parts change](../evidence/pipcart/comparison.jpg) · [Decoded observations](../evidence/pipcart/paired.json) · [Gate](../lab/cases/pipcart.py) · [Replays](../tools/pipcart_pair.py)

**When is a bare hub a mistake?** Not when it is an explicitly labelled exploded view. Not when the editor has shown a removal and the next shot reflects it. This toy mail trolley uses a wheel and a separate brass button. The button needs the wheel, but a seated wheel can be uncapped. Testing only the final shot cannot establish that order.

The six shots start at zero-based F0, F48, F96, F144, F192 and F224. The first three show an exposed mount, a wheel with a dark axle and a secured wheel with a star. The fourth shot lasts exactly 48 frames. The position of the **one mint light** and the contents of the two tray wells must agree with the declared role. The light alone cannot clear the shot.

| Fourth shot | Picture at F162 | Chronological state at F162 | Picture at F192 |
|---|---|---|---|
| [Inspection](../evidence/pipcart/sheet.jpg), left light | Star on the wheel, both wells empty | Secured | Secured |
| [Exploded insert](../evidence/pipcart/insert.jpg), centre light | Exposed mount, wheel left, button right | Still secured | Secured |
| [Removal](../evidence/pipcart/remove.jpg), right light | Exposed mount, button left, wheel right | Neither installed | Wheel seated, button absent until F224 |

**What the decoder sees.** OpenCV finds six violet rivets afresh on every decoded frame. Fit an affine transform to three centres and test the remaining three against it. Require all six to stay within 1.5 px of the prescribed slider path, with held-out errors below 1.6 px. On the inspection delivery the maxima were 0.64767 px and 0.62718 px. Read the four enamel stones in order (red, mint, mint, red), then pull small patches into chassis coordinates. Check the continuous turquoise ring and twelve evenly spaced petals independently of the button face. To call the seat empty, demand the two exposed mounting strips, the stop, the gap below and the absence of a surviving ring. A black rectangle is not an empty seat. The wide views also require a strip of copper rail below **both** tyres.

**Why this library.** [OpenCV 4.13 component measurements](https://docs.opencv.org/4.13.0/d3/dc0/group__imgproc__shape.html) supply areas, bounding boxes and centroids. Its [affine transforms](https://docs.opencv.org/4.13.0/da/d54/group__imgproc__transform.html) register the samples without rescaling a whole shot. [SciPy labelling](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.ndimage.label.html) ([BSD-3-Clause](https://github.com/scipy/scipy/blob/v1.17.0/LICENSE.txt)) could separate islands but would need separate measurements and resampling. The tested [headless wheel 4.13.0.92](https://pypi.org/project/opencv-python-headless/4.13.0.92/) uses [OpenCV 4.13.0, Apache-2.0](https://github.com/opencv/opencv/blob/4.13.0/LICENSE). Use the [existing pin](../lab/motion/requirements.txt); no tracking weights, footage, external samples or third-party binaries are distributed here.

**Can a perfect cut hide a regression?** The opening slider repeats in shot three. Delay only the axle crop by 96 frames, using F16–20 at F112–116. This reproduces the exposed mount instead of blanking it. The inspection gate rejects exactly those five wheel and button readings. The other 283 RGB frames, including the last one, are byte-identical. On the five edits the exterior hashes match outside the crop and a three-pixel chroma guard. Chassis readings, tray role, camera fit, timestamps, AAC packet stream and decoded stereo PCM agree. All twelve per-channel onset offsets are zero samples at F8, F48, F96, F144, F192 and F224. Audio is checked separately, never used to label a wheel.

**Try it.** Run `python -m lab run pipcart`, then `python -m tools.pipcart_pair`. A separate native-luma check uses two mounting strips and two button flanks on the nominal slider path, without fitted RGB masks. Its 2,304 wheel/button classifications agree across the three valid deliveries and the broken one. At F114 the left mounting patch rises from 92.80 to 190 and the button flank drops from 173 to 51. Replaying each special delivery against the inspection brief blocks it at F144 rather than guessing its intent.

A separate compact H.264 reel supplies **31 isolated observations**, not 31 complete films. Replay one decoded observation at a time in the 288-frame inspection. Nine contradictions fail, including a button without a wheel (F41 and F116) and a missing button alone (F103). The other 22 block approval: examples include a different chassis, a hidden seat, a moved holdout, two lit roles, a wrong cut and an obstructed rail. Early testing exposed two misses. A dark cover passed as an empty tray until the well colour bounds were tightened. The original rear fender was a full circle and cut through the rail. It is now an upper arc. The rail check blocks all 96 wide frames in that earlier draft.

**Limits.** A separate fast x264 CRF 24 transfer leaves 45 unreadable frames on the inspection and 14 on the broken copy. In both transfers some empty tray wells fall outside the tested colour bounds. The five conflicts remain visible on the broken transfer. Neither transfer passes. Use the calibrated colours, marks, rail and cut plan, or establish new controls. This is an inspection of a fictional 2D illustration, not proof of hidden actions, rolling physics, every decorative surface or the safety of a real assembly.

## Bellhop: which bell rang on the right?

[Skill](../skills/bellhop/SKILL.md) · [Picture gate](../lab/cases/bellhop.py) · [Sound gate](../lab/sound/bellhop.py) · [Decoded contacts](../evidence/bellhop/sheet.jpg) · [Signed comparison](../evidence/bellhop/comparison.jpg) · [Replays](../evidence/bellhop/paired.json)

At F56, coral plays D4 on the left and aqua plays A4 on the right. At F120 they play together again, on opposite sides. Listening for the attack cannot distinguish these cuts. Even the louder channel gives two different answers during one strike: at F120–121 the whole mix favours the left by 1.41 dB; at F132–137 it favours the right by 4.91 dB. Neither bell changed sides during that decay.

[Afterbeat](../skills/afterbeat/SKILL.md) checks releases on fixed instruments. [Pipcart](../skills/pipcart/SKILL.md) checks edits and foley; [Sidekick](../skills/sidekick/SKILL.md) checks rotary contact. Here the unit is **one visible bell at impact and one signed pair of gains for each of its 22 subsequent audio windows**, starting with the attack. Both bells remain visible when their horizontal positions cross.

### Recover the contact and the voice separately

1. Find three violet theatre studs in decoded RGB, not on the rotor. The side pair gives the origin and the bottom stud checks it within 1 px. A stud or moving bell over 1.25 px from its registered position invalidates the reference or fails the rail test, respectively. Look for both moving jewels over the whole image, refine at full resolution, then cross-check the enamel and both uprights. Measure the projected ellipse in pixels, not the angle of a rotating decoration.
2. In each local crop, read the bottom of the ivory hammer and the top of the lime pad along 46 columns. Require a straight edge and an open, dark slot on release. Up to 1.5 px of unclassified rows can occur at a real touch after chroma subsampling: the seam must also stay above 190 in BT.709-weighted RGB brightness. At least 5 px establishes separation. A dark one-pixel slit is **not verified**, not a strike. Compare all 512 clearances with the stroke envelope to 1.8 px. A visible strike within 100 px of the stage centre cannot prove direction.
3. Read the delivered 48 kHz stereo PCM. Test both fundamentals over the first 3,200 samples and require zero measured attack displacement in the local ±16-sample search. Fit the active **mono** voices jointly to the two channels every 800 samples. Reject deficient rank, a condition number above 8, a relative RMS residual above 8%, a missing voice or an unexpected sound in a rest. Recheck the onset of each channel of each source after subtracting the fitted companion. A test delaying the right channel by one sample survived a mono-only check; it does not survive this check.
4. Read signed pan as `(R − L) / (R + L)` from the fitted gains. Target magnitude 0.48, tolerance 0.04 with a further 0.001 guard inside either boundary. Negative means left. The normal verifier checks both streams against the same fixed score independently. The [paired replay](../tools/bellhop_pair.py) additionally joins each signed reading to its measured contact offset, checks two outer light traces per bell and recovers the three duet balances again using **only the two decoded opening solos** as calibration. A backstage listener reverses every source, not just the ones after the exchange.

### Try to fool it

| Decoded probe | What the check found |
|---|---|
| Audience and declared backstage mixes | Both pass. Same H.264 track. Replaying backstage as audience fails all 10 strikes. |
| Opening sides retained for the two exchanged chords | Four wrong sources, F120–141 and F144–165. All 10 attack times still agree. |
| Only coral misrouted | Just the D4 at F120–141; a separate one-window edit isolates F124 alone. Neither is a channel swap. |
| Lower pan boundary and interior | Magnitude 0.44 is unverified; 0.46 passes. Centred, missing or indistinguishable voices, a noisy chord, an extra sound and timing shifts cannot pass. |
| 18 isolated visual exposures | One intact, four detected errors (missed, early, off rail, altered stroke), 13 unverified. Examples include a masked pad, duplicate jewel, swapped enamel identity, displaced holdout and a centre strike. |
| H.264 veryfast CRF 24 transfer | Eight unreadable frames, including F56 and F144. Copied audio cannot rescue the shot. |

The dry error preserves the exact mono sum and total channel energies to numerical precision. Swapping the affected windows on **decoded PCM** also preserves the exact mono sum. The **re-encoded AAC** fault is not sample-identical: the mono RMS difference is 0.000259, correlation 0.999990. Whole-clip right/left energy balance changes from +0.00646 to −0.00499 dB. The stale cut and both valid versions share one compressed picture track.

Run `python -m lab run bellhop`, `python -m lab verify bellhop`, `python -m lab challenge bellhop` and `python -m tools.bellhop_pair`. Compare the local `bellhop.mp4`, `stale.mp4` and `backstage.mp4` in stereo. Only stills and measurements are in Git.

### Why these libraries?

[OpenCV connected components](https://docs.opencv.org/4.13.0/d3/dc0/group__imgproc__shape.html) identify duplicate and incomplete markers before any local measurement. Tested with [opencv-python-headless 4.13.0.92](https://pypi.org/project/opencv-python-headless/4.13.0.92/) ([OpenCV Apache 2.0](https://github.com/opencv/opencv/blob/4.13.0/LICENSE); MIT wrapper, separate bundled-component terms). [NumPy least squares](https://numpy.org/doc/2.3/reference/generated/numpy.linalg.lstsq.html) returns the rank and singular values alongside both channels' gains ([2.3.5, BSD-3-Clause](https://github.com/numpy/numpy/blob/v2.3.5/LICENSE.txt)). A [SciPy short-time Fourier transform](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.signal.stft.html) ([BSD-3-Clause](https://github.com/scipy/scipy/blob/v1.17.0/LICENSE.txt)) could show pitch activity, but peak-bin energy alone cannot assign shared harmonics reliably. No extra package, model, sampled instrument or third-party recording is distributed.

The result is limited to the supplied two synthetic timbres, fixed camera, known score, marked toy and near-dry stereo routing. It is not a separation model for arbitrary recordings, a localization or listening study, or a test of the toy's hidden mechanism.

## Wrenlift: where does the shoe rest?

[Skill](../skills/wrenlift/SKILL.md) · [Picture gate](../lab/cases/wrenlift.py) · [Decoded frames](../evidence/wrenlift/sheet.jpg) · [Comparison](../evidence/wrenlift/comparison.jpg) · [Paired results](../evidence/wrenlift/paired.json)

At F32 the little blue slider is about 100 px left of the axle. The mint rim reaches that spot **before** it reaches the centre of the red shoe. A broad face cannot sink down to the centre-column radius. A 24 px tip can go lower, but only until its own left edge touches. The camera, glowing inks and square-on view are part of the test.

[Bloomwork](../skills/bloomwork/SKILL.md) checks the phase of teeth at an engagement and [Robinpress](../skills/robinpress/SKILL.md) checks the orientation of a transfer. Neither gives a changing support point on a non-circular shape. The rose stone makes one full clockwise turn while the bird rises twice. The same oval appears 120 frames apart with the stone on the opposite side. Shape alone does not establish phase.

### Measure four things separately

1. **View and phase.** Recover three fixed violet studs, a gold axle and one rose stone. The studs must agree with the registered view within 1 px. Check the axle against the decoded ellipse and the 96 px arm against its measured major axis. The stone must be within 1 px of the signed phase at every frame. The bird's eye glint, both feet, central stem and blue slider must remain legible.
2. **Rim.** Find the inner and outer contours of the mint ring. Fit the **sides and lower arc** of the outer contour, withholding the upper 65 px. Correct the fitted semiaxes by 0.6 px for the thresholded pixel centres; the fitted centre and semiaxes must agree with the calibrated view within 1 px. Check every outer sample, including the withheld shoulder, to less than 2.35 px radial error. Test six interior depths at 1,440 angles for uninterrupted colour. The edge has its own green channel even where the warm shoe crosses it.
3. **Actual footprint.** Recover both red ends, continuity and thickness from the delivered picture. Integrate the red transition over six rows per edge and reject a broken or tilted face. Do not infer a 272 px face just because the brief says `flat`. Use the observed endpoints even when the brief is wrong.
4. **Support.** With y increasing downwards, let `Q = R diag(a²,d²) Rᵀ` for the **measured** ellipse. Its uppermost horizontal tangent is at `x = centre_x − Qxy / sqrt(Qyy)`. Clamp that coordinate to the observed face interval and solve the upper ellipse branch there. The blue slider must match this x within 1 px. The highest actual contour row inside the face must agree with the computed height to less than 1.65 px, with an exposed rim sample near the contact. On near-touches an additional light trace checks for a dark slit.

Signed depth is the observed underside y minus support y. Absolute error **below 0.60 px** passes this test, **above 1.25 px** fails, and the intervening band including the limits is **unverified**. Positive means overlap. A single unverified frame blocks approval. These thresholds are calibrated to this artwork and delivery.

### What survives the wrong path?

| Delivery | Decoded result |
|---|---|
| Wide shoe and declared narrow probe | Both pass all 240 frames. Maximum absolute errors are 0.2832 px and 0.3893 px respectively. Swapping their briefs fails all 240 widths in both directions. |
| Wide shoe riding the centre radius | All four extrema (F0, F60, F120, F180), the axle, phase and blue slider still agree. The centre-column check stays within 1.36 px, yet 209 frames overlap beyond tolerance and 14 lie in the guard band. F32 reads +30.81 px; the largest overlap is +30.82 px at F152. |
| Whole follower lifted by 8 px on F60 | Only F60 fails, at −8.10 px. The other 239 decoded RGB frames are byte-identical, as are the rows from y=482 down on F60. |

The [paired check](../tools/wrenlift_pair.py) also scans for consecutive mint pixels inside the observed width and compares the crest with the lift inferred from a separate bright eye patch. This uses neither the fitted ellipse nor the slider. It agrees with the primary signed reading within 1.38 px across **960 decoded frames**, including the broken deliveries.

A short H.264 reel supplies **27 isolated F32 exposures**, not 27 full films. One intact frame passes. Five contradictions fail: a nine-pixel slider slip, a one-frame lag, half a turn, a narrow face under the wide brief and the centre-radius shortcut. The other 21 are not verified. They include missing or duplicate jewels, a one-row dark slit, an obscured probe, a squeezed mechanism with the camera studs intact and a missing stem.

**Compression is a separate test.** On a second x264 veryfast CRF 24 encode, the intact delivery has 191 unverified eye readings. The shortcut loses 101 eye readings and four face readings. It still shows 124 clear overlaps. Neither transfer passes. Returning an unknown on a damaged highlight is safer here than reporting a successful contact without checking that the bird moved with it. This gate is not calibrated for arbitrary transcodes.

### Why OpenCV?

[OpenCV component statistics, contours and ellipse fitting](https://docs.opencv.org/4.13.0/d3/dc0/group__imgproc__shape.html) give separate measurements for identity, visible boundary and fitted conic in the same headless dependency. [SciPy labelling](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.ndimage.label.html) ([BSD-3-Clause](https://github.com/scipy/scipy/blob/v1.17.0/LICENSE.txt)) can separate islands but does not by itself fit the rim. Tested with [opencv-python-headless 4.13.0.92](https://pypi.org/project/opencv-python-headless/4.13.0.92/) and [OpenCV 4.13.0, Apache-2.0](https://github.com/opencv/opencv/blob/4.13.0/LICENSE). The packaging scripts are MIT; bundled components have separate terms. No wheel, weights, sample images or external art are redistributed.

Run `python -m lab run wrenlift`, `python -m lab verify wrenlift`, `python -m lab challenge wrenlift` and `python -m tools.wrenlift_pair`. The last command produces `probe.mp4`, `centre.mp4` and `raised.mp4` locally. This tests the visible geometry of an illustrated toy, not hidden depth, forces, wear or the safety of any physical mechanism.


## Mothglass: which way does the spark move?

[Skill](../skills/mothglass/SKILL.md) · [Decoded sheet](../evidence/mothglass/sheet.jpg) · [Angle and contact tests](../lab/cases/mothglass.py) · [Side by side](../evidence/mothglass/comparison.jpg) · [Paired report](../evidence/mothglass/paired.json)

The night flower sends out a horizontal stroke. As the clear tile swings, the stroke bends twice. At F60, look at the **end of the ivory stroke**, not the direction of the pink one. The spark belongs below the flower. The wrong drawing moves it above the flower without breaking either join.

[Windrose](../skills/windrose/SKILL.md) registers a print under perspective, [Tintango](../skills/tintango/SKILL.md) tests the order of translucent inks, and [Twinrise](../skills/twinrise/SKILL.md) checks signed displacement between two eyes. Here there is just **one** square-on view. Neither a homography, a colour mixture nor a disparity sign predicts how far the spark should move through a turning plate.

### Read the picture before applying the brief

1. Find the two violet dial stones and the spark. Separate the two cyan faces and the gold, ivory and rose sections by colour and connected area. The two faces share one ink, **not** a fitted slope. Fit each of the five centre lines separately. Refit away from the ends; a slanted cut otherwise biases the direction. On the outside sections, measure coverage above the local background on either side of the line before fitting. A binary chroma edge alone moved the estimated axis by nearly a row in early tests.
2. Inspect finite strips. Check five tracks through the central band, cut positions, width and presence of light at both joins. A line cannot continue through an erased patch just because the rest fits. The 14 px cyan strokes sit in front of the ray. Account for their half-width along the measured ray, not as a fixed horizontal gap.
3. Recover the tile centre and both end-to-end lengths from the face pixels. The centres of the 640 px faces must be 352 px apart along the normal, within 1.5 px. Require less than 1.7 px tangential skew and a normal mismatch below 0.002 in sine. Compare the measured front normal to a signed 36° sinusoidal swing. The beam origin, lit spark and both face intersections must agree with the recovered path.
4. Test **each interface** using [Snell’s law](https://openstax.org/books/university-physics-volume-3/pages/1-3-refraction). For each face tangent T, the outside ray direction dotted with T should equal the declared inside/outside ratio times the middle direction dotted with T. Both directions are unit vectors. No absolute values are taken until **after** subtraction.
5. Predict the exit independently of the painted middle line. Divide the incident tangential component by the declared ratio and choose the forward normal component that gives unit length. Intersect that direction from the measured entry with the **second observed face**. Project the displacement perpendicular to the measured incident ray, with positive pointing down the screen. Compare this signed distance with that from the observed outgoing segment.

To pass, absolute errors must be **below** 0.85 px for either join and for displacement, 0.004 for each tangent residual and 0.12° for outside parallelism. Errors **above** 1.5 px, 0.007 and 0.22° respectively fail. The intervals between, including the bounds, are unverified. A single unverified frame blocks approval. Require at least 52 views of **each** tilt sign at 25° incidence or greater before checking the ratio. Both accepted files have 61 in each direction. F0 and F120 alone cannot distinguish the materials.

### Check the counterexamples

| Decoded delivery | Result |
|---|---|
| Ratio 1.50 | 240 frames pass. F60: +85.59 px, predicted +85.52 px. Worst absolute offset error 0.444 px. The off-axis angle ratios range from 1.4974 to 1.5024, rounded outwards. |
| Ratio 1.25 | 240 frames pass under the other brief. F60: +54.93 px, predicted +55.11 px. Worst error 0.491 px or less. The off-axis ratios stay between 1.2479 and 1.2522. |
| Reversed shift | The incident and emerging sections remain parallel within 0.069°. Both joins agree within 0.55 px, and both straight views agree. Yet the spark is on the wrong side on **all 238 tilted frames**. Both bend tests and the signed displacement independently flag those frames. The largest miss is 171.01 px at F59. |
| Exit lowered by 10 px at F120 | Only F120 changes in decoded RGB. The two directions still agree; the second join misses by 10.30 px. The offset and the spark position also disagree. |

The [paired runner](../tools/mothglass_pair.py) checks both valid files under the other brief. The 1.50 file fails 234 offsets under 1.25; the 1.25 file fails 230 under 1.50. Both swaps fail 230 tests at **each** bend. Counts can overlap and are not added.

A separate method reads two horizontal cuts through both faces and four vertical cuts through the three strokes. It recovers an angle from each pair of crossing positions and predicts displacement with the scalar formula: thickness times sin(incidence minus internal angle), divided by cos(internal angle). Across **960 decoded pictures**, these local readings agree with the primary method within 0.19° for the faces and middle, 1.10 px for observed shift and 0.38 px for predicted shift. They are not a substitute for full-length visibility checks.

The short control reel contains **28 isolated exposures**, not 28 films. An intact frame and a straight-on frame from the second material pass inside the original sequence. Six contradictions fail: an undeclared material at a tilt, reversal, lag, opposite phase, a detached entry and an angled exit. Twenty exposures lack usable evidence, including a missing face, duplicate stripe, two-pixel hole, one-column slit, skewed tile and displaced dial. A separate ledger containing only straight views is unverified.

An additional [full-file replay](../evidence/mothglass/review.json) replaces just F60 with the **actual decoded frame** of the other accepted file. All 239 other RGB digests match. The standard verifier reports a bend error at F60 only. Covering one face, cutting a 2 × 9 px hole in the inner ray or duplicating part of the outgoing ray on that same frame gives unverified evidence instead.

**Transfer is not assumed.** A second x264 veryfast CRF 24 encode of the correct file leaves 114 unreadable frames and another at a guard band. The reversed copy loses 57 frames but still has 182 clear offset errors. Neither transfer earns a pass. The centre-band tests look for continuous painted support, not the integrity of every antialiased fringe.

### Method and limits

[OpenCV component statistics and line fitting](https://docs.opencv.org/4.13.0/d3/dc0/group__imgproc__shape.html) provide both connected support and orthogonal line directions. [SciPy labelling](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.ndimage.label.html) ([BSD-3-Clause](https://github.com/scipy/scipy/blob/v1.17.0/LICENSE.txt)) would identify islands but still needs a line estimator. The verification path requires [opencv-python-headless 4.13.0.92](https://pypi.org/project/opencv-python-headless/4.13.0.92/) with [OpenCV 4.13.0, Apache-2.0](https://github.com/opencv/opencv/blob/4.13.0/LICENSE). The packaging scripts are MIT; bundled third-party components have separate terms. No wheel, model weights or third-party art are included.

Use `python -m lab run mothglass`, `python -m lab verify mothglass`, `python -m lab challenge mothglass` and `python -m tools.mothglass_pair`. The last command builds `haze.mp4`, `reverse.mp4` and `drop.mp4` locally. This is a calibrated illustration in a fixed view with the same outside medium on both sides. It does not recover real material properties, depth, dispersion, forces or light intensity. A missing face, grazing view or unsupported colour is not a successful measurement.

## Lanternwheel: two turns, two clocks

[Skill](../skills/lanternwheel/SKILL.md) · [Profile](../lab/cases/lanternwheel.py) · [Decoded sheet](../evidence/lanternwheel/sheet.jpg) · [Comparison](../evidence/lanternwheel/comparison.jpg) · [Paired measurements](../evidence/lanternwheel/paired.json)

A pair of lanterns slides towards the middle of a brass arm, rests against the inner stops, then slides back out. **Should the arm speed up?** Not enough information. First specify what drives it. Here both versions turn exactly twice in 239 steps, from F0 through F239. The violet pin is at +103.4° in the free version at F64, but already at +162.8° with the motor.

[Moonchime](../skills/moonchime/SKILL.md) checks orbital direction across a join. [Bloomwork](../skills/bloomwork/SKILL.md) checks the phase of two gears. [Pearlwake](../skills/pearlwake/SKILL.md) resolves a single impact into normal and tangential motion. Their results do not tell us whether the clock of **one** rotor correctly follows its **changing inertia** throughout a shot.

### What moves and what stays put

1. Locate the white hub and two different-sized pearls on the fixed bezel. They fix the centre and the handedness of the overhead view. Find the independent violet and lime tip pins, both 432 px from the hub. The off-axis amber key must be 421 px along the violet arm and 42 px to its clockwise side. This also catches a reflection of just the turning part.
2. Locate the scarlet and ice caps separately. They must stay on their own sides. Measure each radius from the observed hub. Sample each lit shell along 300 directions between radii 41 and 63 px and the two exposed brass edges of each rail. An intact cap alone cannot excuse missing silk or a broken rail.
3. Observe three signed angles: hub to violet, lime to hub, and lime to violet. Use clockwise-positive image coordinates. Unwrap each series separately and compare **all three**. Never get arm phase from a globe or a motion table. Require the fixed view, unambiguous marks, continuous observations and a trusted bound of **less than 15°** per exposure interval. A measured step at or above that bound is unverified. Sampled images cannot rule out a hidden extra revolution without a prior bound.
4. Check radial timing. Each globe starts at 316 px, travels to 184 px along a cosine ease from F24 to F94, stays in through F145 and returns to 316 px at F215. The two radii are checked separately even though the intended travel is symmetric.

### The declared model

The [conservation of angular momentum](https://openstax.org/books/university-physics-volume-1/pages/11-3-conservation-of-angular-momentum) motivates the free version. Two equal point masses slide on the rotor without external torque about its axis. Divide inertia by one mass: the fixed assembly contributes 28,800 px². Add the squares of **both measured radii** at each frame. The explicit discrete convention here is:

- Average the two endpoint inertias for each interval. Give it weight equal to the reciprocal of that mean for free motion, or **one** for the constant-speed motor.
- Normalize all 239 weights to the **declared** signed travel, +720° or −720°. Check each signed step, the accumulated angle starting at −30° and the measured end-to-end turn. A bad local step cannot cancel with a later one.
- A motor can exchange angular momentum with the assembly. Even in the free model the radial drive can do work. Neither constant energy nor a real motor torque is inferred.

| Absolute residual | Must be below | Definite failure above |
|---|---:|---:|
| Either radius | 0.75 px | 1.20 px |
| Lateral displacement from either rail | 0.65 px | 1.10 px |
| Any signed step | 0.085° | 0.145° |
| Unwrapped angle | 0.12° | 0.22° |
| Signed total | 0.10° | 0.18° |

The interval between each pair of limits, **including its endpoints**, is unverified. One unknown or failure blocks approval. The limits are specific to these cap sizes, inks and raster.

### Delivered counterexamples

| Test | Decoded result |
|---|---|
| Free, clockwise | All 240 views and 239 steps pass. Maximum step error 0.04792° or less. The independent speed ratio between the inner and outer holds is 2.3668, versus 2.3685 predicted. |
| Motor, clockwise | Pass under the motor brief. Speed ratio 1.0002. Under free motion, **230 steps fail**, five more land in the guard band and 238 positions in angle fail. Worst angle error 59.42° at F176, rounded. |
| Free file under motor brief | Also 230 bad steps and 238 bad angles. Both endpoint angles still pass. Across the two files no corresponding radius differs by more than 0.348 px. |
| Counterclockwise free motion | Pass when specified; the observed arm turns −719.996° to three decimals. All 239 signed steps fail under the clockwise brief. No artwork is reflected. |
| Exchange F121 and F122 | Only those two RGB hashes change. Steps ending F121–123 are +8.72°, −4.36°, +8.73°. The total turn, radial schedule and dwell speed ratio survive. |
| Substitute the motor picture only at F120 | The other 239 RGB hashes match. The two affected steps become +3.69° and +5.06°. Only the F120 angle fails. |

The [paired runner](../tools/lanternwheel_pair.py) also reads all **1,200 frames** a second way. It uses native luma and chroma centroids without an RGB conversion or contour fit. Successive vectors give the signed step through the cross and dot products, without unwrapping. The maximum disagreement is below 0.114 px per hub coordinate, 0.381 px per radius and 0.053° per step. The separate speed ratio uses mean signed steps over F0–24 and F94–145 only; it is not a substitute for local checks.

A short H.264 strip supplies **29 single-picture interventions** at F120: one intact match, four contradictions and 24 unknowns. Hiding a shell, exchanging keys, copying a cap or reflecting only the rotor blocks approval. The 17° perturbation breaks the sampling bound. In the encoded half-turn exposure, the scarlet cap is already unreadable; the separate analytic test exercises alias rejection with all marks present. Four [full-file masks](../evidence/lanternwheel/review.json) each change F120 only. A second x264 veryfast CRF 24 encode loses eight free views and five motor views. Neither transfer earns approval; do not connect angles across a missing observation.

### Method and scope

The decoded path uses [OpenCV contours and ellipse fitting](https://docs.opencv.org/4.13.0/d3/dc0/group__imgproc__shape.html) to check circular support, not just colour centroids. [SciPy centres of mass](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.ndimage.center_of_mass.html) ([BSD-3-Clause](https://github.com/scipy/scipy/blob/v1.17.0/LICENSE.txt)) alone could keep the same centre after the interior was erased. [NumPy unwrap](https://numpy.org/doc/2.3/reference/generated/numpy.unwrap.html) handles the ±180° seam **after** establishing identity; its default half-period rule does not enforce a smaller physical bound. The verifier checks that separately.

Tested with [opencv-python-headless 4.13.0.92](https://pypi.org/project/opencv-python-headless/4.13.0.92/) ([OpenCV 4.13.0, Apache-2.0](https://github.com/opencv/opencv/blob/4.13.0/LICENSE), MIT packaging scripts, separate bundled component licenses) and [NumPy 2.3.5, BSD-3-Clause](https://github.com/numpy/numpy/blob/v2.3.5/LICENSE.txt). No third-party art, weights or wheel is redistributed.

Run `python -m lab run lanternwheel`, `python -m lab verify lanternwheel`, `python -m lab challenge lanternwheel` and `python -m tools.lanternwheel_pair`. The paired runner builds `motor.mp4`, `reverse.mp4`, `swap.mp4` and `pulse.mp4` locally. This is a timed illustration in a fixed projection, not a measurement of real masses, forces, hidden motion, safe operation or every decorative pixel.

## Reedcall: the right speed, the wrong reed

[Skill](../skills/reedcall/SKILL.md) · [Decoded frames](../evidence/reedcall/sheet.jpg) · [Comparison](../evidence/reedcall/comparison.jpg) · [Readings](../evidence/reedcall/paired.json) · [Verifier](../lab/cases/reedcall.py)

The skater changes direction. A ring that has already left it should **not** turn with it. The two flowers make that mistake visible. Each has a coloured heart that stays put, a collar and ten petals that change light. A violet flash launches one pulse and a blue flash the next. The thin turquoise wake is decoration. The white line carries the signal.

Unlike [Starwake](../skills/starwake/SKILL.md), this study asks where an effect goes **after** its birth, not how its trail fades. Unlike [Stillwater](../skills/stillwater/SKILL.md), it cannot compare two poses at a single time offset. Each receiver has its own travel time. Both can agree with the visible wave even if the wave has the wrong origin.

### Three independent questions

1. **Which tap?** In the central stage (columns 550–1369, rows 360–719), isolate the skater's lime, violet or blue jewel and the two permanent hearts by colour. Compare an enclosing circle with an ellipse fitted to each exposed boundary. Require at least 50 visible edge samples per gem, matching centres within 1.4 px and a solid exposed core. The measured flashes must span F14–17 and F134–137, paired one-to-one with the two continuous silver fronts at F14–102 and F134–222. Do not fill a missing view from the drawing.
2. **Where did it travel?** Across the whole image, threshold the decoded greyscale at 232 and fit the outer and inner contours separately. Require one nested pair after excluding specks up to 8 square pixels in contour area. Both edges must be circular to within 3.15 px, their fitted diameters in each ellipse less than 1.5 px apart and their centres less than 0.6 px apart. The measured separation must be strictly between 5.6 and 9.5 px. Average the two fits. The quarter-pixel coordinate and radius offsets account for the twofold drawing grid and its inclusive stroke. Compare with a second circle built from **the measured flash position**, not the insect's subsequent positions. At age `t`, that centre has travelled `t × east_px_per_frame` pixels east and the radius must be `30 + 5t` pixels.
3. **What answered?** For each reed and each circle, subtract the radius from the distance to the observed heart. Require positive separation followed by a single uninterrupted negative interval. The first negative frame is the arrival. Any sample within 0.60 px of zero, a tie, a second crossing or an absent bracket is unknown. Read the bell independently at 300 collar and 30 petal locations per frame. Exclude the silver stripe plus its compression margin (7 px from the centreline). Require over 70% coverage in each set, and unanimous light or dark among the sampled, exposed colours. Compare the **entire** 24-frame response, starting at contact, with both the visible front and the brief. A correct first flash cannot excuse a later gap.

| Absolute error | Pass below | Fail above |
|---|---:|---:|
| Skater path, either heart or wave centre | 0.75 px | 1.25 px |
| Radius | 0.40 px | 0.75 px |
| Growth per frame | 0.35 px | 0.70 px |

The interval between limits, including both boundaries, blocks approval as unknown. A disagreement in arrival frame, order or a single light state is enough to fail.

### Delivery checks

| File | Violet tap at F14 | Blue tap at F134 | Result |
|---|---|---|---|
| Still water | Rose F57, gold F71 | Gold F177, rose F191 | Both responses pass. |
| Follow the skater | Gold F52, rose F84 | Rose F172, gold F204 | **Both orders reversed.** The centre fails on 176 of 178 ring views. Its greatest displacement from the required origin is 146.28 px. |
| Eastward current, 1 px per frame | Gold F62, rose F68 | Gold F170, rose F205 | Both pass under this declaration. Cross-grading in either direction rejects the wrong current. |
| One dark beat | As in still water | As in still water | Only the rose response at F79 fails. Its first and last frames still light correctly. |
| A late opening | As in still water | As in still water | Only the gold response at F177 fails. The ring crosses on time; gold first lights at F178. |

The moving-centre control recalculates both flowers from the **wrong** wave. Its 176 radial steps and all 480 local lamp checks still pass. The two local interventions each change one RGB frame and only one crop in it. The [paired runner](../tools/reedcall_pair.py) checks this against all delivered frame digests and pixel differences.

The corresponding radii in the still and follow files differ by at most **0.042 px**. In the follow file the centre stays within **0.246 px** of the moving jewel. The current changes the first order legitimately. Testing either valid file under the other declaration yields 174 definite centre errors and two boundary readings. The current is not a parameter to fit after the fact.

A second decoder pass checks **1,200 frames** in native YUV. It locates the stationary hearts from first-frame chroma, reads median luma around each collar and extracts the line from a three-by-three bright core. Opposing horizontal and vertical spans give the centre. The areas inside the outer and inner boundaries give two radii, without ellipse fitting. Across 890 ring views, the two methods differ by less than 0.108 px horizontally, 0.117 px vertically and 0.048 px in radius. They agree on all 20 arrivals and 2,400 collar readings. The second read is a cross-check, not a substitute for a missing observation in the main gate.

The 24-picture intervention strip gives one intact pass, five contradictions and 18 unknowns. Covering the tap, copying a heart, adding a nested or overlapping front or losing the distinction between two crossing frames all block approval. Four [single-frame masks in full deliveries](../evidence/reedcall/review.json) also return unknown. An additional x264 veryfast CRF 24 encode loses 190 views in still water and 163 in the eastward current, mostly at the small lime jewel. **Neither transfer is approved.** This conservative contour check is calibrated to the lab master, not a social-media transcode.

### Method and limits

[OpenCV contour hierarchy, enclosing circles and ellipse fits](https://docs.opencv.org/4.13.0/d3/dc0/group__imgproc__shape.html) supply the actual `run` and `verify` measurements. A [SciPy least-squares fit](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.optimize.least_squares.html) ([BSD-3-Clause](https://github.com/scipy/scipy/blob/v1.17.0/LICENSE.txt)) could estimate the radius from points but would need separate evidence of closed edges and a unique pulse. Tested with [opencv-python-headless 4.13.0.92](https://pypi.org/project/opencv-python-headless/4.13.0.92/) ([OpenCV 4.13.0, Apache-2.0](https://github.com/opencv/opencv/blob/4.13.0/LICENSE); MIT packaging scripts and separate component terms, including FFmpeg). No weights, third-party imagery or binary dependencies are redistributed.

Run `python -m lab run reedcall`, `python -m lab verify reedcall`, `python -m lab challenge reedcall` and `python -m tools.reedcall_pair`. The latter writes `east.mp4`, `follow.mp4`, `blink.mp4` and `late.mp4` under `build/reedcall/`. The profile is for this fixed view, known pulse spacing, declared current and palette. It checks marked screen geometry, not real wave propagation, the entire insect's gait, hidden detail or a soundtrack.

## Sunlatch: one reading, two roof heights

[Skill](../skills/sunlatch/SKILL.md) · [Decoded frames](../evidence/sunlatch/sheet.jpg) · [Two visits](../evidence/sunlatch/comparison.jpg) · [Paired readings](../evidence/sunlatch/paired.json) · [Verifier](../lab/cases/sunlatch.py)

At F19, the needle reads about +29° and the glass is down. At F68 it reads about +29° and the glass is up. The missing information is **which stop was passed last**. Between visits the pointer passed gold but never returned past blue. This is hysteresis, not a delayed response to a single threshold.

[Shelfmark](../skills/shelfmark/SKILL.md) checks a click and a pending interval. [Silkmark](../skills/silkmark/SKILL.md) distinguishes a requested initial from an applied one. Neither answers this question by timing the response alone. A midpoint switch and a two-stop latch can use the same twelve-frame lift, agree on every local step from bolt to roof and spend exactly the same time open.

### Measure the cause and both effects

1. **Dial.** Recover one red hub, one blue tip and two separate cyan and gold stops. Each coloured spot needs a solid core, an elliptical contour and a matching component centre. Require a pointer radius of 238 px and stop radii of 306 px, within 1.25 px. Fit the violet inlay between radii 85 and 202; require both endpoints within 2 px of its line and uninterrupted inner samples at 113 distances. The rotating sun can obscure the base of the shaft, so do not extend this test under its teeth. Measure clockwise degrees from vertical with the **observed hub** as origin.
2. **Memory.** Start with an explicitly declared closed rest. Above the higher measured stop, command open. Below the lower one, command closed. Between them, retain the previous command. The alternate `midpoint` brief compares each reading with the mean of the measured stops, without retaining a command. A missing input or a reading within 0.60° of an active boundary makes the result unknown. Never use the glass, green bolt or nominal sinusoid to identify the last excursion.
3. **Bolt.** Locate a single green square with exposed brass shoulders. Its centre must be within 0.9 px on both axes of the closed or open seat, (367, 770) or (565, 770). Compare this reading directly with the command. A wrong bolt cannot redefine the desired roof height.
4. **Glass.** Inspect 680 columns, x = 990 through 1669, for a continuous white lip and a continuous rose sill. Reject broken edges, competing strips or a covered view through the gap. Exclude the row beside each edge and allow a little more red in the next row for subsampled chroma. Take the median clear height and check that the red glass sun has travelled with it. For the expected height, weight the last twelve commands by `3, 6, 9, 12, 15, 18, 18, 15, 12, 9, 6, 3` px. Separately apply those weights to the **visible bolt** to test local coupling. An unresolved bit anywhere in the required window blocks the corresponding prediction.

| Calibrated quantity | Pass below | Fail above |
|---|---:|---:|
| Tip direction vs. the specified sweep, either stop vs. ±30° | 0.30° | 0.60° |
| Hub position or lift error | 0.65 px | 1.25 px |
| Cap ornament relative to the visible gap | 0.85 px | 1.50 px |

The interval between each pair, including its boundaries, is unknown. A mismatch on one exposure blocks approval. The nominal sweep is checked independently and never supplies a missing input.

### Why the shortcut fails

| Decoded change | Preserved | Result |
|---|---|---|
| Midpoint control in the two-stop scene | First and last RGB hashes, all 288 dial crops, the entire histogram of roof heights | Bolt is early at F8–19, F80–91, F152–163 and F224–235. Glass height is wrong on 92 frames. |
| Declare the midpoint rule instead | Same altered pictures | Pass. The original latch now fails the reverse comparison. |
| Borrow the previous cap at F26 | Correct bolt, all 287 other frames | Only 63 px of air, not 81. The glass sun is still correctly attached. |
| Put the bolt back at F52 | Correct roof and dial, all 287 other frames | One wrong bolt. A secondary bolt-to-roof check also disagrees across the following response window. |
| Cover the entire high excursion at F20–67 | Both stops, bolt and roof remain in view | The command remains unknown through F91, even after the needle reappears. Blue resolves it at F92. The first fully known lift is F103. |

Both controllers command open for **144 frames**, including **122 frames** of full lift, and integrate to **18,144 px·frames** of visible height. The [paired runner](../tools/sunlatch_pair.py) renders a fresh midpoint version and copies only its two output regions into the original for the differing intervals. It verifies both the direct render and the replacement under the alternate brief. A second read of the two main deliveries and two isolated faults uses native YUV, chroma centroids, white-line luma, sill chroma and seat brightness. It compares the last qualifying high and low indices, rather than propagating the previous bit. This read is a cross-check, not a fallback for missing evidence.

The independent readers agree on all 1,152 bolt states and gap heights. Their pointer readings differ by less than 0.068°. A separate 25-picture H.264 strip yields one intact pass, five contradictions and 19 unknowns. Covering just the lower stop at F80 leaves the command unresolved through F91. Covering the sill at F68 instead obscures a single gap without losing any dial history. The [unit tests](../tests/test_sunlatch.py) compare 4,096 partial input sequences with the set of commands each sequence permits.

### Every possible contiguous outage

The [review](../evidence/sunlatch/review.json) also records a sweep on the decoded input observations. This is a **history test**, not 83,232 new encodes. For each law, remove the needle for each inclusive interval `[a, z]` in the 288-frame input. Keep the observed stops. Of the 41,616 intervals, 41,328 end before the last frame. On that first visible sample back, the two-stop command is still unknown in **12,240** cases. In **1,142** of those, there is no later decisive excursion before the end. The midpoint rule resolves on the first returning sample in all 41,328 cases. A correct measurement of the roof cannot shorten either interval.

To reproduce the check, call `history` in [the verifier](../lab/cases/sunlatch.py) with tuples `(needle, lower, upper)` from the measured master. Replace just the first element by `None` in the interval. For the two-stop law, the independent reset windows are F20–67, F92–139, F164–211 and F236–283. Let `e` be the first sample **after** z in those windows, or 288 if absent. For midpoint, use `e = z + 1`. Require unknown commands on exactly `[a, e)` and unknown expected heights on `[a, min(288, e + 11))`. The interval digests hash the rows `(a, z, e, min(288, e + 11))` in ascending start then end order as four little-endian signed 16-bit integers each.

An extra x264 veryfast CRF 24 encode makes at least one required observation unreadable on 70 two-stop and 143 switch frames. The opening alone is unreadable on 62 and 141 frames, respectively. Neither transfer earns approval. These are missing measurements, not proof of wrong roof motion.

### Method and limits

[OpenCV component statistics, fitted ellipses and line fitting](https://docs.opencv.org/4.13.0/d3/dc0/group__imgproc__shape.html) are in the decoded verification path. [SciPy component labelling](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.ndimage.label.html) ([BSD-3-Clause](https://github.com/scipy/scipy/blob/v1.17.0/LICENSE.txt)) can count marks but does not itself check the straight inlay or fit the circular faces. Tested with [opencv-python-headless 4.13.0.92](https://pypi.org/project/opencv-python-headless/4.13.0.92/) ([OpenCV 4.13.0, Apache-2.0](https://github.com/opencv/opencv/blob/4.13.0/LICENSE); MIT packaging scripts, separate third-party terms including FFmpeg). No wheels, weights or external art are redistributed.

Run `python -m lab run sunlatch`, `python -m lab verify sunlatch`, `python -m lab challenge sunlatch` and `python -m tools.sunlatch_pair`. Compare `switch.mp4`, `lag.mp4` and `bolt.mp4` under `build/sunlatch/`. The method checks visible, sampled geometry on this fixed palette and view. It does not infer events between exposures, gas flow, actual mechanism behaviour, greenhouse safety or the quality of an entire film.

## Honeyfall: what is still in the air?

[Skill](../skills/honeyfall/SKILL.md) · [Two lamps at the same instant](../evidence/honeyfall/comparison.jpg) · [Decoded profile](../lab/cases/honeyfall.py) · [Control results](../evidence/honeyfall/paired.json)

At F65 the top lamp has already given up three portions. The bottom lamp should show **none of that increase**. The three pearls between the mouths still contain it. In the altered file the lower lamp is 31,200 square pixels fuller at this instant. Compare their opening and closing pictures instead and the two files are indistinguishable.

### Account for unequal portions

1. Read the two 400 × 320 windows separately. Require one bottom-connected amber area per window, with 400 uninterrupted columns, a continuous rippling surface and exposed blue glass above. Measure the area of each component, not the level at a convenient point. Reject cuts, holes and unsupported colours. Allow up to six stray non-glass pixels outside the two-row surface fringe.
2. Check both mint lips. Between them, find connected amber components in the central 292 × 640 lane. Ignore colour flecks up to 16 pixels, not arbitrary small objects. A detached white star is not amber. Require a unique size, a complete near-circular rim and a bright interior. Count the pixels enclosed by each observed contour, including its reflections. Do **not** use a fitted circle as replacement material behind a cover.
3. The three classes are 5,600, 10,400 and 15,200 px². Allow less than 75 px² deviation to identify a class. At most one of each class can be in flight. Read contiguous runs by size. Check a departure under the top lip and a last observation just above the lower lip. The first absent exposure after that is the arrival. A missing middle picture is not two successful trips. Grade the nine release cues, their order, duration and curved paths separately. The analytic path is evaluated on each **measured** clock; it does not locate missing pearls.
4. Add both measured lamp areas and the actual contour areas in every complete picture. The budget is 128,000 px². Compare each lamp's change with the measured area that just appeared or disappeared. Check both running balances against the nominal portions of the observed trips as well. This catches mistakes that cancel in the total. If a track is unresolved, block the result; never balance the books with an expected but unseen pearl.

| Absolute residual | Pass below | Fail above | Worst in the original |
|---|---:|---:|---:|
| Both lamps plus flight, px² | 155 | 255 | 73 |
| Individual lamp, px² | 24 | 60 | 5 |
| Change at release or arrival, px² | 80 | 140 | 24 |
| Position of an individual centre, px | 1.10 | 1.80 | 0.748 |

Values from the first boundary through the second, including both ends, are **unknown**. The limits apply to these colours, windows, sizes and camera. They leave room for the decoded boundary error while blocking even one missing 400-pixel row. The flight duration is exact, not a range.

### What the controls separate

| Delivered pictures | What is preserved | Result |
|---|---|---|
| Original, 48 airborne pictures per pearl | Nine trips and 432 separate observations | Pass. The first landing is F68. |
| Faster, 32 per pearl | Same releases, portions and endpoints of each arc | Pass under its declared brief. First landing F52. Swapping briefs rejects all nine durations both ways. |
| Credit on release, not arrival | All 288 RGB hashes outside the receiving window, including every drop. Both full endpoint hashes. | Extra inventory F20–263. The largest excess is 31,164 px² at F67. |
| Borrow the previous receiver at F89 | Other 287 RGB pictures and the entire flight | Missing 5,614 px² at F89. The landing check flags F89 and the catch-up at F90. |

[The paired runner](../tools/honeyfall_pair.py) checks all four files again in native luma. Counting bright pixels in each window and in vertically separated runs is independent of the RGB colour key and ellipse fitting. The two reads agree on the size classes of all 1,584 individual observations. Chamber counts differ by at most 5 px², drop areas by at most 123 px². This coarser cross-check finds the same two large defects at a 1,000 px² threshold. It is not a substitute for the stricter gate.

An additional 21-picture H.264 strip changes F65 one property at a time. Two pictures pass, including a loose white glint. A missing row, a shifted pearl, two exchanged sizes and two compensating lamp errors are rejected. The last two preserve the total. Fifteen views are unknown, including merged drops, clips and covered mouths. The [tests](../tests/test_honeyfall.py) also remove each of the 720 individual observations of the two **analytical** flights in turn. All 720 absences block approval. These are not 720 separate encoded deliveries.

The [review](../evidence/honeyfall/review.json) records a separate visibility sweep on the **decoded RGB** of the two valid files. All 3,024 individual occlusions return unknown. To reproduce it, read both files with `frames` in the paired runner. Keep the original profile observations. In each picture, apply one black rectangle to a fresh copy and replace only that row with `measure` before calling `outcome`:

- Visit airborne drops in top-to-bottom order. For each, centre a square at the rounded measured centre. Use half-width `ceil(sqrt(400 * size / pi)) + 4`, including both ends. This yields 432 and 288 separate trials.
- Then test 12 × 6 px blocks at these top left coordinates, one per trial: outlet (517,632), inlet (517,1282), donor (544,525), receiver (544,1670). This adds 1,152 trials per file.
- For the per-file digest, concatenate UTF-8 lines in frame and test order: `frame label x y width height outcome`, single spaces, LF after every line. The airborne label is `drop`. The sweep modifies pixels in memory, not 3,024 re-encoded files.

A second x264 veryfast CRF 24 encode loses direct observations on 85 frames in the original and 19 in the fast version. Neither copy is approved. Lost detail is not evidence of wrong timing.

### Method and scope

[OpenCV component statistics, external contours and ellipse fitting](https://docs.opencv.org/4.13.0/d3/dc0/group__imgproc__shape.html) are in the normal decoded path. [SciPy labelling](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.ndimage.label.html) ([BSD-3-Clause](https://github.com/scipy/scipy/blob/v1.17.0/LICENSE.txt)) could identify connected regions but does not itself fit a rim or extract its exterior. Tested with [opencv-python-headless 4.13.0.92](https://pypi.org/project/opencv-python-headless/4.13.0.92/) and [OpenCV 4.13.0, Apache-2.0](https://github.com/opencv/opencv/blob/4.13.0/LICENSE). The packaging scripts are MIT; additional components such as FFmpeg have separate terms. No wheels, weights, fonts or third-party artwork are distributed here.

Run `python -m lab run honeyfall`, `python -m lab verify honeyfall`, `python -m lab challenge honeyfall` and `python -m tools.honeyfall_pair`. Inspect `early.mp4`, `miss.mp4` and `fast.mp4` in `build/honeyfall/`. Only the two illustrated windows, mouth bands and central flight lane are graded. The ornamental moths and foliage are not tracked. This is an area convention for discrete exposures, not a model of liquids, real volume, forces or hidden motion.

## Silverloop: zero turns, two routes

[Skill](../skills/silverloop/SKILL.md) · [Second visit and local slip](../evidence/silverloop/comparison.jpg) · [Decoded profile](../lab/cases/silverloop.py) · [Measured permutations](../evidence/silverloop/paired.json)

At F110 the shuttle should be outside the jade button, heading down. In the other cut it is outside the rose button, also heading down. Both journeys start and finish at the same notch. Each visits both buttons once clockwise and once counterclockwise. Counting turns loses the distinction.

### Separate three questions

1. **Which route remains after undoing adjacent moves?** Measure the rose and jade pins and the gold tip independently in every picture. Draw a horizontal ray left from rose (A) and right from jade (B). Intersect successive tip chords with those rays, not with their entire supporting lines. Screen y increases down, so an upward crossing on the left and a downward one on the right are clockwise. Use upper case for clockwise and lower case for its reverse. Cancel a letter only against its immediate inverse, repeating as needed. `ABab` survives. `AaBb` and `ABba` both become empty. Do not sort the letters, or cancel across the start and end of a based path.
2. **Which visits were requested?** Reducing a path deliberately forgets retracing. The undo brief requires `AaBb`, not just an empty result. There must be one crossing per 73-step visit. Require each chord intersection within 0.10 frame of F36.5, F109.5, F182.5 and F255.5, respectively. These fractional times refer to straight interpolation, not a subframe observation.
3. **Did the tip keep time locally?** For each visit use the **observed** letter to choose centre and direction. From the measured midpoint rotate the radius through a fraction `3u² − 2u³` of a turn, with u the fraction of the 73 steps elapsed. Compare both coordinates of every decoded tip to this clock. Positional error below 1.5 px passes, above 2.5 px fails. The closed band between is unknown. A good clock can still trace the wrong route.

The reduction adapts the directed ray method in [Bhattacharya et al., p. 8](https://www.lehigh.edu/~sub216/local-files/homotopy_caging2_0849f.pdf#page=8) to this pair of disjoint, outward-pointing cuts. It applies to the planar path of a point around fixed centres. It says nothing about material left behind, over-under crossings, knot type or a shuttle passing over a button in depth.

### What makes a crossing readable?

- Use full-picture colour masks. A 3 × 3 opening locates the candidate box, not the position. Recover the original component, check area, rim radii and solid interior, and fit its centre. An unreadable disc, a second distinct disc or a mismatched button identity blocks the shot. The profile is calibrated on decoded BT.709 H.264, not on the pre-codec paint.
- Every button centre must be under 0.8 px from its fixed location. Use the time average of those observed centres as the pair of ray origins. Both endpoints must be under 1.5 px from their midpoint. Reject as unknown any sample at most 205 px from either centre or within 4 px of an outward ray. The latter excludes a sample on the line even when a tie-breaking convention could force an answer.
- The brief assumes a continuous tip path at most 2,880 px/s, hence at most 48 px in a 60 Hz interval. Reserve 2 px for endpoint uncertainty: a measured step of 46 px or more is unknown. The authored cubic has peak speed `3π × 340 / 73`, about 43.90 px per frame. The measured step is **not** an upper bound on hidden travel. A speed limit cannot be proved from samples.
- Under that external bound the unknown curve during a step and the measured chord lie in a common small disc about the starting sample, well clear of both pins. Connecting the two endpoints to home also stays clear. Straightening such a step cannot add a loop around either pin. Reversals across a ray between exposures can still cancel. The gate reads the sampled crossing history; it does not certify exact continuous crossing counts. With no justified bound, the intended result is unknown.

### Decoded tests

| Delivery | Crossing sequence | What the test distinguishes |
|---|---|---|
| Original | ABab | Correct interleave. Peak position error 0.64414 px, largest step 44.13866 px, nearest pin 339.55977 px. |
| Separately rendered undo | AaBb | Passes its own brief. Switching briefs fails both ways. |
| Exchange the middle visits | AaBb | Fails the original pattern but passes the undo brief. All four intersection times remain on cue. |
| Exchange the last visits | ABba | Empty after reduction, but fails the requested undo order. |
| Exchange only F79 and F80 | ABab | Correct pattern and cues. Two positions fail, with a peak error of 14.36 px. |

[The paired runner](../tools/silverloop_pair.py) compares the SHA-256 of every full RGB frame against its remapped original. Each edit is an exact permutation of the 293 pictures. Each keeps both endpoint hashes. For a second measurement it finds the three colour centres directly on the native half-resolution Cb and Cr planes, unwraps the two polar angles and differences them across each visit. This uses neither fitted ellipses nor ray intersections. Both methods read the same four signed visits in each of the five files. Across 4,395 centre comparisons the greatest disagreement is 0.263978 px. At F110 the measured tip is at (1639.35, 561.71) in the original and (280.24, 561.70) after the exchange. Even the direction of vertical travel agrees. The button does not.

An extra H.264 strip tests 17 substitutions at F37, one at a time. The original and an unrelated glint pass. A radial displacement fails only at F37. The other 14 pictures are unknown, including a duplicate, a hidden centre, a near hit and a tip on the cut. Swapping the two pin patches makes the jade observation unreliable before the fixed-location check. In a separate x264 veryfast CRF 24 re-encode the tip cannot be read reliably on 195 original and 178 undo frames. Neither copy gets approval. This is loss of evidence, not a detected change of route.

The [review](../evidence/silverloop/review.json) includes an in-memory visibility sweep, separate from those encodes. In each decoded RGB picture of both valid renders, take the measured rose, jade and tip in that order. For one centre at a time, round x and y, set the 11 × 11 square centred there to black and call `centre` for that key only. Restore the pixels before testing the next key. All 1,758 readings are missing. The per-file digest hashes UTF-8 lines `frame key x y unknown` with single spaces and a final LF on every line, in ascending frame order.

The [regressions](../tests/test_silverloop.py) also exercise every permutation of the four balanced visits: 16 of 24 reduce to empty, but only one meets the undo brief. They compare stack reduction with repeated adjacent deletion on all 5,461 words through length six. These are symbolic and analytic controls, not additional renders.

### Method and limits

[OpenCV component statistics, contours and ellipse fitting](https://docs.opencv.org/4.13.0/d3/dc0/group__imgproc__shape.html) are required by the decoded verifier. [SciPy labelling](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.ndimage.label.html) ([BSD-3-Clause](https://github.com/scipy/scipy/blob/v1.17.0/LICENSE.txt)) could isolate colour regions but would need a separate rim check and geometric fit. The tested [headless wheel 4.13.0.92](https://pypi.org/project/opencv-python-headless/4.13.0.92/) uses [OpenCV 4.13.0, Apache-2.0](https://github.com/opencv/opencv/blob/4.13.0/LICENSE). The packaging scripts are MIT; third-party components including FFmpeg have separate terms. No external art, wheels or models are bundled.

Run `python -m lab run silverloop`, `python -m lab verify silverloop`, `python -m lab challenge silverloop` and `python -m tools.silverloop_pair`. Compare `undo.mp4`, `exchange.mp4`, `nested.mp4` and `slip.mp4` in `build/silverloop/`. The gold tip is the only moving landmark graded here. The silver prongs, decorative stars and fading trail are not measured as independent bodies.

## Oakstep: which shoe carries the load?

[Skill](../skills/oakstep/SKILL.md) · [Decoded comparison](../evidence/oakstep/comparison.jpg) · [Measurements](../evidence/oakstep/paired.json) · [Profile](../lab/cases/oakstep.py)

At F115 the right shoe is **124 px clear of the platform**. Its mass still counts. Its footprint does not. Exchanging the two seals puts the projected centre between the shoes, where a test that used both footprints would accept it.

### Define the toy before seeing the result

The illustration is a fixed, orthographic elevation. The camera looks squarely at the plane of motion. Coordinates are pixel centres, x increasing rightwards. Use a uniform downward field, locked links during holds, level full-width soles and upward contact reactions only. These are assumptions about a drawing. They are not measurements of physical forces.

| Part | Assigned mass units | Horizontal position read from the picture |
|---|---:|---|
| Head | 2 | Cap pin |
| Torso | 4 | Mean of both shoulder and both hip pins |
| Four arm segments | 0.5 each | Midpoint of each adjacent pair of joints |
| Four leg segments | 1 each | Midpoint of each adjacent pair of joints |
| Two shoes | 1 each | Centre of each cyan sole, whether down or raised |
| Ruby and iris cases | 5 and 1 | Centres of the two gold frames, assigned by the seals |

The [centre of mass](https://openstax.org/books/university-physics-volume-1/pages/9-6-center-of-mass) is `sum(mass × x) / 20`. For [static equilibrium](https://openstax.org/books/university-physics-volume-1/pages/12-1-conditions-for-static-equilibrium), the forces and moments must balance. In this model the line of the resultant upward reaction must lie between the extreme contact pixels. If the loaded centre is outside them, no combination of nonnegative reactions there can balance it. This is a necessary check, not proof of stability.

### Read the decoded picture

- Find the cap pin and twelve pivots from their enamel shapes and intact centres. Associate the ankles with the observed soles and the hips with the measured shoulders. Check the articulated lengths against 150 px for each arm segment and 134 px for each leg segment, and the torso against its fixed dimensions. Allow 1 px. Sample nine points from 40% to 56% of the length of **each** wooden link, away from crossing handles. A valid pair of pins does not excuse a missing shaft.
- Read the two gold case rims and four handle ends separately. Require continuous bands along the straight sections, handle registration within 2.25 px of the wrists, and each seal within 2 px of its measured case centre. Check both its colour and its cream dots. The west manifest puts the heavy case on the left. East changes the load, lean, arm heights and supporting shoe. Never choose a manifest from the video.
- Read both cyan soles, including interior fill, bottom-row coverage and their offsets from the ankles (1.8 px limit). Find the blue platform edge along the entire width. During holds only, zero empty rows means contact, eight or more means clear. Anything in between, penetration, no support, a hidden part or an unreliable observation blocks approval. Use the outermost pixels of the **contacting** soles. Compute the smaller signed distance to those two extremes. More than 5 px inside passes; more than 5 px outside fails; the closed interval from −5 to +5 px is unknown.
- Require each observed coordinate to span at most 1.25 px within each stationary hold. Grade both feet down at F0–23 and F211–239, one foot at F82–149. That is **121 of 240** frames. Exclude F24–81 and F150–210 from static grading. Both valid renders have small, ambiguous transition gaps at F41–44 and F186–189. Still check geometry, identity and a 5.5 px per-frame step bound for the pins and case centres throughout the shot. The moving train does not count as body motion.

### Try the controls

| Decoded picture | Result |
|---|---|
| West, F115 | Centre 854.18, support [776, 919]. Inside by 64.82 px. |
| Only exchange the seals, F113–117 | At F115 the centre is 996.58, **77.58 px outside**. Both the load and support checks fail on all five frames. |
| East, F115 | Centre 1065.12, support [1000, 1143]. Inside by 65.12 px. Both valid plans fail the other manifest. |
| Exchange the seals only at F11 | Centre 1030.98, support [776, 1143]. Wrong load, but inside by 112.02 px. |
| Shift only the left elbow patch at F115 | The same loads, soles and other twelve pins remain. A link misses its length by 8.16 px on one frame. |

[The paired runner](../tools/oakstep_pair.py) compares the full decoded geometry on each of the two seal edits against the original. It also compares RGB hashes outside the two 96 px squares plus a two-pixel perimeter on edited frames. Every other picture must be identical. A separate calculation counts bright dots without the colour keys. With those loads, distribute the segment masses onto their endpoints in quarter units and sum signed moments about each support edge. Divide the smaller moment by total mass. All 605 readings across the five files agree with the direct margin to within 0.000000001 px. The two calculations share decoded geometry. This is a consistency check, not a second pose detector.

A 27-picture H.264 diagnostic strip supplies individual substitutions at F115. It tests the unchanged picture, missing or duplicate details, a shifted hold and uncertain contact. Three more stance probes in the same strip use **individually** re-posed legs, not replacement animations. Moving the supporting ankle to x = 924, 936 and 948 gives margins of +10.39, +0.08 and −10.04 px. Their spatial results are inside, unknown and outside, respectively. No one-frame probe can establish a steady hold on its own.

The [review](../evidence/oakstep/review.json) records an additional in-memory occlusion sweep. In both decoded renders, test one feature at a time and restore it before the next. In each frame, in order:

1. Visit each pin in profile order. Blank an 11 × 11 square in the pin mask at its rounded centroid and recheck all the inlays.
2. In RGB, blank an 11 × 11 square at the midpoint of each link, in shoulder, elbow, hip and knee order per side, left side first. Recheck the shafts.
3. Cover 13 × 13 pixels 21 rows below each handle tip, left to right. Check the hardware. Cover 11 × 11 at each case centre and test that seal. Cover 9 × 9 at each sole midpoint seven rows above its bottom and check the shoes.

Round coordinates to the nearest integer, ties to even. The per-render digest hashes lines `frame key x y unknown` with LF endings and single spaces. Keys are `pivot`, `shaft`, `grip`, `seal` and `sole`. All 13,920 individual probes withheld the affected reading. These are component checks on decoded pixels, not extra encodes.

### Method and limits

[OpenCV contours and connected-component statistics](https://docs.opencv.org/4.13.0/d3/dc0/group__imgproc__shape.html) supply part counts, bounding boxes, areas and centroids in the actual decoded verifier. [SciPy label](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.ndimage.label.html) ([BSD-3-Clause](https://github.com/scipy/scipy/blob/v1.17.0/LICENSE.txt)) can identify connected regions; OpenCV also handles the outline and colour operations in the existing environment. A human landmark model would not identify a toy's cap, case emblems, arm links and sole edges. The verifier requires the [headless wheel 4.13.0.92](https://pypi.org/project/opencv-python-headless/4.13.0.92/) with [OpenCV 4.13.0, Apache-2.0](https://github.com/opencv/opencv/blob/4.13.0/LICENSE). The packaging scripts are MIT. Third-party components including FFmpeg retain separate terms. No external artwork, model or wheel is bundled.

Run `python -m lab run oakstep`, `python -m lab verify oakstep`, `python -m lab challenge oakstep` and `python -m tools.oakstep_pair`. Inspect the comparison and the five local files in `build/oakstep/`. These checks apply to this palette, camera, visibility and load model. They do not verify actual mass, grip force, every painted pixel, unsampled motion, inertia, depth, contact pressure or real-world safety.

As a transfer check, x264 veryfast CRF 24 re-encodes lose at least one required reading on 127 west, 184 east and 133 exchanged frames. All three are unknown, not approved and not diagnosed as a change in balance. Use the calibrated master for the comparison.
