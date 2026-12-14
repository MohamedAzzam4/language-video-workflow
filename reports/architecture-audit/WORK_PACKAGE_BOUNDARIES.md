# Mandatory implementation package boundaries

This is a reviewed planning artifact, not permission to edit. Candidate `e22ad4d6c7e0218efef9a12a8065978217b8ad0b`. Scope is deliberately inside the current Flask application, single executor and file-backed projects. References R01–R11, T01–T12 and F01–F12 use the existing [plan](MASTER_REMEDIATION_PLAN.md), [tests](TESTING_PLAN.md) and [audit](ARCHITECTURE_AUDIT.md).

## Terms and IDs

| Term | Meaning here |
| --- | --- |
| Master, ticket | The Master JSON lesson document. The *author ticket* is the project's stored `master_ticket.json`; the native adapter's `--ticket` argument is the same document. |
| OSP | The OpenShot project file, which owns the native montage. |
| rendition | The audio actually rendered into a deliverable (Studio render WAV, or authorized native narration bytes and their sample interval). |
| library, lease | The folder holding project snapshots, artifacts and the journal; the SQLite single-owner lock on it. |
| ledger | The TTS budget and quota ledger in `tts_routes.py`. |
| journal, anchor | The append-only operation record at the library root, and the independent checkpoint of its last synced sequence. |
| fast, native | Studio's FFmpeg render path, and the OpenShot headless CLI path. |
| build | The repository's existing check for a package: the three regression command groups in the [testing plan](TESTING_PLAN.md), run at a phase boundary. |
| BRD | The owner-supplied business requirements document, traced as BR-01–BR-20 in [traceability](TRACEABILITY.md). |

| ID | Meaning |
| --- | --- |
| R01 | Stabilize portable v1 intake. |
| R02 | Protect the complete narration request and recovery. |
| R03/R04 | Native authority, integrity and export. One package: revision authorization, narration guard, then ticket-independent access. |
| R05 | Make alignment a single validated cache decision. |
| R06 | Recover project state one project at a time, with the operation journal. |
| R07 | Bind approval to the exact review and make image resume explicit. |
| R08 | Report truthful result lineage, progress and stop. |
| R09 | Reduce coupling through command ownership (optional). |
| R10 | Bound resource usage where observed (optional). |
| R11 | Broaden locale, format or performance coverage (optional). |
| F01–F12 | Mandatory findings F01–F09 and targeted improvements F10–F12, defined with evidence in the [architecture audit](ARCHITECTURE_AUDIT.md). |
| T01–T12 | Acceptance surfaces defined in the [testing plan](TESTING_PLAN.md). |
| BR-01–BR-20, AT-01–AT-08 | Business requirements and acceptance tests in [traceability](TRACEABILITY.md). |

## Dependency order and write allowlist

Apply and review in this order. Each checkpoint must build and pass targeted regressions before the next package begins. R03/R04 is one package with one allowlist and one checkpoint, and it is the only package that may expose a ticket-independent native path. Write only listed files in the approved package. Listed paths are **Modify** unless marked **Create**, and a named **Create** file is pre-authorized by this table. No deletions. Test fixtures belong to temp directories or existing recorded fixture paths documented in the test plan. No routine commits to `main` or the integration worktree. Any file that is not listed, any new module beyond a named **Create**, or any data format change needs a scope update before editing.

