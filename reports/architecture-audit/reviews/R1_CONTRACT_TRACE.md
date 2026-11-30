# Round 1 — Contract and traceability review

Candidate source `e22ad4d6c7e0218efef9a12a8065978217b8ad0b`. Planning baseline `690420c`. Reviewed `MASTER_JSON_CONTRACT_AUDIT.md` and `TRACEABILITY.md` under `reports/architecture-audit/` against the pinned source, the cited baseline probes, and the owner-supplied `BUSINESS_REQUIREMENTS.md` and `UI_UX_REQUIREMENTS.md` dated 2026-11-29.

Review persona `egm-structural`, EGM 0.1.1. Standard `feature-spec-standard.md`, applied to the boundaries, limits, and compatibility decisions within the delegated scope. Evidence below identifies existing probe results where available. Other findings follow from source inspection.

## Findings

### C-01 · Major · Migrated output can fail normal Master intake

**Scope.** Contract audit lines 15 and 25, BR-02 trace, and R01.

**Evidence.** `studio_contract.py:16–33` enforces the 512 KiB cap and duplicate-name policy on incoming Master text. The migration accepts both inputs through ordinary `json.loads`, runs `validate(result)`, then serializes directly to an exclusively opened destination (`studio_contract.py:81–109`). That path skips intake checks on the exact emitted document. The legacy and Master limits independently permit 120 scenes with 800-character prompts and 400-character descriptions. Those fields alone can exceed 512 KiB in UTF-8. The baseline probe at `evidence/probes.jsonl:1` demonstrates a separate escaped-surrogate persistence failure on Master import. The migration’s direct `ensure_ascii=False` write has the same encoding exposure and can leave the destination occupied after failure.

**Proposed correction.** State the migration invariant explicitly. Decode both migration inputs with an unambiguous JSON policy, serialize the converted ticket, and validate the exact bytes through normal Master intake before exclusively publishing the new file. Describe how oversized or incompatible legacy input is reported, and preserve the source and any pre-existing destination. Keep saved Master v1 read compatibility as its own decision.

### C-02 · Major · Portable correction JSON lacks a defined text and transport contract

**Scope.** Contract audit line 35, BR-08, and UI-AT-05.

**Evidence.** `REVIEW_SCHEMA.json:6–18` defines IDs, correction count, and a nonblank prompt of at most 800 characters. `easylang_studio.py:294–307` reads up to `LIMIT + 1` bytes and parses with ordinary `json.loads`; it never compares the bytes read with the limit. Repeated JSON members are interpreted last-wins. A decoded lone surrogate in a prompt can pass shape and `.strip()` checks in `studio_review.py:56–72` and fail on the UTF-8 write in `visual_assets.py:26–36`. Previews with zero corrections are outside the existing schema. The critic instructions say to suggest a replacement only if needed and give no completion instruction for a package with no changes (`studio_review.py:14–18`).

**Proposed correction.** Give correction interchange its own contract section. Specify complete, bounded UTF-8 JSON, unique member names, proper Unicode strings, digest and scene matching, and the operator’s existing Finish/Skip path when the reviewer suggests zero changes. Identify the current format as the existing unversioned interchange and define which prior exports and drafts remain readable after tightening import. Keep the proposal fingerprint in the Studio apply form, independent of the portable correction shape.

### C-03 · Major · The critic sees an assembled prompt and approves a scene-level replacement

**Scope.** Contract audit lines 12 and 35, BR-03/08 trace, and R07.

**Evidence.** `studio_review.py:30–37` includes the selected asset’s stored `prompt` and also exports style and character guidance. `studio_production.py:385–413` stores the effective ComfyUI prompt after prepending those guidelines. An imported correction becomes the scene override and travels through the same assembly sequence (`easylang_studio.py:297–307`, `studio_production.py:237–244, 385–396`). A reviewer who edits the complete displayed prompt can therefore cause the guidance to be applied twice. The 800-character schema limit applies to the replacement scene component; the assembled prompt shown in the ZIP can be longer. The existing stale-tab probe in `evidence/probes.jsonl:7` addresses a separate consent defect.

**Proposed correction.** Define three terms consistently in the package instructions, preview, and plan: base scene prompt, shared guidance, and effective prompt. Tell the reviewer which component to replace and how Studio assembles it. Prefer clarifying the existing format and preserving receipt of outstanding packages. If the export adds context fields, define whether they change its digest or trigger explicit re-export.

### C-04 · Major · Imported narration still depends on the saved voice roster

**Scope.** Contract audit line 26, BR-04/06 trace, and the F12 dependency under R01/R02.

