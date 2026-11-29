# Integration audit

The business requirements govern acceptance. The UI/UX requirements specify product behavior, the research informs design, and the handoff specifies delivery and verification. The legacy Lesson Studio and the standalone experiments remain available.

| Source | Existing behavior | Integration |
| --- | --- | --- |
| `54cec87`, `lesson_studio.py` and `templates/studio.html` | Flask, Jinja and polling. Rendering blocks the initiating request. | Keep Flask and Jinja. Add persistent per-project stages and a background worker. |
| `43b4bff`, `visual_story.schema.json` and `visual_story.py` | Stable speaker, segment and scene IDs. Consecutive visual coverage and earlier-scene reuse. | Preserve those semantics. Add publishing metadata, target language and style direction. Move voice and delivery to local configuration. |
| `c88e8ef`, `lesson.py`, `visual_audio.py`, `tts_routes.py` | One Gemini request, local budget reservations, original WAV and sample-based alignment. | Persist the request marker immediately before submission. Hash immutable imports and cache real alignment separately from translations. |
| `94ebe74`, `image_generation_benchmark/BEST_API_WORKFLOW.json` | Tested FLUX.2 Klein workflow, local API, saved prompt IDs. | Submit the graph with local settings and resume known job IDs. Cache validated images and record inputs. |
| `10ae65e`, `slideshow_presentation_experiment/` | Stationary cuts and bilingual caption boxes. | Reuse caption style, timeline compiler and FFmpeg slideshow encoder. |
| `53bd0ad`, `native_video_editor_experiment/adapter.py` | Headless creation and export, independent native tracks and locked narration. | Create versioned native snapshots and export the current saved OSP with its original audio verification manifest. |

The original checkout at `10ae65e` contains the 20 benchmark PNGs, reviewed Overthinking WAV, and Nature pilot media. The native experiment worktree at `53bd0ad` contains its prior .osp and MP4 evidence. These are ignored working files. The integration worktree starts at `53bd0ad`; seed its test projects explicitly from those local media files. The OpenShot 4.1 console executable, FFmpeg and Python 3.13 are available locally.

Source JSON is stored as imported. Edits live in project state. A generated OpenShot project owns later native edits. Generated paths are project-local; OpenShot saved generated media paths relative to the OSP in the tested release. Keep the full project tree together and relink missing media in OpenShot. A locally configured trust boundary controls paths, provider settings and budgets. Project run snapshots are atomic; one local process owns a library and runs its production jobs serially.
