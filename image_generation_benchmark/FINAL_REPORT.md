# Local illustration benchmark

## Status

Screening is pending the runtime and checkpoints. No diffusion images or model timings have been measured yet, so no model is ranked and there is no selected workflow. This report is the environment and workflow validation record until the screening results arrive.

## Measured environment

- Windows 11 Pro and a 13th-generation Intel Core i7-13650HX.
- NVIDIA GeForce RTX 4060 Laptop GPU, driver 596.49, 8,188 MiB VRAM. The first NVIDIA query showed 6,053 MiB free.
- 23.79 GiB installed/visible RAM. Free memory varied with the desktop workload. The existing server reported 5.51 GiB available when it was started for the import check.
- E: had about 78.3 GB free at the initial inspection. It holds the isolated runtime and model assets. Full hardware output is in [environment.json](environment.json).
- Existing ComfyUI v0.3.7, commit `9a616b8`, December 2024, with Python 3.12.7, PyTorch 2.5.1+cu124 and CUDA 12.4. A 4096×4096 half-precision matrix multiplication ran on CUDA and returned finite results. This verifies the installed CUDA runtime, not diffusion generation.
- Current isolated ComfyUI source checkout v0.46.0, commit `a277b5bf213e8a44fa34817b7770b54f86ef4cea`. The CUDA runtime installation is being prepared separately.

## Verified so far

The Lightning and SDXL Base UI JSONs imported in the installed ComfyUI frontend and reproduced every corresponding API node and input. The static graph checks also cover FLUX.1 Schnell and FLUX.2 Klein. Their live frontend and inference checks need the isolated runtime. The workflow tests cover the fixed-seed job matrix, all 20 distinct production prompts, the UI/API graph correspondence and checkpoint download resume behavior.

[Model sources](MODEL_SOURCES.md) · [Reproduction commands](README.md) · [Prompt template](PROMPT_TEMPLATE.md)