**Evidence.** Studio permits startup with one configured voice (`easylang_studio.py:343–353`) and a valid Master can declare two speakers (`MASTER_SCHEMA.json:75–91`). Project creation snapshots that roster. `Projects.run` calls `contract.runtime` using the snapshot before checking saved narration or taking the native-export branch (`studio_production.py:120–135, 486–500`). `runtime` requires a voice for every declared speaker (`studio_contract.py:69–77`). An already imported recording can therefore be locked and valid while production rejects the project. Changing the startup roster alone does not alter the stored project roster. Actual alignment uses the transcript and language (`visual_audio.py:20–28`, `lesson.py:311–318`). The architecture audit identifies this as F12, while the trace rows point only to F02 and F05.

**Proposed correction.** Trace F12 to BR-04/06 and name the recovery behavior. A valid recording, including a two-speaker recording, should reach alignment independently of generation settings. Resolve the configured voice mapping at the new TTS request boundary. Preserve the authorized configuration of saved or ambiguously submitted requests. Reflect the separate native-export dependency under the existing F03 work.

### C-05 · Major · Recovery of pinned reuse needs to distinguish the missing bytes from the current scene selection

**Scope.** Contract audit line 23, BR-03/13 trace, and R07.

**Evidence.** Initial reuse copies an earlier selected image record and adds `reused_from`. A valid prior selection stays pinned. With a missing prior selection, the worker falls through to prompt recovery, resolves the source prompt through the author ticket, and keys generation with the recovering scene’s seed. It rejects a missing imported/library selection unless there is an explicit override (`studio_production.py:375–417`). The copied record already retains the earlier image hash and provenance (`studio_production.py:380–383`, `studio_media.py:49–69`). An earlier scene can later point to a different image. Following its current selection or using the dependent scene’s seed can replace a pinned choice.

**Proposed correction.** State that exact-hash recovery preserves the pinned version and all references to it. If the original bytes cannot be restored from an existing validated copy, show the affected scene IDs and require explicit selection or regeneration. Keep those choices separate from live reuse linkage and from the author’s `reuse` declaration.

### C-06 · Major · The trace obscures import-preview recovery and partial-output acceptance

**Scope.** `TRACEABILITY.md` lines 9–10, 18–19, 34–45, BR-01/02/10/11/16, and UI-AT-01/02/05/06.

**Evidence.** The trace links UI-AT-01 only under UX-09 visual hierarchy and omits it from the Master import rows. The owner’s UI-AT-01 requires valid/invalid JSON, input recovery, format and review choices. The route returns a successful Validate preview before project creation and never reads or retains the optional audio file in that branch (`easylang_studio.py:79–98`). The replacement HTML form contains a fresh audio file input (`templates/production/new.html:19–24, 39–48`). An operator who selects recorded narration before validating must select it again. If live TTS is configured, an ensuing Start without the reselected file follows the normal generation path. For outputs, UI-AT-02 explicitly covers both requested with partial failure, and UI-AT-06 explicitly requires separately labeled fast/native lineage. The BR-10/11 and BR-16 entries omit these UI links. BR-08 should also link directly to UI-AT-05 J2 review approval, independently of UX-12’s control coverage.

**Proposed correction.** Map UI-AT-01 to BR-01/02 directly. Record the audio-selection behavior as a UI contract gap and make the retained/required recording choice visible after preview. Map UI-AT-02/06 to deliverable status and artifact availability, and UI-AT-05 to the review interchange and approval rows. Carry partial-success and exact saved-native lineage as observable acceptance conditions.

### C-07 · Major · The status projection needs meanings and a browser compatibility boundary

**Scope.** Contract audit lines 28–37, BR-14, UX-02/03/04/06/07, and R08.

**Evidence.** `GET /project/<ident>/state` copies the whole snapshot and adds `next_action` and an in-memory `stop_requested` flag (`easylang_studio.py:149–153`). `Projects.save` updates project-level `updated_at` on every snapshot save and `Projects.mark` sets stage-level `last_confirmed_at` on a stage event (`studio_production.py:100–106, 275–291`). The browser reads stage counts, cache hits, current operation, last confirmed timestamps, history, and error fields. On a successful HTTP response it clears its disconnected flag and can display “Confirmed” from `updated_at` even if the current stage has no confirmed event (`static/production.js:29–81`). The requirement distinguishes API reachability, worker status, confirmed progress, stop confirmation, and validated results. Listing columns in the compact view leaves those distinctions and the existing consumers unspecified.

**Proposed correction.** Give the browser projection its own row or subsection, separate from persisted snapshots and mutation forms. Define what confirms work, which outcomes distinguish stop-requested from stopped or finished, how stale/unknown activity is reported, and how current versus historic artifacts become available. State the bundled client rollout and which existing URL/form privileges and response fields must survive it. Map these obligations back to the affected UX rows.

No release or plan edits, runtime execution, or new test-design review. Reviewer token usage and cost were unavailable.
