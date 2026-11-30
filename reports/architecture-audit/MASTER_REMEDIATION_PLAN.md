# Master remediation plan

**Audit target** `e22ad4d6c7e0218efef9a12a8065978217b8ad0b`. **Implementation requires explicit owner approval.** Start a separate implementation worktree. Preserve the integration branch, native revisions, UI style and local single-owner scope. The findings and evidence strength are in the [architecture audit](ARCHITECTURE_AUDIT.md).

## Order and gates

| Phase | Tasks | Exit gate |
| --- | --- | --- |
| A · Protect existing production | R01, R02, R03, R04 | Contract examples and old saved projects work. Recovery never automatically repeats uncertain TTS. Altered native narration fails before rendering, and native export works without the author ticket. |
| B · Make restart and consent reliable | R05, R06, R07 | Checkpoint recovery is truthful. A corrupt project leaves others usable. Two browser tabs cannot apply the wrong proposal. Queue/expiry behavior is deterministic against the supported local worker. |
| C · Make output state and UI reliable | R08 | Both deliverables have truthful availability, lineage and stop status. A real browser test covers interrupted and partially successful runs. Existing renderer and legacy suites pass. |
| Optional after gates | R09, R10, R11 | Adopt only work with observed benefit or an owner-approved scope change. |

R01/R02 and R03/R04 can be developed as independent small changes with agreement on test fixtures. R03 and R04 share native path ownership and must pass together. R05 and R07 share durable image/audio transitions with R06. R08 consumes native lineage from R03/R04 and the recovery state from R05–R07. Keep each task independently revertible. Tests for no TTS, no extra image jobs, and no native overwrite apply across phases.

## Implementation steps

### R01 · Stabilize portable v1 intake — mandatory

- **Problem and symbols** F01 and the documentation portion of F12. `studio_contract.read/validate/runtime/migrate_visual_story`, `MASTER_SCHEMA.json`, `GENERATION_PROMPT.md`, `Projects.create`, and Flask `new` disagree on some accepted values. Escaped lone surrogates, trailing LF in an ID and the translation multiline mismatch are reproduced.
- **Steps** Add the reproduced fixtures. Define a single parser and semantic rules with field paths and a consistent portability guide. Reject non-encodable text before any writes, and enforce full-match IDs. Keep semantic-only constraints documented. Document locale, field roles, max bytes/characters and defaults. Ensure migration opens a new destination atomically and refuses to overwrite. Test existing v1 snapshots before tightening the stored-ticket reader. Avoid forcing local TTS prerequisites on a usable recording.
- **Impact and conflicts** External authoring, review IDs, project initialization, migration and publishing metadata. Keeping old project hashes may require a grandfathered read or owner-approved migration. Provider limits remain under R02. Estimate medium.
- **Regression and acceptance** T01/T02/T12. Validate both examples, legacy migration, known imported v1, BOM, byte and character boundaries, strict IDs, surrogate handling, duplicate fields, unknown version, bad references and ordinal coverage. Invalid new import leaves no partial project and invokes no media tool.
- **Rollback and maintenance** Revert intake and docs as one change. No bulk rewrite. Keep test vectors under one authoritative entry point to prevent drift across web and migration.

### R02 · Protect the complete narration request and recovery — mandatory

