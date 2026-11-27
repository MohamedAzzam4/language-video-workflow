# Reproduce the visual storytelling experiment

Use Python 3.13 for real audio alignment on the tested Windows machine. FFmpeg and ffprobe must be on PATH. FFmpeg needs libx264 and libass.

```powershell
git switch experiment/visual-storytelling
py -3.13 -m pip install -r requirements.txt
py -3.13 -m pip install torch torchaudio --index-url https://download.pytorch.org/whl/cpu
py -3.13 -m pip install "stable-ts==2.19.1"
py -3.13 -m unittest -v
```

## Prepare inputs

The optional Illustration Inputs archive contains the three ImageGen outputs as `nature.png`, `overthinking.png` and `watercolor.png`, along with the generation prompts. Extract it to `output/art`. `--stock` downloads only the listed photographs from their public source pages. Their individual source pages and attribution appear in the library and provenance manifest. Stock photographs are kept out of the source bundle.

```powershell
python pilots/prepare_media.py --output output/library --nature output/art/nature.png --overthinking output/art/overthinking.png --watercolor output/art/watercolor.png --stock
python -m pip install piper-tts
python -m piper.download_voices --data-dir output/voices de_DE-thorsten-medium es_ES-sharvard-medium
python pilots/synthesize.py pilots/shopping.json output/voices/de_DE-thorsten-medium.onnx output/recordings/shopping.wav --length-scale 1.85
python pilots/synthesize.py pilots/nature.json output/voices/de_DE-thorsten-medium.onnx output/recordings/nature.wav --length-scale 1.5
python pilots/synthesize.py pilots/overthinking.json output/voices/de_DE-thorsten-medium.onnx output/recordings/overthinking.wav --length-scale 1.34
python pilots/synthesize.py pilots/garden-es.json output/voices/es_ES-sharvard-medium.onnx output/recordings/garden-es.wav --speaker-id 0 --length-scale 1.15
```

Piper produces a new take when synthesized again. Use the original WAV from each pilot archive for exact audio reproduction. The German pilots use the Thorsten voice. [Piper](https://github.com/OHF-Voice/piper1-gpl), [Thorsten model card](https://huggingface.co/rhasspy/piper-voices/blob/main/de/de_DE/thorsten/medium/MODEL_CARD), [Sharvard model card](https://huggingface.co/rhasspy/piper-voices/blob/main/es/es_ES/sharvard/medium/MODEL_CARD).

## Render or review

```powershell
$env:OMP_NUM_THREADS = '4'
py -3.13 slideshow.py --script pilots/nature.json --library output/library/index.json --output output/nature --audio output/recordings/nature.wav
py -3.13 slideshow.py --script pilots/nature.json --library output/library/index.json --output output/nature --review
py -3.13 slideshow.py --script pilots/nature.json --output output/nature --resolved
python pilots/verify_outputs.py output/nature
py -3.13 lesson_studio.py --image-library output/library/index.json
```

Open [Lesson Studio](http://127.0.0.1:8765) and use **Visual story · slideshow**. Use the review button to approve the automatic choices or change the image and motion. Reusing the same ticket and provider choices resumes completed stages. In the CLI, `--review` stages candidates. An optional overrides JSON object maps visual IDs to reviewed asset IDs. `--resolved` reuses the job's audio, alignment and staged images and performs zero retrieval. Use the same output settings across reproducibility checks.

For stock APIs, set `PEXELS_API_KEY` or `PIXABAY_API_KEY` in the environment and select the corresponding Studio checkbox or pass `--provider pexels` or `--provider pixabay`. Without a local audio argument the normal render requests Gemini TTS using the existing configuration or cached WAV. If you want an entirely offline fixture, pass `--demo` for tone-only audio. [Provider rules and limits](phase-00.md).

For a project-generated or owned still, import it under a style with source and license information.

```powershell
python visual_assets.py output/library/index.json patio.jpg --id garden-patio --description "Yellow watering can beside lavender" --style watercolor --source generated --license "Project-generated" --attribution "Artist or generator"
```

For the optional model comparison, install `onnxruntime`, `numpy` and `tokenizers` in the Python environment that runs the benchmark. Download `vision_model.onnx`, `text_model_quantized.onnx` and `tokenizer.json` into `output/mobileclip`. Pass `--semantic-model output/mobileclip` to the CLI as an opt-in scorer for eligible local art. [Model downloads](https://huggingface.co/felixhrdyn/mobileclip2-s0-onnx/tree/main).

```powershell
python pilots/ranking_evidence.py output/library/index.json output/evidence --model output/mobileclip
python pilots/frame_sheet.py output/nature output/evidence/nature-frames.jpg
python pilots/synthesize.py pilots/forest-five-minutes.json output/voices/de_DE-thorsten-medium.onnx output/recordings/forest-five-minutes.wav --length-scale 1.43
python -m pip install psutil
python pilots/measure.py output/forest/performance.json -- py -3.13 slideshow.py --script pilots/forest-five-minutes.json --library output/library/index.json --output output/forest --audio output/recordings/forest-five-minutes.wav --width 1280 --height 720 --font-size 38
python pilots/verify_outputs.py output/forest
```
