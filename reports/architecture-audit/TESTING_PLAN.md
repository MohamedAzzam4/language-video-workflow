# Test audit and regression plan

**Candidate** `e22ad4d6c7e0218efef9a12a8065978217b8ad0b`. Tests ran in the audit worktree on Windows with Python 3.13. The historical 42 is 31 discovered + 8 adapter/presentation + 3 benchmark. The pinned commit adds one launcher test. The audit reran **32 + 8 + 3 = 43 passing**.

```powershell
py -3.13 -m unittest discover -v
py -3.13 -m unittest -v native_video_editor_experiment.test_adapter slideshow_presentation_experiment.test_render
py -3.13 -m unittest discover -v -s image_generation_benchmark/scripts -p 'test_*.py'
```

## What every existing automated test establishes

Each named method is attributable to the reviewed source. A boundary stub tests the application's interpretation of its fixture; service behavior needs separate evidence.

| File | Test method | Proof and boundary |
| --- | --- | --- |
| `test_lesson.py` | `test_offline_video_switches_speaker_on_the_measured_frame` | Real legacy tone render and frame/SRT/codec assertions. Covers speaker artwork and sample positions with synthetic timing. |
| | `test_one_gemini_speech_request_for_all_turns_and_cache` | Fake HTTP response; asserts speech request count, input ordering, speaker fields and private storage flag. No live model. |
| | `test_add_pauses_preserves_recording_and_moves_later_intervals` | Legacy narration augmentation utility preserves non-silence and shifts expected boundaries. Studio does not use this augmentation. |
| | `test_openrouter_writes_script_but_gemini_keeps_voice_and_key` | Stub HTTP shows route and credentials remain separate with expected payloads. Legacy only. |
| | `test_openrouter_rejects_paid_or_automatic_model_ids_before_http` | Disallowed text model names invoke no HTTP. Legacy only. |
| | `test_quota_message_preserves_useful_fields_without_retrying` | Fake 429 checks curated error and one HTTP attempt. No Studio persistence/retry outcome. |
| | `test_three_speaker_script_is_rejected_before_synthesis` | Legacy validation rejects three speakers at intake. |
| `test_slideshow.py` | `test_fade_then_crossfade_preserves_middle_scene_and_audio` | Legacy FFmpeg output pixels, cache and missing-image handling on generated tones. New fast renderer has a separate path. |
| `test_studio.py` | `test_visual_review_accepts_replacement_for_a_missing_scene` | Legacy web workflow accepts an uploaded image and records attribution. |
| | `test_ticket_form_validates_and_renders_a_fenced_demo` | Legacy UI fences, invalid input, token/host checks, real demo video and existing-output reuse. |
| | `test_budgets_move_in_order_and_share_a_ledger_across_instances` | Real SQLite budget exhaustion, ordered routing and on-disk secret absence with fake keys. |
| | `test_cache_and_429_do_not_reserve_another_key` | Cache/429 cannot consume a second key; provider stub around legacy shared speech path. |
| `test_studio_contract.py` | `test_examples_and_portable_schema` | Draft meta-validation and both committed Master examples accepted by Python. |
| | `test_malformed_unknown_duplicate_and_gap` | Parser/version/object duplicates, variant ID/reference/timing and unknown field rejection. Does not require error pointers for every variant or test migration. |
| `test_studio_production.py` | `test_single_request_and_immutable_recovery` | Calls narration directly with fake provider; checks one request, stable saved record and refusal to replace it. Does not execute real provider or alignment. |
| | `test_uncertain_tts_refuses_duplicate_after_reopen` | Stub exception stays uncertain, reopen is interrupted, diagnostics hide sentinel and imported speech blocks another request. Simulates running state; process termination itself is not injected. |
| | `test_review_versions_cache_and_job_resume` | ZIP presence, stale correction, version restore and known job ID handoff. Generation is mocked, so HTTP/queue behavior and UI draft identity are untested. |
| | `test_invalid_import_never_starts_job` | Flask test client sees 400/version context, missing token 403 and queues no job. |
| | `test_open_project_launches_the_gui_with_the_saved_path` | Mocked `Popen` gets spaced executable/project arguments and working directory, missing executable yields helpful error. No editor launch. |
| | `test_native_only_never_calls_fast_or_export` | Stub stages prove worker dispatch is native-only. Real OSP structure is a separate integration check. |
| | `test_partial_output_is_visible_and_resumable` | Stub worker retains fast result on native failure and stores stage status. The test does not click Resume or perform a second run. |
| | `test_portrait_caption_fits_and_cut_keeps_spoken_ids` | Real caption box font/wrap and scene boundary move leaving source text/IDs intact. No visual-change end-to-end render comparison. |
| | `test_reopen_invalidates_a_missing_completed_export` | Restarts a fixture library with missing MP4 and expects failed export state. Does not assert link disappears or the repair works. |
| `test_visual_assets.py` | `test_missing_credentials_and_network_errors` | Legacy stock provider failure messages reject missing credentials and redact fake key. |
| | `test_image_integrity_and_library_duplicates` | Real image/library import validation, dedupe and invalid image sizing. |
| | `test_provider_contract_and_cache` | Mocked legacy stock response yields provenance and an input-equivalent cache hit. |
| `test_visual_audio.py` | `test_demo_alignment_cache` | Deterministic tone-based alignment, gap and cache reuse. No real aligner or tampered manifest. |
| `test_visual_rank.py` | `test_semantic_order_is_optional_and_respects_source` | Stub model score adjusts ranking when available. |
| | `test_action_beats_generic_setting` | Heuristic selects a concrete action and removes watermarked candidate. |
| `test_visual_story.py` | `test_sample_tickets_and_invalid_references` | Legacy ticket shape, references and style rejection. |
| | `test_english_and_spanish_tickets_preserve_original_text` | Legacy language parsing maps speech text without substituting it. No Master renderer locale test. |
| `test_visual_timeline.py` | `test_audio_master_and_gaps` | Deterministic integer-clock visual coverage and cue placement. |
| `native_video_editor_experiment/test_adapter.py` | `test_resampling_uses_frame_boundaries_and_preserves_audio` | Exact command profile, cue and audio bounds from fixture. No CLI in this unit. |
| | `test_different_source_bytes_are_rejected` | Native input checksum mismatch fails. |
| | `test_incomplete_visual_track_is_rejected` | Incomplete picture schedule fails in adapter builder. |
| | `test_export_rejects_timing_changes` | Position change blocked. Does not cover clip time keyframes. |
| | `test_export_accepts_final_frame_padding_at_wav_eof_only` | Allowed WAV-EOF padding and rejection outside the rule. |
| | `test_export_resumes_same_job_after_windows_status_file_lock` | Stub transient lock retries the same job. No real terminal failure or partial file validation. |
| `slideshow_presentation_experiment/test_render.py` | `test_caption_box_follows_rendered_width_and_wrapping` | Actual Pillow sizing and transparent rounded corners. |
| | `test_frame_schedule_uses_audio_boundaries_and_keeps_illustrations_in_gaps` | An exact small timeline produces intended still/caption intervals and full image coverage. |
| `image_generation_benchmark/scripts/test_download.py` | `test_contiguous_prefix_is_preserved` | Fake HTTP range resumes partial model staging. No actual download or Studio provider. |
| `image_generation_benchmark/scripts/test_workflows.py` | `test_rounds` | Benchmark scheduling creates expected round counts and varied prompts/seeds. |
| | `test_ui_template_reproduces_api_links` | Saved benchmark graph and UI links agree structurally. No GPU invocation. |

