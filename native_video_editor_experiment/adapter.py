"""Convert a resolved lesson timeline to OpenShot, or export its saved edit."""
import argparse
from contextlib import contextmanager
from fractions import Fraction
import hashlib
import json
from math import ceil
import os
from pathlib import Path
import subprocess
import sys
from tempfile import NamedTemporaryFile
from time import perf_counter, sleep
import wave

from PIL import ImageFont


TRACKS = ("Narration", "Illustrations", "Deutsch", "English")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def media_path(root, path, expected):
    path = (root / path).resolve(strict=True)
    if digest(path) != expected:
        raise ValueError(f"Source media hash mismatch: {path}")
    return path


def command(method, name=None, **params):
    entry = {"method": method, "params": params}
    if name is not None:
        entry["as"] = name
    return entry


def ref(name):
    return {"$ref": name}


def cli(exe, *args, session=None):
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen")
    if os.name == "nt":
        env.setdefault("QT_QPA_FONTDIR", str(Path(env["WINDIR"]) / "Fonts"))
    options = ["--session", session] if session else []
    result = subprocess.run(
        [str(exe), "--cli", *options, "--timeout", "420", *map(str, args)],
        capture_output=True, env=env, timeout=1850, encoding="utf-8", errors="replace",
    )
    if result.returncode:
        raise RuntimeError(f"OpenShot {' '.join(map(str, args[:2]))}: {result.stderr or result.stdout}")
    response = json.loads(result.stdout)
    if not response.get("ok"):
        raise RuntimeError(str(response))
    payload = response["result"]
    return payload.get("data", payload) if isinstance(payload, dict) else payload


@contextmanager
def opened(exe, project=None):
    args = ["--project", project] if project else []
    session = cli(exe, "session", "start", *args)["session_id"]
    try:
        yield session
    finally:
        failure = sys.exception()
        try:
            cli(exe, "session", "stop", "--discard", session=session)
        except (RuntimeError, subprocess.TimeoutExpired) as cleanup:
            if failure is None:
                raise
            failure.add_note(f"Could not stop session {session}: {cleanup}")


def batch(exe, session, commands):
    # The CLI allows at most 256 commands. Each chunk uses local batch references.
    for offset in range(0, len(commands), 256):
        with NamedTemporaryFile(mode="w", suffix=".json", encoding="utf-8", delete=False) as stream:
            json.dump(commands[offset:offset + 256], stream)
            name = stream.name
        try:
            yield cli(exe, "edit", "apply", "--json", "@" + name, session=session)
        finally:
            Path(name).unlink()


def audio_interval(timeline):
    audio = timeline["audio"]
    start, end, rate = (audio[key] for key in ("start_sample", "end_sample", "sample_rate"))
    if not all(type(value) is int for value in (start, end, rate)) or not (0 <= start < end and rate > 0):
        raise ValueError("Invalid narration sample interval")
    return Fraction(start, rate), Fraction(end, rate)


