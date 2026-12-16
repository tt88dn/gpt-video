# A planted foot does not validate a pose

[Original vs revised](../evidence/sunstride/revision.jpg) · [Deliberate error vs revised](../evidence/sunstride/control.jpg) · [Run the skill](../skills/sunstride/SKILL.md)

Choose the test by the kind of evidence the shot contains. An animated rig gives access to both sides of the body before occlusion. A filmed person does not. Neither path identifies a universal "correct" human posture, assesses health or recommends a running technique.

## Sunstride: tracked illustration

`python -m lab run sunstride` now requires **both body and contact**. It runs with the normal lab dependencies, without a network, human detector or weights.

1. **Reference.** A 48-frame guide drives the timing of pelvic rise, shoulder turn, arm swing and leg drive. The artist controls proportions, rib-cage offset, forearm fold, leg reach, foot return, costume and silhouettes. [The rig check](../lab/posture/guide.py) sees both arms and legs. It rejects a reflected knee, incorrect lengths or joint directions outside this shot's blocking. This is a construction check on a shared timing guide, not independent proof of visual quality.
2. **Output.** [The decoded profile](../lab/posture/drawn.py) never imports the artist. It finds the earbud, visor, near shoulder, elbow, watch, belt and knee in the RGB decode. It recovers the near ankle from the positions of two shoe pads. It removes the camera move, checks the torso against the belt, the head against the chest and the arm segments against their phase. Separate thigh and knee-flexion key poses constrain leg motion. A single out-of-limit frame fails; an absent or ambiguous expected mark is an observation failure, not a predicted point.
3. **Visibility.** Far-arm and far-knee patches are required only in predeclared windows. Around overlaps the proof counts the withheld observations explicitly. The far wrist and hidden anatomy are rig-only. Changes to clipping, camera angle, outfit, palette or layout require reblocking and new evidence.
4. **Contact.** The support test still compares the projected toe pivot with the scrolling lane. Flight measures clearance instead. To test contact alone, `python -m lab.posture.slide` checks the clean build, then pushes a planted shoe sideways and requires the specific nine-frame failure.
5. **Counterexample.** The normal encoded challenge uses a lossless re-encode of the decoded YUV after shearing the upper image at F146–154. In this build, decoded RGB rows 580–1079, including both shoes and the track, were identical on all 360 frames. At F150 the toe error was 0.143 px in both files, but torso deviation from the guide rose from 0.09° to 11.69°. Run `python -m lab.posture.compare` to reproduce the paired decode. The [recorded measurements](../evidence/sunstride/posture.json) distinguish this synthetic fault from the [actual earlier release](https://github.com/tt88dn/gpt-video/tree/c7fc358e6f840cbaac29b00a9685f5f1e86db3ad/evidence/sunstride), which measured contact, not body pose.

## Rebuild the open motion guide

The only imported motion data is a reduction of **Run_jog_forwards** from [Quaternius' Universal Animation Library](https://quaternius.com/packs/universalanimationlibrary.html), retargeted and exported by [KinemIQ](https://github.com/Kinemiq/free-game-animations/tree/647fcdbad15e19de4b05c384896deeae81061f83). The [v1.0 release](https://github.com/Kinemiq/free-game-animations/releases/tag/v1.0), bundled README and [license](https://github.com/Kinemiq/free-game-animations/blob/647fcdbad15e19de4b05c384896deeae81061f83/LICENSE) identify this pack as [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). This is an animation reference, not a measured human-motion study. No mesh or GLB is bundled. The license statement does not apply to other packs.

To reproduce the reduction, obtain `KinemIQ_Free_Animations_CC0_GLB.zip` from the release. Its SHA-256 is `64ca5ab4a92c9da079c5e88ca509391b0a58a24ccf2a1307b16e2f0fc6b23ffc`. The [reducer](../tools/reduce_jog.py) also checks the exact extracted GLB's SHA-256 before parsing.

```sh
unzip -p KinemIQ_Free_Animations_CC0_GLB.zip GLB/Run_jog_forwards.glb > Run_jog_forwards.glb
python tools/reduce_jog.py Run_jog_forwards.glb > reproduced.json
cmp reproduced.json lab/posture/jog.json
```

The reducer evaluates the transform hierarchy at 27 source keys. It discards the closing key, keeps harmonics 2 and 4 for vertical pelvic travel, and 1 and 3 for right-minus-left depth at the upper arms, lower arms and calves. The four signed channels are normalized and evaluated at 48 target phases, starting a half-cycle into the recording. This retimes a reference. It does not claim that the source was captured at 60 fps. The renderer computes each target pose at 60 Hz.

## Single-person footage

This **optional separate CLI** uses [Google AI Edge MediaPipe](https://github.com/google-ai-edge/mediapipe) and the [Pose Landmarker Python VIDEO API](https://ai.google.dev/edge/mediapipe/solutions/vision/pose_landmarker/python). [MMPose / RTMPose](https://github.com/open-mmlab/mmpose) was also considered, not installed or benchmarked. Its configurations and checkpoints are not interchangeable with the MediaPipe landmark layout. Source-code licenses do not automatically license model weights, training sets or footage.

Use your own authorized, upright, square-pixel, constant-resolution video of **one person in one shot**. Obtain a [Lite float16 v1 model](https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_lite/float16/1/pose_landmarker_lite.task) under its applicable terms. The tool checks SHA-256 `59929e1d1ee95287735ddd833b19cf4ac46d29bc7afddbbf6753c459690d574a` before loading it. It never fetches models, uploads frames or installs packages. Use a separate environment: the tested detector needs NumPy 1.x, while rendering uses NumPy 2.x.

```sh
python3.12 -m venv ../pose-env
../pose-env/bin/python -m pip install --only-binary=:all: -r lab/posture/requirements.txt
../pose-env/bin/python -m lab.posture shot.mp4 --model pose_landmarker_lite.task > report.json
```

To screen only the first N decoded frames, append `--frames N` before the redirect. Split cuts into separate shots before analysis. FFprobe supplies presentation timestamps. Synchronous VIDEO mode uses monotonically increasing milliseconds. The detector may return two candidates so it can flag an ambiguous frame. The screen uses 17 of the 33 landmarks, projected into pixel coordinates and normalized to torso length. The [code](../lab/posture/human.py) checks simultaneous three-point angles and tracks head, trunk, shoulder and pelvis directions. Missing segments do not count towards coverage.

| Exit | Report | Meaning |
|---|---|---|
| 0 | NO_FLAGS | No configured continuity flag. A human still needs to inspect the shot. A steady but poorly posed subject may have no jumps. |
| 1 | REVIEW | Inspect the listed inclusive, zero-based frame ranges for movement or visibility flags. |
| 1 | INSUFFICIENT_EVIDENCE | Fewer than 90% fully observed frames or no contiguous torso triplet. Do not treat as approval. |
| 2 | UNAVAILABLE | Missing or unexpected model, unsupported setup or invalid input. No valid result. |

Treat a crash, missing JSON or any other error as **no result**. Project thresholds are not model guarantees: both visibility and presence must reach 0.60, torso length must reach 20 pixels, and a joint step over 0.28 torso lengths, a midpoint residual over 0.08, or an angle step over 32° flags review. These are per-frame screening values; calibrate for other frame rates, perspective and motion. The tool does not establish identity across cuts or recover hidden anatomy.

### Reproduce the detector smoke test

The [Google sample image](https://storage.googleapis.com/mediapipe-assets/pose.jpg), model and test MP4s are **not distributed here**. With authorized local inputs `pose.jpg` and `pose_landmarker_lite.task`, the following steps reproduce the test. The deliberate gap is expected to return exit 1.

```sh
ffmpeg -v error -loop 1 -framerate 60 -i pose.jpg -filter_threads 2 -vf 'scale=1618:1080,pad=1920:1080:151:0,setsar=1' -frames:v 24 -c:v libx264 -crf 16 -threads 3 -pix_fmt yuv420p sample.mp4
ffmpeg -v error -i sample.mp4 -vf "drawbox=x=0:y=0:w=iw:h=ih:t=fill:color=black:enable='between(n,8,14)'" -c:v libx264 -crf 16 -threads 3 mask.mp4
../pose-env/bin/python -m lab.posture sample.mp4 --model pose_landmarker_lite.task
../pose-env/bin/python -m lab.posture mask.mp4 --model pose_landmarker_lite.task
```

The static sample tests integration, not accuracy on moving people. The [smoke report](../evidence/sunstride/human-screen.json) records the 24/24 intact result, 17/24 masked result and exact missing range. On the first 48 frames of **both** Sunstride versions, the model did not provide a confident far elbow or wrist. Neither drawing received a human-detector pass. The stylized test uses the rig and visible apparel instead.

## Encore: a target for one beat

[Stage study](../skills/encore/SKILL.md) · [Decoded comparison](../evidence/encore/comparison.jpg) · [Paired results](../evidence/encore/paired.json)

A motion can be perfectly gradual and still miss a director's instruction. In this shot the dancer returns to centre as a star passes overhead. **Upright is the choice for that beat, not a general rule.** An earlier tilt and the closing bow are outside the target window. Camera roll, foreshortening and viewpoint can change an apparent direction; choose a new reference for a new shot.

Run `python -m lab run encore`, then `python -m lab.posture.encore`. The second command writes `build/encore/comparison.jpg` and prints the paired JSON. It decodes the mint brooch and blue buckle, not the scene's animation keys. The line from buckle to brooch is a visual proxy for the trunk, not a reconstructed spine. The two anchors must be individually observable; ambiguous, clipped or missing details stop the check. The original had 240 observed pairs and 239 continuous intervals.

| Decoded input | Required F120–149, inclusive | Result |
|---|---|---|
| Original | 0° ±3° | 30/30 matches. Peak error 0.0218°. |
| Smooth perturbation of delivery file | 0° ±3° | 30/30 misses. Largest frame step only 0.53905°. |
| **Same perturbed file**, second brief | +15° ±3° | 30/30 matches. Peak error 0.033°. |

The synthetic control rotates the upper figure about the buckle by 0.5° per frame from F90 to F120. It holds to F149 and unwinds by F179. The measured change differed from the intended envelope by at most 0.039°. The largest change in the unit torso vector was 0.009408 and the largest midpoint residual was 0.004704. The stage checks those separately from direction (limits: 1° per step, 0.02 vector step and 0.012 midpoint residual). The decoded lower image, rows 640–1079, was byte-identical in both files throughout. An independent **new render** using the edited +15° brief also passed. That render is distinct from checking the same perturbed file twice.

### Reuse with scene observations

Pass a full sequence of directions in degrees clockwise from screen up to [the optional phase evaluator](../lab/posture/target.py). Use one item per frame, including `None` when a required point is hidden, cropped, uncertain or ambiguous. Do not fill gaps with expected positions. Targets use the shortest circular distance. The exact tolerance boundary is accepted. Only the requested zero-based, inclusive interval is judged.

```python
from lab.posture.target import evaluate

phase = dict(first=1, last=3, angle_deg=15, tolerance_deg=3)
assert evaluate([0, 14, 15, 16, 0], phase)["status"] == "MATCH"
assert evaluate([0, 14, None, 16, 0], phase)["status"] == "UNKNOWN"
assert evaluate([0, 14, 10, 16, 0], phase)["missed_frames"] == [2]
```

A known miss remains a miss even if other frames are unknown. Both lists remain visible. A match requires every target sample; a shot average cannot excuse even one miss. These checks do not prove arm positions, intent, anatomy, physical balance or health.

### Opt in on a human shot

Use the **same isolated MediaPipe environment and local model** as [the continuity screen](#single-person-footage). The original CLI retains its continuity-only behaviour. The following extension uses the midpoint between the two hips and the midpoint between the two shoulders. Mark any **known** torso occlusion with `--hidden FIRST LAST` (repeatable). This withholds those anchors even if the model predicts them confidently.

```sh
../pose-env/bin/python -m lab.posture.hold shot.mp4 --model pose_landmarker_lite.task --phase 120 149 --angle 15 --tolerance 3
```

Pick these arguments **before** checking the shot. The new `hold` section and existing `continuity` section report independently. A missing person, multiple candidates, any absent or low-confidence shoulder or hip, or a degenerate trunk yields an unknown observation. A hold cannot override a continuity flag. Exit 0 requires both a complete match and no continuity flags; exit 1 means review or insufficient evidence; exit 2 means unavailable or invalid input. Never interpret a missing report as a pass.

[Adapter smoke evidence](../evidence/encore/human-smoke.json) uses the exact 24-frame repeated still and blanked copy [above](#reproduce-the-detector-smoke-test), **not moving-person validation**. Repeat with `--phase 0 23 --angle 0 --tolerance 3` on the intact sample (24 matches), then change only `--angle` to 15 (24 misses despite no continuity flags). Back at 0°, append `--hidden 9 10` (two unknowns), or use the blanked file without that option (seven unknowns at F8–14). Omitting the model file on disk returns unavailable. The test suite also exercises a synthetic 0.5°-per-frame landmark sequence. No detector is used to approve the illustration.

## Fireside: a pose is not a grip

[Handoff skill](../skills/fireside/SKILL.md) · [Decoded sequence](../evidence/fireside/sheet.jpg) · [Paired results](../evidence/fireside/paired.json)

Keep three questions separate. Do both drawn arms keep their shape? Does each visible mitten meet its own side of the tray? Is it supposed to be touching **now**? A pose screen cannot answer the last two.

In this illustration the near shoulder and elbow each have an embroidered patch. The near wrist sits at a fixed offset from the measured palm. Those points define two projected sleeve lengths per character. A separate test reads the snowflake on the cup, the red tray lip and the two mitten silhouettes. It compares each active palm with the lip at 41 adjacent columns, then checks its lateral offset from the tray centre. The yellow palm supports the tray at F0–176 and the lilac one at F124–299. They carry it **108 px together**, not just for an instant at rest.

| F146–153 control | Arm samples matching the original across the film | Median gap per palm | Lateral offset error | Verdict |
|---|---:|---:|---:|---|
| Lift the cup and tray | 600/600 | 40 px | ≤0.5 px | Reject the gap |
| Slide them to the right | 600/600 | 0 px | 19.5–20 px | Reject the slip |

Run `python -m lab run fireside`, then `python -m tools.fireside_pair`. The matched F150 crops appear in `build/fireside/comparison.jpg`. Both control files preserve all decoded YUV samples outside the moving patch. A separate one-frame timing edit fails even with the original picture: if the receiver must wait until F125, the visible contact at F124 is early.

This is not a two-person extension of the single-person detector. The illustrated palms stay visible throughout the shared carry. If a hand disappears behind a real prop, mark the interval unobserved or inspect another view. A clean sleeve track cannot supply the missing evidence.
