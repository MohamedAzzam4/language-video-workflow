"""Render one illustration from a saved API workflow on a running local ComfyUI server."""

import argparse
from pathlib import Path
from time import monotonic, sleep
from urllib.parse import urlencode

from benchmark import fetch, records
from workflows import ROOT, read_json


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workflow", type=Path, default=ROOT / "BEST_API_WORKFLOW.json")
    parser.add_argument("--prompt", required=True)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--port", type=int, default=8189)
    args = parser.parse_args()
    workflow = read_json(args.workflow)
    positive = next(node for node in workflow.values() if node["class_type"] == "CLIPTextEncode")
    positive["inputs"]["text"] = args.prompt
    sampler = next(node for node in workflow.values() if node["class_type"] in ("RandomNoise", "KSampler"))
    seed_key = "noise_seed" if sampler["class_type"] == "RandomNoise" else "seed"
    sampler["inputs"][seed_key] = args.seed
    base = f"http://127.0.0.1:{args.port}"
    prompt_id = records(base, "/prompt", {"prompt": workflow})["prompt_id"]
    deadline = monotonic() + 1200
    while monotonic() < deadline:
        result = records(base, f"/history/{prompt_id}").get(prompt_id)
        if result:
            images = [image for output in result.get("outputs", {}).values() for image in output.get("images", [])]
            if len(images) != 1:
                raise RuntimeError(result.get("status", "Expected one ComfyUI image."))
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_bytes(fetch(base, "/view?" + urlencode(images[0])))
            print(args.output)
            return
        sleep(.4)
    raise TimeoutError(f"ComfyUI prompt {prompt_id} did not finish.")


if __name__ == "__main__":
    main()