def project_commands(ticket, timeline, source_root, timeline_dir, layers, fps, width, height):
    rate, frame_count = timeline["fps"], timeline["frame_count"]
    start, end = audio_interval(timeline)
    if frame_count != ceil((end - start) * rate):
        raise ValueError("Compiled frame count does not match the narration")
    output_frames = ceil((end - start) * fps)
    narration = media_path(timeline_dir, timeline["audio"]["file"], timeline["audio"]["sha256"])

    def timing(row):
        left, right = row["start_frame"], row["end_frame"]
        if not (0 <= left < right <= frame_count):
            raise ValueError(f"Invalid compiled frame span: {left}–{right}")
        left = ceil(Fraction(left * fps, rate))
        right = min(output_frames, ceil(Fraction(right * fps, rate)))
        if left >= right:
            raise ValueError("A clip would disappear at the requested FPS")
        return left, right

    audio, pictures, german, english = layers
    commands = [
        command("project.profile.set", width=width, height=height, fps_num=fps),
        command("file.import", "narration", path=str(narration)),
        command("clip.add", file_id=ref("narration.id"), layer=audio,
                position=0, start=float(start), end=float(end), audio_only=True, volume=1),
    ]
    visual_ids = {visual["id"] for visual in ticket["visuals"]}
    cursor = source_cursor = 0
    for index, visual in enumerate(timeline["visual_track"]):
        if visual["id"] not in visual_ids or visual["motion"] != "static" or visual["transition"] != "cut":
            raise ValueError("Expected stationary, cut-only illustrations from the ticket")
        left, right = timing(visual)
        if left != cursor or visual["start_frame"] != source_cursor:
            raise ValueError("Illustrations must cover the timeline without gaps or overlaps")
        cursor, source_cursor = right, visual["end_frame"]
        path = media_path(source_root, visual["image"], visual["sha256"])
        name = f"image{index}"
        commands.extend([
            command("file.import", name, path=str(path)),
            command("clip.add", name + "clip", file_id=ref(name + ".id"), layer=pictures, position=left / fps,
                    end=(right - left) / fps),
        ])
        if height > width:
            # libopenshot ScaleType: SCALE_CROP is 0 and preserves the source aspect ratio.
            commands.append(command("clip.set", id=ref(name + "clip.id"), values={"scale": 0}))
    if cursor != output_frames or source_cursor != frame_count:
        raise ValueError("Illustrations must cover the entire narration")

    segments = {segment["id"]: segment for segment in ticket["segments"]}
    cues = []
    for row in timeline["caption_track"]:
        segment = segments[row["segment"]]
        if any(not row.get(key) or row[key] != segment.get(key) for key in ("text", "translation")):
            raise ValueError(f"Timeline and ticket disagree on bilingual text for {row['segment']}")
        left, right = timing(row)
        cues.append((left / fps, (right - left) / fps, row["text"], row["translation"]))
    if not cues:
        raise ValueError("Expected at least one bilingual caption")
    return commands, cues, (german, english)


def add_captions(exe, session, cues, layers, style, font, font_path, width, height):
    scales = min(width, height) / 1080
    padding = round(style["vertical_padding"] * scales)
    bottom = round(style["bottom_margin"] * scales)
    gap = round(style["language_gap"] * scales)
    max_width = min(round(width * .92), style["max_width"])
    caption_params = []
    for language, layer in zip(("german", "english"), layers, strict=True):
        size = round(style[language + "_size"] * scales)
        measure = ImageFont.truetype(font_path, size)
        red, green, blue, alpha = style["background"]
        caption_params.append(({
            "layer": layer, "place": "bottom", "alignment": "center",
            "font_family": font, "font_size": size, "color": style[language + "_color"],
            "stroke": style[language + "_color"], "stroke_width": style.get(language + "_stroke", 0),
            "background": f"#{alpha:02x}{red:02x}{green:02x}{blue:02x}",
            "background_padding": padding, "background_corner": style["corner_radius"] * scales,
        }, measure))
    commands = []
    for position, duration, german, english in cues:
        for text, (params, measure) in zip((german, english), caption_params, strict=True):
            # Leave room for small differences between Pillow and Qt font metrics.
            box_width = ceil(max(measure.getlength(line) for line in text.splitlines()) * 1.03)
            box_width += 2 * round(style["horizontal_padding"] * scales)
            commands.append(command("text.add", text=text, position=position, duration=duration,
                                    width=min(max(box_width, 64), max_width), **params))
    clips = [clip for result in batch(exe, session, commands) for clip in result]
    positions = []
    for german, english in zip(clips[::2], clips[1::2], strict=True):
        for clip, offset in ((english, bottom), (german, bottom + english["box"]["height"] + gap)):
            positions.append(command("clip.set", id=clip["clip"]["id"], values={"location_y": -offset / height}))
    list(batch(exe, session, positions))


def label_tracks(project, layers, labels=TRACKS):
    # shortcut: the 4.1 CLI exposes layer discovery only, use a track command when OpenShot adds one.
    saved = read_json(project)
    saved["layers"] = [layer for layer in saved["layers"] if layer["number"] in layers]
    by_number = {layer["number"]: layer for layer in saved["layers"]}
    for layer, label in zip(layers, labels, strict=True):
        by_number[layer].update(label=label, lock=label == "Narration")
    with NamedTemporaryFile(mode="w", suffix=".osp", dir=project.parent, encoding="utf-8", delete=False) as stream:
        json.dump(saved, stream, ensure_ascii=False, indent=1)
        name = stream.name
    try:
        Path(name).replace(project)
    finally:
        Path(name).unlink(missing_ok=True)