| Package | Changed files and primary ownership | Checkpoint |
| --- | --- | --- |
| R01 | `studio_contract.py`, `MASTER_SCHEMA.json`, `GENERATION_PROMPT.md`, `studio_media.py` no-replacement atomic publish (`atomic_bytes`), `studio_production.py` creation/ticket reader, `easylang_studio.py` import/validate handlers, `templates/production/new.html`, `test_studio_contract.py`, `test_studio_production.py`, `pilots/studio_browser_check.py` | T01/T02; prove mode retention and strict new intake with old stored reads. |
| R06 | `studio_production.py` snapshot/lease/job registry, journal and anchor, `studio_media.py` durable append and fsync primitive for `operations.jsonl`, `easylang_studio.py` lookup/list, `templates/production/projects.html`, `templates/production/project.html`, `test_studio_production.py`, `pilots/studio_browser_check.py` | T09/T10; per-project recovery and compatible no-write adapter before introducing new durable fields. |
| R02 | `lesson.py` request/envelope boundary, `tts_routes.py` reservation boundary, `studio_contract.py` runtime voice validation ownership, `studio_media.py` durable write primitive for the intent record, `studio_production.py` narration intent/recovery, `visual_audio.py` transcript mapping if used by alignment, `test_lesson.py`, `test_studio.py`, `test_studio_production.py` | T03/T04; actual HTTP seam with mocked transport, paid replay blocked across restore. |
| R03/R04 | `studio_production.py` native revision records, dispatch, export publication; `studio_media.py` validated revision locator, stream and dependency validation; `easylang_studio.py` native routes; `templates/production/project.html`; `native_video_editor_experiment/adapter.py` native interpretation and terminal status; `native_video_editor_experiment/acceptance_cli.py` guard's second caller, exercised by the T05/T06 acceptance run; `native_video_editor_experiment/test_adapter.py`; `test_studio_production.py`; `pilots/studio_native_check.py`; `pilots/studio_browser_check.py`; **Create** `native_video_editor_experiment/verify_native_media.py` decoded narration and AV sync verifier, **Create** `native_video_editor_experiment/test_verify_native_media.py`, **Create** `native_video_editor_experiment/fixtures/native-media/` fixture directory | T05/T06/T07; one checkpoint: revision authorization, guard and terminal-status checks pass before ticket-independent open/download/export, with decoded narration and sync evidence for the accepted fixtures. |
| R05 | `studio_production.py` Studio cache decision, `visual_audio.py` reuse/force path, `visual_timeline.py` resolved rendition reference, `test_visual_audio.py`, `test_visual_timeline.py`, `test_studio_production.py`, `pilots/studio_integration.py` | T04/T06/T09; derived WAV and cues publish only together, legacy/demo scope verified. |
| R07 | `studio_review.py` intake/manifest/package, `REVIEW_SCHEMA.json` compatible clarifications, `studio_production.py` atomic review command and image reconciliation, `studio_media.py` Comfy transport, `easylang_studio.py` form/settings/ZIP response, `templates/production/assets.html`, `templates/production/settings.html`, `test_studio_production.py`, `pilots/studio_browser_check.py` | T08/T09; exact multi-tab intent, same-job resume or hold, bounded ZIP. |
| R08 | `studio_production.py` stop/lineage projection values, `easylang_studio.py` shared readiness/download projection, `templates/production/project.html`, `templates/production/projects.html`, `static/production.js`, `test_studio_production.py`, `pilots/studio_browser_check.py` | T07/T09/T10; terminal, stop, stale polling/links and partial results end to end. |

Each phase can also update the existing module index in `reports/studio-integration/README.md`, `reports/architecture-audit/TRACEABILITY.md`, and **Create** one evidence Markdown per package under the audit evidence directory after owner approval. These are documentation updates. Run the three existing regression commands at phase boundaries. An accepted merge or green checkpoint never authorizes a second package automatically.

## Contract decisions by package

### R01 · Intake, migration and existing projects

New import and migration share reject-on-duplicate, strict UTF-8 scalar encoding, optional leading UTF-8 BOM, published encoded-size cap, strict ID full match and documented CLI/runtime-only semantic rules. Segment text/translation remain single-line printable text. Other descriptive fields can contain valid Unicode and allowed formatting; reject unpaired surrogates before any publication. Existing hash-matched v1 may reopen through the current compatibility validator; use a visible recovery message if the persisted document fails that historical contract. Store original bytes with the recorded hash. Serialize migration before touching the destination, reparse exact bytes, stage in its directory and publish with a no-replacement atomic rename on Windows. Artifacts from a failed creation never get a discoverable snapshot. In Validate, keep the declared recording choice, signal browser file re-selection, and require explicit switch to generation.

### R06 · Durable project state and downgrade

Put a single reader/writer in the project command layer. Add top-level integer `snapshot_version`, with absence interpreted as the historical shape. Validate project ID, ticket hash, existing status and required container types for stages, results, audio and versions before constructing a view. In new snapshots require the same fields plus known version. Keep unknown fields when round-tripping legacy snapshots and do not rewrite merely on list/read. An invalid or unknown project entry exposes only project location and an actionable restore message; do not run or auto-repair it. Other projects remain accessible. Unwind the lease if initialization as a whole fails. Queued/running persisted state without current execution ownership is interrupted, unless the current owner still holds explicit in-memory recovery from a failed snapshot publish. On a transient write failure retry once through existing safe write semantics, keep last valid snapshot and expose recovery without dropping runnable work invisibly. Startup reconciles persisted run ID; it does not start pending remote work. Make cleanup idempotent.

