"""Preview and render the stationary bilingual slideshow from the benchmark originals."""

import argparse
from bisect import bisect_right
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import textwrap
import time

from PIL import Image, ImageDraw, ImageFont, ImageOps

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))

import lesson
import visual_assets as assets
import visual_audio
import visual_story
from visual_timeline import compile_timeline

SIZE = (1920, 1080)
SOURCE = ROOT / "image_generation_benchmark" / "production_sample"
CACHE = ROOT / "output" / "slideshow-presentation"
OVERSAMPLE = 2


def caption_lines(text, font, stroke, limit):
    def width(line):
        left, _, right, _ = font.getbbox(line, anchor="ls", stroke_width=stroke)
        return right - left

    if width(text) <= limit:
        return [text]
    words = text.split()
    candidates = [(" ".join(words[:i]), " ".join(words[i:])) for i in range(1, len(words))]
    fits = [pair for pair in candidates if max(map(width, pair)) <= limit]
    if not fits:
        raise ValueError(f"Caption needs more than two lines: {text}")
    def rank(pair):
        left, right = pair
        clause = left.endswith((",", ".", "?", "!", ":")) or right.split()[0] in {
            "and", "but", "or", "und", "aber", "oder", "weil", "wenn",
        }
        return abs(width(left) - width(right)) - (limit // 5 if clause else 0)

    return min(fits, key=rank)


def caption_box(caption, style):
    scale = OVERSAMPLE
    hpad, vpad = (style[key] * scale for key in ("horizontal_padding", "vertical_padding"))
    limit = style["max_width"] * scale - 2 * hpad
    rows = []
    language_lines = []
    y = vpad
    for language, key in (("german", "text"), ("english", "translation")):
        stroke = round(style.get(language + "_stroke", 0) * scale)
        font_file = ROOT / style["font"]
        size = style[language + "_size"]
        while True:
            font = ImageFont.truetype(font_file, size * scale)
            try:
                lines = caption_lines(caption[key], font, stroke, limit)
                break
            except ValueError:
                if size <= 18:
                    # At the readability floor, allow extra lines instead of clipping the cue.
                    widest = max(map(font.getlength, caption[key]))
                    columns = max(1, int((limit - 2 * stroke) / widest) - 1)
                    lines = textwrap.wrap(caption[key], width=columns)
                    break
                size -= 1
        language_lines.append(list(lines))
        _, ascender, _, descender = font.getbbox("ÄÖÜäöüğßyp", anchor="ls", stroke_width=stroke)
        for index, line in enumerate(lines):
            left, top, right, bottom = font.getbbox(line, anchor="ls", stroke_width=stroke)
            upper, lower = min(top, ascender), max(bottom, descender)
            rows.append((line, font, stroke, style[language + "_color"], left, right, y - upper))
            y += lower - upper
            if index < len(lines) - 1:
                y += style["line_gap"] * scale
        if language == "german":
            y += style["language_gap"] * scale
    width = max(row[5] - row[4] for row in rows) + 2 * hpad
    height = y + vpad
    output_size = ((width + scale - 1) // scale, (height + scale - 1) // scale)
    box = Image.new("RGBA", tuple(n * scale for n in output_size))
    draw = ImageDraw.Draw(box)
    draw.rounded_rectangle((0, 0, box.width - 1, box.height - 1), style["corner_radius"] * scale,
                           fill=tuple(style["background"]))
    for line, font, stroke, color, left, right, baseline in rows:
        draw.text(((box.width - (right - left)) / 2 - left, baseline), line, font=font,
                  fill=color, anchor="ls", stroke_width=stroke)
    return box.resize(output_size, Image.Resampling.LANCZOS), language_lines


def illustration(path, size=None):
    with Image.open(path) as image:
        if size is not None:
            return ImageOps.fit(ImageOps.exif_transpose(image).convert("RGB"), size, Image.Resampling.LANCZOS)
        if image.width * SIZE[1] != image.height * SIZE[0]:
            raise ValueError(f"Expected a 16:9 benchmark illustration: {path.name}")
        return image.convert("RGB").resize(SIZE, Image.Resampling.LANCZOS)


def composite(background, box, style):
    frame = background.copy()
    if box is not None:
        frame.paste(box, ((frame.width - box.width) // 2, frame.height - style["bottom_margin"] - box.height), box)
    return frame


def selections(ticket):
    manifest = assets.load(SOURCE / "manifest.json")
    names = [entry["file"] for entry in manifest]
    if len(names) != 20 or set(names) != {file.name for file in SOURCE.glob("*.png")}:
        raise ValueError("The 20 original benchmark PNGs must match the production manifest.")
    result = {}
    for visual, name in zip(ticket["visuals"], names, strict=True):
        if visual["motion"] != "static" or visual["transition"] != "cut":
            raise ValueError("This slideshow renderer supports stationary illustrations with cuts.")
        path = SOURCE / name
        result[visual["id"]] = {"file": path.relative_to(ROOT).as_posix(),
                                "sha256": assets.digest(path.read_bytes())}
    return result


def previews(ticket, selection, style):
    boxes = [(segment, *caption_box(segment, style)) for segment in ticket["segments"]]
    singles = sorted((item for item in boxes if list(map(len, item[2])) == [1, 1]), key=lambda item: item[1].width)
    wrapped = max((item for item in boxes if max(map(len, item[2])) == 2), key=lambda item: item[1].height)
    directory = HERE / "caption_previews"
    directory.mkdir(exist_ok=True)
    ids = [item["id"] for item in ticket["segments"]]
    for label, (segment, box, lines) in zip(("short", "medium", "wrapped"),
                                           (singles[0], singles[len(singles) // 2], wrapped)):
        index = ids.index(segment["id"])
        scene = next(v for v in ticket["visuals"] if ids.index(v["from_segment"]) <= index <= ids.index(v["through_segment"]))
        frame = composite(illustration(ROOT / selection[scene["id"]]["file"]), box, style)
        frame.save(directory / f"{label}.png")
        frame.resize((480, 270), Image.Resampling.LANCZOS).save(directory / f"{label}-mobile.png")
        print(f"{label}: {segment['id']} · {box.width} × {box.height} px · lines {list(map(len, lines))}")


def schedule(timeline):
    visuals = {v["start_frame"]: v for v in timeline["visual_track"]}
    captions = {}
    previous_end = 0
    for caption in timeline["caption_track"]:
        start, end = caption["start_frame"], caption["end_frame"]
        if not previous_end <= start < end <= timeline["frame_count"]:
            raise ValueError(f"Caption {caption['segment']} is empty, overlapping, or outside the video.")
        captions[end] = None
        captions[start] = caption
        previous_end = end
    boundaries = sorted(visuals.keys() | captions.keys() | {timeline["frame_count"]})
    current_visual = current_caption = None
    for start, end in zip(boundaries, boundaries[1:]):
        current_visual = visuals.get(start, current_visual)
        current_caption = captions.get(start, current_caption)
        yield start, end, current_visual, current_caption


def write_captions(ticket, timeline, style):
    for language, field, suffix in (("narration", "text", "de"), ("translation", "translation", "en")):
        (HERE / f"{language}_{suffix}.txt").write_text(
            "\n".join(s[field] for s in ticket["segments"]) + "\n", encoding="utf-8")
        cues = []
        fps = timeline["fps"]
        for i, caption in enumerate(timeline["caption_track"], 1):
            start, end = (lesson.srt_time(round(caption[k] * 1000 / fps)) for k in ("start_frame", "end_frame"))
            lines = caption_box(caption, style)[1][0 if suffix == "de" else 1]
            cues.append(f"{i}\n{start} --> {end}\n" + "\n".join(lines))
        (HERE / f"captions_{suffix}.srt").write_text("\n\n".join(cues) + "\n", encoding="utf-8")


def apply_alignment_review(alignment):
    review = assets.load(HERE / "alignment_review.json")
    if review["wav_sha256"] != alignment["wav_sha256"]:
        print("Reviewed adjustments apply only to the original WAV. Review the new alignment before rendering.")
        return
    for segment in alignment["segments"]:
        if segment["id"] in review["bounds_ms"]:
            start, end = review["bounds_ms"][segment["id"]]
            for key, ms in (("start_sample", start), ("end_sample", end)):
                if ms is not None:
                    segment[key] = round(ms * alignment["sample_rate"] / 1000)


def encode(timeline, style, destination, wav, *, root=ROOT, progress=None):
    fps = timeline["fps"]
    size = (timeline.get("width", SIZE[0]), timeline.get("height", SIZE[1]))
    entries = ["ffconcat version 1.0"]
    previous = None
    started = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="slideshow-") as temporary:
        work = Path(temporary)
        jobs = list(schedule(timeline))
        for index, (start, end, scene, caption) in enumerate(jobs):
            if progress:
                progress("Preparing stills", index, len(jobs))
            if scene != previous:
                background = illustration(root / scene["image"], size)
                previous = scene
            box = caption_box(caption, style)[0] if caption else None
            filename = f"{start}.png"
            composite(background, box, style).save(work / filename, compress_level=1)
            microseconds = round(end * 1_000_000 / fps) - round(start * 1_000_000 / fps)
            entries.extend((f"file {filename}", f"option framerate {fps}", f"duration {microseconds / 1_000_000:.6f}"))
        entries.extend((f"file {filename}", f"option framerate {fps}"))
        (work / "frames.ffconcat").write_text("\n".join(entries) + "\n", encoding="ascii")
        partial = destination.with_suffix(".partial.mp4")
        filtergraph = (f"fps={fps},trim=end_frame={timeline['frame_count']},"
                       "scale=out_color_matrix=bt709,format=yuv420p")
        if progress:
            progress("Encoding video", 0, timeline["frame_count"])
        command = ["ffmpeg", "-v", "error", "-nostdin", "-y", "-progress", "pipe:1", "-nostats",
                   "-filter_threads", "2", "-f", "concat", "-safe", "0",
                        "-i", "frames.ffconcat", "-i", str(wav), "-map", "0:v", "-map", "1:a",
                        "-vf", filtergraph, "-c:v", "libx264", "-threads", "4", "-preset", "fast", "-crf", "17",
                        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                        "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(partial)]
        with subprocess.Popen(command, cwd=work, stdout=subprocess.PIPE, text=True) as process:
            for line in process.stdout:
                if progress and line.startswith("frame="):
                    done = min(int(line.split("=", 1)[1]), timeline["frame_count"])
                    progress("Encoding video", done, timeline["frame_count"])
            if process.wait():
                raise subprocess.CalledProcessError(process.returncode, "ffmpeg")
        verify_streams(partial, timeline)
        partial.replace(destination)
    return time.perf_counter() - started


def verify_streams(video, timeline):
    command = ["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(video)]
    picture, sound = json.loads(subprocess.check_output(command))["streams"]
    fps = timeline["fps"]
    audio = timeline["audio"]
    duration = audio["end_sample"] / audio["sample_rate"]
    if ((picture["codec_name"], sound["codec_name"]) != ("h264", "aac")
            or (picture["width"], picture["height"]) != (timeline.get("width", SIZE[0]), timeline.get("height", SIZE[1]))
            or picture["avg_frame_rate"] != f"{fps}/1"
            or int(picture["nb_frames"]) != timeline["frame_count"]
            or abs(float(sound["duration"]) - duration) > 0.002
            or abs(float(picture["duration"]) - duration) > 1 / fps + 0.001):
        raise ValueError("Encoded streams do not match the compiled timeline.")
    return picture, sound


def extract(video, index, fps):
    command = ["ffmpeg", "-v", "error", "-ss", f"{max(0, index - 0.01) / fps:.8f}",
               "-i", str(video), "-frames:v", "1"]
    data = subprocess.check_output(command + ["-c:v", "png", "-threads", "1", "-f", "image2pipe", "-"])
    with Image.open(io.BytesIO(data)) as frame:
        return frame.convert("RGB")


def contact_sheet(video, timeline):
    sheet = Image.new("RGB", (1254, 1032), "#f5eadc")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype(lesson.FONT, 15)
    fps = timeline["fps"]
    captions = timeline["caption_track"]
    starts = [c["start_frame"] for c in captions]
    for i, scene in enumerate(timeline["visual_track"]):
        mid = (scene["start_frame"] + scene["end_frame"]) // 2
        caption = captions[max(0, bisect_right(starts, mid) - 1)]
        frame = min(mid, caption["end_frame"] - 1)
        x, y = 12 + i % 4 * 310, 12 + i // 4 * 204
        thumb = extract(video, frame, fps).resize((300, 169), Image.Resampling.LANCZOS)
        sheet.paste(thumb, (x, y))
        draw.text((x, y + 177), f"{i + 1:02d}  {Path(scene['image']).stem[3:]}  ·  {frame / fps:.2f} s",
                  fill="#392b23", font=font)
    sheet.save(HERE / "video_contact_sheet.jpg", quality=92)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("previews", "audio", "render"))
    parser.add_argument("--audio", type=Path, help="Import an existing WAV in the audio stage.")
    args = parser.parse_args()
    if args.audio and args.stage != "audio":
        parser.error("--audio requires the audio stage")
    ticket = assets.load(HERE / "story_ticket.json")
    visual_story.validate(ticket)
    style = assets.load(HERE / "caption_style.json")
    selection = selections(ticket)
    if args.stage == "previews":
        previews(ticket, selection, style)
        return
    if args.stage == "audio":
        import torch

        torch.set_num_threads(min(6, os.cpu_count() or 1))
        alignment = visual_audio.prepare(ticket, CACHE, audio=args.audio, key=os.getenv("GEMINI_API_KEY"))
        apply_alignment_review(alignment)
        timeline = compile_timeline(ticket, alignment, selection, font_size=style["german_size"])
        timeline["audio"]["file"] = "narration.wav"
        shutil.copyfile(CACHE / "audio.wav", HERE / "narration.wav")
        assets.dump(HERE / "compiled_timeline.json", timeline)
        write_captions(ticket, timeline, style)
        print(f"Narration: {alignment['samples'] / alignment['sample_rate']:.3f} seconds")
        return
    video = HERE / "FINAL_VIDEO.mp4"
    wav = HERE / "narration.wav"
    timeline = assets.load(HERE / "compiled_timeline.json")
    for scene in timeline["visual_track"]:
        if (scene["image"], scene["sha256"]) != (selection[scene["id"]]["file"], selection[scene["id"]]["sha256"]):
            raise ValueError(f"Benchmark original changed: {scene['image']}")
    if assets.digest(wav.read_bytes()) != timeline["audio"]["sha256"]:
        raise ValueError("Narration WAV does not match the compiled timeline.")
    write_captions(ticket, timeline, style)
    print(f"Render: {encode(timeline, style, video, wav):.2f} seconds including stream verification", flush=True)
    contact_sheet(video, timeline)


if __name__ == "__main__":
    main()
