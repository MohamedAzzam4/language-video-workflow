# Local ComfyUI illustration benchmark

This experiment uses an isolated ComfyUI installation outside the video pipeline. The Git branch holds benchmark code and records. The checkpoint weights are stored separately, and generated PNGs are kept in this directory as local evidence.

## Windows reproduction

The pre-existing ComfyUI portable release at `C:/ComfyUI_windows_portable_nvidia/ComfyUI_windows_portable` was inspected. Its December 2024 build lacks the FLUX.2 nodes, so keep it intact and use one pinned v0.46.0 runtime for the benchmark. The commands below use the separate `E:/LanguageVideoComfyBenchmark` directory.

```powershell
$bench = 'E:/LanguageVideoComfyBenchmark'
git clone --depth 1 --branch v0.46.0 https://github.com/Comfy-Org/ComfyUI "$bench/ComfyUI"
uv venv --python 3.13 "$bench/.venv"
$env:UV_CACHE_DIR = "$bench/uv-cache"
$py = "$bench/.venv/Scripts/python.exe"
uv pip install --python $py --index https://download.pytorch.org/whl/cu128 --default-index https://pypi.org/simple torch torchvision torchaudio
Get-Content "$bench/ComfyUI/requirements.txt" | Where-Object {
  $_ -notmatch '^comfyui-(workflow-templates|embedded-docs)'
} | Set-Content "$bench/render-requirements.txt"
uv pip install --python $py -r "$bench/render-requirements.txt" nvidia-ml-py websocket-client
New-Item -ItemType Directory -Force "$bench/custom_nodes" | Out-Null
git clone https://github.com/city96/ComfyUI-GGUF "$bench/custom_nodes/ComfyUI-GGUF"
uv pip install --python $py -r "$bench/custom_nodes/ComfyUI-GGUF/requirements.txt"
```

From the repository root, run the following for each model in order. Downloads resume from a partial file and are checked against the upstream SHA-256 before ComfyUI sees them.

```powershell
foreach ($model in 'lightning','sdxl','schnell','klein') {
  & $py image_generation_benchmark/scripts/download.py $bench $model
  if ($LASTEXITCODE -ne 0) { break }
  & $py image_generation_benchmark/scripts/benchmark.py --installation $bench --round 1 --model $model
  if ($LASTEXITCODE -ne 0) { break }
}
& $py image_generation_benchmark/scripts/contact_sheets.py
```

After inspecting the screening grids, run `--round 2` for the two finalists. It uses all six scenes in four styles at 1024×576. Then run `--round 3 --style LOOK` for the finalist configurations to compare resolutions, and `--round 4 --style LOOK --width WIDTH` for the selected model. The 20 production prompts vary actions and camera compositions. Existing job records are skipped by default. Use `--retry-errors` to retry failures.

`benchmark.py` only reads existing models. After visual review, use `--scene SCENE --seed-offset 100` on production retakes. Keep the original attempts in `outputs/production_attempts` and use `publish_sample.py --model klein --style storybook --width 1024` to select one reviewed pass per scene and write the two best workflows. Run `contact_sheets.py` after publishing to build the selected grid.

Use the winning workflow in the ComfyUI canvas or send it to the loopback API. In the standard canvas, load `BEST_WORKFLOW.json` and edit the prompt and seed. To generate via Python, start the isolated server with the existing model directories, then run `generate.py` from another terminal.

```powershell
& $py "$bench/ComfyUI/main.py" --base-directory $bench --listen 127.0.0.1 --port 8189 --offline --disable-all-custom-nodes --lowvram --reserve-vram 1.5
& $py image_generation_benchmark/scripts/generate.py --prompt 'Warm gouache storybook, a person walking beside a quiet lake, clear gesture, wide illustration' --seed 58231 --output image_generation_benchmark/outputs/manual-test.png
```

Benchmark subprocesses bind to 127.0.0.1:8189, disable API nodes and use a fresh server per model and round. NVIDIA Management Library is sampled every 200 ms. Reported total VRAM and utilization are device-wide. PyTorch peaks attribute CUDA allocator usage to ComfyUI. The increase over the pre-prompt device total is a separate measurement, because Windows WDDM often omits per-process VRAM. Windows RSS and system RAM are sampled. CUDA loader time and node loader time measure different stages. Generation measures API submission through completed history, excluding image transfer to the client and server startup. The first successful prompt in a server session is cold.

The round 1 and round 2 negative guidance differs only where required by the model. Use rendered checks to score semantic accuracy (30%), style (25%) and simplicity (20%). Use measured generation time for the 15% speed component and device or process VRAM for the 10% memory component. Keep visual observations alongside the raw metrics so speed cannot hide unusable images.
