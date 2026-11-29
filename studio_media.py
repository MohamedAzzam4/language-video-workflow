"""Local media adapters used by the durable production worker."""

import hashlib
import json
import os
from io import BytesIO
from pathlib import Path
import subprocess
from tempfile import NamedTemporaryFile
from time import monotonic, sleep
from types import SimpleNamespace
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, build_opener, ProxyHandler
from uuid import uuid4

from PIL import Image

import lesson
from native_video_editor_experiment import adapter
from slideshow_presentation_experiment import render as fast
from studio_contract import ROOT
from visual_assets import digest, inspect_image, load, NoRedirect, LIMIT

WORKFLOW = ROOT / "image_generation_benchmark" / "BEST_API_WORKFLOW.json"
CAPTIONS = ROOT / "slideshow_presentation_experiment" / "caption_style.json"


def file_hash(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def identity(value):
    return digest(json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False).encode("utf-8"))


def atomic_bytes(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
    try:
        temporary.write_bytes(data)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def valid(folder, record):
    if not record:
        return False
    try:
        return file_hash(folder / record["file"]) == record["sha256"]
    except OSError:
        return False


def record(folder, path):
    return {"file": path.relative_to(folder).as_posix(), "sha256": file_hash(path)}


def save_image(folder, data, **source):
    info = inspect_image(data)
    formats = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}
    with Image.open(BytesIO(data)) as img:
        suffix = formats[Image.MIME[img.format]]
    path = f"assets/images/{info['sha256']}{suffix}"
    if not valid(folder, {**info, "file": path}):
        atomic_bytes(folder / path, data)
    return {**info, "file": path, **source}


class Comfy:
    def __init__(self, port, workflow):
        self.base = f"http://127.0.0.1:{port}"
        self.workflow = workflow
        self.opener = build_opener(ProxyHandler({}), NoRedirect)

    def fetch(self, path, payload=None, limit=LIMIT):
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        request = Request(self.base + path, data=data, headers={"Content-Type": "application/json"})
        with self.opener.open(request, timeout=8) as response:
            result = response.read(limit + 1)
        if len(result) > limit:
            raise ValueError("ComfyUI response exceeded the size limit.")
        return result

    def json(self, path, payload=None):
        return json.loads(self.fetch(path, payload))

    def generate(self, workflow, prompt, seed, job, checkpoint):
        if job is None:
            graph = json.loads(workflow)
            positive = next(node for node in graph.values() if node["class_type"] == "CLIPTextEncode")
            positive["inputs"]["text"] = prompt
            sampler = next(node for node in graph.values() if node["class_type"] in ("RandomNoise", "KSampler"))
            sampler["inputs"]["noise_seed" if sampler["class_type"] == "RandomNoise" else "seed"] = seed
            job = str(uuid4())
            self.json("/queue")  # Check availability before recording a submission attempt.
            checkpoint(job, "Submitting illustration")
            try:
                reply = self.json("/prompt", {"prompt": graph, "prompt_id": job, "client_id": job})
            except HTTPError as error:
                if error.code in (400, 422):
                    checkpoint(None, "Workflow rejected")
                    raise ValueError("ComfyUI rejected the workflow. Check the configured models and workflow.") from error
                raise
            job = reply["prompt_id"]
            checkpoint(job, "Illustration queued")
        deadline = monotonic() + 1200
        missing_since = None
        while monotonic() < deadline:
            result = self.json(f"/history/{job}").get(job)
            if result:
                images = [image for output in result.get("outputs", {}).values() for image in output.get("images", [])]
                if len(images) != 1:
                    checkpoint(None, "Illustration failed")
                    raise ValueError("ComfyUI did not produce one image. Check its execution history.")
                image = images[0]
                data = self.fetch("/view?" + urlencode({key: image[key] for key in ("filename", "subfolder", "type")}))
                inspect_image(data)
                return data, job
            queue = self.json("/queue")
            present = any(entry[1] == job for key in ("queue_running", "queue_pending") for entry in queue[key])
            if present:
                missing_since = None
                checkpoint(job, "Generating illustration" if any(
                    entry[1] == job for entry in queue["queue_running"]) else "Illustration queued")
            elif missing_since is None:
                missing_since = monotonic()
            elif monotonic() - missing_since > 5:
                checkpoint(None, "Previous job absent from ComfyUI")
                raise ValueError("ComfyUI has no record of the previous job. Retry this scene to submit it again.")
            sleep(1)
        raise TimeoutError("ComfyUI has not finished this job. Resume to check the same job.")


