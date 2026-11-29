# EasyLang Studio acceptance

The BRD governs product scope. UI requirements govern the interface. The research and public review guides informed the design review. The [integration guide](README.md) gives exact reproduction commands and paths.

## Business acceptance

| Test | Requirements | Modules | Evidence |
| --- | --- | --- | --- |
| AT-01 | BR-01, BR-02 | `studio_contract.py`, `MASTER_SCHEMA.json`, `easylang_studio.py` | Both portable examples validated. Contract tests rejected malformed JSON, unknown versions, duplicate keys and IDs, missing coverage and unrecognized fields. Flask confirmed invalid input never starts a run. Chromium retained invalid input and displayed its error. |
| AT-02 | BR-03, BR-04, BR-05, BR-06 | `studio_production.py`, `studio_media.py`, `lesson.py`, `visual_audio.py`, `tts_routes.py` | Real Nature speech aligned locally. Overthinking reused reviewed real alignment and the original WAV. A real ComfyUI correction produced one image. Tests verified one complete mocked provider submission, zero repeat requests, and immutable audio. Live paid TTS was outside the authorized test budget. |
| AT-03 | BR-07, BR-10, BR-15, BR-16 | `visual_timeline.py`, `studio_media.py`, `slideshow_presentation_experiment/render.py`, `native_video_editor_experiment/adapter.py` | Overthinking produced MP4 and OSP with 20 illustrations, 61 caption pairs and locked narration. Nature produced native-only with no MP4, and a separate Fast MP4 in portrait. Stream and track data are in [MEDIA_EVIDENCE.json](MEDIA_EVIDENCE.json). FFmpeg export checks frame counts and compares audio duration with the input. |
| AT-04 | BR-08, BR-09, BR-13 | `studio_review.py`, `REVIEW_SCHEMA.json`, `studio_production.py` | Chromium exercised explicit review skip, ZIP export, correction preview, one approved scene, stale correction rejection, restoration, and translation edit. ComfyUI job `5a865413-d8b7-4a8a-bfd8-5fe7c2d58880` returned a new image. The other scene and original narration kept their hashes. Unit tests covered an interrupted ComfyUI job and reuse of its saved ID. |
| AT-05 | BR-11, BR-13 | `studio_production.py`, `studio_media.py`, `pilots/studio_native_check.py` | OpenShot's supported CLI saved a caption change, then the worker exported that exact OSP. The export manifest records the edited hash. Rebuild created a separate OSP and preserved the edit. The [native frame](screens/nature-native-edited-frame.png) shows the saved caption. |
| AT-06 | BR-12, BR-14 | `studio_production.py`, `easylang_studio.py`, `static/production.js` | Failure and restart simulation recovered checkpoints with no duplicate speech request. The browser navigated away and back during a real ComfyUI job, with unchanged run ID. Partial delivery survived a simulated native failure. Safe stop preserved the result of a provider operation intercepted by the test harness. |
| AT-07 | BR-14, BR-17 | `easylang_studio.py`, `templates/production/`, `static/production.js` | Chromium exercised real progress and review states, a missing-budget error, and diagnostic copy with details initially collapsed. A simulated provider exception containing a test credential was omitted from snapshots. The app and the ComfyUI worker ran on loopback. |
| AT-08 | BR-18, BR-19, BR-20 | `pilots/studio_integration.py`, `studio_contract.py`, `studio_media.py` | 42 unit and regression tests passed, including the original renderer, adapter and benchmark suites. Two lesson fixtures used the same code. Portrait MP4 and OSP were verified. Existing Git branches were preserved. Comparative performance remains unmeasured. |

## Interface acceptance

| Test | Requirements | Evidence |
| --- | --- | --- |
| UI-AT-01 | UX-09, UX-11, UX-12 | Import, validation, input retention and controls in [new project](screens/new-project-1280x720.png). |
| UI-AT-02 | UX-01, UX-02, UX-03, UX-04, UX-07 | [Real image progress](screens/progress-1280x720.png), [indeterminate narration with a stub provider](screens/tts-indeterminate-1920x1080.png), [waiting for review](screens/review-1280x720.png), [fast-only](screens/fast-output-1920x1080.png), [native-only](screens/native-only-1920x1080.png) and [both outputs](screens/both-outputs-1920x1080.png). Partial failure was covered with worker fault injection. |
| UI-AT-03 | UX-05, UX-09 | [Dependency error](screens/failure-1280x720.png) exposes narration import. Chromium verified collapsed technical details and copy. Failed-unit recovery was tested with an interrupted job fixture. |
| UI-AT-04 | UX-04, UX-06, UX-07 | Chromium navigated away and back during image generation. Tests verified interrupted TTS remains uncertain on reopen, and requests are serialized. |
| UI-AT-05 | UX-05, UX-09, UX-12 | [Assets](screens/assets-1280x720.png) and [long translation](screens/long-caption-1920x1080.png). Chromium exercised review package, targeted regeneration, stale review error and version restoration. |
| UI-AT-06 | UX-06, UX-07, UX-12 | Native-only deliverable controls verified in Chromium. The CLI test verified the edited export and distinct rebuild without using desktop automation. Windows shell click-through remains for owner verification. |
| UI-AT-07 | UX-08, UX-10, UX-11 | Screens reviewed at 1280 × 720 and 1920 × 1080, with no horizontal overflow in captured states. [Keyboard focus at 390px](screens/keyboard-390x844.png). Owner visual and usability sign-off remains pending. |

## Design review

- UI UX Pro Max generated the starting proposal. The locally installed instruction file has SHA-256 `305a7527fcb2f5b6e4129ab22cd839b5172d26df7f14d3324bfdec8fc1763560`. The [design system](../../design-system/easylang-studio/MASTER.md) records the production-oriented choices used by the interface.
- Uizze Anti UI Slop 1.3.0 was applied to rendered production, error, assets, and delivery states. Review found a tall header that pushed stages below the smaller viewport, duplicated failure instructions, and a recovery action buried in a collapsed section. Layout and recovery copy were revised and recaptured. [Uizze audit playbook](https://github.com/uizze/uizze/blob/main/plugins/claude-directory/skills/anti-ui-slop/reference/audit.md)
- Vercel Web Design Guidelines 1.1.0 was applied to the Jinja, CSS and browser behavior. Reviewed native controls, explicit labels, keyboard focus, tab links, image dimensions, local font loading, long content, and reduced-motion styling. The large-viewport and narrow screenshots were checked in Chromium. Secondary interface text measured 6.53:1 on its light surface, and control borders were darkened to exceed 3:1. Screen-reader and cross-browser testing remain unverified. [Vercel guidelines](https://vercel.com/design/guidelines)
- Visual QA at 1.2 seconds compared the [landscape Fast MP4](screens/overthinking-fast-frame.png), [portrait Fast MP4](screens/nature-fast-frame.png), and [edited native export](screens/nature-native-edited-frame.png). Both languages are visible and the edited native caption appears in its own box.

## Evidence files

Generated project media remains in the worktree's local `output/` directory. [MEDIA_EVIDENCE.json](MEDIA_EVIDENCE.json) gives exact relative paths, dimensions, timings and original narration hashes. The browser harness also saved a review ZIP and corrections under `output/browser-screens`. [Local screenshot index](screens/)
