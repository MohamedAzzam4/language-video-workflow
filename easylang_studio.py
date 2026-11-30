"""Run the local EasyLang Studio production app."""

import argparse
from hmac import compare_digest
import json
import os
from pathlib import Path
from secrets import token_urlsafe
import shutil
import socket
import subprocess
import wave

from flask import (Flask, abort, flash, redirect, render_template, request, send_file,
                   send_from_directory, url_for)

import lesson
import studio_contract as contract
import studio_media as media
from studio_production import ACTIVE, DONE, STAGES, Projects
import studio_review
from tts_routes import TTSRoutes
from visual_assets import LIMIT, dump, load

LABELS = dict(pending="Pending", queued="Queued", running="Running", cached="Cached",
              completed="Completed", waiting_for_review="Waiting for review", skipped="Skipped",
              retrying="Retrying", failed="Failed", interrupted="Interrupted", cancelled="Stopped")


def next_action(state):
    status = state["status"]
    if status in ACTIVE:
        return {"queued": "Waiting for the local worker", "retrying": "Resuming saved work",
                "running": "Production in progress"}[status]
    if status == "failed":
        return state["error"]["next_action"]
    return {"pending": "Continue production", "completed": "Open deliverables",
            "waiting_for_review": "Review illustrations or continue", "interrupted": "Resume saved work",
            "cancelled": "Resume saved work"}[status]