def create(args):
    if args.project.exists():
        raise FileExistsError(args.project)
    timeline, ticket, style = map(read_json, (args.timeline, args.ticket, args.style))
    fps = args.fps or timeline["fps"]
    if fps < 1:
        raise ValueError("FPS must be a positive integer")
    width, height = (1080, 1920) if args.portrait else (1920, 1080)
    with opened(args.openshot) as session:
        native = cli(args.openshot, "project", "get", session=session)
        layers = sorted(layer["number"] for layer in native["layers"])[:4]
        if len(layers) != 4:
            raise ValueError("Set OpenShot's default track count to at least four")
        commands, cues, caption_layers = project_commands(
            ticket, timeline, args.source_root, args.timeline.parent, layers, fps, width, height,
        )
        # Each scene uses batch-local references. Keep its commands together.
        chunk = []
        for item in commands:
            if len(chunk) >= 252 and item["method"] == "file.import":
                list(batch(args.openshot, session, chunk))
                chunk = []
            chunk.append(item)
        list(batch(args.openshot, session, chunk))
        add_captions(args.openshot, session, cues, caption_layers, style, args.font, args.font_file, width, height)
        cli(args.openshot, "project", "save", args.project.resolve(), session=session)
    label_tracks(args.project, layers, getattr(args, "track_labels", TRACKS))


def verify_narration(project, timeline):
    data = read_json(project)
    layer, = (track for track in data["layers"] if track.get("label") == "Narration" and track.get("lock"))
    clip, = (clip for clip in data["clips"] if clip["layer"] == layer["number"])
    source, = (row for row in data["files"] if row["id"] == clip["file_id"])
    start, end = audio_interval(timeline)
    if (clip["position"], clip["start"]) != (0, float(start)):
        raise ValueError("Narration timing changed")
    for key, allowed in (("volume", [1]), ("has_audio", [-1, 1]), ("has_video", [0])):
        points = clip[key]["Points"]
        if len(points) != 1 or points[0]["co"]["Y"] not in allowed:
            raise ValueError(f"Narration {key} changed")
    if clip["effects"] or clip["reader"]["path"] != source["path"]:
        raise ValueError("Narration source or effects changed")
    path = media_path(project.parent, source["path"], timeline["audio"]["sha256"])
    if clip["end"] == float(end):
        return
    # OpenShot may snap a saved clip's final out-point to the next project frame.
    fps = Fraction(data["fps"]["num"], data["fps"]["den"])
    if path.suffix.lower() == ".wav" and clip["end"] == float(ceil(end * fps) / fps):
        with wave.open(str(path), "rb") as audio:
            if end == Fraction(audio.getnframes(), audio.getframerate()):
                return
    raise ValueError("Narration timing changed")


def wait_for_export(exe, session, job_id):
    deadline = perf_counter() + 1800
    while (remaining := deadline - perf_counter()) > 0:
        try:
            return cli(exe, "export", "status", job_id, "--wait",
                       "--wait-timeout", remaining, session=session)
        except RuntimeError as error:
            # Windows can lock the worker's status file while it is being replaced.
            if "status.json" not in str(error) or "[Errno 13] Permission denied" not in str(error):
                raise
            sleep(1)
    raise TimeoutError(f"OpenShot job {job_id} is still running in session {session}")


def export(args):
    project = args.project.resolve(strict=True)
    verify_narration(project, read_json(args.master))
    with opened(args.openshot, project) as session:
        start = perf_counter()
        job = cli(args.openshot, "export", "start", args.video.resolve(),
                  "--preset", "builtin:format_mp4_x264", session=session)
        result = wait_for_export(args.openshot, session, job["job_id"])
        print(json.dumps({"seconds": round(perf_counter() - start, 2), "export": result}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--openshot", type=Path, required=True, help="OpenShot 4.1 console executable")
    sub = parser.add_subparsers(required=True)
    new = sub.add_parser("create", help="Create a new .osp")
    for flag in ("ticket", "timeline", "style", "source-root", "project", "font-file"):
        new.add_argument("--" + flag, type=Path, required=True)
    new.add_argument("--font", default="Arial", help="Installed font family matching --font-file")
    new.add_argument("--fps", type=int)
    new.add_argument("--portrait", action="store_true")
    new.set_defaults(run=create)
    render = sub.add_parser("export", help="Render the current saved .osp")
    for flag in ("project", "master", "video"):
        render.add_argument("--" + flag, type=Path, required=True)
    render.set_defaults(run=export)
    args = parser.parse_args()
    args.run(args)


if __name__ == "__main__":
    main()
