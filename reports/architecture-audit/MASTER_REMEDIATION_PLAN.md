# Master remediation plan

**Audit target** `e22ad4d6c7e0218efef9a12a8065978217b8ad0b`. **Implementation requires explicit owner approval.** Start a separate implementation worktree. Preserve the integration branch, native revisions, UI style and local single-owner scope. The findings and evidence strength are in the [architecture audit](ARCHITECTURE_AUDIT.md).

Execution sequencing, exact file allowlists and storage/transition decisions are in [Mandatory implementation package boundaries](WORK_PACKAGE_BOUNDARIES.md). Read both before approving a package.

## Terms and finding index

Read this before the package steps. The package boundaries document repeats the ID index so each document can be read alone.

| Term | Meaning here |
| --- | --- |
| Master, Master JSON | The portable lesson document defined by `MASTER_SCHEMA.json` and read by `studio_contract`. |
| ticket | The Master JSON for one lesson. The *author ticket* is the project's stored `master_ticket.json`; the native adapter's `--ticket` argument and the legacy slideshow `story_ticket.json` carry the same kind of document on other paths. |
| Studio | The local Flask application, single worker and project library in this repository, for one operator. |
| fast output | The FFmpeg render of Studio's compiled timeline (MP4 plus SRT). |
| native output | The OpenShot project (OSP) and its headless CLI render. |
| OSP | OpenShot project file; the owner-editable native montage. |
| rendition | The audio actually rendered into a deliverable: the Studio render WAV, or the authorized native narration bytes with their sample interval. |
| library | The folder holding project snapshots, artifacts, the lease and the operation journal. |
| lease | The SQLite single-owner lock on one library. |
| ledger | The TTS budget and quota ledger in `tts_routes.py`. |
| snapshot | One project's JSON state file. |
| journal | The append-only operation record specified in R06. |
| anchor, head, tail | The independent local checkpoint of the journal's last synced sequence and digest; the journal's last complete line; an intent event written but not yet anchored. |
| Comfy | The local ComfyUI worker used for scene images. |
| worker | The single process that runs project stages. |
| BRD, BR-n, AT-n | The owner-supplied business requirements document; its requirements traced as BR-01–BR-20 in [traceability](TRACEABILITY.md); acceptance tests referenced there. |

| ID | Finding (evidence in the [architecture audit](ARCHITECTURE_AUDIT.md)) | Package |
| --- | --- | --- |
| F01 | Portable v1 intake: schema, parser, runtime and the first write accept different values, and a surrogate can fail after partial creation. | R01 |
| F02 | An incomplete multi-block TTS response is accepted, and recovery trusts a conventionally named WAV without a request match. | R02 |
| F03 | Saved-native operations resolve the author ticket first, so an intact revision is unreachable without it. | R03/R04 |
| F04 | The native guard ignores `time` keyframes, and export publishes without terminal success or content checks. | R03/R04 |
| F05 | Alignment is blessed twice, model provenance is missing, and repair can overwrite the shared render WAV. | R05 |
| F06 | One malformed snapshot breaks the library; a failed final write can leave a "running" record with no worker. | R06 |
| F07 | Review apply rereads whichever proposal is current, and enqueue is not bound to the approved intent. | R07 |
| F08 | Output lineage, readiness and stop status disagree, and polling treats an HTTP response as liveness. | R08 |
| F09 | Comfy job and worker-model identity cannot be reconciled after an ambiguous submission (source-derived). | R07 |
| F10 | The Flask action edits project state directly (targeted improvement). | R09 |
| F11 | Review ZIP and upload reads grow with supported input; the mandatory part is R07 (targeted). | R07/R10 |
| F12 | Locale, voice and track-label scope is stated inconsistently; its documentation part is R01 (targeted). | R01/R11 |

Full evidence for each finding is in the [architecture audit](ARCHITECTURE_AUDIT.md); the ID index in [package boundaries](WORK_PACKAGE_BOUNDARIES.md) lists every R and T entry on one line.

## Order and gates

| Phase | Tasks | Exit gate |
| --- | --- | --- |
| A · Protect existing production | R01 → R06 → R02 → R03/R04 | Contract examples and old saved projects work. Recovery never automatically repeats uncertain TTS. Altered native narration fails before rendering, and native export works without the author ticket. |
| B · Verify derived media and consent | R05 → R07 | Checkpoint recovery is truthful. A corrupt project leaves others usable. Two browser tabs cannot apply the wrong proposal. Queue/expiry behavior is deterministic against the supported local worker. |
| C · Make output state and UI reliable | R08 | Both deliverables have truthful availability, lineage and stop status. A real browser test covers interrupted and partially successful runs. Existing renderer and legacy suites pass. |
| Optional after gates | R09, R10, R11 | Adopt only work with observed benefit or an owner-approved scope change. |

