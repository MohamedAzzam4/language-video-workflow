"""Render a resolved visual story with FFmpeg and a single audio-clock timeline."""

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unicodedata

from PIL import Image, ImageEnhance, ImageFilter, ImageFont, ImageOps

import lesson
from tts_routes import TTSRoutes, is_key_env
import visual_assets as assets
import visual_audio
import visual_rank
from visual_semantic import load_scorer
import visual_story
from visual_timeline import compile_timeline


def ffmpeg(args, cwd):
    subprocess.run(["ffmpeg", "-v", "error", "-nostdin", *args], cwd=cwd, check=True)


def check_frames(file, expected):
    result = subprocess.check_output(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=nb_frames", "-of", "csv=p=0", str(file)], text=True,
    ).strip()
    if result != str(expected):
        raise ValueError(f"{file.name} contains {result or 'no'} frames, expected {expected}.")


def compose(path, timeline, focal_point):
    width, height = timeline["width"], timeline["height"]
    size = (width * 2, height * 2)
    with Image.open(path) as source:
        source = ImageOps.exif_transpose(source).convert("RGBA")
    # Use an opaque matte for transparent imports.
    photo = Image.new("RGB", source.size, "#231c1a")
    photo.paste(source, mask=source.getchannel("A"))
    mode = timeline["composition"]
    ratio = (photo.width * height) / (photo.height * width)
    if mode == "cover" or (mode == "auto" and 0.88 <= ratio <= 1.14):
        return ImageOps.fit(photo, size, Image.Resampling.LANCZOS, centering=focal_point)
    if mode == "contain":
        return ImageOps.pad(photo, size, color="#231c1a", method=Image.Resampling.LANCZOS)
    # Keep the whole illustration above the subtitle area.
    background = ImageOps.fit(photo, (width // 4, height // 4), centering=focal_point)
    background = ImageEnhance.Brightness(background.filter(ImageFilter.GaussianBlur(12))).enhance(0.52)
    background = background.resize(size, Image.Resampling.BICUBIC)
    foreground = ImageOps.contain(photo, (int(size[0] * 0.94), int(size[1] * 0.84)), Image.Resampling.LANCZOS)
    background.paste(foreground, ((size[0] - foreground.width) // 2, int(size[1] * 0.035)))
    return background


def movement(scene, fps, width, height, *, frozen=False):
    length = scene["end_frame"] - scene["start_frame"]
    progress = "1" if frozen else f"min(on/{max(1, length - 1)},1)"
    motion = scene["motion"]
    zoom = {"slow_zoom_in": f"1+0.065*{progress}", "slow_zoom_out": f"1.065-0.065*{progress}"}
    axis = {"slow_pan_left": "x", "slow_pan_right": "x", "slow_pan_up": "y", "slow_pan_down": "y"}
    points = [format(value, ".4f") for value in scene["focal_point"]]
    if motion in axis:
        step = progress if motion.endswith(("right", "down")) else f"1-{progress}"
        points[0 if axis[motion] == "x" else 1] = f"0.14+0.72*({step})"
    return (f"zoompan=z='{zoom.get(motion, '1.065' if motion in axis else '1')}':"
            f"x='(iw-iw/zoom)*({points[0]})':y='(ih-ih/zoom)*({points[1]})':"
            f"d={1 if frozen else length}:s={width}x{height}:fps={fps},format=yuv420p")


def ass_time(centiseconds):
    seconds, fraction = divmod(centiseconds, 100)
    minutes, second = divmod(seconds, 60)
    hours, minute = divmod(minutes, 60)
    return f"{hours}:{minute:02}:{second:02}.{fraction:02}"


def escape_ass(value):
    return value.replace("\\", "\\\u2060").replace("{", "\\{").replace("}", "\\}")


def token(word):
    return "".join(c for c in unicodedata.normalize("NFKC", word).casefold() if c.isalnum())


def caption_lines(text, size, width):
    words = text.split()
    for font_size in range(size, max(12, size // 2) - 1, -1):
        font = ImageFont.truetype(lesson.FONT, font_size)
        if font.getlength(text) <= width:
            return [words], font_size
        if len(words) < 2:
            continue
        split = min(range(1, len(words)), key=lambda i: max(font.getlength(" ".join(words[:i])),
                                                             font.getlength(" ".join(words[i:]))))
        lines = [words[:split], words[split:]]
        if max(font.getlength(" ".join(line)) for line in lines) <= width:
            return lines, font_size
    return [words], max(12, size // 2)


def write_subtitles(timeline, folder):
    width, height, fps = timeline["width"], timeline["height"], timeline["fps"]
    size = min(timeline["font_size"], max(16, round(height * 0.07)))
    margin = max(18, height // 22)
    ass = [
        "[Script Info]", "ScriptType: v4.00+", f"PlayResX: {width}", f"PlayResY: {height}", "WrapStyle: 0",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
        "Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: Main,Noto Sans,{size},&H00FFFFFF,&H00FFFFFF,&H15201A17,&H15201A17,-1,0,0,0,100,100,0,0,3,5,0,2,{margin},{margin},{margin},1",
        "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    srt, word_dump = [], []

    def event(start, end, payload):
        start_cs, end_cs = start * 100 // fps, end * 100 // fps
        if end_cs > start_cs:
            ass.append(f"Dialogue: 0,{ass_time(start_cs)},{ass_time(end_cs)},Main,,0,0,0,,{payload}")

    for number, caption in enumerate(timeline["caption_track"], 1):
        text, translation = caption["text"], caption["translation"]
        start, end = caption["start_frame"], caption["end_frame"]
        subtitle = text + (f"\n{translation}" if translation else "")
        srt.append(f"{number}\n{lesson.srt_time(caption['start_ms'])} --> {lesson.srt_time(caption['end_ms'])}\n{subtitle}")
        lines, font_size = caption_lines(text, size, width * 0.86)
        font_tag = rf"{{\fs{font_size}}}"
        translated = ""
        if translation:
            translated_lines, translated_size = caption_lines(translation, round(size * 0.74), width * 0.84)
            translated = rf"\N{{\fs{translated_size}\1c&H00E3DBD3&}}" + r"\N".join(
                escape_ass(" ".join(line)) for line in translated_lines)

        def payload(active=None):
            offset, rows = 0, []
            for line in lines:
                words = []
                for word in line:
                    escaped = escape_ass(word)
                    if offset == active:
                        escaped = r"{\1c&H0076E3FF&}" + escaped + r"{\1c&H00FFFFFF&}"
                    words.append(escaped)
                    offset += 1
                rows.append(" ".join(words))
            return font_tag + r"\N".join(rows) + translated

        timings = caption["words"]
        eligible = [token(w["text"]) for w in timings] == [token(w) for w in text.split()]
        word_dump.append(dict(segment=caption["segment"], words=timings, warnings=caption["warnings"],
                              highlight_eligible=bool(eligible and timings)))
        if timeline["highlight"] and eligible:
            cursor = start
            for index, word in enumerate(timings):
                left, right = max(cursor, word["start_frame"]), min(end, word["end_frame"])
                if left >= right:
                    continue
                event(cursor, left, payload())
                event(left, right, payload(index))
                cursor = right
            event(cursor, end, payload())
        else:
            event(start, end, payload())
    (folder / "captions.ass").write_text("\n".join(ass) + "\n", encoding="utf-8")
    (folder / "subtitles.srt").write_text("\n\n".join(srt) + "\n", encoding="utf-8")
    assets.dump(folder / "words.json", word_dump)


def encode(timeline, output):
    fps, width, height = (timeline[key] for key in ("fps", "width", "height"))
    previous, previous_png, entries, compositions = None, None, [], {}
    with tempfile.TemporaryDirectory(dir=output, prefix=".slideshow-") as directory:
        temp = Path(directory)
        for index, scene in enumerate(timeline["visual_track"]):
            identity = (scene["sha256"], tuple(scene["focal_point"]))
            if identity not in compositions:
                art = f"art-{index}.png"
                compose(output / scene["image"], timeline, scene["focal_point"]).save(temp / art)
                compositions[identity] = art
            art, clip = compositions[identity], f"clip-{index}.mp4"
            frames = scene["end_frame"] - scene["start_frame"]
            filter_graph = movement(scene, fps, width, height)
            commands = ["-filter_threads", "2", "-filter_complex_threads", "2", "-i", art]
            transition, length = scene["transition"], scene["transition_frames"]
            if transition == "crossfade":
                prior = movement(previous, fps, width, height, frozen=True)
                commands += ["-i", previous_png, "-filter_complex",
                             f"[0:v]{filter_graph}[in];[1:v]{prior}[out];"
                             f"[in][out]blend=all_expr='A*(N-1)/{length}+B*(1-(N-1)/{length})'"
                             f":enable='lt(n,{length})'[v]",
                             "-map", "[v]"]
            else:
                if transition == "fade":
                    filter_graph += f",fade=t=in:s=0:n={length}:color=0x191614"
                commands += ["-vf", filter_graph]
            ffmpeg([*commands, "-frames:v", str(frames), "-an", "-threads", "4", "-c:v", "libx264",
                    "-preset", "ultrafast", "-crf", "15", "-pix_fmt", "yuv420p",
                    "-video_track_timescale", "60000", clip], temp)
            check_frames(temp / clip, frames)
            entries.append(f"file {clip}\nduration {frames / fps:.9f}\n")
            previous, previous_png = scene, art
        (temp / "clips.ffconcat").write_text("ffconcat version 1.0\n" + "".join(entries), encoding="ascii")
        fonts = temp / "fonts"
        fonts.mkdir()
        shutil.copyfile(lesson.FONT, fonts / lesson.FONT.name)
        write_subtitles(timeline, temp)
        filters = [f"setpts=N/({fps}*TB)"]
        if timeline.get("fade_out") and timeline["frame_count"] > fps:
            filters.append(f"fade=t=out:s={timeline['frame_count'] - fps // 3}:n={fps // 3}:color=0x191614")
        filters.append("ass=captions.ass:fontsdir=fonts")
        ffmpeg(["-filter_threads", "2", "-f", "concat", "-safe", "1", "-i", "clips.ffconcat",
                "-i", str((output / "audio.wav").resolve()), "-map", "0:v:0", "-map", "1:a:0",
                "-vf", ",".join(filters), "-r", str(fps),
                "-threads", "4", "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", "video.mp4"], temp)
        check_frames(temp / "video.mp4", timeline["frame_count"])
        for name in ("subtitles.srt", "words.json", "video.mp4"):
            (temp / name).replace(output / name)


def visual_requirements(ticket):
    return [{key: value for key, value in item.items() if key not in ("motion", "transition", "focal_point")}
            for item in ticket["visuals"]]


def prepare_images(ticket, output, *, library=None, providers=(), count=10, review=False, progress=print,
                   semantic_model=None):
    visual_story.validate(ticket)
    identity = dict(style=ticket["visual_style"], visuals=visual_requirements(ticket), seed=ticket["seed"],
                    library=str(library.resolve()) if library else None, providers=list(providers), count=count)
    if library:
        identity["library_sha256"] = assets.digest(library.read_bytes())
    if semantic_model:
        identity["model_sha256"] = [
            assets.digest((semantic_model / name).read_bytes())
            for name in ("vision_model.onnx", "text_model_quantized.onnx", "tokenizer.json")
        ]
    path = output / "candidates.json"
    if path.is_file():
        saved = assets.load(path)
        if saved.get("identity") == identity and (not review or saved.get("review")):
            if review and any(not entry.get("selected") and "reuse" not in entry
                              for entry in saved["visuals"].values()):
                return saved
            try:
                visual_rank.resolve(ticket, saved, output)
                return saved
            except ValueError:
                pass
    progress("Image retrieval")
    scorer = load_scorer(semantic_model) if semantic_model else None
    manifest = visual_rank.prepare(ticket, output, library, providers, output.parent / ".stock-search",
                                   count=count, review=review, progress=progress, scorer=scorer)
    manifest.update(identity=identity, review=review)
    assets.dump(path, manifest)
    return manifest


def render(ticket, output, *, audio=None, library=None, providers=(), count=10, overrides=None,
           review=False, key=None, model=lesson.TTS_MODEL, routes=None, demo=False, resolved=False,
           fade_out=False, progress=print, semantic_model=None, **settings):
    progress("Ticket validation")
    visual_story.validate(ticket)
    output.mkdir(parents=True, exist_ok=True)
    if resolved:
        manifest = assets.load(output / "candidates.json")
        alignment = assets.load(output / "alignment.json")
        if (manifest["identity"]["visuals"] != visual_requirements(ticket)
                or manifest["identity"]["style"] != ticket["visual_style"]
                or manifest["identity"]["seed"] != ticket["seed"]
                or alignment["identity"][2:] != [ticket["language"], ticket["segments"]]):
            raise ValueError("Resolved inputs belong to a different story ticket.")
        if assets.digest((output / "audio.wav").read_bytes()) != alignment["wav_sha256"]:
            raise ValueError("Resolved audio checksum changed.")
    else:
        try:
            manifest = prepare_images(ticket, output, library=library, providers=providers, count=count,
                                      review=review, progress=progress, semantic_model=semantic_model)
        except (ValueError, OSError, KeyError) as exc:
            raise ValueError(f"Image retrieval or ranking: {exc}") from exc
        if review:
            return manifest
        try:
            alignment = visual_audio.prepare(ticket, output, audio, demo=demo, key=key, model=model,
                                             routes=routes, progress=progress)
        except (ValueError, RuntimeError, OSError, subprocess.CalledProcessError) as exc:
            raise ValueError(f"Audio generation or alignment: {exc}") from exc
    resolved_assets = visual_rank.resolve(ticket, manifest, output, overrides)
    progress("Timeline compilation")
    timeline = compile_timeline(ticket, alignment, resolved_assets, **settings)
    timeline["fade_out"] = fade_out
    timeline_path = output / "timeline.json"
    incomplete = output / ".render-incomplete"
    if (resolved or incomplete.exists()
            or not all((output / name).is_file() for name in ("video.mp4", "subtitles.srt", "words.json"))
            or not timeline_path.is_file() or assets.load(timeline_path) != timeline):
        progress("Video rendering")
        incomplete.touch()
        encode(timeline, output)
        assets.dump(timeline_path, timeline)
        incomplete.unlink()
    assets.dump(output / "provenance.json", {v: {k: item[k] for k in
                ("asset_id", "file", "description", "source", "source_url", "license", "attribution", "width", "height", "sha256")}
                for v, item in resolved_assets.items()})
    assets.dump(output / "script.json", ticket)
    return output / "video.mp4"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--script", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--audio", type=Path)
    parser.add_argument("--library", type=Path)
    parser.add_argument("--provider", choices=assets.PROVIDERS, action="append", default=[])
    parser.add_argument("--candidates", type=int, default=10)
    parser.add_argument("--semantic-model", type=Path, help="Optional MobileCLIP2 ONNX directory for eligible local art.")
    parser.add_argument("--overrides", type=Path)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--review", action="store_true")
    modes.add_argument("--resolved", action="store_true")
    modes.add_argument("--demo", action="store_true")
    parser.add_argument("--tts-model", default=lesson.TTS_MODEL)
    parser.add_argument("--gemini-key-env", default="GEMINI_API_KEY")
    parser.add_argument("--tts-routes", type=Path)
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--width", type=int, default=1920)
    parser.add_argument("--height", type=int, default=1080)
    parser.add_argument("--composition", choices=("auto", "cover", "contain", "blur"), default="auto")
    parser.add_argument("--font-size", type=int, default=52)
    parser.add_argument("--preferred-duration", type=int, default=10)
    parser.add_argument("--highlight", action="store_true")
    parser.add_argument("--fade-out", action="store_true")
    args = parser.parse_args()
    if not is_key_env(args.gemini_key_env):
        parser.error("Use a supported Gemini environment variable.")
    try:
        routes = TTSRoutes(args.tts_routes) if args.tts_routes and not args.audio and not args.demo else None
        result = render(assets.load(args.script), args.output, audio=args.audio, library=args.library,
                        providers=args.provider, count=args.candidates, demo=args.demo, model=args.tts_model,
                        semantic_model=args.semantic_model,
                        key=os.environ.get(args.gemini_key_env), routes=routes, review=args.review,
                        resolved=args.resolved, overrides=assets.load(args.overrides) if args.overrides else None,
                        width=args.width, height=args.height, fps=args.fps, composition=args.composition,
                        font_size=args.font_size, highlight=args.highlight, fade_out=args.fade_out,
                        preferred_duration=args.preferred_duration)
    except (ValueError, OSError, RuntimeError, KeyError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Error: {exc}\n")
    print(f"Exported {args.output / 'candidates.json' if args.review else result}")


if __name__ == "__main__":
    main()