- **Problem and symbols** F02. `lesson.gemini/speech_track/read_pcm`, `tts_routes.TTSRoutes.reserve`, `Projects.narration/import_audio/failure`. A stub incomplete response with multiple audio blocks returns the last block; a conventional WAV can be recovered without mapping it to the request.
- **Steps** Confirm documented response status/cardinality and payload limits for the configured API/model before writing the check. Keep exactly one request. Validate status and the entire expected response shape and WAV before accepting it. If multiple blocks are legal, define supported behavior from documented semantics before assembly. Persist a request fingerprint before submitting and match on recovery. Distinguish definitive rejection from ambiguous completion, with safe retry only when evidence supports it. Keep the ledger and immutable source; any live verification needs separately approved budget.
- **Impact and conflicts** Fresh TTS, imported speech, restart, local budget, legacy `lesson.py` callers. Existing valid WAVs need explicit provenance or a compatibility read. Changing production recovery globally can break legacy users. Estimate medium.
- **Regression and acceptance** T03/T04/T12. Transport fixture checks serialized request and statuses, bad WAV, wrong fingerprint, successful crash recovery, lost reply, rejected request, used budget and no duplicate sends. Recorded/mocked tests gate code; live service remains separately labeled.
- **Rollback and maintenance** Keep original WAVs and request records. Revert the reader only after preventing retry of newly recorded uncertain jobs. Maintain one request builder and one clear recovery decision.

### R03 · Isolate saved native access and revisions — mandatory

- **Problem and symbols** F03. `Projects.run/start/output/export` and Flask `detail/artifact/action` read/parse the source ticket before saved-native operations. An intact saved native fixture is rejected as narration when the author ticket is missing.
- **Steps** Dispatch native-export operation before source-ticket resolution. Load only the validated native revision and manifest. Expose a minimal recovery view to open/download/export intact native deliverables if source or compilation is unavailable. Require source material for rebuild. Keep exact saved hash, explicit new revision, and separate fast/native artifact lineage. Verify relative media and missing-link guidance.
- **Impact and conflicts** Open in OpenShot, Windows handoff, native export, historical revisions, copy/relink and rebuild. Do not relax containment or authorization, return stale video labeled as current, or bypass R04 checks. Estimate medium.
- **Regression and acceptance** T05/T07/T09. Copy a real native project, remove only its author ticket, and verify open/download and headless edited export. Build a separate revision with source restored; prior OSP bytes unchanged. Broken dependencies report a native-stage recovery message.
- **Rollback and maintenance** Preserve original paths, manifests and revisions. Revert dispatch/view change without deleting files. Treat the saved-native read path as an independent boundary.

### R04 · Enforce native audio integrity and export completion — mandatory

- **Problem and symbols** F04. `adapter.verify_narration/export/wait_for_export` and `studio_media.verify_native/export_native`. Modified `time.Points` passes the guard. MP4 acceptance currently checks only that a video and an audio stream exist.
- **Steps** Guard narration edit-affecting parameters using real saved OSP shapes. Validate authorized source and effective timing, preserve valid end-frame rounding, and decide how to report native additions that change narration audibility. Propagate terminal export status before publishing. Probe readable output, expected streams, relevant timing/duration and native profile according to the current revision. Verify with clips saved by the supported editor CLI.
- **Impact and conflicts** Existing native editor workflows, edits, project portability, frame padding, output validation. Don't equate source hash with audio identity after rendering or impose original montage timing on all native edits. Estimate medium.
- **Regression and acceptance** T05/T06. Use a real OSP fixture with neutral keyframes and tampered copies, including retime, media change, volume and boundary padding. Fake failed/cancelled/truncated output must not replace a usable export. A successful headless edit renders the intended visual change.
- **Rollback and maintenance** Revert stricter validators separately from launcher changes. Keep both previous and new exports, mark suspect outputs for inspection, and centralize checks shared by create, reopen and export.

### R05 · Make alignment a single validated cache decision — mandatory

- **Problem and symbols** F05. `Projects.align` rejects a modified manifest that `visual_audio.prepare` then accepts. Cache identity omits model provenance. `compile_timeline` trusts approved alignment shape and audio sample ownership.
- **Steps** Choose one authority for cache reuse. Pass an explicit regenerate decision to the lower-level aligner after a hash mismatch, or return its candidate only after shared verification. Include selected model/algorithm version in newly generated provenance. Keep owner-reviewed alignment separate from automatic outputs and require explicit repair of questionable timings. Preserve original and effective render WAV identities.
- **Impact and conflicts** Captions, timeline, imported audio, previous datasets and old demo/CLI. Avoid re-aligning on translation, reorder or visual-only changes. Migration of reviewed alignment needs evidence rather than a blanket invalidation. Estimate medium.
- **Regression and acceptance** T04/T06/T09. Change timing while leaving source, manifest identity and WAV hash intact; it must be rejected or recomputed. Test model swap, corrupt/absent WAV, imported/decoded duration, stable segment IDs and unchanged cache after a caption-only edit.
- **Rollback and maintenance** Treat upgraded alignment as a staged output, preserving prior bytes and provenance. Revert cache policy with a compatible reader. Do not introduce parallel fallback rules.

