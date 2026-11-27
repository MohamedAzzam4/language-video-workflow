"""Compare optional MobileCLIP with metadata ranking on owned art and draw contact sheets."""

import argparse
from pathlib import Path
import sys
import textwrap
import time

from PIL import Image, ImageDraw, ImageFont, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import lesson
import visual_assets as assets
from visual_rank import rank
from visual_semantic import load_scorer


GOLD_STOCK = [35556634, 4198226, 4173316, 7451957, 36772947, 8422728]
INDEPENDENT_CAPTIONS = {
    "nature": ["Hiker walking with a backpack on a path through tall forest trees",
               "Close-up of a hand resting against the bark of a tree",
               "Walker crouches next to shallow running water and rocks",
               "Woman walks across a timber footbridge in the woods",
               "Woman stands among yellow flowers in a sunlit meadow",
               "Hiker watches the sun go down above rolling hills"],
    "overthinking": ["Worried woman under a lamp looking at a mobile phone",
                     "Sleepless person watches the moon from her bed",
                     "Arrows circle a woman with a jumble of thought bubbles",
                     "Woman writes in a paper journal at her desk",
                     "Person closes her eyes and breathes on a park path",
                     "Woman drinks from a warm mug beside a closed book and sunrise"],
}


def sheet(name, rows, pool, output):
    cell_w, cell_h = 177, 174
    width = max(len(pool), 6) * cell_w + 32
    image = Image.new("RGB", (width, 82 + len(rows) * 246), "#f4e9db")
    draw = ImageDraw.Draw(image)
    heading = ImageFont.truetype(lesson.FONT, 27)
    regular = ImageFont.truetype(lesson.FONT, 15)
    small = ImageFont.truetype(lesson.FONT, 13)
    ink = "#302720"
    style_sheet = name == "style comparison"
    title = "Visual styles" if style_sheet else f"{name.title()} · image ranking"
    legend = ("Styles rendered and reviewed" if style_sheet else
              "Green outline = visually adjudicated target · M = metadata · C = MobileCLIP cosine")
    draw.text((16, 12), title, font=heading, fill=ink)
    draw.text((16, 50), legend,
              font=regular, fill=ink)
    for index, row in enumerate(rows):
        y = 78 + 246 * index
        draw.text((16, y), f"{row['id']}  {row['description']}", font=regular, fill=ink)
        reason = row["reason"] or "no candidate met the metadata threshold"
        if not style_sheet:
            choice = f" · MobileCLIP chose {row['clip_choice']}" if row["clip_choice"] else ""
            draw.text((16, y + 24), f"Metadata chose {row['baseline'] or 'none'} · {reason}{choice}",
                      font=small, fill=ink)
        for col, item in enumerate(pool):
            x, top = 16 + col * cell_w, y + 50
            ident = item["asset_id"]
            with Image.open(item["path"]) as source:
                photo = ImageOps.pad(source.convert("RGB"), (168, 112), color="#332d29")
            image.paste(photo, (x, top))
            if ident == row["gold"]:
                draw.rectangle((x, top, x + 167, top + 111), outline="#17a663", width=5)
            baseline, clip = row["metadata"].get(ident), row["clip"].get(ident)
            m = f"{baseline:.3f}" if baseline is not None else "—"
            c = f"{clip:.3f}" if clip is not None else "—"
            label = item["style"].replace("_", " ").title() if style_sheet else f"{ident} · M {m}"
            draw.text((x, top + 115), label, font=small, fill=ink)
            draw.text((x, top + 133), item["source"] if style_sheet else f"C {c} · {item['source']}", font=small, fill=ink)
            draw.text((x, top + 151), textwrap.shorten(item["attribution"], width=23, placeholder="…"),
                      font=small, fill=ink)
    image.save(output, quality=89)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("library", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--model", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    library = assets.local_assets(args.library)
    started = time.perf_counter()
    scorer = load_scorer(args.model) if args.model else None
    model_load = time.perf_counter() - started
    results, measured = {}, 0
    for name in ("shopping", "nature", "overthinking"):
        ticket = assets.load(Path(__file__).with_name(f"{name}.json"))
        pool = [a for a in library if a["style"] == ticket["visual_style"]]
        # Stock assets are visually reviewed, but excluded from the model benchmark.
        if name in INDEPENDENT_CAPTIONS:
            pool = [{**item, "description": INDEPENDENT_CAPTIONS[name][int(item["asset_id"][-2:]) - 1]}
                    for item in pool]
        rows = []
        for i, visual in enumerate(ticket["visuals"]):
            gold = f"pexels-{GOLD_STOCK[i]}" if name == "shopping" else f"{name}-{visual['id']}"
            metadata = rank(visual, pool, set(), ticket["seed"])
            sparse = rank(visual, [{**item, "description": " ".join(item["description"].split()[-3:])}
                                   for item in pool], set(), ticket["seed"])
            started = time.perf_counter()
            clip = scorer(visual["description"], pool) if scorer and name in INDEPENDENT_CAPTIONS else {}
            measured += time.perf_counter() - started
            first = metadata[0] if metadata else {}
            rows.append(dict(id=visual["id"], description=visual["description"], gold=gold,
                             baseline=first.get("asset_id"), reason=first.get("reason"), clip_choice=max(clip, key=clip.get) if clip else None,
                             baseline_sparse=sparse[0]["asset_id"] if sparse else None,
                             clip=clip, metadata={item["asset_id"]: item["score"] for item in metadata}))
        results[name] = rows
        sheet(name, rows, pool, args.output / f"{name}-ranking.jpg")
    style_sample = [next(asset for asset in library if asset["asset_id"] == ident) for ident in
                    (f"pexels-{GOLD_STOCK[1]}", "nature-v01", "overthinking-v01", "watercolor-garden")]
    style_rows = [dict(id="Styles", description="Photography, storybook gouache, editorial print, watercolor",
                       gold=None, baseline=None, reason="", metadata={}, clip={})]
    sheet("style comparison", style_rows, style_sample, args.output / "styles.jpg")
    assets.dump(args.output / "ranking.json", dict(model_load_seconds=round(model_load, 3),
                                                  model_inference_seconds=round(measured, 3), scenes=results))
    for name, rows in results.items():
        print(name, {key: sum(row[key] == row["gold"] for row in rows)
                     for key in ("baseline", "baseline_sparse", "clip_choice")}, "of", len(rows))


if __name__ == "__main__":
    main()
