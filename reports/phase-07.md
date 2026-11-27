# Phase 7 — FFmpeg renderer

**PASS** for offline scene rendering, composition and caption placement. The slideshow exports H.264/AAC, the original audio or identical source WAV, SRT, word timings, timeline and image provenance. Motion, transition, composition, translation and word highlighting are driven by the compiled timeline. The renderer verifies each encoded scene and the final frame count.

Frame inspection found a real failure: FFmpeg's fade promoted the opening scene to yuv444p. Concatenation with yuv420p scenes reinitialized the timing filter and displaced the visuals. Explicit yuv420p on every intermediate clip fixed it. The regression checks the middle scene's decoded pixels and total frame count. A corrected 6-second nature frame shows the caption about rough bark centered beneath the matching close-up.
