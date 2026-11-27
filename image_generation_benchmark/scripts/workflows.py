"""Build the native API graph and ComfyUI canvas from the same connections."""

from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".part")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


MODELS = read_json(ROOT / "models.json")
PROMPTS = read_json(ROOT / "prompts.json")
RESOLUTIONS = ((768, 432), (1024, 576), (1280, 720))
SEEDS = (58231, 91407)
SCREEN_SCENES = ("shopping", "nature", "overthinking")


def jobs(round_id, models, width, style):
    for model_id in models:
        if round_id == 1:
            plans = [(scene, "flat", seed, *size) for size in RESOLUTIONS[:2]
                     for scene in SCREEN_SCENES for seed in SEEDS]
        elif round_id == 2:
            plans = [(scene, look, SEEDS[0], 1024, 576)
                     for look in PROMPTS["styles"] for scene in PROMPTS["scenarios"]]
        elif round_id == 3:
            plans = [(scene, style, 30341, *size) for size in RESOLUTIONS for scene in SCREEN_SCENES]
        else:
            plans = [(scene, style, 43211 + index, width, width * 9 // 16)
                     for index, (scene, _) in enumerate(PROMPTS["production"])]
        for scene, look, seed, w, h in plans:
            yield dict(round=round_id, model=model_id, scene=scene, style=look, seed=seed, width=w, height=h)


def prompt_for(job):
    style = PROMPTS["styles"][job["style"]]
    if job["round"] == 4:
        offset = job.get("seed_offset")
        retake = PROMPTS.get("production_refinements", {}).get(job["scene"]) if offset and offset >= 200 else None
        if offset and retake is None:
            retake = PROMPTS.get("production_retakes", {}).get(job["scene"])
        if retake:
            description = retake
        else:
            description = dict(PROMPTS["production"])[job["scene"]] + " " + PROMPTS["production_identity"]
    else:
        description = PROMPTS["scenarios"][job["scene"]]
    return f"{style} {description} {PROMPTS['guard']}"


def graph(model, prompt, width, height, seed, output="benchmark/example"):
    nodes = {}

    def add(kind, *position, **inputs):
        ident = str(len(nodes) + 1)
        nodes[ident] = dict(class_type=kind, inputs=inputs, position=position)
        return [ident, 0]

    files = [Path(item["path"]).name for item in model["files"]]
    family = model["family"]
    if family == "xl":
        loaded = add("CheckpointLoaderSimple", 20, 60, ckpt_name=files[0])
        network, clip, vae = loaded, [loaded[0], 1], [loaded[0], 2]
    elif family == "flux1":
        network = add("UnetLoaderGGUF", 20, 60, unet_name=files[0])
        clip = add("DualCLIPLoaderGGUF", 20, 230, clip_name1=files[2], clip_name2=files[1], type="flux")
        vae = add("VAELoader", 20, 430, vae_name=files[3])
    else:
        network = add("UNETLoader", 20, 60, unet_name=files[0], weight_dtype="default")
        clip = add("CLIPLoader", 20, 230, clip_name=files[1], type="flux2", device="default")
        vae = add("VAELoader", 20, 430, vae_name=files[2])
    positive = add("CLIPTextEncode", 350, 60, clip=clip, text=prompt)
    sizes = dict(width=width, height=height, batch_size=1)
    if family == "flux2":
        latent = add("EmptyFlux2LatentImage", 350, 640, **sizes)
        schedule = add("Flux2Scheduler", 350, 440, steps=model["steps"], width=width, height=height)
        noise = add("RandomNoise", 700, 60, noise_seed=seed)
        negative = add("ConditioningZeroOut", 350, 325, conditioning=positive)
        guider = add("CFGGuider", 700, 220, model=network, positive=positive, negative=negative, cfg=model["cfg"])
        sampler = add("KSamplerSelect", 700, 365, sampler_name=model["sampler"])
        sampled = add("SamplerCustomAdvanced", 1040, 160, noise=noise, guider=guider, sampler=sampler,
                      sigmas=schedule, latent_image=latent)
    else:
        latent_kind = "EmptyLatentImage" if family == "xl" else "EmptySD3LatentImage"
        latent = add(latent_kind, 350, 610, **sizes)
        if model["negative"]:
            negative = add("CLIPTextEncode", 350, 325, clip=clip, text=PROMPTS["negative"])
        else:
            negative = add("ConditioningZeroOut", 350, 330, conditioning=positive)
        sampled = add("KSampler", 760, 100, model=network, positive=positive, negative=negative, latent_image=latent,
                      steps=model["steps"], sampler_name=model["sampler"], scheduler=model["scheduler"],
                      cfg=model["cfg"], denoise=1, seed=seed)
    decoded = add("VAEDecode", 1420, 125, samples=sampled, vae=vae)
    add("SaveImage", 1710, 125, images=decoded, filename_prefix=output)
    api = {identifier: {k: value for k, value in node.items() if k != "position"}
           for identifier, node in nodes.items()}
    return api, {identifier: node["position"] for identifier, node in nodes.items()}


def canvas(api, positions, info):
    nodes, links = {}, []
    for identifier, node in api.items():
        kind = node["class_type"]
        schema = info[kind]
        inputs = node["inputs"]
        inputs_order = schema.get("input_order", {})
        order = [name for group in ("required", "optional")
                 for name in (inputs_order.get(group) or schema["input"].get(group, {}))]
        outputs = [dict(name=name, type=kind, links=[])
                   for kind, name in zip(schema["output"], schema["output_name"])]
        entry = dict(id=int(identifier), type=kind, pos=list(positions[identifier]),
                     size=[300 if kind != "CLIPTextEncode" else 350, 205 if kind == "CLIPTextEncode" else 120],
                     flags={}, order=int(identifier) - 1, mode=0, inputs=[], outputs=outputs,
                     properties={"Node name for S&R": kind}, widgets_values=[])
        if kind == "SaveImage":
            entry["size"] = [360, 300]
        for name in order:
            if name not in inputs:
                continue
            value = inputs[name]
            if isinstance(value, list):
                upstream, slot = value
                output = nodes[upstream]["outputs"][slot]
                link = len(links) + 1
                links.append([link, int(upstream), slot, int(identifier), len(entry["inputs"]), output["type"]])
                output["links"].append(link)
                entry["inputs"].append(dict(name=name, type=output["type"], link=link))
            else:
                entry["widgets_values"].append(value)
                if name in ("seed", "noise_seed"):
                    entry["widgets_values"].append("fixed")
        nodes[identifier] = entry
    for node in nodes.values():
        for output in node["outputs"]:
            if not output["links"]:
                output["links"] = None
    result = dict(last_node_id=len(nodes), last_link_id=len(links), nodes=list(nodes.values()),
                  links=links, groups=[], config={}, extra={}, version=0.4)
    assert sum((len(node["inputs"]) for node in result["nodes"])) == len(links)
    assert len(links) > 0
    return result
