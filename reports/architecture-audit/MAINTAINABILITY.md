# Maintainability and scalability assessment

Candidate `e22ad4d6c7e0218efef9a12a8065978217b8ad0b`. This assessment complements the component decisions in [the architecture audit](ARCHITECTURE_AUDIT.md).

## Workload and evidence

The supported topology is one local Windows operator, one Studio library lease, one production executor, and potentially multiple browser tabs. The contracts permit up to 120 scenes and 24 MiB per accepted image. Repeated reuse can create repeated ZIP entries even when the bytes are shared. The review ZIP can therefore account for up to 2,880 MiB of source image entries before compression and metadata. That is a static bound. The audit did not measure peak memory. A local browser run verified the existing small workload. No throughput claim follows from one ComfyUI prompt.

| Boundary | Decision and evidence | Review after a change |
| --- | --- | --- |
| Local worker and lease | Keep one executor and SQLite lease. `Projects.start` checks the in-process registry under a lock. A separate parsed snapshot in each Flask request makes lock scope important across draft approval, durable intent and enqueue. | R06/R07 exercise concurrent tabs and final-write/submit failures. No parallel generation or daemon needed. |
| Snapshot and artifacts | Keep JSON with bounded per-project validation. The current startup hashes completed artifacts while listing all projects. Startup I/O grows with retained output bytes. Native revisions cannot share a mutable render input. | Stabilize ownership and recovery in R03/R05/R06. Measure startup at representative library sizes before proposing an index. |
| Review ZIP path | The in-memory archive can grow with valid input. R07 includes a disk-backed archive and a bounded transfer/recovery policy because review must work within the supported shape. Image codec, deduplication, transcoding and broader storage tuning stay optional under R10. | Run large synthetic/reused-file fixtures with disk-denial and early-disconnect tests. Verify checksum/manifest and affordable memory. |
| Code ownership | Flask owns form input, project commands own mutation and state, adapters own external protocol. Direct state writes and duplicate cache rules are structural findings. Line length and file length alone do not justify extraction. | Prove the changed invariant with actual code diffs and tests. Defer residual R09 cleanup until a repeated rule or coupling warrants it. |
| Media work | Retain the proven integer clock, native adapter and FFmpeg still renderer. Bound stream validation by the present product and test harnesses. | Expand language/template scope under R11 only with an approved recorded fixture. Benchmark identical inputs before tuning output performance. |

The safe review archive change is a limited correction of the supported path. Any production performance work beyond it needs observed data and an explicit scope decision. See [the impact analysis](IMPACT_ANALYSIS.md) for rollback and compatibility risks.
