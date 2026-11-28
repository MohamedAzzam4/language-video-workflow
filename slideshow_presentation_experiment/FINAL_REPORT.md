# Warum denken wir zu viel nach?

The German B1 pilot runs **4:05.367**. It uses the 20 selected FLUX.2 Klein 4B originals in manifest order, from the phone message to the closing cup of tea. All 19 illustration changes are hard cuts at narration boundaries. The illustrations are stationary and fill the 16:9 frame with conventional Lanczos upscaling.

| Measurement | Result |
| --- | --- |
| Output | H.264 / AAC MP4, 1920 × 1080, 30 FPS, 33.30 MB |
| Video duration | 245.366667 s (7,361 frames) |
| Narration and AAC stream duration | 245.360000 s |
| Picture extends past the narration | 6.67 ms, from rounding to a whole frame |
| Rendering time | 62.12 s including still compositing, FFmpeg encoding and stream verification. Excludes speech synthesis, alignment, contact sheet and review. |
| Gemini TTS requests | 1 successful whole-script request using the configured Martin / Charon voice and project model `gemini-3.8-flash-lite-tts`. Later audio builds reused its cached WAV. |
| New illustrations / additional image models | 0 / 0. SHA-256 comparisons verified all 20 original PNGs and the manifest were unchanged. The existing cached Whisper base model was used for speech alignment. |

## Captions and synchronization

The 61 German phrases share boundaries with their English translations both in the video and in the paired SRTs. The WAV is the master clock. The compiled timeline keeps the illustration and caption tracks separate. Cue starts and ends move to the next 30 FPS frame as needed, with less than one frame of rounding at any individual boundary and no accumulated offsets. The pictures cover the complete video, including silent gaps.

The existing stable-ts pipeline aligned the German transcript to the delivered recording. A separate local transcription and silence analysis were used to review its results. The audio-specific corrections in `alignment_review.json` adjust 25 cues and are keyed to the WAV hash. A focused transcription of the 53–66 second passage confirmed the full question about waking up late and located the starts of the clock and worry cues. The original aligner flagged one unreliable word timestamp in each of 14 cues. Those notices remain in the timeline. Each of those cues still has a phrase interval. Word-level annotation is outside this pilot.

Noto Sans at 42 px with a subtle increase in weight carries the German. The English uses 32 px regular in warm beige. Both sit in one 76%-opaque rounded panel with a 66 px bottom margin. Pillow measures the text from the font. The short, medium and wrapped previews measured 622 × 116, 1,167 × 116 and 1,358 × 209 px. Seven cues wrap in at least one language, and the two lines in the longest sample break at a clause boundary. The three designs were reviewed at 1920 × 1080 and at a 480 × 270 mobile simulation before the final encode.

## Verification

- Decoded all 7,361 frames and compared them against the composited schedule. All 123 frame ranges matched their scheduled illustration and cue state. First and last frames of each range matched the expected state more closely than either differing neighbor. The maximum mean luma difference within an unchanged range was 0.241 on a 0–255 scale.
- FFmpeg black-frame detection reported zero black frames. The final contact sheet shows an actual decoded frame for each of the 20 illustrations. Opening, middle, closing, wrapped captions and the `Füße` cue were also inspected in extracted frames from the MP4.
- Checked the encoded audio against the original WAV at 0, 53, 120, 184 and 239 seconds. Zero-lag waveform correlation exceeded 0.9998 at each checkpoint. FFmpeg measured −20.4 LUFS integrated loudness and −1.4 dBFS true peak. Audio review used waveform comparison, loudness and local transcription. A complete human listening pass and playback on a physical phone were outside this verification.
- The 21 existing project tests and both new regressions passed. The new tests cover measured caption sizing and gaps, back-to-back caption boundaries and subframe audio timing.

## Reproduction

Run these commands from the repository root. Use the existing Python environment with the repository requirements, stable-ts and FFmpeg/FFprobe on PATH. The benchmark PNGs must be available locally in `image_generation_benchmark/production_sample/`. Keep the delivered WAV to reproduce these exact spoken timings.

```powershell
py -3.13 slideshow_presentation_experiment/render.py previews
py -3.13 slideshow_presentation_experiment/render.py render
py -3.13 -m unittest discover
py -3.13 -m unittest slideshow_presentation_experiment.test_render
```

To rebuild the alignment and text outputs from the delivered narration, run this before rendering. This command reproduced the compiled timeline byte for byte.

```powershell
py -3.13 slideshow_presentation_experiment/render.py audio --audio slideshow_presentation_experiment/narration.wav
```

If the delivered WAV is missing, run the `audio` stage without `--audio`. It uses a matching cache entry or the configured `GEMINI_API_KEY` for one whole-script request. A fresh Gemini take can differ, so review any new alignment before rendering. Generated media are stored locally in this directory. The branch tracks the renderer, style, script, reviewed timing data, text exports and report.
