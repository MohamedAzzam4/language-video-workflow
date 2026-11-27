"""Write standalone templates before downloading weights; live runs recheck node metadata."""

import argparse

from workflows import MODELS, ROOT, canvas, graph, jobs, prompt_for, write_json


PORTS = {
    "CheckpointLoaderSimple": ("ckpt_name", "MODEL CLIP VAE"),
    "UnetLoaderGGUF": ("unet_name", "MODEL"),
    "UNETLoader": ("unet_name weight_dtype", "MODEL"),
    "DualCLIPLoaderGGUF": ("clip_name1 clip_name2 type", "CLIP"),
    "CLIPLoader": ("clip_name type device", "CLIP"),
    "VAELoader": ("vae_name", "VAE"),
    "CLIPTextEncode": ("text clip", "CONDITIONING"),
    "EmptyLatentImage": ("width height batch_size", "LATENT"),
    "EmptySD3LatentImage": ("width height batch_size", "LATENT"),
    "EmptyFlux2LatentImage": ("width height batch_size", "LATENT"),
    "Flux2Scheduler": ("steps width height", "SIGMAS"),
    "RandomNoise": ("noise_seed", "NOISE"),
    "CFGGuider": ("model positive negative cfg", "GUIDER"),
    "KSamplerSelect": ("sampler_name", "SAMPLER"),
    "SamplerCustomAdvanced": ("noise guider sampler sigmas latent_image", "LATENT LATENT"),
    "KSampler": ("model seed steps cfg sampler_name scheduler positive negative latent_image denoise", "LATENT"),
    "ConditioningZeroOut": ("conditioning", "CONDITIONING"),
    "VAEDecode": ("samples vae", "IMAGE"),
    "SaveImage": ("images filename_prefix", ""),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=MODELS, action="append")
    args = parser.parse_args()
    info = {name: dict(input_order={"required": inputs.split()}, input={},
                       output=outputs.split(), output_name=outputs.split())
            for name, (inputs, outputs) in PORTS.items()}
    for job in jobs(1, args.model or MODELS, 768, "flat"):
        ident = job["model"]
        if job["scene"] != "shopping" or job["seed"] != 58231 or job["width"] != 768:
            continue
        api, positions = graph(MODELS[ident], prompt_for(job), 1024, 576, 58231)
        for node in api.values():
            assert set(PORTS[node["class_type"]][0].split()) == set(node["inputs"])
        write_json(ROOT / "workflows" / f"{ident}_api.json", api)
        write_json(ROOT / "workflows" / f"{ident}.json", canvas(api, positions, info))


if __name__ == "__main__":
    main()
