"""Launch the pinned ComfyUI tree and emit per-prompt model-loader and CUDA metrics."""

import json
import os
from pathlib import Path
import sys
from time import perf_counter


def main():
    comfy = Path(sys.argv.pop(1)).resolve()
    sys.argv[0] = str(comfy / "main.py")
    sys.path.insert(0, str(comfy))
    os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    import main as comfy_main
    import torch
    import execution
    from comfy import model_management

    if not torch.cuda.is_available():
        raise RuntimeError("CUDA runtime not available.")
    print("BENCH_ENV " + json.dumps(dict(torch=torch.__version__, cuda=torch.version.cuda,
                                         comfy=comfy_main.comfyui_version.__version__,
                                         capability=torch.cuda.get_device_capability(),
                                         device=torch.cuda.get_device_name())), flush=True)
    native_load = model_management.load_models_gpu
    native_execute = execution.PromptExecutor.execute
    loader_times = []

    def load(*args, **kwargs):
        start = perf_counter()
        try:
            return native_load(*args, **kwargs)
        finally:
            loader_times.append(perf_counter() - start)

    def execute(self, prompt, prompt_id, *args, **kwargs):
        loader_times.clear()
        torch.cuda.reset_peak_memory_stats()
        try:
            return native_execute(self, prompt, prompt_id, *args, **kwargs)
        finally:
            report = dict(prompt_id=prompt_id, gpu_loader_seconds=round(sum(loader_times), 4),
                          torch_allocated_mib=round(torch.cuda.max_memory_allocated() / 2**20, 1),
                          torch_reserved_mib=round(torch.cuda.max_memory_reserved() / 2**20, 1))
            print("BENCH_JOB " + json.dumps(report), flush=True)

    model_management.load_models_gpu = load
    execution.PromptExecutor.execute = execute
    loop, server, start = comfy_main.start_comfyui()
    try:
        loop.run_until_complete(start())
    except KeyboardInterrupt:
        pass
    finally:
        server.asset_manager.shutdown()


if __name__ == "__main__":
    main()
