# EasyLang Studio integration

The integration lives on `feature/easylang-studio-integration`, starting from the preserved native experiment at `53bd0ad`. Use [the audit](AUDIT.md) for source history and [the acceptance matrix](ACCEPTANCE.md) for requirement coverage. The product contract is the supplied BRD.

## Run locally

Run these commands from the integration worktree on Windows. Use Python 3.13 with the repository dependencies and the existing stable-ts environment. FFmpeg and FFprobe are resolved from PATH. Studio looks for `~/.cache/whisper/base.pt` or the file you supply with `--alignment-model`. The ComfyUI worker starts separately with the existing installed models and the benchmark workflow. Configure its local port with `--comfy-port`.

```powershell
$editor = "$env:LOCALAPPDATA/NativeVideoEditorExperiment/OpenShot/openshot-qt-cmd.exe"
py -3.13 -m easylang_studio --openshot $editor
```

Open <http://127.0.0.1:8766>, choose **New project** and import an [example Master ticket](../../studio_examples/nature.json) or generate one with the [portable instructions](../../GENERATION_PROMPT.md). Choose output formats and optionally pause for visual review. For offline narration, use **Audio and format** to import a recording before starting. With an owner-configured `--tts-routes` file, the existing budget ledger controls live Gemini requests. `--voice` sets speaker order, `--delivery` sets local direction, and `--caption-style` selects a compatible local copy of the existing bilingual style. Run `py -3.13 -m easylang_studio --help` for paths and defaults.

The app stores each source ticket byte-for-byte, then records translation edits, visual selections, cue-boundary changes and hashes in `project_state.json`. Source narration locks as soon as an import or provider response is validated. Resume after a failure reuses valid media. If narration submission is uncertain, recover a saved provider WAV or import a recording. A revised spoken script belongs in a separate project. The original media, paired subtitle files, timeline, publishing metadata, run manifest and redacted activity log are available under **Outputs**.

Before native creation, **Assets & review** lets you import, regenerate, restore or swap illustrations, move a scene cut to another caption boundary, and edit translations. An optional review ZIP contains images, their lesson context and a correction schema. Preview returned corrections and select which scenes to regenerate. After creation, the saved OSP is authoritative. **Export saved OpenShot** reads that file. **Create new revision** writes a new directory. Fast MP4 uses Studio's timeline. Keep the project tree and the OpenShot assets directory together. If links break, resolve them in OpenShot and save before export.

The dashboard launches the GUI executable openshot-qt.exe from the same installation folder as the configured console executable. In Windows File Explorer, you can also right-click a .osp file, select **Open with**, and choose OpenShot Video Editor. If it is missing from the list, browse to openshot-qt.exe in that installation folder.

## Reproduce the evidence

The cached fixtures reference the original experiment's ignored media in the adjacent checkout. They keep the SHA-256 of existing images and the original Overthinking WAV. Nature uses the same 12-second excerpt as the native experiment and can be aligned again. Each command creates a separate project ID.

```powershell
$source = (Resolve-Path '../Language Videos Automation').Path
$editor = "$env:LOCALAPPDATA/NativeVideoEditorExperiment/OpenShot/openshot-qt-cmd.exe"
$env:OMP_NUM_THREADS = '4'
$env:MKL_NUM_THREADS = '4'
py -3.13 -m unittest discover
py -3.13 -m unittest native_video_editor_experiment.test_adapter slideshow_presentation_experiment.test_render
py -3.13 -m unittest discover -s image_generation_benchmark/scripts -p 'test_*.py'
py -3.13 -m pilots.studio_integration --source $source --root output/integration-evidence --name overthinking --outputs fast native --openshot $editor
py -3.13 -m pilots.studio_integration --source $source --root output/integration-evidence --name nature --outputs native --fresh-alignment --openshot $editor
py -3.13 -m pilots.studio_native_check --source $source --root output/native-final --openshot $editor
```

For browser evidence, serve the completed fixtures in one shell. Start the installed offline ComfyUI benchmark worker on port 8191, following the [benchmark setup](../../image_generation_benchmark/README.md) with a separate output directory. Run the isolated browser check in another shell with the existing Python Playwright installation and its Chromium runtime.

```powershell
py -3.13 -m easylang_studio --port 8870 --projects output/integration-evidence
py -3.13 -m pilots.studio_browser_check --source $source --root output/browser-release --evidence output/browser-screens --completed-app http://127.0.0.1:8870
```

Inspect representative frames with `ffmpeg -ss 1.2 -i <movie> -frames:v 1 <frame.png>`. Inspect streams with `ffprobe -v error -show_streams -of json <movie>`.

## Module index

| Module | Responsibility |
| --- | --- |
| [studio_contract.py](../../studio_contract.py), [MASTER_SCHEMA.json](../../MASTER_SCHEMA.json), [studio_examples](../../studio_examples/) | Portable JSON, validation, migration and runtime mapping |
| [studio_production.py](../../studio_production.py) | Checkpoints, immutable narration, per-scene versions, review state, recovery and output revisions |
| [studio_media.py](../../studio_media.py) | Local ComfyUI, asset validation, bilingual subtitle files and rendering adapters |
| [studio_review.py](../../studio_review.py), [REVIEW_SCHEMA.json](../../REVIEW_SCHEMA.json) | Review packaging, freshness checks and selected corrections |
| [easylang_studio.py](../../easylang_studio.py), [templates/production](../../templates/production/), [static](../../static/) | Local Flask UI, polling, settings, imports and deliverables |
| [lesson.py](../../lesson.py), [tts_routes.py](../../tts_routes.py), [visual_audio.py](../../visual_audio.py), [visual_timeline.py](../../visual_timeline.py) | Reused speech, budget, alignment and sample-clock timeline logic |
| [FFmpeg renderer](../../slideshow_presentation_experiment/render.py), [OpenShot adapter](../../native_video_editor_experiment/adapter.py) | Reused bilingual stationary export and native project creation |
| [Design system](../../design-system/easylang-studio/MASTER.md), [browser checks](../../pilots/studio_browser_check.py) | Implemented design tokens and reproducible browser evidence |

## Limits

Live TTS was outside the authorized test budget. Integration tests intercepted the provider boundary to verify one full request and zero repeat calls. Real alignment and exports used existing recordings. Visual design and usability remain subject to owner sign-off. The Windows shell actions are available in Studio, and native acceptance used the supported offscreen CLI.

The shipped format options are 1920 × 1080 and 1080 × 1920 at 30 fps. Portrait uses a centered crop with the existing scene illustrations. German and English caption appearance was checked in the reference projects. Other scripts, alternative aspect ratios, portability across machines, and performance benchmarks remain unverified. Settings are configured through startup options. A stopped run waits for the current provider operation or export to return before stopping at a stage or scene boundary.
