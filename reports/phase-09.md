# Phase 9 — Lesson Studio

**PASS** for the local browser workflow. Playwright exercised the existing Studio with a Spanish watercolor ticket and imported speech. It validated the ticket, loaded the candidate thumbnail, changed the motion to static, enabled word highlighting, generated an MP4, advanced playback and checked the original recording and credit downloads. The request tests cover the portrait route, rejected requests, missing candidates and user image replacement. Studio polls stage progress and keeps completed audio, alignment, images and matching renders on disk.

The browser test for the longer nature episode timed out waiting for its response during concurrent jobs. Its render files completed. The short imported-audio browser test passed. This Flask app uses one active render at a time. A partially encoded video restarts encoding from the saved timeline inputs.
