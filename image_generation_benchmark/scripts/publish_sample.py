"""Copy one reviewed passing frame per production scene and export the winning workflow."""

import argparse
import csv
import hashlib
from shutil import copyfile

from export_workflows import PORTS
from workflows import MODELS, PROMPTS, ROOT, canvas, graph, read_json, write_json


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=MODELS, required=True)
    parser.add_argument("--style", choices=PROMPTS["styles"], required=True)
    parser.add_argument("--width", type=int, required=True)
    args = parser.parse_args()
    results = read_json(ROOT / "results.json")
    with (ROOT / "visual_review.csv").open(encoding="utf-8-sig", newline="") as file:
        reviews = {row["id"]: row for row in csv.DictReader(file)}
    selected = {}
    for row in results:
        if (row["round"] == 4 and row["model"] == args.model and row["style"] == args.style
                and row["width"] == args.width and row["status"] == "ok"
                and reviews.get(row["id"], {}).get("accepted") == "yes"):
            selected.setdefault(row["scene"], row)
    scene_order = [scene for scene, _ in PROMPTS["production"]]
    missing = [scene for scene in scene_order if scene not in selected]
    if missing:
        parser.error("Missing reviewed passing scenes: " + ", ".join(missing))
    checksum = {hashlib.sha256((ROOT / selected[scene]["image"]).read_bytes()).hexdigest() for scene in scene_order}
    if len(checksum) != len(scene_order):
        parser.error("A selected image is repeated.")
    output = ROOT / "production_sample"
    output.mkdir(exist_ok=True)
    manifest = []
    for index, scene in enumerate(scene_order, 1):
        original = selected[scene]
        destination = output / f"{index:02d}-{scene}.png"
        copyfile(ROOT / original["image"], destination)
        manifest.append(dict(index=index, file=destination.name, attempt=original["id"],
                             original=original["image"], seed=original["seed"],
                             prompt=original["prompt"], review=reviews[original["id"]]["observation"]))
    write_json(output / "manifest.json", manifest)
    example = selected[scene_order[0]]
    api, pos = graph(MODELS[args.model], example["prompt"], example["width"], example["height"],
                     example["seed"], "lesson_illustration")
    info = {name: dict(input_order={"required": names.split()}, input={},
                       output=out.split(), output_name=out.split())
            for name, (names, out) in PORTS.items()}
    write_json(ROOT / "BEST_API_WORKFLOW.json", api)
    write_json(ROOT / "BEST_WORKFLOW.json", canvas(api, pos, info))


if __name__ == "__main__":
    main()
