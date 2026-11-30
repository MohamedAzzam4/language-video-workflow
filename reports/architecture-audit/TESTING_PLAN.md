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
| | `test_native_only_never_calls_fast_or_export` | Stub asserts the final output call targets native and the explicit export call is absent. An earlier fast call would escape this assertion. Real OSP structure is a separate integration check. |
| | `test_partial_output_is_visible_and_resumable` | Stub worker stores a record for a nonexistent fast file on native failure and checks stage status. It does not prove a usable link, resume, or a second run. |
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
| Audit Playwright run, `output/audit-browser-stub.log` and `output/audit-stub/screens` | Existing harness passed with real browser/HTTP/FFmpeg and a controlled Comfy adapter stub, also using the harness's built-in mocked TTS. It verifies invalid import preservation, keyboard focus, clipboard, review package and chosen regeneration, unaffected hashes, restore, captions, skip, readiness screenshots, navigation and stop between stages. The both-output screenshot does not assert links. | Stops use a TTS fixture before a following stage. No two-tab review, partial-output UI or actual process-crash recovery. Backend helpers seed media directly. Both narration and image requests are stubbed in this run. |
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

### Evidence required before green or approval

1. For each reproduced defect F01–F08, create the corresponding regression before the fix. Run the same assertion against pinned `e22ad4d` with the new test overlaid in a disposable worktree/new fixture. Save the expected assertion failure and exact test command. After the change run that same test unchanged and require green. Proving the defective behavior with an inverted audit probe does not count. For a new test helper that needs code absent at the baseline, use the old public entry point or a black-box harness so the red result is the business assertion, not an import error. Source-derived findings receive targeted fault tests and coverage labels reflecting evidence.
2. Trace each task to changed files, the direct affected feature, nearby/inherited callers, and required preserved behavior. A work-package review records direct tests and adjacent regressions. Examples include import retaining earlier v1 state, a review apply leaving other scene hashes unchanged, and a native change leaving FFmpeg lineage and old projects intact. Exercise the true boundary for trust, persistence and negative assertions.
3. Independent test reviewers inspect actual test diff, mocks, fixture provenance, exact assertions and failure injection. They verify red failed at the expected assertion, green proves the intended business effect, and prior artifacts/other media are preserved. If a mocked result hides the actual issue or a fixture avoids the risky path, reopen the review. Record reviewer invocation, exact revision and artifact/log references.
4. Before each phase exit, rerun affected legacy suites and the 43-test baseline commands plus the accepted new regressions. Use real local tools for applicable media/browser integration, labeled separately from unit, fake and historical results. Record blocked checks, failures, tool versions, hashes and output paths. Do not run live TTS or owner desktop/OpenShot GUI. Final independent engineering acceptance involves code and test evidence across approved task boundaries and remains separate from owner implementation approval.

### Native narration content and sync gate for T05/T06

For T05/T06, the media verifier runs on a normal headless Nature portrait export and an actual native landscape export of Overthinking before publishing the native acceptance result. A fast landscape MP4 or archived OSP cannot qualify for that result. The verifier uses the independently verified revision's authorized narration hash and exact sample interval. It trims only the reference to that interval. Save original input hash, selected tracks, stream/packet time bases, edit/skip/discard metadata, measured durations and decoded sample counts before comparison. The imported original and authorized render rendition are separately recorded for compressed source formats.

Decode reference and rendered AAC with installed FFmpeg into the same timeline representation. Use 8 kHz mono for matching, with an explicit deterministic channel mix; retain native channel metrics separately. Use the first presented video PTS as origin. Map decoded sample indices back using the rendered audio presentation PTS after AAC skip/discard processing; preserve any legitimate leading timing information. Probe packet duration and encoder padding rather than inferring them from an equal-length slice. Check end padding at most one authorized video frame plus measured decoder-only tail; do not count that decoder-only tail as presented content. A missing tail stays a failure even when its removal only cuts silence.

Use ordered 500 ms source windows every 250 ms with source RMS at least −45 dBFS. Search ±250 ms around the expected presentation position, allow only monotonic matches and a consistent track delay, and reject ambiguous matches with nonadjacent competing peaks within 0.02 correlation. Require every scorable source window to match at ≥0.90 across the head, middle and tail, and require at least one scorable window in each third. Ambiguous or insufficient measurement holds the fixture for a sharper predeclared window; it is never recorded as passed. Measure source-silent intervals and the export's unmatched content separately and include per-channel comparisons against expected mapping and gain. Use initial upper bounds of ±1 native frame absolute presented offset, at most one frame of lag variation across speech, ±1 dB gain per scorable window and no added audible content in source-silent windows. Check stereo equivalence for known mono fixtures and independent channel behavior for stereo fixtures. A calibrated fixture may document normal variance if it still rejects all relevant negative controls. An AAC packet of time quantization is reported uncertainty, not additional allowable content offset. Lock calibrated thresholds and control definitions before scoring acceptance. Use existing numerical tooling if already in the verification environment, isolated from runtime dependencies.

Check AV sync by decoding frames around at least one audible identifiable cue at the head, middle and tail, plus the edited caption cue. Compare actual first/last visible caption frames against expected frame intervals from the saved OSP, and check them against matched audio presentation time. Permit one frame of quantization for boundaries; detect a displaced picture/caption control. Save sampled frame PTS, cue clip provenance and the corresponding audible interval. Do not infer native cue placement from the Studio timeline after an intentional native edit.