Work through the ordered packages against one pinned baseline. R06 lands its compatible reader and downgrade guard before R02–R08 write new durable fields. R03/R04 is a single package with one allowlist and one checkpoint: its revision authorization, narration guard and terminal-status checks pass T05/T06 before the ticket-independent native path is exposed. R05 requires native rendition pinning, and R07 uses R06 snapshot and job rules. R08 consumes validated native lineage and recovery projections. Keep earlier tasks independently revertible when their compatibility readers and durable protections remain active. Tests for zero unintended TTS, no extra image jobs and no native overwrite apply across phases.

## Implementation steps

### R01 · Stabilize portable v1 intake — mandatory

- **Problem and symbols** F01 and the documentation portion of F12. `studio_contract.read/validate/runtime/migrate_visual_story`, `MASTER_SCHEMA.json`, `GENERATION_PROMPT.md`, `Projects.create`, and Flask `new` disagree on some accepted values. Escaped lone surrogates, trailing LF in an ID and the translation multiline mismatch are reproduced.
- **Steps** Add the reproduced fixtures. Define a single parser and semantic rules with field paths and a consistent portability guide. Reject non-encodable text before any writes, and enforce full-match IDs. Keep semantic-only constraints documented. Document locale, field roles, max bytes/characters and defaults. Parse migration sources with the same duplicate-key and strict UTF-8 policy. Serialize the exact candidate bytes, validate them through new Master intake, then publish a new destination without replacement. Preserve the existing reader semantics for recognized stored v1 tickets with matching hashes, and report newly rejected values when importing or migrating. Test existing v1 snapshots before tightening the stored-ticket reader. Preserve the selected narration input mode when validating the form. If the browser requires the recording to be selected again after preview, keep Start blocked until that file is re-selected or the operator explicitly switches to generation. Do not silently invoke TTS. R02 moves voice prerequisites to the fresh request boundary.
- **Impact and conflicts** External authoring, review IDs, project initialization, migration and publishing metadata. Keeping old project hashes may require a grandfathered read or owner-approved migration. Provider limits remain under R02. Estimate medium.
- **Regression and acceptance** T01/T02/T12. Validate both examples, legacy migration, known imported v1, BOM, byte and character boundaries, strict IDs, surrogate handling, duplicate fields, unknown version, bad references and ordinal coverage. Invalid new import leaves no partial project and invokes no media tool.
- **Rollback and maintenance** Revert intake and docs as one change. No bulk rewrite. Keep test vectors under one authoritative entry point to prevent drift across web and migration.

### R02 · Protect the complete narration request and recovery — mandatory

- **Problem and symbols** F02. `lesson.gemini/speech_track/read_pcm`, `tts_routes.TTSRoutes.reserve`, `Projects.narration/import_audio/failure`. A stub incomplete response with multiple audio blocks returns the last block; a conventional WAV can be recovered without mapping it to the request.
- **Steps** Confirm documented response status/cardinality and payload limits for the configured API/model before writing the check. Check voices only when a new request is needed. Imported or already verified locked recordings align independently of the configured voice roster. Keep exactly one request. Validate status and the entire expected response shape and WAV before accepting it. If multiple blocks are legal, define supported behavior from documented semantics before assembly. Persist a request fingerprint before submitting and match on recovery. Distinguish definitive rejection from ambiguous completion, with safe retry only when evidence supports it. Keep the ledger and immutable source; any live verification needs separately approved budget.
- **Impact and conflicts** Fresh TTS, imported speech, restart, local budget, legacy `lesson.py` callers. Existing valid WAVs need explicit provenance or a compatibility read. Changing production recovery globally can break legacy users. Estimate medium.
- **Regression and acceptance** T03/T04/T12. Transport fixture checks serialized request and statuses, bad WAV, wrong fingerprint, successful crash recovery, lost reply, rejected request, used budget and no duplicate sends. Recorded/mocked tests gate code; live service remains separately labeled.
- **Rollback and maintenance** Keep original WAVs and request records. Revert the reader only after preventing retry of newly recorded uncertain jobs. Maintain one request builder and one clear recovery decision.

### R03/R04 · Native authority, integrity and export — mandatory, one package