## Browser, media and audit evidence

| Evidence | What it establishes | Limits |
| --- | --- | --- |
| Prior Playwright run, integration report plus local browser log/screenshots | Prior evidence shows a local ComfyUI job, real FFmpeg, cached media, state/render pages and verification screenshots. Audit matched logged job/image hash to saved version record and reviewed the harness. | Historical run belongs to the implementation phase. The documented mandatory UI paths are broader than the harness. Visible OpenShot button is not proof of GUI handoff. |
| Audit Playwright run, `output/audit-browser-stub.log` and `output/audit-stub/screens` | Existing harness passed with real browser/HTTP/FFmpeg and a controlled Comfy adapter stub, also using the harness's built-in mocked TTS. It verifies invalid import preservation, keyboard focus, clipboard, review package and chosen regeneration, unaffected hashes, restore, captions, skip, distinct ready states, navigation and stop between stages. | Stops use a TTS fixture before a following stage. No two-tab review, partial-output UI or actual process-crash recovery. Backend helpers seed media directly. Both narration and image requests are stubbed in this run. |
| Isolated local ComfyUI run, `output/audit-browser.log` and `output/audit-live/comfy.log` | First live GPU rerun timed out during local initialization, before the API became reachable. | No inference result in the first attempt. The second run disabled dynamic VRAM and passed the existing browser harness with real local generation. See the next row. |
| Audit Playwright + real ComfyUI,  `output/audit-browser-retry.log` | Same browser harness with the offline local Comfy worker on an isolated port, after disabling dynamic VRAM. Job and image hash verified. | Narration remains mocked by the harness. No inference benchmark or provider failure recovery proof. |
| Headless native pilot, `output/audit-native.log` | Real portrait native creation, owner-style caption edit via CLI, export, before/after OSP hash, prior revision preservation, and rebuild. Native export is 360 frames at 1080 × 1920. | Harness checks saved-object/output hashes rather than changed pixels on every run. The archived edited frame is separate visual evidence. |
| Fresh alignment pilot, `output/audit-alignment.log` | Real existing Nature audio was independently aligned locally and exported with FFmpeg, 360 frames at 1080 × 1920. | Seed uses pre-existing images and speech, not direct public-browser upload. |
| Artifact checks, `output/audit-media.txt` | Archived Overthinking and Nature render dimensions/frame counts match manifests. Archived native files have resolvable clip sources and locked narration. Audit render output hashes match saved manifests. | No broad visual quality, output benchmarking or full audio content invariance sweep. |
| Audit-only probes, `output/audit-probes.jsonl` and `output/audit-workflow-probes.jsonl` | Reproduced F01–F08 on copied or temporary state, with explicit stubs for provider responses and a final output stage. Evidence includes malformed IDs, write-time Unicode failure, incomplete TTS fixture, native dependency, elapsed-run recovery and approval races. | F09 and resource limits remain source-derived. Audit code and runtime data stay local. |