### R06 · Recover project state one project at a time — mandatory

- **Problem and symbols** F06. `Projects.__init__/list/get/save/start/run/mark`, `next_action`, and `/state`. One malformed snapshot prevents boot. Failure writing a final snapshot can leave an active-looking record after the job disappears.
- **Steps** Isolate bad entries and surface the folder/recovery action. Add explicit snapshot version, minimal schema checks, and unversioned-reader compatibility. Ensure boot failure cleans up the lease. Define observable state for a worker gone after a failed final write, with consistent previous snapshot repair. Observe worker exceptions and reconcile against the actual local job. Keep JSON replacement and existing SQLite lease. Move construction outside long snapshot locks only where safe.
- **Impact and conflicts** List, detail, restart/resume, error diagnostics and API projection. Do not casually replace files or regenerate locked media. Coordinate R05/R07/R08. Estimate medium.
- **Regression and acceptance** T04/T09/T10. One malformed project beside a healthy project leaves the library and healthy project usable. Process interruption, save denial and final publication failure preserve previous artifacts and show actionable status. No duplicate worker or provider request.
- **Rollback and maintenance** Back up snapshots before writing a new version. Keep old-reader export or a reversible migration. One parser and recovery path replaces ad hoc reads.

### R07 · Bind approval to the exact review and make image resume explicit — mandatory

- **Problem and symbols** F07/F09. `easylang_studio.action`, `studio_review.corrections`, `assets.html`, `Projects.request_scenes/images/select`, `studio_media.Comfy.generate`. A first tab confirmed the second tab's prompt in a local reproduction. Worker identity/version and ambiguous remote submission need a stated policy.
- **Steps** Submit a proposal fingerprint plus context with apply, then verify under the same mutation lock before scheduling. Keep selected scene subset and exact prompt. Consume the proposal only after durable intent. Classify known active, completed, failed, missing and ambiguous jobs. Bind cached results to the supported service/workflow identity and define what change requires explicit regeneration. Retain current validated images and provenance. Use a real readiness probe in Settings and keep ComfyUI on loopback.
- **Impact and conflicts** Two browser tabs, imports, retry, topology of reused images and selected image durability. Shared `.image-cache` policy depends on F06 migration. Avoid GPU restart tests using unrelated processes. Estimate medium.
- **Regression and acceptance** T08/T09. Apply A after B upload must either apply A exactly or reject staleness. Expired or unresolved Comfy ID remains actionable. Reconcile known jobs with no duplicate submission. Reject invalid payloads and preserve all unapproved scene hashes and previous versions.
- **Rollback and maintenance** Keep v1 package import and existing selected assets, permit re-preview of draft proposals. Roll back cache lookup without deleting image versions. Keep HTTP transport and state transition APIs aligned.

### R08 · Report truthful result lineage, progress and stop — mandatory