- **Problem and symbols** F03/F04. `Projects.run/start/output/export` and Flask `detail/artifact/action` read and parse the source ticket before saved-native operations, so an intact saved native fixture is rejected as narration when the author ticket is missing. `adapter.verify_narration/export/wait_for_export` and `studio_media.verify_native/export_native` ignore `time.Points`, and MP4 acceptance currently checks only that a video and an audio stream exist.
- **One package, one order** Ticket-independent native access is only safe once the integrity guard exists, so both halves ship together and are tested in this order: **A** revision authorization, **B** narration and export integrity, **C** ticket-independent access. Part C is enabled only after A and B pass T05/T06.
- **Steps · A · revision authorization** Record each editable revision's ID, project-local OSP and manifest paths, immutable manifest hash, exact source/rendition identity and immutable sample interval when the revision is created. On older revisions, validate congruence with any independently retained authorized source, rendition and interval evidence; if it is missing, enter recovery and require owner confirmation with corroborating bytes before export. Never regenerate or infer the original audio. Keep the exact saved hash, an explicit new revision, and separate fast and native artifact lineage. Verify relative media and missing-link guidance. For existing revisions that use project-wide `audio.wav`, preserve its bytes and path and never overwrite it as part of alignment repair. A verified relink operates on a copy with matching source hash and requires owner action.
- **Steps · B · narration and export integrity** Guard narration edit-affecting parameters using real saved OSP shapes. Validate authorized source and effective timing, preserve valid end-frame rounding, and report additions that change the rendered narration's audibility or timing as a narration-integrity failure. Verify the linked file and revision-sidecar identity before reading expected values from them. Propagate terminal export status before publishing. Probe complete readable output, expected streams, relevant timing and duration, and the native profile according to the current revision. Record OSP and resolved active media digests before rendering and check them again before publishing. If supported native files cannot be resolved or change during export, fail validation, preserve the old result and report the dependency. Verify with clips saved by the supported editor CLI, and keep the guard's second caller, `native_video_editor_experiment/acceptance_cli.py`, covered by its own test.
- **Steps · C · ticket-independent access** Dispatch the native-export operation before source-ticket resolution. Load only the selected native revision and its independently anchored authorization. Expose a minimal recovery view that can open, download and export intact native deliverables when the source or compilation is unavailable. Require source material for rebuild.
- **Impact and conflicts** Open in OpenShot, Windows handoff, native export, historical revisions, copy and relink, rebuild, and the existing native editor workflows, edits, project portability, frame padding and output validation. Do not relax containment or authorization, return stale video labeled as current, equate a source hash with audio identity after rendering, or impose original montage timing on native edits. Estimate medium.
- **Regression and acceptance** T05/T06/T07, with the recovery-state cases staying with R06/T09. Copy a real native project, remove only its author ticket, and verify open, download and headless edited export through the guarded path. Build a separate revision with source restored and confirm the prior OSP bytes are unchanged. Broken dependencies report a native-stage recovery message. Use a real OSP fixture with neutral keyframes and tampered copies, including retime, media change, volume and boundary padding. Fake failed, cancelled or truncated output must not replace a usable export. A successful headless edit renders the intended visual change and passes the decoded content and sync controls against the authorized source.
- **Rollback and maintenance** Preserve original paths, manifests and revisions. Revert the dispatch and view change without deleting files, and revert launcher changes separately. If integrity validators must roll back, keep the protected export path or disable native publication until the guards return. Keep both previous and new exports, mark suspect outputs for inspection, and centralize checks shared by create, reopen and export. Treat the saved-native read path as an independent boundary.

### R05 · Make alignment a single validated cache decision — mandatory

- **Problem and symbols** F05. `Projects.align` rejects a modified manifest that `visual_audio.prepare` then accepts. Cache identity omits model provenance. `compile_timeline` trusts approved alignment shape and audio sample ownership.
- **Steps** Give Projects.align sole authority for Studio cache reuse. On an accepted hash/provenance match return the saved alignment. On a confirmed miss, pass an explicit lower-level no-cache directive for Studio, leaving legacy defaults intact. Reuse an existing verified render WAV for alignment-only repair. A needed different decode gets a fresh path and hash; keep old revisions' pinned bytes and links. Include selected model/algorithm version in newly generated provenance. Keep verified pre-existing, manually reviewed alignment untouched during unrelated changes. Record provenance when available and require explicit repair when proof is missing. Existing native editorial timing stays in the saved OSP. Preserve original and effective render WAV identities.
- **Impact and conflicts** Captions, timeline, imported audio, previous datasets and old demo/CLI. Avoid re-aligning on translation, reorder or visual-only changes. Migration of reviewed alignment needs evidence rather than a blanket invalidation. Estimate medium.
- **Regression and acceptance** T04/T06/T09. Change timing while leaving source, manifest identity and WAV hash intact; it must be rejected or recomputed. Test model swap, corrupt/absent WAV, imported/decoded duration, stable segment IDs and unchanged cache after a caption-only edit.
- **Rollback and maintenance** Treat upgraded alignment as a staged output, preserving prior bytes and provenance. Revert cache policy with a compatible reader. Do not introduce parallel fallback rules.

