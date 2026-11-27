"""Verify produced videos, and optionally compare two independent deterministic renders."""

import argparse
import json
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import visual_assets as assets


def inspect(folder):
    timeline = assets.load(folder / "timeline.json")
    alignment = assets.load(folder / "alignment.json")
    video = folder / "video.mp4"
    probe = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(video)]))
    picture, sound = [next(s for s in probe["streams"] if s["codec_type"] == name)
                      for name in ("video", "audio")]
    assert (picture["codec_name"], sound["codec_name"]) == ("h264", "aac")
    assert int(picture["nb_frames"]) == timeline["frame_count"]
    audio_s = alignment["samples"] / alignment["sample_rate"]
    assert abs(float(sound["duration"]) - audio_s) < 0.006
    assert 0 <= float(picture["duration"]) - audio_s + 0.000001 < (1 / timeline["fps"] + 0.000001)
    audio = (folder / "audio.wav").read_bytes()
    assert assets.digest(audio) == alignment["wav_sha256"]
    if alignment["original"] and alignment["original"].endswith(".wav"):
        assert audio == (folder / alignment["original"]).read_bytes()
    black = subprocess.run(["ffmpeg", "-hide_banner", "-v", "info", "-i", str(video),
                            "-vf", "blackdetect=d=0.06:pic_th=0.98:pix_th=0.03",
                            "-an", "-f", "null", "-"], capture_output=True, check=True).stderr
    assert b"black_start:" not in black
    captions = timeline["caption_track"]
    assert all(a["end_ms"] <= b["start_ms"] for a, b in zip(captions, captions[1:]))
    images = timeline["visual_track"]
    assert all(a["end_frame"] == b["start_frame"] for a, b in zip(images, images[1:]))
    return dict(video_seconds=float(picture["duration"]), audio_seconds=float(sound["duration"]),
                width=picture["width"], height=picture["height"], frames=timeline["frame_count"],
                size_bytes=video.stat().st_size,
                scenes=len(images), unique_images=len({v["sha256"] for v in images}),
                warnings={c["segment"]: c["warnings"] for c in captions if c["warnings"]},
                eligible_highlight=sum(w["highlight_eligible"] for w in assets.load(folder / "words.json")),
                timeline_sha256=assets.digest((folder / "timeline.json").read_bytes()),
                image_sha256=[v["sha256"] for v in images],
                caption_sha256=assets.digest((folder / "subtitles.srt").read_bytes()))


def frames(folder):
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(folder / "video.mp4"),
                                   "-an", "-f", "framemd5", "-"])
    return [line.rsplit(b",", 1)[-1].strip() for line in raw.splitlines() if not line.startswith(b"#")]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("first", type=Path)
    parser.add_argument("--compare", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = inspect(args.first)
    if args.compare:
        second = inspect(args.compare)
        for field in ("video_seconds", "audio_seconds", "frames", "timeline_sha256", "image_sha256", "caption_sha256"):
            assert result[field] == second[field], field
        assert frames(args.first) == frames(args.compare)
        result["identical_decoded_video_frames"] = result["frames"]
    if args.output:
        assets.dump(args.output, result)
    print(json.dumps({k: v for k, v in result.items() if k != "image_sha256"}, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()
