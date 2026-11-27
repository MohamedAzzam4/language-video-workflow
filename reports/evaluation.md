# Visual storytelling experiment evaluation

The slideshow workflow can take a validated ticket and available media to a finished lesson with an original recording, captions, a deterministic timeline and image credits. The three pilots used 18 scenes and were produced on the experimental branch. The separate five-minute and Spanish watercolor lessons used the same renderer. [Pilot results](phase-10.md), [Reproduction](reproduce.md), [Determinism](phase-11.md).

| Gate | Result |
|---|---|
| 0 Environment and offline portrait baseline | PASS |
| 1 Ticket and reference validation | PASS |
| 2 Image acquisition | PARTIAL. Local images and public pilot photo files worked. Authenticated stock requests were blocked by missing keys. |
| 3 Ranking | PARTIAL. Eighteen scene descriptions and both algorithms were evaluated. The original stock checkout selection failed. The revised pilot passed review. Live API candidate relevance remains unknown. |
| 4 Styles | PARTIAL. All four styles rendered. External illustration import worked. Local diffusion was scoped but not benchmarked. |
| 5 Speech alignment | PARTIAL. Local German speech, pauses and repeats were tested and timing errors measured. Live Gemini and human recordings with noise were unverified. |
| 6 Timeline | PASS |
| 7 FFmpeg composition, captions and rendering | PASS |
| 8 Image library and repeat usage | PASS |
| 9 Studio review and automatic workflow | PASS for normal local operation. The concurrent long-case browser check timed out. |
| 10 Three pilots and five-minute render | PASS for technical output and inspected scene relevance. |
| 11 Generalization and resolved determinism | PASS in the checked environment. |

The image and frame sheets in the evidence archive show the actual selections. Rich local metadata worked well with a curated library. Sparse or differently worded captions sometimes fell below the relevance threshold. MobileCLIP2 improved top-1 selection from 7/12 to 12/12 on the two illustration sets. Review remains warranted with unfamiliar topics, missing context, potential watermarks or misleading source captions. Exact-byte duplicates are detected. Near-duplicate crops and untagged watermark text were outside the automated filter. [Ranking and costs](ranking-evaluation.md).

Verified duration drift was below one video frame. Word timings are exported and weak segments use sentence captions. The small German stress probe found a sentence end 167 ms early. It establishes approximate timing rather than word-level ground truth. Source clips from a live paid route were not needed or verified. [Alignment measurement](alignment-evaluation.md).

Generating lessons from a new ticket requires an available image source and narration. Matching local assets and imported audio make reruns offline. The five-minute lesson ran in 175 seconds on this machine and used no new assets. It shows practical throughput once the library exists, with limited variety because it revisits the same six vocabulary scenes. Generated illustrations helped express abstract concepts and preserve character continuity. Their billable platform cost was unavailable, so cost-effectiveness against other art sources is unmeasured.

Optional extensions with limited evidence for this experiment include a larger stock ranking study, OCR or manual watermark detection on more source material, real microphone speech alignment, and a local diffusion feasibility benchmark. Vocabulary-specific emphasis beyond timed word highlighting was omitted.