| Snapshot/job case | Project view and command |
| --- | --- |
| Historical or v1 snapshot | Require matching directory ID, well-formed recorded ticket hash (check current Master bytes only in commands that need them), known core status and object maps for stages and results. Audio is a verified record or null. Optional alignment/delivery/image history, run data and job/stop state are absent until used. A present malformed field produces per-project recovery. |
| Active persisted run with a live owned job | Show queued/running/retrying as applicable. Start is rejected, Stop targets this run ID, and status uses actual worker events. |
| Queued/running/retrying without a job, in this process or at boot | Present interrupted and preserve intent/receipts. Resume depends on reconciliation; Stop reports no live matching run. |
| Enqueue failure after durable intent | Do not leave live ownership or offer Stop. Show saved recoverable work; Resume claims the same intent after repair and revalidation. |
| Final publication failed after worker exits | Remove live ownership, keep a distinct in-process pending-publication marker and last good state. Resume cannot race the exact terminal publication retry. If it remains unwritable, present an actionable degraded/read-only state. At restart use journal and verified artifacts to reconstruct interruption or terminal result. |

**R06 operation journal protocol.** The journal is a small append-only file at the library root, `operations.jsonl`, outside restored per-project snapshot sets, under the existing lease. Its *head* is the last complete line, a *prefix* is the journal as read after a restore, and the *anchor* is an independent local checkpoint of the last synced sequence and digest, kept outside the copied library and its normal backup set at `%LocalAppData%/EasyLangStudio/operation-heads/<library_uuid>.json`. *Enrollment* assigns the library UUID once; *recovery-only* withholds provider work for affected projects until the owner reconciles.

1. **Enroll once.** Assign the stable library UUID during explicit enrollment. Never auto-enroll a restored or pre-existing unknown library as new.
2. **Check the anchor.** Before any provider operation, compare the live journal head with the anchor. A mismatch, a missing anchor, or a restored or unknown library puts the affected projects in recovery-only.
3. **Write intent.** Flush and sync one intent event carrying the project directory UUID, provider and operation, request fingerprint and correlation ID. A journal append failure blocks submission.
4. **Sync the anchor.** Update and sync the anchor only after the intent event is durable. A crash between steps 3 and 4 leaves an unanchored tail.
5. **Submit once.** POST only after the anchor is synced. No provider may infer a fresh request from absent evidence.
6. **Record the receipt.** After validation, append the correlated receipt with status, returned identifiers and artifact hashes.
7. **Reconcile.** On restore and at startup, reconcile the journal against each project snapshot. A terminal receipt closes an intent only with the exact matching correlation ID and a later sequence; an older receipt with the same fingerprint cannot clear a newer intent.
8. **Never rewrite history.** Append only. The quota ledger proves usage counters only, never submission intent.

| Journal and anchor state | Allowed provider action |
| --- | --- |
| Head matches the anchor, no unanchored tail, no unresolved intent | Normal work. |
| Intent durable, anchor not yet synced (unanchored tail) | Hold that operation; no POST until reconciliation. |
| Prefix missing a committed tail | Incomplete even when the prefix parses; hold. |
| Journal missing, corrupt or incomplete | Withhold affected projects from provider work until owner reconciliation. |
| Unresolved or ambiguous intent while the snapshot claims ready | The journal wins; hold and require owner reconciliation. |
| Terminal receipt with the exact correlation ID, a later sequence and validated artifacts | Closes the intent; verified media may be reused; no new POST. |
| Older receipt, same fingerprint, different or earlier correlation ID | Cannot clear the newer intent. |
| Anchor missing or corrupt, or library restored or unknown | Recovery-only for affected projects, even if the restored journal is structurally valid. |
| Legacy unresolved marker present | Protective hold until reconciled. |

Preserve verified local artifacts. A legacy unresolved marker that predates the journal stays protective.

