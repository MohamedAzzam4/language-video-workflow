# Local ComfyUI illustration benchmark

## Recommendation

Use **FLUX.2 Klein 4B FP8 at 1024 × 576** for the default educational illustration workflow on this RTX 4060 Laptop GPU. It was the fastest model that produced a coherent, usable style set. Warm storybook was its strongest production style. Use the **FLUX.1 Schnell Q4_K_S** workflow for the strongest minimalist flat/editorial or true stickman drawings when visual fidelity justifies the longer run.

| Purpose | Choice | Why |
|---|---|---|
| Best overall and fastest acceptable | Klein 4B FP8 | **6.95 s median** for new style-comparison prompts, versus Schnell’s 52.58 s. |
| Best minimalist cartoon or editorial, judging illustrations alone | Schnell Q4_K_S | 5/6 accepted flat and 4/6 editorial. Klein produced simpler images faster but more often dropped scene context or added lettering. |
| Best stickman, judging illustrations alone | Schnell Q4_K_S | Cleaner circular heads and single-line limbs. 4/6 accepted versus Klein’s 3/6. |
| Best consistent educational style | Klein 4B FP8, warm storybook | Both finalists scored 5/6 in the storybook style. Klein was faster and kept the restrained cream, rust and teal look across the selected 20 frames. |
| Production size | 1024 × 576 | Readable subjects and clean 16:9 framing. Use 768 × 432 for previews. |

**Exact winning settings** use the distilled `flux-2-klein-4b-fp8.safetensors` UNet, `qwen_3_4b_fp4_flux2.safetensors` with native CLIPLoader type `flux2`, `flux2-vae.safetensors`, native Flux2Scheduler, Euler, CFG 1, four steps, batch 1 and no separate negative prompt. The benchmark used ComfyUI `--lowvram --reserve-vram 1.5`, native PyTorch CUDA attention and DynamicVRAM. The run used CUDA 12.8. ComfyUI's CUDA 13 optimized-kernel path was outside the test.

## Measured results

151 images generated locally across the four rounds, including 37 production attempts. No completed generation job failed or ran out of memory. Windows suspended once before the SDXL Base server started, and switching servers after Klein caused one loopback connection reset. Both stages were resumed. No model weights are tracked in Git.

| Round 1 model | Accepted / 12 | Cold first image | Warm median | Warm maximum | Peak total device VRAM | Peak Python RSS |
|---|---:|---:|---:|---:|---:|---:|
| SDXL Lightning 4-step | 1 | 45.79 s | 4.05 s | 8.61 s | 7,850 MiB | 2,685 MiB |
| SDXL Base 1.0 | 3 | 27.30 s | 11.84 s | 17.13 s | 7,234 MiB | 2,681 MiB |
| FLUX.1 Schnell Q4_K_S | 9 | 88.57 s | 35.99 s | 85.36 s | 6,988 MiB | 12,614 MiB |
| FLUX.2 Klein 4B FP8 | 6 | 16.74 s | 3.87 s | 8.84 s | 7,729 MiB | 2,655 MiB |

Round 1 changed only the seed on half its runs, which could reuse text conditioning. Use Round 2 and production readings for new-prompt throughput. Schnell’s GGUF encoder ran on CPU and the Comfy logs show partial GPU loading and CPU offload. Klein and the SDXL models used native dynamic VRAM staging.

| Round 2 look | Klein accepted / 6 | Schnell accepted / 6 |
|---|---:|---:|
| Flat cartoon | 4 | 5 |
| Minimal editorial | 2 | 4 |
| Stickman | 3 | 4 |
| Warm storybook | 5 | 5 |

Klein’s new-prompt warm median and maximum were **6.95 / 10.89 s**. Schnell measured **52.58 / 55.35 s**. Visual acceptance and weighted results are separate. The weighted score uses semantics (30%), style (25%), simplicity (20%), measured speed (15%), and peak device memory (10%). Klein scored 96.70 to Schnell’s 75.48 on the storybook comparison. The fastest and lightest measured contestant in each matched group receive the full speed or memory points. [Visual review](visual_review.csv) · [Weighted scores](weighted_scores.json) · [Raw results](results.csv) · [Machine-readable results](results.json)

