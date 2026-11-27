"""Local browser UI for turning a pasted lesson ticket into a video."""

import argparse
import hashlib
from hmac import compare_digest
import json
import os
from pathlib import Path
import re
from secrets import token_urlsafe
import shutil
import subprocess
from threading import Lock
import wave

from flask import Flask, abort, render_template, request, send_from_directory
from PIL import Image

import lesson
import slideshow
import visual_assets
from visual_audio import IMPORT_FORMATS
import visual_story
from tts_routes import TTSRoutes, is_key_env


HERE = Path(__file__).resolve().parent
DOWNLOADS = {"video.mp4", "audio.wav", "subtitles.srt", "script.json"}
VISUAL_DOWNLOADS = {"timeline.json", "provenance.json", "words.json"}


def read_ticket(text):
    text = text.strip().removeprefix("\ufeff").strip()
    fenced = re.fullmatch(r"```(?:json)?\s*\n(.*?)\n?```", text, flags=re.I | re.S)
    if fenced:
        text = fenced[1]
    ticket = json.loads(text)
    if isinstance(ticket, dict) and "schema_version" in ticket:
        visual_story.validate(ticket)
    else:
        lesson.validate_story(ticket)
    return ticket


def create_app(output, *, key=None, model=lesson.TTS_MODEL, routes=None, demo=False, library=None):
    app = Flask(__name__, static_folder=None)
    app.config.update(TRUSTED_HOSTS=["127.0.0.1", "localhost"], MAX_CONTENT_LENGTH=64 * 1024 * 1024)
    output = Path(output).resolve()
    token, running = token_urlsafe(32), Lock()
    prompt = (HERE / "lesson_prompt.txt").read_text(encoding="utf-8")
    example = (HERE / "example.json").read_text(encoding="utf-8")
    visual_prompt = (HERE / "visual_story_prompt.txt").read_text(encoding="utf-8-sig")
    visual_example = (HERE / "pilots" / "nature.json").read_text(encoding="utf-8-sig")
    styles = visual_assets.load(HERE / "visual_styles.json")
    motions = visual_story.SCHEMA["properties"]["visuals"]["items"]["properties"]["motion"]["enum"]
    stage = "Ready"

    def progress(message):
        nonlocal stage
        stage = message

    def visual_job(ticket, page, action):
        providers = [name for name in visual_assets.PROVIDERS if name in request.form.getlist("providers")]
        page["providers"] = providers
        page["highlight"] = request.form.get("highlight") == "yes"
        identity = json.dumps([ticket, providers, model, demo, str(library)], sort_keys=True, ensure_ascii=False)
        job = hashlib.sha256(identity.encode("utf-8")).hexdigest()[:24]
        folder = output / job
        page.update(visual=True, asset_job=job, visual_ticket=ticket)
        if action == "validate":
            page["notice"] = "Ticket is valid."
            return
        folder.mkdir(parents=True, exist_ok=True)
        upload = request.files.get("audio")
        recorded = folder / "upload.json"
        if upload and upload.filename:
            extension = Path(upload.filename).suffix.lower()
            if extension not in IMPORT_FORMATS:
                raise ValueError("Audio import: choose WAV, MP3, FLAC, M4A, OGG, AAC or WebM.")
            data = upload.read()
            if not data:
                raise ValueError("Audio import: the selected file is empty.")
            name = f"upload-{visual_assets.digest(data)[:24]}{extension}"
            temporary = folder / ".upload-partial"
            temporary.write_bytes(data)
            temporary.replace(folder / name)
            visual_assets.dump(recorded, name)
        audio = folder / visual_assets.load(recorded) if recorded.is_file() else None
        page["has_audio"] = bool(audio)
        if action == "review":
            page["manifest"] = slideshow.prepare_images(ticket, folder, library=library, providers=providers,
                                                         review=True, progress=progress)["visuals"]
            page["notice"] = "Review the selected images, adjust motion, then generate the video."
            return
        overrides = {}
        manifest_path = folder / "candidates.json"
        if manifest_path.is_file():
            page["manifest"] = visual_assets.load(manifest_path)["visuals"]
        for visual in ticket["visuals"]:
            ident = visual["id"]
            motion = request.form.get(f"motion-{ident}")
            if motion:
                visual["motion"] = motion
            chosen = request.form.get(f"choice-{ident}")
            if chosen:
                overrides[ident] = chosen
            replacement = request.files.get(f"replace-{ident}")
            if replacement and replacement.filename and "reuse" not in visual:
                manifest = slideshow.prepare_images(ticket, folder, library=library, providers=providers,
                                                    review=True, progress=progress)
                data = replacement.read(visual_assets.LIMIT + 1)
                info = visual_assets.inspect_image(data)
                ident_asset = f"upload-{info['sha256'][:24]}"
                file = folder / "images" / info["sha256"]
                file.parent.mkdir(exist_ok=True)
                file.write_bytes(data)
                candidate = dict(asset_id=ident_asset, file=f"images/{file.name}", description=visual["description"],
                                 attribution="User-supplied image", license="Permission supplied by uploader",
                                 source="local", source_url="", score=1, reason="Manual replacement", **info)
                entry = manifest["visuals"][ident]
                options = entry["candidates"]
                if not any(option["asset_id"] == ident_asset for option in options):
                    options.append(candidate)
                entry["selected"] = ident_asset
                overrides[ident] = ident_asset
                visual_assets.dump(manifest_path, manifest)
                page["manifest"] = manifest["visuals"]
        slideshow.render(ticket, folder, audio=audio, library=library, providers=providers, overrides=overrides,
                         key=key, model=model, routes=routes, demo=demo, progress=progress,
                         highlight=page["highlight"])
        original = visual_assets.load(folder / "alignment.json")["original"]
        page.update(job=job, title=ticket["title"], manifest=None,
                    original_audio=original if original and original.startswith("original-") else None)

    @app.route("/", methods=["GET", "POST"])
    def index():
        page = dict(prompt=prompt, example=example, token=token, demo=demo,
                    model=model, languages=lesson.LANGUAGES, levels=lesson.LEVELS,
                    visual_prompt=visual_prompt, visual_example=visual_example, styles=styles, voices=lesson.VOICES,
                    motions=motions, available_providers=visual_assets.PROVIDERS, providers=[],
                    text="", error=None, job=None, title=None, visual=False)
        if request.method == "GET":
            return render_template("studio.html", **page)
        supplied = request.form.get("token", "")
        if not compare_digest(supplied.encode("utf-8"), token.encode("ascii")):
            abort(403)
        page["text"] = request.form.get("ticket", "")
        if len(page["text"]) > 128 * 1024:
            abort(413)
        try:
            ticket = read_ticket(page["text"])
        except ValueError as exc:
            page["error"] = str(exc)
            return render_template("studio.html", **page), 400
        if not running.acquire(blocking=False):
            page["error"] = "A video is already rendering. Wait for it to finish, then try again."
            return render_template("studio.html", **page), 409
        try:
            progress("Ticket validation")
            if ticket.get("schema_version") == "visual_story_v1":
                visual_job(ticket, page, request.form.get("action", "render"))
            else:
                identity = json.dumps([ticket, model, demo], sort_keys=True, ensure_ascii=False)
                job = hashlib.sha256(identity.encode("utf-8")).hexdigest()[:24]
                folder = output / job
                if not all((folder / name).is_file() for name in DOWNLOADS):
                    lesson.render(ticket, folder, key, model, demo, routes=routes)
                page.update(job=job, title=ticket["title"])
        except (OSError, ValueError, RuntimeError, EOFError, KeyError, wave.Error,
                Image.DecompressionBombError, subprocess.CalledProcessError) as exc:
            page["error"] = f"{stage}: {exc}" if page["visual"] else str(exc)
            return render_template("studio.html", **page), 422
        finally:
            progress("Ready")
            running.release()
        return render_template("studio.html", **page)

    @app.get("/files/<job>/<name>")
    def file(job, name):
        allowed = (name in DOWNLOADS | VISUAL_DOWNLOADS or
                   re.fullmatch(r"original-[a-f0-9]{24}\.(wav|mp3|flac|m4a|ogg|aac|webm)", name))
        if not re.fullmatch(r"[a-f0-9]{24}", job) or not allowed:
            abort(404)
        return send_from_directory(output / job, name, as_attachment=request.args.get("download") == "1")

    @app.get("/images/<job>/<digest>")
    def candidate(job, digest):
        if not re.fullmatch(r"[a-f0-9]{24}", job) or not re.fullmatch(r"[a-f0-9]{64}", digest):
            abort(404)
        directory = output / job / "images"
        try:
            with Image.open(directory / digest) as img:
                mime = Image.MIME[img.format]
        except (OSError, KeyError):
            abort(404)
        return send_from_directory(directory, digest, mimetype=mime)

    @app.get("/progress")
    def status():
        return {"stage": stage}

    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--output", type=Path, default=Path("output/studio"))
    parser.add_argument("--tts-model", default=lesson.TTS_MODEL)
    parser.add_argument("--gemini-key-env", default="GEMINI_API_KEY")
    parser.add_argument("--tts-routes", type=Path, metavar="FILE")
    parser.add_argument("--demo", action="store_true", help="Render offline test tones instead of live speech.")
    parser.add_argument("--image-library", type=Path, help="JSON index for local slideshow images.")
    args = parser.parse_args()
    if not is_key_env(args.gemini_key_env):
        parser.error("--gemini-key-env must name a supported Gemini key variable.")
    if not shutil.which("ffmpeg"):
        parser.error("Install FFmpeg and put it on PATH.")
    key = os.environ.get(args.gemini_key_env)
    try:
        routes = TTSRoutes(args.tts_routes) if args.tts_routes and not args.demo else None
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    create_app(args.output, key=key, model=args.tts_model, demo=args.demo, routes=routes, library=args.image_library).run(
        host="127.0.0.1", port=args.port, debug=False,
    )


if __name__ == "__main__":
    main()