Downgrade uses a separate library under its own lease. Copy only verified legacy-safe snapshots and reachable artifacts. Carry forward current unresolved provider intent and known media/revision pointer requirements. If an old binary cannot safely read a job state or might trust an unmatched conventionally named WAV, withhold that project from the downgrade library and retain the protective reader for reconciliation. Never restore a pre-submission snapshot in place and reopen it with an older binary.

### R02 · Request intent and provider qualification

Voice resolution is used only for a fresh TTS request. Keep the existing serialized request identity from `lesson.py`, extended in stored Studio intent to bind provider endpoint/revision, model, exact canonical request hash and a non-secret local budget reservation identifier. Keep legacy callers on current interfaces unless their tested behavior is affected. Under project ownership, verify no compatible locked recording and no unresolved intent, reserve the local budget, publish intent with fingerprint in the independent library journal and project snapshot, then make one POST. A failure between reservation and send can use a budget slot without making a request; never reconstruct permission to send after an uncertain boundary. Save provider bytes and metadata for the matching request before publishing locked state. Read only records that match the intent, file identity and authorized bytes.

Persist distinct confirmed completion, documented definitive rejection, and uncertain states. Unknown status, an unrecognized block shape or fingerprint mismatch does not publish audio or permit an automatic retry. Store no provider credentials or raw provider response in project diagnostics. Preserve legacy locked verified recordings and block uncertain legacy states. Before authorizing this package's implementation, pin the configured endpoint/model, documented completion status, legal block cardinality and serialized payload limits, and review an offline provider-envelope fixture. If documentary evidence is unavailable, leave fresh production TTS behavior unqualified and require owner disposition. No live spend is granted here.

### R03/R04 · Native authority, integrity and export (one package)

One package, one allowlist and one checkpoint. Implement and test in this order, because ticket-independent native access is only safe once the guard exists: **A** revision authorization, **B** narration and export integrity, **C** ticket-independent access. Part C is enabled only after A and B pass T05/T06.

**A · Revision authorization.** An editable revision stores its ID, project-local OSP/manifest paths, independent manifest SHA‑256, authorized original/rendition hashes and immutable sample interval. Preserve a legacy shared render WAV if referenced and keep file-opening and download behavior usable even if Master intake fails. Resolve existing absolute media links through validated prior evidence or an explicit verified relink. A missing/changed sidecar, identity mismatch or inability to independently corroborate a legacy revision blocks native export and displays recovery. The OSP remains owner-editable. Rebuild requires Master inputs and publishes a new revision without replacing prior bytes.

**B · Narration and export integrity.** Limit automatic export qualification to supported saved-OSP edits: picture/caption layout, styling, and timing can change; narration clip/path/sample range stays locked. Accept a constant neutral playback-rate/time mapping, original effective channel map, and unchanged volume, mute and effects. The supported track rule is one rule: exactly one narration clip on the locked Narration track, no second active audio-bearing clip, no second audio track, and no mixer or effect capable of modifying narration; picture, caption and label tracks may be added or edited only while those narration controls stay verifiably unchanged and the render passes its qualification controls. When inspection cannot establish audibility or the mapping, withhold Studio native publication and preserve the OSP for owner resolution. This is a conservative release profile for the BRD's image/caption editing paths. Any additional audio authoring profile needs separate owner review. Resolve active dependency paths under the project root or through independent owner-verified relink evidence, and fail closed for unknown or nondeterministic inputs. Validate and hash active linked media, and apply the supported OpenShot headless CLI terminal-state check before publishing. The observed result has state completed. Require that exact terminal value and a valid final probe under the supported CLI profile. An unavailable terminal status or unresolved material media leaves the last good output in place. Compare OSP and dependency digests before and after. Preserve legitimate EOF frame rounding. Picture, caption and label tracks stay allowable exactly as the rule above states: additions must not change authorized audible narration or cause the render to fail its qualification controls. Runtime rejects unverified or audio-affecting native edits in the supported revision profile; it does not claim that a stream-existence probe proves content. Validator rollback keeps these guards active or disables native publication. T05/T06 separately prove actual decoded narration and synchronized cue frames for the accepted fixture profiles. Record operational profile limits rather than certifying arbitrary user edits from those fixtures.

**C · Ticket-independent access.** Resolve the selected native revision and its independently anchored authorization before any source-ticket lookup, so an intact revision opens, downloads and exports without the author ticket. Rebuild still requires source material, and an uncorroborated legacy revision stays in recovery with an owner action.