### Resolution comparison

| Size | Klein warm median | Klein accepted / 3 | Schnell warm median | Schnell accepted / 3 |
|---|---:|---:|---:|---:|
| 768 × 432 | 5.49 s | 2 | 50.14 s | 2 |
| 1024 × 576 | 7.07 s | 2 | 53.70 s | 1 |
| 1280 × 720 | 9.34 s | 2 | 58.81 s | 3 |

Each stage used three scenes and one common seed. The first size has two warm timings since its first trial was cold. Bigger Klein images brought more background detail without improving acceptance. Schnell at 1280 produced the strongest exact shopping scene in this small resolution set. At 1024 one Schnell frame had a generated signature-like marking. Counts, clock hands, pseudo-text and omitted actions need review even on otherwise coherent images.

### Production throughput

The 20 selected images cover distinct visual beats about overthinking. All 20 are original local generations with unique image hashes. Six passed the first visual inspection. Targeted retakes used explicit one-person framing and omitted the character description from object-only shots. The late-night clock image reads around 1 a.m. It supports the scene concept. Full artwork and observed retake issues are in the local [production manifest](production_sample/manifest.json) and [contact sheet](contact_sheets/production-selected.jpg).

On the 37 attempted images, the warm median was **6.81 seconds**, maximum **10.31 seconds**, peak device VRAM **7,740 MiB**, and peak Python RSS **2,593 MiB**. The attempts took **276.93 seconds of measured generation** in total. Review and server startup time are outside that sum.

| Illustrations | Raw generation projection from the warm median | With the same retake effort as this sample |
|---|---:|---:|
| 30 | ~3 min 24 s | ~6 min 55 s |
| 60 | ~6 min 49 s | ~13 min 51 s |
| 100 | ~11 min 21 s | ~23 min 5 s |

These are extrapolations, including a retake estimate for the 30 illustrations in a five-minute video. Actual approval rates vary with the prompts. Allow time for visual review.

## Environment and integration

Windows 11 Pro, i7-13650HX, 23.79 GiB visible RAM and NVIDIA RTX 4060 Laptop GPU with **8,188 MiB** VRAM, driver **596.49**. The pinned benchmark runtime is ComfyUI **0.46.0** at `a277b5bf213e8a44fa34817b7770b54f86ef4cea`, Python 3.13.13 and PyTorch **2.11.0+cu128**. The older ComfyUI install was used for the initial CUDA calculation and SDXL canvas import check. [Environment record](environment.json)

Device VRAM and GPU utilization were sampled by NVIDIA Management Library every 200 ms. Peak total VRAM includes the display and other apps. The CSV also records the increase over the pre-prompt baseline and separate PyTorch allocator peaks. The allocator number excludes DynamicVRAM allocations outside PyTorch. Windows WDDM did not provide process VRAM through NVIDIA’s process query. Process RSS, total RAM, GPU loader time and checkpoint node time are separately recorded.

All **32.39 GB** of verified model files are under `E:/LanguageVideoComfyBenchmark/models`. The isolated server can run offline and be called by a Python process on loopback. The benchmark left the existing video production pipeline unchanged. A future integration can pass descriptions and seeds to the API workflow, then review and import accepted images using the existing image-library path.

All four UI templates and the winning copy were imported in the current ComfyUI frontend. Each import reproduced the corresponding API graph's nodes and inputs. The standalone Python client replayed the first selected illustration through the offline API and reproduced its pixels exactly at 1024 × 576.

[Winning UI workflow](BEST_WORKFLOW.json) · [Winning API graph](BEST_API_WORKFLOW.json) · [Prompt template](PROMPT_TEMPLATE.md) · [Model sources](MODEL_SOURCES.md) · [Reproduce](README.md)