### R06 · Recover project state one project at a time — mandatory

- **Problem and symbols** F06. `Projects.__init__/list/get/save/start/run/mark`, `next_action`, and `/state`. One malformed snapshot prevents boot. Failure writing a final snapshot can leave an active-looking record after the job disappears.
- **Steps** Isolate bad entries and surface the folder/recovery action. Add explicit snapshot version, minimal schema checks, and unversioned-reader compatibility. Ensure boot failure cleans up the lease. Define observable state for a worker gone after a failed final write, with consistent previous snapshot repair. Observe worker exceptions and reconcile against the actual local job. Keep JSON replacement and existing SQLite lease. Move construction outside long snapshot locks only where safe.
- **Impact and conflicts** List, detail, restart/resume, error diagnostics and API projection. Do not casually replace files or regenerate locked media. Coordinate R05/R07/R08. Estimate medium.
- **Regression and acceptance** T04/T09/T10. One malformed project beside a healthy project leaves the library and healthy project usable. Process interruption, save denial and final publication failure preserve previous artifacts and show actionable status. No duplicate worker or provider request.
- **Rollback and maintenance** Back up snapshots into an isolated archive. Do not run the old binary against the migrated library; its reader ignores new version fields. Downgrade into a separate library under the lease only after carrying forward unresolved TTS/Comfy markers and verified outputs or isolating affected projects from submission. Test restore of a pre-submission backup after an ambiguous send. Never let an old snapshot or clean ledger reset intent. One parser and recovery path replaces ad hoc reads.

### R07 · Bind approval to the exact review and make image resume explicit — mandatory

- **Problem and symbols** F07/F09. `easylang_studio.action`, `studio_review.corrections`, `assets.html`, `Projects.request_scenes/images/select`, `studio_media.Comfy.generate`. A first tab confirmed the second tab's prompt in a local reproduction. Worker identity/version and ambiguous remote submission need a stated policy.
- **Steps** Use strict bounded JSON at correction import. Keep the portable shape and distinguish base scene prompt, shared guidance and effective prompt. Send proposal and context fingerprints with selected scene IDs. Under the existing lock, validate, persist exact intent and claim/queue the run as one command. A competing/stale proposal is rejected. If enqueue fails after persistence, the UI shows saved retryable work, and retry reuses that intent. Resolve any recorded uncertain or active Comfy job before considering an unrelated cache hit. An exact matching receipt can close a job if its artifact validates. If the job cannot be reconciled, block resubmission until explicit operator resolution. Bind shared cache to verified service, workflow and installed model identity; withhold shared reuse if evidence is unavailable. Preserve prior project-owned selections. Restore a missing reused file only by verifying an exact hash; otherwise report all affected scenes and require explicit replacement. Build review ZIPs into a temporary disk-backed file, verify safe names and contents, clean up after response/failed build, and return an actionable space error without holding the mutation lock. A Settings readiness check verifies compatible API behavior over loopback.
- **Impact and conflicts** Two browser tabs, imports, retry, topology of reused images and selected image durability. Shared `.image-cache` policy depends on F06 migration. Avoid GPU restart tests using unrelated processes. Estimate medium.
- **Regression and acceptance** T08/T09. Apply A after B upload must either apply A exactly or reject staleness. Expired or unresolved Comfy ID remains actionable. Reconcile known jobs with no duplicate submission. Reject invalid payloads and preserve all unapproved scene hashes and previous versions.
- **Rollback and maintenance** Keep v1 package import and existing selected assets, permit re-preview of draft proposals. Roll back cache lookup without deleting image versions or unresolved journal records. Keep HTTP transport and state transition APIs aligned.

### R08 · Report truthful result lineage, progress and stop — mandatory