def create_app(projects):
    app = Flask(__name__)
    app.config.update(TRUSTED_HOSTS=["127.0.0.1", "localhost"], MAX_CONTENT_LENGTH=201 * 1024 * 1024)
    app.secret_key = token_urlsafe(32)
    token = token_urlsafe(32)

    @app.context_processor
    def common():
        return dict(token=token, labels=LABELS, stages=STAGES, active=ACTIVE, done=DONE, next_action=next_action)

    @app.before_request
    def authorize():
        if request.method == "POST" and not compare_digest(request.form.get("token", "").encode(), token.encode()):
            abort(403)

    @app.after_request
    def headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Content-Security-Policy"] = ("default-src 'self'; frame-ancestors 'none'; "
                                                       "base-uri 'none'; form-action 'self'")
        if request.endpoint != "static":
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.errorhandler(413)
    def too_large(_):
        return render_template("production/error.html", message="File too large. Check the upload limit and try again."), 413

    @app.get("/")
    def index():
        return render_template("production/projects.html", projects=[state for _, state in projects.list()])

    @app.route("/new", methods=["GET", "POST"])
    def new():
        values = dict(text="", outputs=["fast"], review=False, portrait=False)
        if request.method == "GET":
            return render_template("production/new.html", **values)
        upload = request.files.get("ticket_file")
        values.update(text=request.form.get("ticket", ""), outputs=request.form.getlist("outputs"),
                      review=request.form.get("review") == "yes", portrait=request.form.get("format") == "portrait")
        try:
            if upload and upload.filename:
                values["text"] = upload.read(contract.LIMIT + 1).decode("utf-8")
            ticket = contract.read(values["text"])
            if request.form.get("action") == "validate":
                return render_template("production/new.html", summary=ticket, **values)
            audio = request.files.get("audio")
            ident = projects.create(values["text"], values["outputs"], portrait=values["portrait"], review=values["review"])
            if audio and audio.filename:
                folder, state = projects.get(ident)
                try:
                    projects.import_audio(folder, state, audio.read(), Path(audio.filename).suffix.lower())
                except (ValueError, OSError, wave.Error, subprocess.CalledProcessError):
                    flash("Studio saved the ticket. Import a valid audio recording before starting.")
                    return redirect(url_for("detail", ident=ident), code=303)
            projects.start(ident)
            return redirect(url_for("detail", ident=ident), code=303)
        except (ValueError, UnicodeError) as error:
            return render_template("production/new.html", error=str(error), **values), 400

    def lookup(ident):
        try:
            return projects.get(ident)
        except FileNotFoundError:
            abort(404)

    @app.get("/project/<ident>")
    def detail(ident):
        folder, state = lookup(ident)
        tab = request.args.get("tab", "production")
        if tab not in {"production", "assets", "outputs"}:
            abort(404)
        try:
            ticket = projects.visual_ticket(projects.ticket(folder, state), state)
        except (ValueError, FileNotFoundError):
            return render_template("production/error.html", message="Restore the original Master JSON file to reopen this project."), 409
        proposal = None
        proposal_file = folder / "reviews/pending.json"
        if tab == "assets" and proposal_file.is_file():
            try:
                proposal = studio_review.corrections(projects, folder, state, ticket, load(proposal_file))
            except ValueError:
                pass
        scene_ids = [row["id"] for row in ticket["visuals"]]
        selected_scene = request.args.get("scene", scene_ids[0])
        if selected_scene not in scene_ids:
            abort(404)
        scene = ticket["visuals"][scene_ids.index(selected_scene)]
        segments = [row["id"] for row in ticket["segments"]]
        excerpt = ticket["segments"][segments.index(scene["from_segment"]):segments.index(scene["through_segment"]) + 1]
        return render_template("production/project.html", state=state, ticket=ticket, tab=tab, scene=scene,
                               excerpt=excerpt, image=projects.selected(state, scene["id"]), proposal=proposal,
                               cut_options=projects.cut_options(ticket, scene["id"]), live_tts=bool(projects.routes),
                               library=projects.library is not None, files=artifacts(folder, state, ticket),
                               review_ready=all(projects.selected(state, row["id"]) for row in ticket["visuals"]))

    def artifacts(folder, state, ticket=None):
        files = {"master_ticket.json": "Master ticket", "publishing_metadata.json": "Publishing metadata",
                 "project_state.json": "Production manifest", "compiled_timeline.json": "Compiled timeline",
                 "alignment.json": "Alignment manifest", "logs/activity.jsonl": "Activity log"}
        if state["audio"]:
            files[state["audio"]["file"]] = "Original narration"
        if ticket:
            files[f"captions/text-{ticket['language']}.srt"] = "Source subtitles"
            files[f"captions/translation-{ticket['translation_language']}.srt"] = "Translated subtitles"
        return {path: name for path, name in files.items() if (folder / path).is_file()}

    @app.get("/project/<ident>/state")
    def progress(ident):
        _, state = lookup(ident)
        stop = projects.jobs.get(ident)
        return {**state, "next_action": next_action(state), "stop_requested": bool(stop and stop.is_set())}

    @app.get("/project/<ident>/file/<path:name>")
    def artifact(ident, name):
        folder, state = lookup(ident)
        ticket = projects.ticket(folder, state)
        outputs = [*state["results"].values(),
                   *(item for items in state.get("previous_results", {}).values() for item in items)]
        if name in artifacts(folder, state, ticket) or any(row["file"] == name for row in outputs):
            return send_from_directory(folder, name, as_attachment=not name.endswith((".mp4", ".wav", ".mp3")))
        if any(row["file"] == name for scene in state["images"].values() for row in scene["versions"]):
            return send_from_directory(folder, name)
        abort(404)

    @app.get("/project/<ident>/review.zip")
    def review_package(ident):
        folder, state = lookup(ident)
        try:
            ticket = projects.visual_ticket(projects.ticket(folder, state), state)
            buffer = studio_review.package(projects, folder, state, ticket)
        except ValueError as error:
            flash(str(error))
            return redirect(url_for("detail", ident=ident, tab="assets"), code=303)
        return send_file(buffer, as_attachment=True, download_name="visual-review.zip", mimetype="application/zip")

    @app.get("/ui-font")
    def font():
        return send_from_directory(contract.ROOT / "assets", "noto-sans-latin.ttf", max_age=86400)

    @app.get("/contract/<name>")
    def materials(name):
        package = {"schema": contract.SCHEMA, "instructions": contract.ROOT / "GENERATION_PROMPT.md",
                   "example": contract.ROOT / "studio_examples/nature.json"}
        if name not in package:
            abort(404)
        return send_file(package[name], as_attachment=True)

    @app.post("/project/<ident>/action")
    def action(ident):
        folder, _ = lookup(ident)
        task = request.form.get("action")
        tab = request.form.get("tab", "production")
        scene = request.form.get("scene")
        try:
            if task == "open_folder":
                if not hasattr(os, "startfile"):
                    raise ValueError("The Windows open action is unavailable.")
                os.startfile(folder)
            elif task == "stop":
                projects.stop(ident)
                flash("Stop requested. Studio will stop before the next stage or illustration.")
            elif task in {"start", "resume", "rebuild", "native_export", "skip_review", "finish_review"}:
                with projects.lock:
                    _, state = projects.idle(ident)
                    if task == "finish_review":
                        if state["status"] != "waiting_for_review":
                            raise ValueError("Production is not waiting for review.")
                        state["reviewed"] = True
                        state["stages"]["review"]["status"] = "completed"
                        projects.save(folder, state)
                operation = state.get("operation", "produce") if task == "resume" else (
                    task if task in {"rebuild", "native_export"} else "produce")
                projects.start(ident, operation, skip_review=task == "skip_review")
                tab = "production"
            else:
                with projects.lock:
                    folder, state = projects.idle(ident)
                    ticket = projects.ticket(folder, state)
                    if task == "open_project":
                        result = state["results"].get("native")
                        if not result:
                            raise ValueError("This deliverable is unavailable.")
                        path = folder / result["file"]
                        if not path.is_file():
                            raise ValueError("The saved OpenShot project is missing.")
                        editor = projects.openshot.with_name("openshot-qt.exe") if projects.openshot else None
                        if not editor or not editor.is_file():
                            raise ValueError("Set --openshot to the console executable in a folder that also contains openshot-qt.exe.")
                        try:
                            subprocess.Popen([str(editor), str(path)], cwd=editor.parent)
                        except OSError as error:
                            raise ValueError("Windows could not launch openshot-qt.exe. Check the OpenShot installation.") from error
                    elif task == "audio":
                        upload = request.files["upload"]
                        projects.import_audio(folder, state, upload.read(), Path(upload.filename).suffix.lower())
                        flash("Original narration imported and locked.")
                    else:
                        projects.editable(state)
                        if task in {"upload_image", "restore", "regenerate", "reuse_image", "swap_images", "library"}:
                            if scene not in {row["id"] for row in ticket["visuals"]}:
                                raise ValueError("Select an existing scene.")
                            if scene in state["jobs"] and task == "regenerate":
                                raise ValueError("Resume to reconcile the previous ComfyUI job first.")
                            if task == "upload_image":
                                upload = request.files["upload"]
                                asset = media.save_image(folder, upload.read(LIMIT + 1), source="imported",
                                                         original_name=Path(upload.filename).name)
                            elif task == "restore":
                                rows = state["images"].get(scene, {}).get("versions", [])
                                version = int(request.form.get("version", -1))
                                if not 0 <= version < len(rows):
                                    raise ValueError("Choose a saved image version.")
                                asset = rows[version]
                            elif task in {"reuse_image", "swap_images"}:
                                asset = projects.selected(state, request.form.get("source_scene"))
                            elif task == "library":
                                from visual_assets import local_assets
                                entry = next((row for row in local_assets(projects.library)
                                              if row["asset_id"] == request.form.get("asset_id")), None)
                                if entry is None:
                                    raise ValueError("That asset ID is absent from the local image library.")
                                asset = media.save_image(folder, entry["path"].read_bytes(), source="library",
                                                         asset_id=entry["asset_id"], license=entry["license"],
                                                         attribution=entry["attribution"])
                            if task == "regenerate":
                                projects.request_scenes(folder, state, {scene: None})
                            else:
                                swap = request.form.get("source_scene") if task == "swap_images" else None
                                if swap == scene:
                                    raise ValueError("Select a different scene to swap.")
                                projects.select(folder, state, scene, asset, swap_with=swap)
                                flash("Image selection saved.")
                        elif task == "scene_cut":
                            if scene not in {row["id"] for row in ticket["visuals"]}:
                                raise ValueError("Select an existing scene.")
                            projects.change_cut(folder, state, ticket, scene, request.form["cut_segment"])
                            flash("Scene cut saved. Narration and captions keep their timing.")
                        elif task == "translation":
                            updates = {}
                            for row in ticket["segments"]:
                                value = request.form.get("translation-" + row["id"])
                                if value is not None:
                                    if not lesson.clean_string(value, 220):
                                        raise ValueError(f"{row['id']}: enter a translation of 1–220 printable characters.")
                                    updates[row["id"]] = value
                            if not updates:
                                raise ValueError("Choose a segment to update.")
                            state["translations"].update(updates)
                            projects.invalidate(state, "timeline", "fast")
                            projects.save(folder, state)
                            flash("Translation saved.")
                        elif task in {"preview_review", "apply_review"}:
                            file = folder / "reviews/pending.json"
                            proposal = (json.loads(request.files["upload"].read(contract.LIMIT + 1).decode("utf-8-sig"))
                                        if task == "preview_review" else load(file))
                            resolved = projects.visual_ticket(ticket, state)
                            updates = studio_review.corrections(projects, folder, state, resolved, proposal)
                            if task == "preview_review":
                                dump(file, proposal)
                                flash("Review the proposed corrections and select scenes to regenerate.")
                            else:
                                chosen = set(request.form.getlist("scenes"))
                                if not chosen or chosen - updates.keys():
                                    raise ValueError("Select at least one proposed scene.")
                                projects.request_scenes(folder, state, {scene_id: updates[scene_id] for scene_id in chosen})
                                file.unlink()
                        else:
                            raise ValueError("Choose a production action.")
                if task in {"regenerate", "apply_review"}:
                    projects.start(ident)
                    tab = "production"
        except (ValueError, OSError, KeyError, wave.Error, subprocess.CalledProcessError) as error:
            flash(str(error) if isinstance(error, ValueError) else "Studio could not complete this action. Check the local file and try again.")
        return redirect(url_for("detail", ident=ident, tab=tab, scene=scene, _anchor="scene" if scene else None), code=303)

    @app.get("/settings")
    def settings():
        from urllib.parse import urlsplit
        try:
            with socket.create_connection(("127.0.0.1", urlsplit(projects.comfy.base).port), timeout=0.3):
                comfy_ready = True
        except OSError:
            comfy_ready = False
        return render_template("production/settings.html", projects=projects, comfy_ready=comfy_ready,
                               ffmpeg=bool(shutil.which("ffmpeg") and shutil.which("ffprobe")))

    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8766)
    parser.add_argument("--projects", type=Path, default=Path("output/easylang-studio"))
    parser.add_argument("--comfy-port", type=int, default=8189)
    parser.add_argument("--workflow", type=Path, default=media.WORKFLOW)
    parser.add_argument("--caption-style", type=Path, default=media.CAPTIONS)
    parser.add_argument("--alignment-model", type=Path)
    parser.add_argument("--openshot", type=Path)
    parser.add_argument("--tts-routes", type=Path)
    parser.add_argument("--tts-model", default=lesson.TTS_MODEL)
    parser.add_argument("--voice", action="append", choices=list(lesson.VOICES))
    parser.add_argument("--delivery", default="Clear, natural delivery")
    parser.add_argument("--image-library", type=Path)
    args = parser.parse_args()
    voices = args.voice or ["martin", "anna"]
    if len(voices) > 2 or len(set(voices)) != len(voices) or not lesson.clean_string(args.delivery, 120):
        parser.error("Configure one or two distinct voices and a plain-text delivery style.")
    default_editor = Path(os.environ.get("LOCALAPPDATA", "")) / "NativeVideoEditorExperiment/OpenShot/openshot-qt-cmd.exe"
    projects = Projects(args.projects, openshot=args.openshot or default_editor, model_file=args.alignment_model,
                        workflow=args.workflow, caption_style=args.caption_style, port=args.comfy_port,
                        voices=voices, delivery=args.delivery,
                        routes=TTSRoutes(args.tts_routes) if args.tts_routes else None, tts_model=args.tts_model,
                        library=args.image_library)
    try:
        create_app(projects).run(host="127.0.0.1", port=args.port, use_reloader=False)
    finally:
        projects.close()


if __name__ == "__main__":
    main()
