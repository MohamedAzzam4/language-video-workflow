# Phase 10 — Pilot renders

**PASS** for the three reviewed short pilots and the five-minute performance test. The narration uses free local Piper Thorsten speech imported as WAV. Visually inspected decoded scene samples and played each MP4 in Chrome. FFprobe verified H.264/AAC, exact planned frame counts, and picture duration within one frame of the recording. FFmpeg black detection found no interval of black frames at the test threshold. The original WAV was byte-identical to the exported WAV.

| Lesson | Video duration | Scenes | Unique images | Resolution | MP4 |
|---|---:|---:|---:|---|---:|
| Shopping A1 | 57.233 s | 6 | 6 | 1920×1080 | 19.84 MB |
| Nature A2 | 54.700 s | 6 | 6 | 1920×1080 | 16.47 MB |
| Overthinking B1 | 68.300 s | 6 | 6 | 1920×1080 | 22.29 MB |
| Forest B1 | 298.600 s | 24 | 6 | 1280×720 | 37.57 MB |

The 298.574 s forest recording drove 8,958 video frames. The render took 174.58 s including alignment. The elapsed interval between saving alignment and finishing the MP4 was 139.4 s. A 350 ms process-tree sampler observed 1,031.1 MiB peak resident memory and 476.28 sampled CPU seconds (2.73 CPU cores on average). CPU figures are sampled lower-bound estimates. The five-minute render reused six registered images and explicitly revisited them for vocab and practice, keeping 100% of its image uses local. It incurred zero new stock searches, image downloads, generations and Gemini calls. Shopping used ten individually downloaded public stock candidates during asset preparation with no authenticated stock API requests. The images and Piper take were free, excluding compute and ordinary platform usage.

The storybook and editorial episodes keep a consistent character and palette. Multi-sentence illustrations support the scene rather than visualizing every detail. In the nature episode, the bird is heard in narration but the close-up keeps the learner's attention on the tree. In overthinking, the night, looping thoughts and notebook read clearly as separate ideas. The five-minute test deliberately revisits the same six reference images and is a reuse and throughput trial, with limited visual variety for a general five-minute lesson.
