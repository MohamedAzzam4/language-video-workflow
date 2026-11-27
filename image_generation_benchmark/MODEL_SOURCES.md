# Model sources

The exact Git revisions, relative install paths, publisher SHA-256 values and byte counts are in [models.json](models.json). Checkpoints live on the E: drive outside this Git repository.

| Model | Weights | License and selection |
|---|---:|---|
| SDXL Lightning 4-step | 6.938 GB | ByteDance full checkpoint, OpenRAIL++. Official Euler, sgm_uniform, 4 steps, CFG 1. No LoRA. [Model card](https://huggingface.co/ByteDance/SDXL-Lightning) |
| SDXL Base 1.0 | 6.938 GB | Official base model, OpenRAIL++. Compare 22 steps, DPM++ 2M, Karras, CFG 6 without a refiner. [Model card](https://huggingface.co/stabilityai/stable-diffusion-xl-base-1.0) |
| FLUX.1 Schnell Q4_K_S | 10.262 GB including encoders and VAE | Apache-2.0 base model. Four Euler steps, simple scheduler and Comfy CFG 1. One GGUF loader extension makes the quantized diffusion weights and quantized T5 usable on modest host and GPU memory. The VAE mirror matches the upstream hash. [Base model](https://huggingface.co/black-forest-labs/FLUX.1-schnell), [GGUF quantization](https://huggingface.co/city96/FLUX.1-schnell-gguf), [T5 quantization](https://huggingface.co/city96/t5-v1_1-xxl-encoder-gguf), [Comfy’s workflow](https://comfyanonymous.github.io/ComfyUI_examples/flux/) |
| FLUX.2 Klein 4B FP8 | 8.255 GB including encoder and VAE | Apache-2.0 4B distilled model. Native loaders, FP8 diffusion weights and Comfy’s FP4 Qwen text encoder. Four Euler steps with Flux2Scheduler and CFG 1. [4B base license](https://huggingface.co/black-forest-labs/FLUX.2-klein-4B), [FP8 checkpoint](https://huggingface.co/black-forest-labs/FLUX.2-klein-4b-fp8), [Comfy documentation](https://docs.comfy.org/tutorials/flux/flux-2-klein) |

The SD 1.5 shortlist included DreamShaper 8 and Ghibli Diffusion. The first-party DreamShaper single-file repo identifies its terms as Other and points to Civitai. The separate DreamShaper 8 Diffusers repo uses CreativeML OpenRAIL-M. Ghibli Diffusion has a documented license, but its narrow style would limit the requested style comparison. Klein was selected as the one additional candidate. [DreamShaper monolith](https://huggingface.co/Lykon/DreamShaper), [DreamShaper Diffusers](https://huggingface.co/Lykon/dreamshaper-8), [Ghibli Diffusion](https://huggingface.co/nitrosocke/Ghibli-Diffusion).

Relevant upstream runtime code is [ComfyUI](https://github.com/Comfy-Org/ComfyUI) and, for the two non-native weights loaders, [ComfyUI-GGUF](https://github.com/city96/ComfyUI-GGUF).
