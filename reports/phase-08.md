# Phase 8 — Reusable local images

**PASS** for local import, exact-byte deduplication, style filtering and provenance. The nature short and the five-minute forest lesson used the same six licensed project-generated assets. The later lesson displayed 24 beats, including 18 explicit reuses. It made zero stock searches, zero stock downloads and zero new image requests. Without those six library files, it would have needed six replacement images. Same-job renders reuse staged media, and provider integrations also share 24-hour search and image download caches across jobs.

The optional MobileCLIP2-S0 scorer recalculates in-memory embeddings for eligible local art and avoids embedding Pexels and Pixabay results. The prepared job stores scores and image SHA-256 values. Rendering consumes those files without model or network access.