## Regression plan by acceptance surface

| ID | Test design and observable acceptance | Route |
| --- | --- | --- |
| **T01** | Check published v1 fixtures using both structural schema and semantic validator. Assert clear field paths, strict encoding, duplicate keys/IDs and total limits. Invalid import invokes no external calls and creates no partial directory. | Fast unit + Flask integration |
| **T02** | Migrate valid legacy source to a fresh destination; preserve original bytes. Verify current unversioned project snapshots and source hashes still open after deploying the new reader. | Temp-directory functional tests |
| **T03** | Inject auth, quota, model/payload, timeouts, incomplete/multiblock responses and bad WAVs. Assert one full payload, one reservation, correct ambiguity and zero automatic duplicate POST. | Fake transport; future gated live smoke only |
| **T04** | Exercise crash windows before reservation, after intent, after provider reply and before/after publishing WAV/state; no invalid original is used. Verify valid checkpoint reuse and edited manifest/model policy. | Recorded WAV, fake provider, process-level fault fixture |
| **T05** | Native project without Master ticket opens/exports from saved revision. Reject retiming/amplitude/asset change but accept verified padding. Hold old OSP hash through rebuild; handle CLI terminal failure and partial file. | Headless actual and fake CLI outputs |
| **T06** | Use Nature/Overthinking fixtures. Verify real measured cues, independent picture schedule, 1080p/portrait at 30 fps, source WAV/hash, caption pair/cuts, and deliberate saved OSP caption edit in the exported frame. | Local Whisper, FFmpeg, headless OpenShot |
| **T07** | Assert public Flask and isolated browser behavior for native/fast/both, partial result, previous/current outputs, missing deliverable, link and copy diagnostics. Keep explicit no-automatic-native-render check. | Functional and browser with real exports in a supported run |
| **T08** | Upload proposals in two tabs with same context and same scene, approve the exact displayed prompt or reject. Also test reused scene, stale context, unknown scene, restore, zipped context and a real local generated image where available. | Browser/stub and optional local GPU |
| **T09** | Recover stale, cancelled, interrupted or malformed state with one worker, correct operation/run identity, no stale locks, no unsafe tool retry and preserving successful checkpoints. Include final-write failure and final-stage stop. | Process/fault fixtures and browser |
| **T10** | Cover honest worker/connection status, elapsed/count semantics, error actions, focus, scroll and redacted copied diagnostics at required viewports. Include tab left open while another tab starts the run. | Isolated browser, no desktop |
| **T11** | Measure current 20-scene and near-limit workloads before optional changes. Additional approved locale pair gets real captions, independent labels and font coverage in both export paths. | Optional operational benchmark |
| **T12** | Run all inherited automated suites and play the fixed fixture probes after every affected change. Record command, pin, test type, failure and skip reasons. | Fast regression plus local media gate |

Open defects override a green baseline. Live Gemini is outside the authorized run, and the Windows shell/owner OpenShot GUI remains outside automation. See [the remediation plan](MASTER_REMEDIATION_PLAN.md) for the approval gates.
