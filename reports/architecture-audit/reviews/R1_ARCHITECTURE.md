# R1 architecture review — EasyLang Studio

**Persona** Skeptical Architect, `egm-zoom-out`, review mode. Read the installed `agents/zoom_out.md` and `resources/document_standards/zoom-out-standard.md` from EGM 0.1.1.

**Review pins** Candidate `e22ad4d6c7e0218efef9a12a8065978217b8ad0b`. Planning baseline `690420cff0604819cd41d3fc230a32a848e75f69`. Architecture audit comparison baseline `53bd0ad`.

**Scope** Architecture audit, impact analysis, evidence and component boundaries. Read the pinned probe records, targeted source, integration guide, BRD §§3, 5 and 6, and UI/UX requirements §§3 and 4. Used the remediation plan to check whether the proposed boundaries resolve the findings. Detailed sequencing, schema usability and test design were outside this review. Findings below are source-derived unless they cite an existing probe. No runtime or provider calls were made. Review usage and cost figures were unavailable.

## A-01 · Blocker · Alignment repair can invalidate the narration of a saved native revision

**Evidence** `ARCHITECTURE_AUDIT.md:29,51,56,59` and `IMPACT_ANALYSIS.md:9,11,16` treat alignment repair and saved-native recovery as separate, with immutable audio preserved. `visual_timeline.py:65–69` points at the project-wide `audio.wav`. `studio_media.py:167–184` gives each native revision an absolute path to that same file. After a cache miss, `visual_audio.py:115–130` recreates and replaces `audio.wav` even when the input is unchanged. For compressed imports, the file is a new FFmpeg decode. `native_video_editor_experiment/adapter.py:242–265` checks the linked WAV against the original revision’s expected hash. Probe F05 demonstrates the nested cache bypass. It does not exercise a repair against an existing native revision.

**Impact** A legitimate repair can replace a file owned by an older native revision. If the bytes differ, for example after a change in decoding, a previously valid saved OSP fails verification even while its original imported recording and OSP bytes remain intact. This conflicts with BR-05 and BR-11.

**Proposed correction** Put the render WAV’s ownership in the component decision for alignment and native output. Keep the verified render WAV when repairing only alignment. If a repair genuinely needs different derived audio bytes, write a separate rendition and preserve the bytes referenced by existing revisions. Reuse the project’s existing path-and-hash records. Existing OSPs that point at `audio.wav` must retain that path or have an explicit verified relink.

**Open question** Are there existing native revisions whose recorded render-WAV identity cannot be matched to the current shared `audio.wav` or a retained copy?

## A-02 · Blocker · Snapshot downgrade can erase evidence needed to prevent a paid replay

**Evidence** `IMPACT_ANALYSIS.md:13,16` promises a restorable backup, a guard for older binaries, and no replay of uncertain submissions. `studio_production.py:70–98,113–118` shows that the candidate reads ordinary JSON and ignores unknown version fields. `studio_production.py:321–341` uses the current snapshot’s `tts == "submitted"` to prevent another request when there is no saved WAV. `tts_routes.py:27–55` records daily route counters. It has no per-project or per-request identity.

**Impact** A pre-migration backup with `tts="ready"` can predate a later paid submission whose response was lost. Restoring that backup lets the candidate treat the request as fresh. The budget counter can still have room. In the image case, restoring a snapshot can also discard the only saved provider job ID. This violates the recovery promises in BR-04 and §6.

**Proposed correction** State how rollback preserves unresolved external-operation markers and validated links created after the backup. Use an explicit downgrade check before opening the library with an older executable, since writing a new version field to the snapshot will not stop the current reader. If a restore cannot carry uncertainty forward safely, reopen that project in a recovery state with submissions blocked until reconciliation. Keep JSON snapshots and the existing lease.

**Open question** Can the previous executable be launched directly on the migrated library, or can the existing launch workflow enforce the downgrade check?

## A-03 · Major · The native export guard takes its expected values from the file it needs to verify

