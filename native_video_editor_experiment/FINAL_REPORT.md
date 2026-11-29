# Native video editor experiment

**OpenShot 4.1.1 is the selected editor for the experiment.** The Windows CLI created an editable project from the complete overthinking ticket and compiled timeline, reopened it, edited a copy, and exported both saved projects in offscreen sessions. OpenShot also rendered a second story at 1920 × 1080 and 1080 × 1920. The experiment is ready for an isolated Lesson Studio integration trial. A full visual editing pass and repeat export testing under production load remain pending.

## What was delivered

| Project | Video format and duration | Render time |
| --- | --- | --- |
| [Compatibility fixture](artifacts/minimum.osp) · [MP4](artifacts/minimum.mp4) | 1920 × 1080, 30 FPS, 9.000 s, 270 frames | 11.23 s |
| [GUI-saved compatibility edit](artifacts/minimum-gui.osp) · [MP4](artifacts/minimum-gui.mp4) | 1920 × 1080, 30 FPS, 9.000 s, 270 frames | 16.91 s |
| [Generated overthinking project](artifacts/overthinking.osp) · [MP4](artifacts/overthinking.mp4) | 1920 × 1080, 30 FPS, 245.367 s, 7,361 frames | 298.11 s |
| [CLI-edited overthinking project](artifacts/overthinking-cli-edited.osp) · [MP4](artifacts/overthinking-cli-edited.mp4) | 1920 × 1080, 30 FPS, 245.367 s, 7,361 frames | 318.45 s |
| [Nature landscape](artifacts/nature.osp) · [MP4](artifacts/nature.mp4) | 1920 × 1080, 30 FPS, 12.000 s, 360 frames | 17.41 s |
| [Nature portrait](artifacts/nature-portrait.osp) · [MP4](artifacts/nature-portrait.mp4) | 1080 × 1920, 24 FPS, 12.000 s, 288 frames | 17.30 s |

The videos use H.264 and AAC. Render time measures the export command through completion. The edited full render time comes from the OpenShot worker's job creation and final status timestamps after recovering a status-read failure. The 77.81 s full project creation measurement includes validation, imports, title placement and save. Landscape and portrait Nature project creation took 5.28 s and 5.25 s. Activities overlapped on this machine, so the render times are observations from this run. The original slideshow renderer recorded 62.12 s for its compositing and encoding pass. [Stream and media verification](artifacts/verification.json) · [Edited export job receipt](artifacts/edited-export.json)

## Quality gates