- **Problem and symbols** F08. `Projects.start/stop/mark/run/output/export/invalidate`, Flask `progress/artifact`, `project.html`, `production.js`. Stop at the final stage can disappear. Historical results are not uniformly labeled and an HTTP response alone cannot prove worker liveness.
- **Steps** Record stop request and outcome in state. Allow a successful final output to stay valid while communicating that the stage finished before stop could take effect. Derive readiness per operation and availability per result. Use current dependency hashes for Studio outputs and verified native export revision plus active media digests for claims of currentness. Native exports without trustworthy dependency evidence are labeled with the actual revision/time as historical. Existing native revisions remain accessible when author inputs fail independently. Keep downloads only for valid existing artifacts, with appropriate historical labels and repair actions. Expose a compact progress view on the current URL, with stage/running job identity and last verified progress as separate fields from HTTP polling success and generic snapshot timestamp. A degraded or missing worker state uses the R06 recovery outcome. Update server and bundled client together. Keep a genuine last success and update stale idle tabs without restarting work. Preserve keyboard focus and refresh/reopen behavior across transitions.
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
- **Steps** Measure real 20-scene and near-limit cases on the supported machine. R07 alone owns disk-backed review packaging and storage failure recovery. R10 can tune other upload, cache and storage bottlenecks only after those measurements. Document safe storage management and schedule retention only with owner approval.
- **Impact and conflicts** Review ZIP download, concurrent browser response, cache copies and user-owned versions. Never remove current or historical assets implicitly. Estimate small to medium proportional to observed bottleneck.
- **Regression and acceptance** T08/T10/T11. Document time, peak memory and disk by size. Preserve ZIP content and snapshot/no-delete guarantees. If scaling improvement is adopted, show measured benefit.
- **Rollback and maintenance** Revert optional tuning without touching persistent media or removing the mandatory R07 ZIP safety boundary. Prefer standard-library bounds and avoid a separate service.

### R11 · Broaden locale, format or performance coverage — optional

- **Problem and symbols** F12 and BR-19/20. `MASTER_SCHEMA.json`, `studio_media.caption_style/create_native`, native track labels, and fonts. Only German/English Master rendering is verified; no comparative throughput result supports model or renderer change.
- **Steps** Document verified scope in R01. If the owner approves another locale or template, add one real recorded fixture and probe glyphs/cues, labels and existing native/fast adapters. Choose formatting or font changes only where evidence requires them. Performance changes need a controlled same-input comparison.
- **Impact and conflicts** Additional languages, portrait tools and renderer defaults. Keep existing German/English captions readable, and keep supported model tooling offline unless explicitly authorized. Estimate based on the proposed additional format only.
- **Regression and acceptance** T06/T11/T12. Add fixture only for approved pair, verify both paths, and compare known-good frames. Benchmark only approved changes.
- **Rollback and maintenance** Remove optional additions without migrating existing projects. Keep legacy schema versions and current fixture hashes.

## Future implementation review protocol

Each implementation package requires its own explicit owner-approved plan boundary. Before editing, record the baseline SHA, exact file allowlist, invariant, acceptance and rollback. After editing, capture the actual diff against that baseline, the unchanged red/green assertion for reproduced defects, targeted tests for the direct feature and affected existing features, and artifact evidence. Record expected and observed results, versions and fixture hashes in the package report.

Use the installed Elephant Goldfish workflow with fresh contexts, `gpt-6.2-sol` and Medium unless the owner later authorizes a different GPT‑6.2 variant or configuration. Give implementation and test-quality reviewers disjoint scopes. Give the code reviewer the actual diff plus relevant source and invariants. Give the test-quality reviewer the actual test diffs, fake boundary definitions, red and green evidence and observably affected callers. Resolve blockers, then re-review changed hunks and affected dependencies with fresh reviewers. Record reviewer IDs, model, effort, revisions, evidence and measured usage or “unavailable.” A missing required review or blocked acceptance test leaves the gate open.

At each phase boundary run the affected end-to-end fixtures, existing 43-test command groups and approved regressions. The final independent engineering gate checks outstanding findings, phase evidence, native content/sync, backward compatibility and rollback. Obtaining planning approval does not itself pass implementation or engineering acceptance. Keep live TTS and owner desktop/OpenShot GUI outside automation.

## Approval

**Decision requested:** approve the planning baseline and name the first implementation package or scope to authorize. Accepting residual risk and authorizing optional tasks (R09–R11) are separate choices.

**Gate status:** the bounded R1–R4 document review is complete; the E1–E4 corrections have not been re-reviewed and no package is approved. Stated once in [independent review status](INDEPENDENT_REVIEW_STATUS.md). The first package is the owner's choice; R01 is the recommendation.