**Evidence** `ARCHITECTURE_AUDIT.md:27–28,59` and `IMPACT_ANALYSIS.md:11` rely on a validated native revision. `studio_media.py:173–175,188–201` writes and later reloads `editor/<revision>/timeline.json`. `studio_production.py:440–466` records the OSP’s hash and the Studio timeline input key, with no separate hash for the revision timeline copy. The adapter derives both the expected narration hash and interval from that copy at `native_video_editor_experiment/adapter.py:95–100,242–265,282–284`. Probe F04 changed only the OSP time keyframes and left the manifest intact.

**Impact** A stale or accidentally substituted sidecar can redefine the recording or interval accepted as the immutable baseline. Matching the OSP against the sidecar proves agreement between two mutable files. The risk increases when native-only recovery intentionally runs without the original Master or compiled project timeline.

**Proposed correction** At native creation, persist revision-specific narration identity and interval, or a hash of the sidecar carrying those values, in the existing project state. Validate the sidecar for the selected revision and treat the OSP montage as owner-editable. For existing revisions without recorded provenance, use corroborating project state where available and state what the operator can recover when it is missing.

**Open question** Which retained v1 records supply independent evidence for older native revision sidecars, especially after a rebuild?

## A-04 · Major · A cache hit can discard an unresolved ComfyUI job

**Evidence** F09 at `ARCHITECTURE_AUDIT.md:33` centers on client/server ID differences and cache identity. `IMPACT_ANALYSIS.md:10` calls for retaining valid selections and migrating shared cache lookup separately. In `studio_production.py:394–417`, the cache is checked before `state["jobs"]` is read. Either path then removes the job record. `studio_media.py:98–109` shows the checkpoint is intentionally written before an external request completes. No pinned probe covers this ordering.

**Counterexample** Project A leaves a stored job after an interruption. Project B later puts the same graph, prompt and seed in the shared cache. Resuming A takes B’s cache hit, discards A’s job ID and never asks the server about that job. A single Studio executor still permits this sequence across runs.

**Proposed correction** Document that an unresolved job owns the decision before cache lookup. Reconcile its recorded service and job identity first. A cache artifact may close the pending record only when the artifact is verified evidence of that job, such as the same job and service receipt persisted between image save and snapshot commit. A stable configured benchmark identity can scope reuse for this release. Weight hashing on every lookup adds work without addressing the state ordering.

**Open question** Which job or service identity can the supported worker provide after restart?

## A-05 · Major · The native export lineage omits mutable render dependencies

**Evidence** `ARCHITECTURE_AUDIT.md:32` identifies stale exports after a rebuild. `IMPACT_ANALYSIS.md:11–12` and remediation R08 promise current and historical lineage. `studio_production.py:469–483` records only the OSP hash for a native export and checks only that the OSP has the same hash after rendering. `studio_media.py:188–194` checks used media paths for existence, with content verification limited to narration. The integration guide at `reports/studio-integration/README.md:18` directs the owner to edit and relink native media in OpenShot.

**Counterexample** An illustration already linked by an OSP is replaced at the same path. The saved OSP hash is unchanged, but the historical export and a fresh export can show different content. A linked file can also change during export without tripping the OSP hash check. F08’s recorded stop probe does not cover native media changes.

**Proposed correction** Decide whether “current” means the rendered OSP together with its effective dependencies, or only the OSP bytes that were observed. For the stronger claim, use the existing hash helper to bind used render dependencies at export and validate them at the defined integrity boundary. Treat native profile and duration expectations as properties of the authorized current OSP. Where dependency identity is unavailable for historical results, label the result with the export revision and time instead of asserting currentness.

**Open question** Are manually linked external assets expected to remain stable after export, and can the supported OpenShot version enumerate all used sources consistently?

## A-06 · Major · Exact review approval needs one project command through enqueue

