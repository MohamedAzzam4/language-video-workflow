# Master JSON and interchange contracts

**Reviewed baseline** `e22ad4d6c7e0218efef9a12a8065978217b8ad0b`. Current behavior below describes the committed files. Proposed changes are tracked in the [remediation plan](MASTER_REMEDIATION_PLAN.md).

## Master v1 today

| Part | Shape and meaning |
| --- | --- |
| Version and identity | `schema_version` is exactly `easylang_master_v1`. `project_id` is an author-facing identifier. Studio uses a generated 32-character UUID for library identity and paths. Importing the same author ID creates another project. |
| Lesson | `title`, `language` (`de-DE`, `en-US`, `es-ES`), CEFR `level` (A1–C2), `content_type`, and `target_duration_minutes` (0.1–15). Duration is an editorial target. The renderer consumes measured audio duration. |
| Speech and translation | One or two speaker IDs. One to 120 ordered segments with stable IDs, declared speaker, and 1–220 characters each for `text` and `translation`. Semantic validation enforces plain printable text, not just JSON Schema constraints. Spoken text across segments is capped at 12,000 characters. `translation_language` checks a language-shaped token and can accept locales unverified by renderers. |
| Visuals | One to 120 ordered scenes, each with an ID, description and inclusive segment boundaries. The rows cover all segments in order with no gaps or overlap. Exactly one of `generation_prompt` and earlier-scene `reuse` applies. `style_guidance` is appended to generation, `character_guidance` is optional, and optional integer `seed` defaults to 42 before adding the scene index. `visual_style` is required but unused by the current worker. |
| Publishing | Separate text metadata title, description, tags, hashtags, pinned comment. The app saves and displays these locally. |
| Prohibited at the top level or in closed fields | Unknown fields, command paths, credentials, provider selection, voice settings, timestamps and output destinations. Local settings control media tools and format. |
| Intake | UTF-8 with optional BOM; Python limits the encoded input to 512 KiB, rejects duplicate object member names and explicitly named non-finite constants. Validation returns the first finding. Studio preserves accepted input text and stores its digest. |

Source authority is [the schema](../../MASTER_SCHEMA.json) plus [compiler-time semantic checks](../../studio_contract.py), with [the prompt](../../GENERATION_PROMPT.md), [Nature](../../studio_examples/nature.json) and [Overthinking](../../studio_examples/overthinking.json) as the current author package. The artifact [architecture audit](ARCHITECTURE_AUDIT.md) records concrete parser mismatches under F01.

## Recommended v1 compatibility rules

- Make semantics visible in the generator handoff. Specify byte size, strict UTF-8 strings, duplicate member rejection, ID end-of-string behavior, independent ID namespaces, reference ordering, locale limits, total spoken characters, defaults, and descriptive versus operative fields. Publish representative valid and invalid fixtures that run through the real intake. JSON Schema handles structural constraints and Python owns cross-row constraints.
- Treat author `project_id` as a portable label, and keep UUID as project/asset identity. Explain that author IDs, source order and text are stable after import. Fresh imports stay separate, including identical source text.
- Describe earlier-scene reuse as a pinned initial selection that copies provenance. The current worker does not update dependent scenes upon replacement. Preserve that behavior unless the owner approves live linkage. If one shared project-local file is missing, repair the existing hash if possible, and report all affected scenes.
- Specify support by dimension. Studio accepts three spoken locale codes. German/English is the verified Master pair, and legacy English/Spanish ticket tests establish only earlier parsing. UI labels should display independent source/translation roles even when locale tags match. Typeface and render behavior for additional scripts remain acceptance work.
- Define explicit migration behavior for `visual_story_v1` only. The current command carries user-facing content forward, drops old voice, delivery, motion, search and transition fields, requires publishing metadata and translations, and uses an exclusive destination open. Add deterministic fixtures and atomic creation of a separate file. Preserve original Master bytes and native projects. If the correction would materially narrow values accepted in saved v1 projects, use a compatibility reader on existing projects or an explicit migration and owner sign-off.
- Keep provider readiness separate from structure. Imported speech needs no TTS authorization. A local preflight for new speech should check configured signer/voice and documented model size policy. The current global text ceiling is an application rule until supported provider payload limits are validated.

## Separate persisted contracts

| Interface | Risk today | Proposed compatibility boundary |
| --- | --- | --- |
| `project_state.json` | No explicit version and unvalidated shape on list/reopen. Snapshots expose worker internals. | Add an explicit snapshot version and per-project validation with a backwards reader for existing unversioned snapshots. Unknown versions produce a recovery view. State records retain artifact hashes, previous outputs and run identity. |
| `alignment.json` and render WAV | Two readers accept different evidence and model identity is absent. WAV used in the timeline may be separate from immutable compressed original. | One verified checkpoint policy with provenance for source bytes, render bytes, model and algorithm. Timeline times remain derived from real samples. Preserve reviewed legacy alignment with provenance, and require an explicit repair before replacing it. |
| ComfyUI job and image cache | Input key is graph, prompt, seed. Saved remote job ID can outlive a server process. | Document cache provenance and supported server compatibility. Distinguish missing/stale history from a failed or never-submitted job. Preserve validated version selections as project-owned artifacts. |
| `REVIEW_SCHEMA.json`, ZIP and apply form | Schema has no version field. ZIP context binds scene/image/excerpts; form commits current pending file using scene IDs. | Keep v1 packages readable. Bind a rendered proposal to a separate proposal hash plus review context ID. Give a future breaking interchange revision an explicit version. Apply stays scoped to approved scene IDs. |
| Studio timeline and OSP | Timeline has version 1 with integer sample/frame bounds and resolved hash links. Native manifest adds an absolute audio path while the test OSP uses relative project media paths. The OSP is authoritative for later native edits. | Keep author, compiled timeline and saved native revision independent. Existing OSP open/export must recover from its own manifest. Store version-specific output lineage and resolve only the references each operation needs. |
| `GET /state` and project actions | Polling sends a whole state object. Status and action predicates repeat across server, Jinja and JS. | Document a compact UI view with run identity, stage, counts, timestamps, stop state, reason and artifact availability. Preserve existing routes and form semantics while moving mutation behind one command owner. |

The portable author schema needs no new runtime knobs for these changes. The source contract should be approved before using it as the basis of creative-author or critic skills.
