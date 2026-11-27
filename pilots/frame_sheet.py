"""Extract scene frames from the produced MP4, with compiled scene starts."""

import argparse
import io
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import lesson
import visual_assets as assets


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    timeline = assets.load(args.folder / "timeline.json")
    ticket = assets.load(args.folder / "script.json")
    lookup = {v["id"]: v for v in ticket["visuals"]}
    scenes = timeline["visual_track"]
    columns = min(len(scenes), 3)
    width, height = 400, 263
    sheet = Image.new("RGB", (columns * width, ((len(scenes) + columns - 1) // columns) * height), "#f5eadc")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype(lesson.FONT, 15)
    captions = {c["segment"]: c for c in timeline["caption_track"]}
    for index, scene in enumerate(scenes):
        source = lookup[scene["id"]]
        last_caption = captions[source["through_segment"]]
        mid = min(scene["end_frame"] - 1, (last_caption["start_frame"] + last_caption["end_frame"]) // 2)
        mid = max(scene["start_frame"], mid) / timeline["fps"]
        data = subprocess.check_output(["ffmpeg", "-v", "error", "-ss", f"{mid:.6f}",
                                        "-i", str(args.folder / "video.mp4"), "-frames:v", "1",
                                        "-vf", "scale=384:216", "-f", "image2pipe", "-c:v", "mjpeg", "-"])
        x, y = (index % columns) * width + 8, (index // columns) * height + 8
        with Image.open(io.BytesIO(data)) as frame:
            sheet.paste(frame.convert("RGB"), (x, y))
        draw.text((x, y + 222), f"{scene['id']} · {mid:.2f}s · starts {scene['start_ms'] / 1000:.2f}s",
                  font=font, fill="#231c19")
    args.destination.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(args.destination, quality=92)


if __name__ == "__main__":
    main()