**Evidence** `ARCHITECTURE_AUDIT.md:31,39,53` and `IMPACT_ANALYSIS.md:10,13` identify proposal identity, ownership and two-tab risk. Probe F07 confirms the displayed proposal can differ from the applied one. At `easylang_studio.py:218–220,294–313` the route validates and saves overrides while holding `projects.lock`, unlinks the draft, then releases the lock before calling `start`. Review completion has the same split at `easylang_studio.py:204–215`. `Projects.start` rereads current state and captures it for the executor at `studio_production.py:246–267`. R07 mentions checking the fingerprint before scheduling, while R09 makes remaining command extraction optional.

**Impact** Binding the form to a proposal hash fixes draft substitution at validation time. A competing accepted command can still change durable intent before the first request queues it. A failure between the save and the enqueue can also consume a proposal while leaving the project with a misleading state. BRD §6 requires one active mutation per project.

**Proposed correction** Make approval, durable intent and worker ownership one narrow command under the existing mutation lock. If enqueue fails after intent persistence, report that work was saved and is awaiting resumption. Keep the rest of the Flask command extraction optional.

**Open question** When a conflicting mutation arrives from another tab, should it reject as a stale action or explicitly ask the operator to replace queued intent?

## A-07 · Major · The review ZIP’s resource bound belongs to the supported release contract

**Evidence** `ARCHITECTURE_AUDIT.md:40,50,64` flags archive memory but emphasizes typical two- and twenty-scene inputs. `IMPACT_ANALYSIS.md:14` defers performance tuning. `MASTER_SCHEMA.json:130–134` allows 120 visuals, and `visual_assets.py:18,51–59` allows up to 24 MiB per image. `studio_review.py:41–53` deflates the entire archive into `BytesIO` and writes each selected file once per scene. An intentionally reused source still gets a separate archive entry per scene. BR-08 requires working optional review export when chosen, and UX-06 requires responsive UI.

**Impact** The allowed inputs permit up to 2,880 MiB of image bytes across archive entries before ZIP compression and overhead. Even one large, already compressed image reused across many scenes can approach that scale. This is a static upper bound, not an observed peak. A valid workload can therefore threaten the Studio process while live production shares that process. A separate scaling risk exists at boot, since `studio_production.py:70–88` validates every completed project’s output and `studio_media.py:29–31,49–55` reads each checked file for hashing.

**Proposed correction** Keep broader tuning optional. Make a safe review-package bound or a disk-backed archive with actionable resource errors part of the supported review behavior. The existing ZIP implementation and an ordinary temporary-file facility are sufficient. Document startup cost against retained output bytes before considering an index or new storage.

**Open question** What package size and temporary disk headroom should the supported Windows release promise?

## A-08 · Nit · Alignment repair does not need a new editorial timing record

**Evidence** `IMPACT_ANALYSIS.md:9` promises to preserve reviewed alignment artifacts. R05 at `MASTER_REMEDIATION_PLAN.md:50–56` asks to keep owner-reviewed alignment separate from automatic output. `studio_production.py:345–362` records one generated alignment manifest and warnings. The UI at `templates/production/project.html:62–64,94–96` surfaces warnings and diagnostics. Translation changes update a separate map at `easylang_studio.py:280–293`. BR-11 and the integration guide place native editorial changes in the saved OSP.

**Impact** The preservation intent is sound. The wording can lead implementers to add a second editable alignment artifact even though the inspected product path does not persist an alignment approval.

**Proposed correction** Name the existing ownership rules. Preserve verified legacy alignment for unrelated edits. Regenerate or flag only when the applicable repair policy requires it. Preserve owner-edited caption timing in the saved OSP. Add an editable alignment record only if the owner identifies an actual workflow that needs one.

**Open question** Is there an out-of-band set of owner-reviewed alignment manifests that the release must support?

## Component decisions

Retain the Flask and Jinja frontend, single executor, JSON snapshots, SQLite lease, compiled timeline, FFmpeg renderer and OpenShot adapter. Their current boundaries are adequate for one local operator once ownership is explicit for the render WAV, native revision baseline, mutation intent and unresolved provider jobs. The audit’s existing probes substantiate their specific fixture outcomes. Live Gemini behavior, altered native rendering and the new counterexamples above remain unverified at runtime.