### R05 · Alignment and rendition promotion

Use only the Studio-level verified cache decision. Store identity over source, authorized render rendition, model identity and algorithm revision, retaining distinct observed output hashes. If an outer check fails, the Studio call explicitly bypasses inner reuse while legacy defaults stay available. Use a frozen pathname/hash for a verified rendition referenced by an OSP; if a new decode is needed it is published at a separate digest-bound path. Stage the new alignment and rendition, then advance the pointer only after both validate. Old evidence or reviewed timings remain unchanged except under explicit repair. Rollback restores a verified compatible pointer and manifest/WAV pair, with saved native revisions continuing to resolve old pinned bytes.

### R07 · Selected review and local image jobs

A preview binds canonical proposal bytes and context via a proposal digest. The apply command receives that digest and a user-selected subset of the preview's scene IDs. The apply command compares it with the current draft and review context under one lock, records accepted intent including scene IDs and base prompts, and claims/queues that intent. A crash between write and enqueue leaves resumable intent; retry does not reread a different proposal. Draft cleanup is after durable acceptance and is idempotent. A competing or stale submission receives a refresh/re-preview action. Bounds and scalar validation precede serialization. Preserve the exact v1 review ID projection: canonical hash of the existing project UUID and original v1 payload, including the original prompt field value. New explanatory fields are outside the v1 digest. Keep old correction packages readable, and assemble shared guidance once.

Reconcile saved image-job identity before unrelated cache lookup. Use configured local service/workflow identity, the persisted job ID and exact associated receipt. Shared cache reuse requires verified identity of weights in the compatible active worker. A saved digest receipt alone supplies historical identity. Confirm the current active worker identifies the exact loaded/configured model weights represented by the receipt. A changed same-path file or unavailable proof bypasses shared cache; do not infer loaded weights solely from filesystem contents. Preserve verified project-owned selections and exact same-job receipts. Known completed jobs can publish verified bytes. Before POST persist one client-generated UUID as the provisional ID and send it as both request `prompt_id` and `client_id`. Validate the returned `prompt_id` as a single parseable UUID and persist it separately in the correlated receipt before polling. Preserve both when they differ. After receipt-write loss, accept provisional-ID queue/history only if the pinned worker returns that exact ID with matching stored service, request identity and client association. Otherwise keep the intent on hold; no unrelated lookup can authorize a resubmit. Active jobs remain attached. Known rejection can report retry eligibility only when evidence establishes the job did not run, and a transport ambiguity, expired history or service change leaves a hold with explicit owner resolution. A valid unrelated cache hit cannot clear the pending ID. Under the project lock capture one immutable list of safe archive names, selected asset paths and expected digests from the review manifest. Release the lock before packaging. Stream each exact entry into a disk-backed temporary ZIP, hashing the bytes actually written and comparing to the captured digest. Withhold the response and discard the temporary ZIP on mismatch or I/O failure. A later selection is irrelevant to this frozen snapshot. Preflight selected byte/headroom against all entries including repeats. Keep storage failure recoverable even if free space changes. Use bounded-lifetime cleanup; surface I/O errors and clean it up on response finish or failure without holding a global mutation lock. Do not auto-delete owner assets.

### R08 · Result projection and stop

One read-only projection supplies initial templates, `/state`, and artifact authorization. Status precedence is missing/invalid first, then verified historical/stale, then verified current. Retain ready results for unaffected targets during a partial failure. Existing native exports are historical when their dependency identities cannot be proven. Use a run-scoped record for the stop request and outcome (stopped at boundary, or completed before stop could take effect). A finished output may stay current after late Stop. A generic HTTP response is reachability. Show actual worker identity/ownership, last verified progress timestamp and distinct stale/unknown or interrupted states. Poll initially idle tabs at a slower cadence than active runs and preserve focus and recovery affordances. Roll back projection and bundled client together while retaining all durable artifacts.

## Approval conflicts

The roadmap is bounded but authorizing execution still requires the named owner gate, a satisfactory scoped review for each package and a separately qualified provider compatibility decision for R02. If native legacy manifests cannot be corroborated or the real positive/negative T05/T06 matrix is incomplete, withhold the corresponding acceptance claim. Optional R09–R11 remain outside the mandatory allowlist.
