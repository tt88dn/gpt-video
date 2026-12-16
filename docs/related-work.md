# Where this lab fits

Read-only review of primary GitHub pages, 16 December 2026. These are **references**, not dependencies, compatibility promises or benchmarks of those projects. No third-party repository code, examples, agent instructions, catalog entries, recordings or imagery were imported. License labels below describe the repository-level signal on the linked page, not clearance for every asset or dependency. Absence of a clear license is not permission.

## The two starting points

| Repository | What its own documentation describes | Design decision here |
|---|---|---|
| [AltanEsmer/Video-Gen](https://github.com/AltanEsmer/Video-Gen) · [MIT](https://github.com/AltanEsmer/Video-Gen/blob/main/LICENSE) | Astra-authored editable JSON, a local macOS/Swift renderer, and a revision exercise that moves a timing cue. | Keep editing separate from execution. On a changed cue, invalidate the old proof by hash and check what moved in the decoded file. |
| [zhenbai123/GPT-code-video-skills](https://github.com/zhenbai123/GPT-code-video-skills) · MIT at root, [additional notices](https://github.com/zhenbai123/GPT-code-video-skills/blob/main/NOTICE) | A broad skills catalog, selection guides, and analysis of existing footage. Its own notice identifies Apache-licensed reverse-analysis material. | Keep search results separate from tested skills. An upstream count is not a count of successful local renders. |

## Thirteen neighbouring projects

| Primary repository | License signal | What to examine | Boundary or application |
|---|---|---|---|
| [WhiteTowerAI/cut-as-code](https://github.com/WhiteTowerAI/cut-as-code) | MIT | [Project schema](https://github.com/WhiteTowerAI/cut-as-code/blob/main/skills/video-understand/reference/project-schema.md) ties decisions to dependency revisions. | Our small fixtures use byte hashes, not that operation graph. |
| [unclejobs-ai/motion-video-skill](https://github.com/unclejobs-ai/motion-video-skill) | MIT | Seven stages separate scripted checks from picture and sound review. | Split machine measurements and reviewer notes. |
| [win4r/video-director](https://github.com/win4r/video-director) | MIT | Checks a timeline before encoding and measures the resulting file. | Add defects to the encoded file, not only to the plan. |
| [hculap/skill-motion-graphic](https://github.com/hculap/skill-motion-graphic) | MIT | Time-addressable rendering, a shared score clock and critique sheets. | Test non-sequential seeks and compare decoded attacks against two independent signals. |
| [Dr4wOne/motion-skill](https://github.com/Dr4wOne/motion-skill) | [MIT text](https://github.com/Dr4wOne/motion-skill/blob/main/LICENSE) | Converts prose to storyboard and code-driven canvas scenes, with review material. | Keep inspectable story beats; no browser or narration dependency here. |
| [madhavsomani/animation-skills](https://github.com/madhavsomani/animation-skills) | MIT | Style-specific recipes paired with storyboards and starter examples. | A genre needs its own craft decision, not only a new palette. |
| [iart-ai/motion-skills](https://github.com/iart-ai/motion-skills) | MIT | Groups motion-design skills by the creator's intended output. | Route by task and distinguish local evidence from an online demo. |
| [Hmzbo/animation-skills](https://github.com/Hmzbo/animation-skills) | MIT for scaffolding; separate engine terms | Compares Manim, Motion Canvas, Three.js and other engines by use and licensing. | A wrapper's terms are not the terms of every engine it calls. |
| [siegerts/skill-canvas-video](https://github.com/siegerts/skill-canvas-video) | MIT | Portable canvas previews and an MP4 export path. | Inspect a small preview, but reject defects based on the final decode. |
| [heygen-com/hyperframes](https://github.com/heygen-com/hyperframes) | Apache-2.0 | Agent skills and HTML video compositions in a single project. | Keep content and rendering distinct; HTML is not required for these tests. |
| [remotion-dev/skills](https://github.com/remotion-dev/skills) | No clear repository-level grant verified in this review | Topic-specific guidance for React video authoring. | Reference only. Do not infer rights to the runtime or copy its skills. |
| [dmtrKovalenko/fframes](https://github.com/dmtrKovalenko/fframes) | MIT | Rust functions yielding SVG frame trees, alongside an authoring skill. | A candidate backend for a future timing comparison, not exercised here. |
| [motion-canvas/motion-canvas](https://github.com/motion-canvas/motion-canvas) | MIT | TypeScript generators define animation sequences with editor support. | Contrast stateful animation with our seekable, frame-indexed scenes. |

## Provenance and scope

The code in this project draws its own shapes and generates its own PCM. The Python dependencies and the host FFmpeg installation are not redistributed. The test uses that installation's H.264 encoder and AAC encoder, not a hosted video-generation service. The license of a referenced project does not govern this independently authored implementation. No license for this repository is inferred from the reference list.
