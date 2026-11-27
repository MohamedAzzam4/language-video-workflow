# Phase 0 — Baseline

**PASS** for the offline baseline, 2026-11-27. Branch `experiment/visual-storytelling` started at upstream `8930632`.

Windows 11 Pro, Intel Core i7-13650HX (20 logical CPUs), 23.8 GiB visible RAM, RTX 4060 Laptop (8,188 MiB VRAM, 6,412 MiB free at inspection), 12.8 GiB free on D:. Python 3.14.5 and Python 3.13 are installed. FFmpeg and ffprobe are 8.1.1 full build. Pillow 12.2.0 was installed. The initial suite could not import Studio until the declared Flask dependency was installed. After installing requirements, all 10 upstream tests passed. GitHub, package indexes and provider documentation were reachable.

`python lesson.py --script example.json --demo --output output/baseline` rendered H.264 at 1280×720 and 30 fps (6.133333 s) with AAC (6.133 s). A frame extracted at 2 s was visually inspected. The active speaker and sentence were legible. The audio consists of test tones.

Reuse the full-lesson TTS request, configured voices, WAV cache, TTS budgets and stable-ts Whisper base alignment. The legacy interface returns turn intervals, discards words and can insert pauses. Slideshow should retain original audio, surface alignment failures with segment IDs and expose reliable word intervals through the same alignment path. Leave the legacy portrait renderer available.

[Pexels API](https://www.pexels.com/api/), [limits and attribution](https://help.pexels.com/hc/en-us/articles/900005852323-How-do-I-get-unlimited-requests), [response caching](https://help.pexels.com/hc/en-us/articles/900006470063-What-steps-can-I-take-to-avoid-hitting-the-rate-limit), and [terms](https://www.pexels.com/terms-of-service/) were consulted. Use an Authorization header, 24-hour search-response cache, photo/source credit and bounded editorial use. The default published limits are 200/hour and 20,000/month. Do not redistribute standalone stock assets.

[Pixabay API](https://pixabay.com/api/docs/) and [terms](https://pixabay.com/service/terms/) were consulted. Use the key query parameter, cache API responses for 24 hours, download selected images for local use, avoid permanent hotlinks and systematic downloads. The default published limit is 100/60 seconds. Store creator, source page, and license. Both stock keys are absent. A Gemini environment variable exists, but billing eligibility was unverified and no requests were made.

Use Pillow for validated composition and native FFmpeg for frame-based motion and encoding. Use the existing Flask Studio and a JSON image library. Test stock adapters offline until credentials are available.
