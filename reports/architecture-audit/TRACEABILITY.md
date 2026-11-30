# Requirements traceability

Based on the supplied BRD and UI/UX requirements [fingerprinted in Audit Evidence](AUDIT_EVIDENCE.md#inputs). The reviewed source is `e22ad4d6c7e0218efef9a12a8065978217b8ad0b`. “Verified slice” records positive evidence within a bounded flow. Findings keep the full requirement open. Test IDs T01–T12 are prospective gates from the [testing plan](TESTING_PLAN.md).

## Business requirements

| Requirement | Primary implementation | Current evidence and gap | Plan and acceptance |
| --- | --- | --- | --- |
| BR-01 · Portable Master, external authoring | `studio_contract`, `MASTER_SCHEMA.json`, examples, prompt, `/contract` | Two accepted bundled examples and download routes. Semantic requirements need a clearer portable contract. | R01 · T01 · AT-01, UI-AT-01 |
| BR-02 · Early useful validation/migration | `validate/read/migrate_visual_story`, new-project route | Bad JSON/version/references rejected; F01 demonstrates structural/semantic divergence and a late persistence error. Validate can discard browser file selection, so preserve the intended input mode before Start. | R01 · T01/T02 · AT-01, UI-AT-01 |
| BR-03 · ComfyUI, reuse and provenance | `Projects.images/select`, `Comfy.generate` and benchmark graph | Historical and audit real ComfyUI images, plus audit browser stub evidence. Worker restart/version ambiguity remains in F09. | R07 · T08/T09 · AT-02/04 |
| BR-04 · One TTS request and safe reuse | `lesson.speech_track/gemini`, `Projects.narration`, `TTSRoutes.reserve` | Offline transport cases establish one request, zero repeats and budget behavior. F02 response/recovery gap and F12 early voice gate on imported speech. Live provider unverified. | R02 · T03/T04 · AT-02 |
| BR-05 · Immutable narration | `Projects.import_audio/narration`, `visual_audio.prepare`, `adapter.verify_narration` | Source hash persists across review and revisions. F04 time-keyframe and F02 acceptance gaps remain. | R02/R04/R05 · T03–T06 · AT-02/05 |
| BR-06 · Source-driven alignment | `Projects.align`, `visual_audio`, `visual_timeline` | Real local Nature audio aligns/exports. F05 checkpoint integrity and F12 early voice gate remain open. | R02/R05 · T03/T04/T06 · AT-02 |
| BR-07 · Independent tracks and complete coverage | `visual_timeline`, native adapter, FFmpeg render schedule | Integer-clock unit test, valid archived OSP tracks, real native CLI edit. Guard gaps remain under F04. | R04/R05 · T05/T06 · AT-03 |
| BR-08 · Optional review and selected corrections | `studio_review`, assets form, `Projects.request_scenes` | Unattended, skip, package, stale context and selected image pass happy paths. F07 applies an unapproved prompt across tabs. Base/effective prompt semantics, transport bounds and archive cost also need coverage. | R07 · T08/T09 · AT-04, UI-AT-05 |
| BR-09 · Image versions and pre-native edits | `Projects.select/change_cut/editable`, assets/translation actions | Browser restore/translation passed; test checks stable spoken IDs. Full image import/library and missing-asset UI cases are partial. | R07/R08 · T07/T08 · AT-04 |
| BR-10 · Independent fast and native outputs | `Projects.run/output`, FFmpeg and OpenShot adapters | Native-only avoids MP4, both and fast-only supported. Real artifacts with probed dimensions/frame counts. | Keep paths · T05–T07 · AT-03, UI-AT-02/06 |
| BR-11 · Native timeline ownership/rebuild | `Projects.export/output`, `studio_media`, native open action | Headless saved edit and separate rebuild independently reproduced. Missing Master and stale native export lineage violate robustness. | R03/R04/R08 · T05/T06/T07 · AT-05, UI-AT-06 |
| BR-12 · Recoverable durable checkpoints | `Projects.__init__/start/save/run`, snapshots, event log and lease | Stub interruption, saved-job and missing-output tests. F05/F06 expose trusted stale timing and one-project boot failure. | R05/R06/R08 · T04/T09 · AT-06 |
| BR-13 · Version and targeted invalidation | `Projects.select/align/images/timeline/output`, hashes | Selected scene changes, restored selection and unaffected narration/image hashes. Missing or stale result handling and portability remain partial. | R03/R05/R07/R08 · T04/T07–T09 · AT-04/05 |
| BR-14 · Truthful progress and recovery | `Projects.mark/failure`, Flask `progress`, production markup/JS | Counts, indeterminate narration, hidden details and copy covered. F06/F08 leave stop/worker status/lineage ambiguous. | R06/R08 · T09/T10 · AT-06/07 |
| BR-15 · Stationary bilingual presentation | `compile_timeline`, presentation renderer, native caption creation | Profiles, archived frames and real output demonstrate verified German/English presentation. Native audio is covered separately. | Keep media style · T06 · AT-03 |
| BR-16 · Artifacts and metadata | `Projects.create/timeline/output`, artifacts service and outputs view | Required kinds are stored in observed sample projects. Missing/stale links and dependence on author ticket limit recoverability. | R03/R08 · T05/T07 · AT-03, UI-AT-02/06 |
| BR-17 · Windows local operation, secrets and authorizations | Flask loopback/forms, `studio_media`, TTS routing, settings | Redaction fixture and local-only app/worker paths. No new model downloads or paid calls in audit. Provider outcome and recovery evidence remain partial. | R02/R06/R07/R08 · T03/T09/T10 · AT-07 |
| BR-18 · Reuse, isolation and traceable modules | Integration branch, existing adapters and module guide | Preserved legacy branch/worktree. All suites pass. Direct Flask mutations and duplicated policy need targeted refactor. | R06/R09 · T12 · AT-08 |
| BR-19 · Portrait and wider language compatibility | Portrait fixture, schema locales, fonts and track roles | Real native/fast portrait proven. Only German/English Master output verified. | R01/R11 · T06/T11 · AT-08 |
| BR-20 · Evidence-driven optimization | Benchmark graph/renderer harness | Historical hardware data exists. No controlled integration comparison or current archive resource benchmark. | R10/R11 optional · T11 · AT-08 |

## UI/UX requirements

| Requirement | Evidence and gap | Plan and acceptance |
| --- | --- | --- |
| UX-01 · Truthful start and stage identity | Initial queued/active paths visible. Idle browser does not see another tab's run. | R08 · T10 · UI-AT-02/04 |
| UX-02 · Measured counts | Browser sees actual completed/total progress and cached work; no synthetic percent. | R08 · T10 · UI-AT-02 |
| UX-03 · Indeterminate and elapsed | Passing stubbed TTS screenshot; HTTP reachability can falsely imply worker activity. | R06/R08 · T10 · UI-AT-02/04 |
| UX-04 · State vocabulary and recovery | Snapshot states modeled. Boot and final-stop gaps are demonstrated. | R06/R08 · T09/10 · UI-AT-02/04 |
| UX-05 · Actionable error and diagnostics | Invalid ticket/missing budget/copy behavior captured. Missing-source native failure points at narration. | R03/R08 · T07/T10 · UI-AT-03 |
| UX-06 · Responsive navigation and stopping | Active-run navigation passed. Final-stage stop outcome and lock pressure remain. | R08/R10 · T09/T10 · UI-AT-04 |
| UX-07 · Durable and accessible results | Partial worker result unit test and saved assets. History/state can label stale outputs as ready. | R06/R08 · T07/T09 · UI-AT-02/04/06 |
| UX-08 · Coherent visual language | Local tokens, typography and committed screenshots. Keep. | T10 · UI-AT-07 |
| UX-09 · Hierarchy and collapsed technical data | Browser verifies collapsed details, actionable import/review. Some file-state errors remain generic. | R08 · T10 · UI-AT-01/03/05 |
| UX-10 · Responsive layouts and tokens | Audit browser screenshot harness covers specified desktops and a narrow viewport. No overflow in harness snapshots. | Keep · T10 · UI-AT-07 |
| UX-11 · Keyboard, semantics, accessible announcements | Skip focus and named controls exercised. Needs focus after active→terminal refresh and last-confirmed announcement checks. | R08 · T10 · UI-AT-07 |
| UX-12 · Operable controls and reversible edits | Restore and native rebuild paths demonstrated. Review apply stale-tab defect and stale links remain. Launcher test mocks the OS call. | R03/R07/R08 · T07/T08 · UI-AT-05/06 |