Use normal native exports and a supported end-frame padding positive. Require bad controls to fail for constant lead and lag, drift/speed, a near-boundary short deletion and insertion/replacement, muted speech, altered gain, channel imbalance, narration plus extra speech and an AV-offset control. Retain counts, lags, scores, gains and timestamps. The small Nature calibration in [the evidence](evidence/narration-calibration.jsonl) proves waveform discrimination for some controls. It does not qualify full AV sync, valid EOF control or the landscape fixture. R04 acceptance remains open until the complete fixture matrix runs.

### Red–green cases and failure boundaries

Record the expected baseline failure for each row. Keep one passing control at the same boundary so a broken setup does not satisfy red.

| Defect | New outcome assertion on the reproduced case | Adjacent behavior to preserve |
| --- | --- | --- |
| F01 · T01/T02 | Run independent JSON Schema and semantic checks for LF-suffixed ID, lone surrogate and multiline translation. The strict intake follows its published semantic policy. An invalid public POST creates no project, job or tool request. Exact migration bytes re-import successfully or fail without occupying a new result. | Valid BOM and existing stored v1, original bytes, explicit recorded-audio mode after Validate. |
| F02 · T03/T04 | Mock HTTP transport with the incomplete multiblock envelope, not the post-extraction provider helper. Assert no narrated artifact published, durable failure/ambiguity, one POST/reservation and zero replay. | Completed one-block provider fixture succeeds, wrong-request cached WAV is not accepted, imported WAV bypasses speech and budget. |
| F03 · T05/T07 | Remove only the author ticket from a copied real native project. Public open/download/export actions reach the correct healthy native branch using the retained authorization. | Rebuild requires source, corrupt sidecar remains blocked, media and OSP hashes unchanged. |
| F04 · T05/T06 | Change a real saved OSP's time.Points with valid source path/hash. Native export refuses it before CLI dispatch. A completed good export separately meets the decoded gate below. | Neutral keyframes and legitimate EOF padding accepted. Truncated or failed output does not replace prior MP4. |
| F05 · T04/T06/T09 | Retain a matching source/WAV/input identity, change the saved cue end, and exercise Studio alignment through its ordinary worker path. Check rejected/replaced timing with aligner execution or explicit repair. | Caption-only cache hit, previously pinned render WAV and native revision remain valid. |
| F06 · T09/T10 | Boot and read the healthy project next to one malformed snapshot. Exercise failure after lease acquisition and fail final snapshot publication with a deterministic barrier. Reopen shows recoverable state, not a permanently active job. | Existing unversioned read, one library owner, known artifacts and unresolved provider intent survive. |
| F07 · T08/T09 | Use two pages of one browser project and different prompts for the same scene/context. Page A commits A or is refused with stale preview. Inject failure after intent write and before enqueue to show one recoverable intended selection. | Valid prior package accepted, no-change Finish/Skip, pinned reuse, unapproved image/hash unchanged. |
| F08 · T07/T09/T10 | Request Stop while the final output is blocked; release it and verify both recorded stop outcome and actual artifact status. Test public download of current vs prior artifacts and duplicate dispatch via two requests. | Usable fast output persists through native failure and resume without re-encoding, user can recover a prior valid output. |

### Operation readiness scenarios

| Selected operation | Required and bypassed dependencies | Assertions at the public command and view |
| --- | --- | --- |
| Imported and already verified speech | Verified locked WAV or approved decoded rendition, then aligner only when needed. Avoid provider, voice mapping and budget. | Resume shows the correct stage; zero TTS calls even for two speakers with one configured voice. |
| Fresh TTS or unresolved submission | Only fresh authorized production checks provider settings and local budget. Unknown prior outcome never retries automatically. | One intent, one run, one request or explicit hold. Definitive and ambiguous outcomes present different recovery guidance. |
| Cached or queued image | Valid cached selections bypass Comfy for that image. Pending intent needs the compatible service/history; a socket alone does not establish readiness. | Known status or explicit recovery. Old job ID remains present across disconnect and exact receipt reconciliation. No new submission through a cache hit. |
| Fast-only, native-only, both, or saved-native export | Require only chosen/pending paths. Saved-native export requires the native tool and its own authorization/input identities. | Assert the entire target call sequence and artifact links/content. On partial failure, successful target remains usable, same hash on next run. Manual saved export is separate. |
| Multi-tab start, resize, disconnect and stop | Single owner under the project lock. Stage confirmation comes from actual worker state. | Two real tabs, controlled barriers, run identities, no overlapping mutation, actionable missing-worker response and honest late stop. No focus loss across state changes. |

## Reviewer and phase gates

Use the actual diff and test evidence per package. The [future implementation protocol](MASTER_REMEDIATION_PLAN.md#future-implementation-review-protocol) requires independent code and test-quality reviews plus scoped re-review of material fixes with GPT‑6.2 Medium. Preserve the prior 43 test definitions and rerun the three command groups at affected phase boundaries. Record blocked native, GPU or other mandatory evidence against the specific requirement and hold the associated acceptance claim. Live provider execution needs owner authorization. The [retained audit probes](evidence/probes.jsonl) and [media evidence](evidence/media.txt) are the portable record; ignored outputs are local provenance and may need regeneration.

Open defects override a green baseline. Live Gemini is outside the authorized run, and the Windows shell/owner OpenShot GUI remains outside automation. See [the remediation plan](MASTER_REMEDIATION_PLAN.md) for the approval gates.
