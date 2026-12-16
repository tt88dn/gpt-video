# Add one case without invalidating the whole lab

Start with a falsifiable question and a **specific incorrect file** that the verifier must catch. A second backdrop with the same failure mode is not a new skill. For moving parts that interact, follow the [complex-motion checklist](complex-motion.md) before accepting evidence. Keep new code under review before importing it: these modules run as ordinary local Python, not in a sandbox.

1. Pick a lowercase identifier such as `latch`. Use only letters and digits so the Python module and agent skill names agree. A file `lab/cases/latch.py` is discovered automatically. Do not edit the central registry.
2. Write `skills/latch/SKILL.md`: YAML name and description, a concrete use case, creative decisions, how to vary the brief, and what a pass cannot tell you. Keep references relative to the repository.
3. Write `briefs/latch.json` with `id`, `width`, `height`, `fps`, `frames`, `audio` and scene parameters. Frame 0 is the first visible sample. The shared runner expects integer frames at 60 Hz, a 16:9 or 9:16 canvas and continuous movement. Do not add meaningless motion to pass the no-adjacent-repeat check. For a deliberate hold, design a separate, explicit hold policy first.
4. Implement `lab/scenes/latch.py` with `draw(frame, brief)` returning a fresh RGB Pillow image. Never accumulate time or rely on the last requested frame. For sound add `lab/sound/latch.py` with `synth(brief)` returning finite stereo floats in (−1, 1) at 48 kHz and `check_audio(brief, decoded)` returning JSON-native measurements or raising `ValueError`. For an AAC case prefer a multiple of 32 frames: each frame is 800 samples and full AAC blocks are 1,024. The decoder requires exact length, not an unexamined padded tail.
5. Implement the independent profile in `lab/cases/latch.py`. Read [the aperture example](../lab/cases/aperture.py). Use physical image features, not invisible test markers or calls back into the artist's drawing routine.

| Profile field | Contract |
|---|---|
| `FORMAT` | Tuple of width, height, frame count and an audio boolean. |
| `validate(brief)` | Reject ambiguous inputs, underspecified timings and impossible geometry. |
| `measure(frame, brief, rgb)` | Inspect a decoded H×W×3 uint8 frame. Return small numeric observations, or raise a meaningful `ValueError`. |
| `keyframes(brief)` | Ordered list of unique integer review frames, including opening, key transitions and final hold or release. |
| `summarize(brief, probes)` | Return only JSON-native measurements and computed limits. |
| `fault(brief)` | Return `(fault_label, expected_error_prefix, ffmpeg_output_arguments)`. Preserve the original stream contract. A bad codec or unrelated error must not pass as detection. |
| `EXTRA_INPUTS` | Optional tuple of reviewed repository-relative asset/helper paths for the hash manifest. Declare every additional dependency. |

6. Add a targeted regression, including a plausible wrong case. Run `python -m lab run latch`, `python -m lab audit latch --local`, and the test suite. Review decoded contact frames and check sound if present. Inspect the final MP4 in motion when judging animation quality. A stable codec test does not substitute for a creative review.
7. Only after review, copy the local `proof.json` and `sheet.jpg` into `evidence/latch/`. Add a separate `review.json` with case, date, proof SHA-256, who or what actually performed the tests, `reviewed_sheets: true` and limits. Do not infer an agent model from a prompt or put personal IDs, tokens or workspace paths into source. Check `python -m lab audit` before accepting the change.

A single change to a brief, artist, test, declared dependency, or skill invalidates the affected receipt. Changes to a shared module in `lab/*.py` invalidate every case. Re-render what changed; do not rewrite just the hashes. Never accept a failing sample because the aggregate score looks good.
