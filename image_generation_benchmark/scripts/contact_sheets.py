"""Make annotated visual grids and per-round performance summaries from results.json."""

from collections import defaultdict
from pathlib import Path
import statistics

from PIL import Image, ImageDraw, ImageFont, ImageOps

from workflows import ROOT, read_json, write_json


def font(size):
    return ImageFont.truetype(str(ROOT.parent / "assets/noto-sans-latin.ttf"), size)


def sheet(rows, title, path):
    width, height, cols = 356, 263, min(len(rows), 4)
    sheet = Image.new("RGB", (cols * width, ((len(rows) + cols - 1) // cols) * height + 65), "#f4eadb")
    draw = ImageDraw.Draw(sheet)
    draw.text((13, 10), title, font=font(25), fill="#251f1a")
    draw.text((13, 43), "Elapsed API generation · GPU peak is total device memory", font=font(13), fill="#5a4d40")
    for i, row in enumerate(rows):
        x, y = i % cols * width + 8, 66 + i // cols * height
        size = (width - 16, 191)
        if row["image"]:
            with Image.open(ROOT / row["image"]) as frame:
                sheet.paste(ImageOps.pad(frame.convert("RGB"), size, color="#292522"), (x, y))
        else:
            draw.rectangle((x, y, x + size[0], y + size[1]), fill="#ded1c4")
            draw.text((x + 12, y + 15), f"{row['status']} {row.get('error', '')}"[:49], font=font(13), fill="#5e221e")
        draw.text((x, y + 199), f"{row['model_name']} · {row['scene']} · {row['style']}", font=font(12), fill="#201d1a")
        draw.text((x, y + 218), f"{row['width']}×{row['height']} · seed {row['seed']} · {row['generation_seconds']:.2f}s",
                  font=font(12), fill="#201d1a")
        draw.text((x, y + 238), f"Peak {row['peak_total_gpu_mib']:.0f} MiB  |  Torch {row.get('torch_allocated_mib', '?')} MiB",
                  font=font(12), fill="#5a4d40")
    sheet.save(path, quality=89)


def main():
    rows = read_json(ROOT / "results.json")
    out = ROOT / "contact_sheets"
    out.mkdir(exist_ok=True)
    groups = defaultdict(list)
    summary = {}
    for row in rows:
        group = (row["round"], row["model"], row["width"], row["style"])
        groups[group].append(row)
    for (phase, name, width, style), group in groups.items():
        key = f"r{phase}-{name}-{style}-{width}"
        sheet(group, key.replace("-", " · "), out / f"{key}.jpg")
        warm = [row["warm_generation_seconds"] for row in group if row["warm_generation_seconds"] is not None]
        median = statistics.median(warm) if warm else None
        summary[key] = dict(
            ok=sum(row["status"] == "ok" for row in group), attempts=len(group),
            median_warm_seconds=round(median, 3) if median else None,
            max_warm_seconds=max(warm) if warm else None,
            max_total_vram_mib=max(row["peak_total_gpu_mib"] for row in group),
            estimates_seconds={n: round(median * n, 1) for n in (30, 60, 100)} if median else {},
        )
    for phase, field in ((1, "scene"), (2, "style"), (3, "scene")):
        labels = sorted({row[field] for row in rows if row["round"] == phase})
        for label in labels:
            compare = [row for row in rows if row["round"] == phase and row[field] == label]
            if phase == 1:
                compare = [row for row in compare if row["seed"] == 58231]
            sheet(compare, f"Round {phase} comparison · {label}", out / f"compare-r{phase}-{label}.jpg")
    production = ROOT / "production_sample" / "manifest.json"
    if production.is_file():
        lookup = {row["id"]: row for row in rows}
        selected = [lookup[item["attempt"]] for item in read_json(production)]
        sheet(selected, "Overthinking · 20 selected production frames", out / "production-selected.jpg")
    write_json(ROOT / "performance_summary.json", summary)


if __name__ == "__main__":
    main()