- **Problem and symbols** F08. `Projects.start/stop/mark/run/output/export/invalidate`, Flask `progress/artifact`, `project.html`, `production.js`. Stop at the final stage can disappear. Historical results are not uniformly labeled and an HTTP response alone cannot prove worker liveness.
- **Steps** Record stop request and outcome in state. Allow a successful final output to stay valid while communicating that the stage finished before stop could take effect. Derive per-result ready/stale/missing/historical from its source/revision and validation result. Keep downloads only for valid existing artifacts, with appropriate historical labels and repair actions. Expose a compact progress view and distinguish API connection from worker status. Preserve keyboard focus and refresh/reopen behavior across transitions.
- **Impact and conflicts** Production, Projects, Outputs, exports, logs and error handling. Coordinate with R03 and R06. Keep real counts, named statuses and one backend truth. Estimate medium.
- **Regression and acceptance** T07/T09/T10. Fixed fixtures cover final-stage stop, no-stop completion, partial output, stale fast output, old native export after rebuild, missing file, inactive-to-active poll, disconnected/stale state, keyboard focus and redacted diagnostics. Explicitly distinguish retained artifacts and current requested outputs.
- **Rollback and maintenance** Preserve route and artifact paths while changing the projection. Revert frontend and projection together. Keep enum/transition meanings documented once and assert any client mapping against them.

### R09 · Reduce coupling through command ownership — optional after R01–R08

- **Problem and symbols** F10. The Flask action edits raw state and mixes unrelated concerns. `Projects` carries storage, lifecycle and orchestration; extraction by size would not improve invariants.
- **Steps** Finish relocating mutation logic to narrow project commands while addressing R03/R07/R08, then evaluate remaining duplication. If multiple paths still validate state separately, extract the shared snapshot boundary. Keep functional adapter boundaries, no new framework or plugin abstraction.
- **Impact and conflicts** Forms, CLI fixtures and project commands. Avoid route changes in the same patch as a persistence migration. Estimate small after phase C.
- **Regression and acceptance** T07/T08/T10/T12. API and state behavior identical against fixtures. Review diff for removal of direct route writes and absence of circular imports.
- **Rollback and maintenance** Revert individual extractions without persistence changes. Remove redundant route handlers in the same change as their replacement.

### R10 · Bound resource usage where observed — optional unless measurements show release failure

- **Problem and symbols** F11. `studio_review.package` buffers the entire ZIP, and `new` and `import_audio` read entire uploads. Cache persistence retains multiple copies and unbounded run/version history over time.
- **Steps** Measure real 20-scene and near-limit cases on the supported machine. If required, use a capped/spooled archive and bounded upload handling, and keep expensive work outside globally shared locks. Document safe storage management and schedule retention only with owner approval.
- **Impact and conflicts** Review ZIP download, concurrent browser response, cache copies and user-owned versions. Never remove current or historical assets implicitly. Estimate small to medium proportional to observed bottleneck.
- **Regression and acceptance** T08/T10/T11. Document time, peak memory and disk by size. Preserve ZIP content and snapshot/no-delete guarantees. If scaling improvement is adopted, show measured benefit.
- **Rollback and maintenance** Revert buffering/streaming without touching persistent media. Prefer standard-library bounds and avoid a separate service.

### R11 · Broaden locale, format or performance coverage — optional

- **Problem and symbols** F12 and BR-19/20. `MASTER_SCHEMA.json`, `studio_media.caption_style/create_native`, native track labels, and fonts. Only German/English Master rendering is verified; no comparative throughput result supports model or renderer change.
- **Steps** Document verified scope in R01. If the owner approves another locale or template, add one real recorded fixture and probe glyphs/cues, labels and existing native/fast adapters. Choose formatting or font changes only where evidence requires them. Performance changes need a controlled same-input comparison.
- **Impact and conflicts** Additional languages, portrait tools and renderer defaults. Keep existing German/English captions readable, and keep supported model tooling offline unless explicitly authorized. Estimate based on the proposed additional format only.
- **Regression and acceptance** T06/T11/T12. Add fixture only for approved pair, verify both paths, and compare known-good frames. Benchmark only approved changes.
- **Rollback and maintenance** Remove optional additions without migrating existing projects. Keep legacy schema versions and current fixture hashes.

## Approval

The owner decides whether to approve the mandatory sequence, accept any residual risk, or authorize optional tasks. The requested independent document review is a separate open gate. See [review status](INDEPENDENT_REVIEW_STATUS.md).
