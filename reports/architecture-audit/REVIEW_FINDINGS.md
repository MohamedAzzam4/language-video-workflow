# Consolidated Goldfish findings

Candidate `e22ad4d6c7e0218efef9a12a8065978217b8ad0b`. Severity is the independent reviewer's assessment of the reviewed revision. Package references keep the identifiers used by the reviewer; R03 and R04 are now the two halves of one R03/R04 package. **Addressed in plan** means the documents prescribe an outcome and test. Product defects stay open until the owner authorizes work and the fixing diff passes its gates. Actual reviewer reports are linked in [Independent review status](INDEPENDENT_REVIEW_STATUS.md).

## Round 1

| Findings | Severity | Disposition and implementation/test map |
| --- | --- | --- |
| A-01 · Native WAV replaced by alignment repair | Blocker | Addressed in plan. Pin old rendition path/hash before R05; stage different derived bytes at a new path. R03/R05 · T04/T05/T06. |
| A-02 · Downgrade loses uncertain intent | Blocker | Addressed in plan. Independent library journal, unresolved-first precedence, separate-library downgrade and hold on missing evidence. R02/R06 · T03/T04/T09. |
| Q-01 · Decoded native narration and AV gate underspecified | Blocker | Addressed in plan. Separate native portrait/landscape fixture proof, sample spans, ordered waveform/per-channel checks, timestamp-negative controls, cue frames, partial Nature calibration. Runtime evidence remains open. R04 · T05/T06. |
| Q-02 · Independent implementation gates implicit | Blocker | Addressed in plan. Package code/test/diff review, material re-review, phase regressions, final independent engineering acceptance and unavailable-evidence holds. R01–R08 · T12. |
| P-01 · Allowlist, ownership and package sequence | Blocker | Addressed in plan by exact files/checkpoints, R06 before durable changes, R03/R04 combined gate and owner approval. R01–R08 · T12. |
| P-03 · Narration response, identity and safe rollback | Blocker | Addressed in plan with fingerprint binding and journal. Provider envelope/cardinality/payload evidence remains an explicit R02 implementation prerequisite, with no live TTS authorization. R02/R06 · T03/T04. |
| P-04 · Saved-native authority and publication | Blocker | Addressed in plan. Independently anchored authorization, strict supported OSP profile, terminal `completed` and probe before promotion, dependency hashes and preserved old output. Legacy projects without corroboration hold. R03/R04 · T05/T06/T07. |
| P-06 · Snapshot validation, isolation and ownership | Blocker | Addressed in plan with per-project proof, historical shape, active/recovery transitions and same-process fault tests. R06 · T04/T09/T10. |
| P-07 · Apply commit point and image reconciliation | Blocker | Addressed in plan. Bound proposal, exact durable intent, recover enqueue, keep client and server ID, reconcile before cache, hold unknown. R07 · T08/T09. |
| A-03/A-05 · Sidecar trust and active media lineage | Major | Addressed in plan. Independent per-revision manifest digest, pre/post active media digests, historical labels when evidence is missing. R03/R04/R08 · T05/T07. |
| A-04/C-05 · Unresolved job vs shared cache, and pinned reuse | Major | Addressed in plan. Only exact receipt closes job; restore selected hash or require explicit replacement. Folder and library candidates preserve provenance. R07 · T08/T09. |
| A-06 · Review race after proposal match | Major | Addressed in plan. Own validation, durable intent and worker claim across one project command lock and recover same plan on failure. R07 · T08/T09. |
| A-07 · Supported ZIP can exhaust memory | Major | Addressed in plan. R07 owns disk-backed package/cleanup and deterministic bound tests. R10 remains optional wider workload tuning. R07 · T08. |
| C-01 · Migration bypasses normal intake | Major | Addressed in plan. Verify exact candidate bytes, strict JSON and atomic no-clobber destination. Preserve accepted old reads. R01 · T01/T02. |
| C-02/C-03 · Correction transport and prompt assembly | Major | Addressed in plan. Bounded strict JSON, no-change Finish/Skip, preserve exact v1 projection, base/effective prompt split. R07 · T08. |
| C-04 · Imported speech depends on local voice roster | Major | Addressed in plan and trace. Require voices only for a fresh authorized request. R01/R02 · T03/T04. |
| C-06 · Import preview and partial-output trace | Major | Addressed in plan. Explicit recording intent after Validate, public artifact and lineage acceptance. R01/R08 · T01/T07. |
| C-07 · Browser projection ambiguity | Major | Addressed in plan. Initial view and poll share one read-only projection, reachability distinct from work and terminal ownership. R06/R08 · T09/T10. |
| Q-03 · Red–green at wrong boundaries | Major | Addressed in plan with exact F01–F08 assertions, unchanged red/green test, positive controls and side effect checks. T01–T10. |
| Q-04/Q-05 · Readiness, jobs and historical coverage overread | Major | Addressed in plan. Operation matrix; whole dispatch sequence, actual output links and resume with preserved hash; historical mocks and screenshots qualified. R03/R06/R08 · T05/T07/T09/T10. |
| Q-06 · Structural check needs named edges and checks | Major | Addressed in clean-code rules. Allowed/forbidden edges, smoke import limits, changed-edge review, trust boundary and lock/IO ownership. R01–R08 · T12. |
| P-02/P-05 · Legacy reads, alignment authority and rollback | Major | Addressed in plan. Historical-reader compatibility; exact no-clobber migration, Studio cache owner, isolated pointer and staged WAV. R01/R05/R06 · T01/T02/T04/T06. |
| P-08 · Projection precedence and stop | Major | Addressed in plan. Missing/invalid then historical then verified current; persist run-scoped stop vs completion. R08 · T07/T09/T10. |
| A-08/Q-07 · Editorial timing and provenance clarity | Nit | Addressed in documents. No new editable alignment record. Preserve native edit ownership and link committed evidence separately from local artifacts. R05 · T04/T06. |