| Requirement | Result | Evidence |
| --- | --- | --- |
| Native project and independent tracks | PASS | The original OSP reopened with 20 illustration clips, 61 German titles, 61 English titles and a locked narration clip. The four named tracks appear in the editor's own CLI timeline rendering. [Full timeline](artifacts/overthinking-timeline.png) |
| German and English text editable | PASS | The English caption changed in the actual editor on the compatibility fixture and via CLI on the full project. The German title was edited and undone in a separate CLI probe on the full project. [Editor dialog](artifacts/minimum-caption-editor.png) · [German and narration-lock probe](artifacts/german-and-lock-cli.log) |
| Compact and adaptive caption background | PASS | Rounded dark backgrounds match the reference colors, opacity and lower margin. OpenShot adjusts height when text wraps. Box Width is a native control that narrowed the edited English line from 996 px to 735 px without wrapping. The project uses two boxes for independent German and English styling. [Opening comparison](artifacts/caption-comparison-opening.png) · [Long cue comparison](artifacts/caption-comparison-wrapped.png) |
| Narration preservation and synchronization | PASS | All 20 illustration hashes and the WAV hash match the compiled timeline. Both full exports decode to identical 48 kHz stereo PCM. The two-second waveform windows at 0.1, 53, 120, 184 and 239 seconds had zero lag at 12 kHz and correlation of at least 0.99921 with the source. [Verification](artifacts/verification.json) |
| Stationary illustration and acceptable picture | PASS | Picture clips use cuts and preserve original aspect ratios. The portrait uses a center crop. Both full MP4s decoded with zero black frames. Start, middle and end checks across the picture spans matched the expected scene at 60 original and 63 edited frames. [Portrait preview](artifacts/portrait-preview.png) · [Verification](artifacts/verification.json) |
| Usable manual editing | PARTIAL | The actual editor opened and saved a revised English title and its fitted box in the small fixture. Full-project image operations, caption styling, timing and undo/redo were demonstrated through OpenShot's CLI after the direction to use only the CLI. The requested full GUI acceptance runs are BLOCKED under that direction. [Acceptance tests](ACCEPTANCE_TESTS.md) |
| Edit persistence and automated export | PASS | A new OpenShot session reopened and checked the edited clip positions and words. Its export shows the replacement opening image, revised translation and inserted image. The GUI-saved compatibility edit also survived reopening for CLI export. [Opening edit](artifacts/full-edit-before-after.png) · [Inserted image](artifacts/insert-before-after.png) · [GUI edit export comparison](artifacts/gui-edit-before-after.png) |
| Repeatable project creation and second story | PASS | The same adapter generated the two-image fixture, the complete overthinking video, and both versions of Nature. The 24 FPS portrait also exercised frame-rate conversion. Six adapter regression tests, 21 repository tests and two earlier slideshow tests passed. [Reproduction](README.md) |
| Headless Windows export | PASS | The separate CLI sessions and workers ran with Qt offscreen. The exports did not open an editor window. An intermittent Windows status-file lock was recovered against the same completed job. The adapter now resumes that job on this specific error. A parallel landscape render hit a frame-buffer allocation failure and completed on retry. [Compatibility](COMPATIBILITY_REPORT.md) · [Wait-path smoke test](artifacts/wait-check-export.json) |

## Editing behavior and limits

The project remains the authority once created. In the full-project CLI acceptance copy, OpenShot replaced the opening image, swapped two others, removed a clip and covered its span, inserted an existing illustration, and adjusted one visual boundary and one English cue independently. The edit changed one title's font size, color and position. A bulk CLI command demonstrated applying a style to all 61 English titles while retaining German styling. The picture edit steps preserved the caption and narration clip metadata. [CLI acceptance log](artifacts/acceptance-cli.log)

OpenShot snaps the 245.360 s WAV out-point up to the last project frame when the project is reopened or saved again. The adapter accepts that exact frame padding only after verifying the original sample EOF and unchanged source bytes. It rejects changed timing, gains, effects or source hashes at export. The track lock protects normal timeline editing and the tested bulk CLI operation. Some low-level CLI commands can address individual clips directly, which makes the export check important. [German and narration-lock probe](artifacts/german-and-lock-cli.log) · [Media verification](artifacts/verification.json)

The reference uses Noto Sans and one shared caption background. This experiment uses Windows Arial, separate German and English boxes, and OpenShot's word wrapping. Very long lines may break at a different word. If the English caption grows vertically after an edit, the German title may need to move upward. The native GUI or CLI can update both positions. The adapter supports stationary cuts and the compiled timeline's integer FPS, with an optional integer FPS override. The single media import batch has OpenShot's 256-command limit.

## Implementation and integration

The reusable adapter is 309 lines of Python including CLI handling, input checks, creation and export. The experiment adds a 159-line CLI acceptance harness and 102 lines of regression tests. OpenShot provides its own timeline, preview, native text, edit history and export engine. The only direct OSP metadata change labels and locks the four existing tracks because the 4.1.1 CLI has no track-management command. Existing Pillow handles width measurement. Neither an editor frontend nor another render pipeline was needed.

OpenShot covers the required montage and rendering operations with a small integration layer and gives editors native projects they can continue editing. Lesson Studio can trial the create and export operations without altering its existing generation workflow. Preserve the original assets and compiled timeline with each lesson, keep editorial changes in the OSP, and use a fresh filename for an explicit rebuild. The previous production pipeline and branches were left intact. The experiment lives on experiment/native-video-editor-integration in a separate worktree.

**New illustrations, additional TTS requests and additional AI model downloads were all zero.**