def source_audio(path, suffix):
    if suffix == ".wav":
        import wave
        with wave.open(str(path), "rb") as audio:
            sample_size = audio.getsampwidth() * audio.getnchannels()
            if not audio.getnframes() or len(audio.readframes(audio.getnframes())) != audio.getnframes() * sample_size:
                raise ValueError("The WAV is empty or incomplete.")
    else:
        from visual_audio import IMPORT_FORMATS
        subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-xerror",
                        "-protocol_whitelist", "file,pipe", "-f", IMPORT_FORMATS[suffix], "-i", str(path),
                        "-map", "0:a:0", "-f", "null", "-"], capture_output=True, check=True)


def caption_style(timeline, path):
    style = load(path)
    style["max_width"] = min(style["max_width"], round(timeline["width"] * 0.92))
    return style


def subtitles(folder, timeline, ticket):
    for field, language in (("text", ticket["language"]), ("translation", ticket["translation_language"])):
        cues = []
        for index, row in enumerate(timeline["caption_track"], 1):
            start, end = (lesson.srt_time(round(row[key] * 1000 / timeline["fps"])) for key in ("start_frame", "end_frame"))
            cues.append(f"{index}\n{start} --> {end}\n{row[field]}")
        atomic_bytes(folder / "captions" / f"{field}-{language}.srt", ("\n\n".join(cues) + "\n").encode("utf-8"))


def create_native(exe, folder, revision, ticket, timeline, style_file):
    from visual_assets import dump
    if not exe or not exe.is_file():
        raise ValueError("Configure the OpenShot console executable in local settings.")
    revision.mkdir(parents=True, exist_ok=False)
    # The native adapter resolves narration relative to its timeline. Give this snapshot an absolute path.
    timeline = {**timeline, "audio": {**timeline["audio"], "file": str(folder / timeline["audio"]["file"])}}
    dump(revision / "timeline.json", timeline)
    dump(revision / "ticket.json", ticket)
    path = revision / "lesson.osp"
    font_file = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts/arial.ttf"
    adapter.create(SimpleNamespace(openshot=exe, project=path, timeline=revision / "timeline.json",
                                   style=style_file, ticket=revision / "ticket.json", source_root=folder,
                                   portrait=timeline["height"] > timeline["width"], fps=timeline["fps"],
                                   font="Arial", font_file=font_file,
                                   track_labels=("Narration", "Illustrations", ticket["language"],
                                                 ticket["translation_language"])))
    verify_native(path, timeline)
    return path


def verify_native(osp, timeline):
    data = load(osp)
    used = {row.get("file_id") for row in data["clips"]}
    for entry in data["files"]:
        if entry["id"] in used and entry.get("path") and not (osp.parent / entry["path"]).is_file():
            raise ValueError("A media file is missing. Relink the saved project in OpenShot, then retry.")
    adapter.verify_narration(osp, timeline)


def export_native(exe, osp, output):
    if not exe or not exe.is_file():
        raise ValueError("Configure the OpenShot console executable in local settings.")
    verify_native(osp, load(osp.parent / "timeline.json"))
    adapter.export(SimpleNamespace(openshot=exe, project=osp, master=osp.parent / "timeline.json", video=output))
    streams = json.loads(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(output)]))["streams"]
    if not {"video", "audio"} <= {row["codec_type"] for row in streams}:
        raise ValueError("OpenShot export is missing video or audio.")