## Round 2

| Review and finding | Severity | Disposition in `a7d859f` |
| --- | --- | --- |
| Boundaries · Restore source and precedence | Blocker | Library-root synced journal, matching project/request IDs, receipt validation and explicit hold. R02/R06 · T03/T04/T09. |
| Boundaries · Native qualification and rollback | Blocker | Profile allows image/caption edits only if narration controls and active dependencies can be verified. Rollback keeps guard or disables publication. R03/R04 · T05/T06. |
| Contract/impact · Required ZIP also assigned to optional R10 | Blocker | R07 sole owner, deterministic T08 archive/low disk/disconnect cases, optional tuning cannot remove gate. |
| Boundaries · Snapshot transitions and Comfy ID | Major | Table for queued/running/retrying and post-worker recovery, both client and server IDs preserved; uncertainty holds. R06/R07 · T08/T09/T10. |
| Verification · Final-write red could pass during reopen | Major | Fail final write only, await finished worker, check public view and Resume before reopening; prove no duplicate and preserve results/intent. R06 · T09/T10. |
| Verification · Multi-tab proof needs side effect assertions | Major | Exact durable intent and one run, zero work on stale, positive control and same-intent retry after enqueue fault. R07 · T08/T09. |
| Verification · Native clocks, content and negative controls | Major | Declared timestamp spans, per-channel/unmatched coverage, PTS-only controls, cue frames, versions/hashes. Nature waveform calibration stays partial. R04 · T05/T06. |
| Contract/impact · Old digest, native authorization and weight identity | Major | Exact v1 hash projection excludes new labels, independent native manifest authorization and shape-only snapshot validation, shared-cache misses when model identity unknown. R03/R06/R07 · T05/T08/T09. |
| Verification and contract/impact · Edge label and package links | Nit | Forbidden import edge explicit, index expanded, owner input provenance linked. |

## Round 3 and targeted closure

| Finding | Severity | Disposition in bdf1a2a |
| --- | --- | --- |
| R3 integrity · Valid stale prefix and old receipt | Major | Independent synced head anchor; hold restored/unknown libraries; same-correlation later receipt only; T04/T09. |
| R3 integrity/interchange · Provisional/server ID mapping | Major | Define submitted fields, durable validated returned ID before polling, exact reconciliation or hold; T08/T09. |
| R3 interchange · Existing model receipt can go stale | Major | Require current active-worker identity; bypass shared cache without proof; preserve known assets and same-job receipts; T08. |
| R3 interchange · ZIP entry changes after manifest | Major | Freeze selected names/paths/hashes under the lock, stream and hash actual archived bytes outside it; T08. |
| R4 targeted closure | Scope limited | Independent reviewer found no direct remaining blocker in those four changes. Full code/test acceptance remains future. |

## External and implementation holds

- No authorization to begin R01–R11. The proposal calls for separate package approval and a jointly qualified R03/R04 gate.
- R02 cannot proceed to fresh-provider acceptance until the configured model and response envelope are qualified. No live TTS or additional cost authorization is implied.
- Native decoded acceptance remains incomplete. Nature waveform calibration does not prove presented AV sync, the authorized-padding positive, or the Overthinking native landscape export. Reopen the gate for any native authorization that cannot be corroborated.
- Historical proof does not eliminate the need for tests against actual remediation diffs. All eight reproduced defects require an unchanged red–green business assertion at the pinned source and the corrected revision.
