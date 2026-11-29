"""Project checkpoints, asset versions and the serialized production worker."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
from threading import Event, Lock, RLock
from time import sleep
from uuid import uuid4

import lesson
import studio_contract as contract
import studio_media as media
import visual_audio
import visual_story
from visual_assets import dump, load, digest
from visual_timeline import compile_timeline

STAGES = {
    "narration": "Narration", "alignment": "Align speech", "images": "Illustrations",
    "review": "Visual review", "timeline": "Build timeline", "fast": "Fast MP4", "native": "Editable OpenShot",
    "native_export": "Export saved OpenShot",
}
DONE = {"completed", "cached", "skipped"}
ACTIVE = {"queued", "running", "retrying"}
HINTS = {
    "narration": "Import a usable recording or enable a local narration budget.",
    "alignment": "Check the recording and locally installed alignment model, then resume.",
    "images": "Check ComfyUI or select an existing image, then resume this scene.",
    "review": "Review the illustrations or continue without external review.",
    "timeline": "Check the scene ranges and aligned caption intervals.",
    "fast": "Check FFmpeg and available disk space, then retry the export.",
    "native": "Check the OpenShot console setup, then retry project creation.",
    "native_export": "Check the saved project, narration and media links, then retry export.",
}


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Stopped(Exception):
    pass


class Projects:
    def __init__(self, root, *, openshot=None, model_file=None, workflow=media.WORKFLOW,
                 caption_style=media.CAPTIONS, port=8189,
                 voices=("martin", "anna"), delivery="Clear, natural delivery", routes=None,
                 tts_model=lesson.TTS_MODEL, library=None):
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self.lease = sqlite3.connect(self.root / ".studio-lock.sqlite3", timeout=0.1, check_same_thread=False)
        try:
            self.lease.execute("BEGIN EXCLUSIVE")
        except sqlite3.OperationalError as error:
            self.lease.close()
            raise RuntimeError("Another Studio process owns this project library.") from error
        self.lock = RLock()
        self.snapshot_lock = Lock()
        self.worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix="studio")
        self.jobs = {}
        self.openshot = Path(openshot).resolve() if openshot else None
        self.model_file = Path(model_file or Path.home() / ".cache/whisper/base.pt").resolve()
        self.comfy = media.Comfy(port, Path(workflow).resolve())
        self.caption_style = Path(caption_style).resolve()
        self.voices, self.delivery, self.routes, self.tts_model = voices, delivery, routes, tts_model
        self.library = library
        for folder, state in self.list():
            if state["status"] in ACTIVE:
                stage = state["stages"].get(state["stage"])
                if stage:
                    stage.update(status="interrupted", finished_at=now())
                state.update(status="interrupted", finished_at=now())
                self.save(folder, state)
            elif state["status"] == "completed":
                for target, result in state["results"].items():
                    try:
                        if target == "native":
                            path = folder / result["file"]
                            media.verify_native(path, load(path.parent / "timeline.json"))
                        elif not media.valid(folder, result):
                            raise ValueError("The saved video is missing or changed. Render it again.")
                    except (OSError, ValueError, KeyError) as error:
                        state.update(status="failed", operation="native_export" if target == "native_export" else "produce")
                        state["error"] = self.failure(folder, state, target, error)
                        self.save(folder, state)
                        break

    def close(self):
        self.worker.shutdown()
        self.lease.close()

    def list(self):
        with self.snapshot_lock:
            rows = [(path.parent, load(path)) for path in self.root.glob("*/project_state.json")]
        return sorted(rows, key=lambda row: row[1]["updated_at"], reverse=True)

    def save(self, folder, state):
        state["updated_at"] = now()
        with self.snapshot_lock:
            # Windows can briefly deny replacement when a reader or antivirus holds the file.
            for attempt in range(5):
                try:
                    dump(folder / "project_state.json", state)
                    return
                except PermissionError:
                    if attempt == 4:
                        raise
                    sleep(0.02 * (attempt + 1))

    def get(self, ident):
        if len(ident) != 32 or any(c not in "0123456789abcdef" for c in ident):
            raise FileNotFoundError(ident)
        folder = self.root / ident
        with self.snapshot_lock:
            return folder, load(folder / "project_state.json")

    def create(self, text, outputs, *, portrait=False, review=False):
        ticket = contract.read(text)
        if not outputs or set(outputs) - {"fast", "native"}:
            raise ValueError("Choose Fast MP4, Editable OpenShot, or both.")
        ident = uuid4().hex
        folder = self.root / ident
        media.atomic_bytes(folder / "master_ticket.json", text.encode("utf-8"))
        dump(folder / "publishing_metadata.json", ticket["publishing"])
        stages = {stage: {"status": "pending"} for stage in ("narration", "alignment", "images", "review", "timeline",
                                                            *dict.fromkeys(outputs))}
        state = dict(id=ident, title=ticket["title"], ticket_hash=digest(text.encode("utf-8")),
                     outputs=list(dict.fromkeys(outputs)), portrait=portrait, review=review, reviewed=False,
                     status="pending", stage=None, stages=stages, translations={}, images={}, overrides={}, jobs={},
                     results={}, history=[], audio=None, tts="ready", cuts={}, created_at=now(), error=None,
                     tts_model=self.tts_model, voices=self.voices, delivery=self.delivery)
        self.save(folder, state)
        return ident

    def ticket(self, folder, state):
        path = folder / "master_ticket.json"
        if media.file_hash(path) != state["ticket_hash"]:
            raise ValueError("The imported ticket has changed on disk. Restore it or create a separate project.")
        return contract.read(path.read_bytes().decode("utf-8"))

    def idle(self, ident):
        folder, state = self.get(ident)
        if ident in self.jobs:
            raise ValueError("Production is running. Wait for a safe stopping point.")
        return folder, state

    def editable(self, state):
        if state["results"].get("native"):
            raise ValueError("The editable project is ready. Make montage edits in OpenShot.")

    def import_audio(self, folder, state, upload, suffix):
        if state["audio"] or any((folder / "assets").glob("narration-*")):
            raise ValueError("Narration is locked. Create a separate project for a different recording.")
        if suffix not in visual_audio.IMPORT_FORMATS or not upload:
            raise ValueError("Choose a nonempty WAV, MP3, FLAC, M4A, OGG, AAC or WebM recording.")
        if len(upload) > 200 * 1024 * 1024:
            raise ValueError("The recording exceeds 200 MiB.")
        assets = folder / "assets"
        # Recover a successfully written TTS response before accepting any replacement.
        if any((assets / "speech").glob("speech-*.wav")):
            raise ValueError("Studio found a saved narration response. Resume to recover it.")
        from tempfile import TemporaryDirectory
        with TemporaryDirectory(dir=folder) as directory:
            temporary = Path(directory) / ("input" + suffix)
            temporary.write_bytes(upload)
            media.source_audio(temporary, suffix)
        target = assets / f"narration-{digest(upload)}{suffix}"
        media.atomic_bytes(target, upload)
        state.update(audio={**media.record(folder, target), "source": "imported"}, tts="imported")
        if state["stage"] == "narration" and state["status"] in {"failed", "interrupted"}:
            state.update(status="pending", error=None, stage=None)
            state["stages"]["narration"] = {"status": "pending"}
        self.save(folder, state)

    def visual_ticket(self, ticket, state):
        cuts = state.get("cuts", {})
        if not cuts:
            return ticket
        segments = [row["id"] for row in ticket["segments"]]
        visuals = [row.copy() for row in ticket["visuals"]]
        for index, row in enumerate(visuals[1:], 1):
            row["from_segment"] = cuts.get(row["id"], row["from_segment"])
            visuals[index - 1]["through_segment"] = segments[segments.index(row["from_segment"]) - 1]
        return {**ticket, "visuals": visuals}

    def cut_options(self, ticket, scene):
        segments = [row["id"] for row in ticket["segments"]]
        index = next(i for i, row in enumerate(ticket["visuals"]) if row["id"] == scene)
        if index == 0:
            return []
        previous, current = ticket["visuals"][index - 1:index + 1]
        return ticket["segments"][segments.index(previous["from_segment"]) + 1:
                                  segments.index(current["through_segment"]) + 1]

    def change_cut(self, folder, state, ticket, scene, segment):
        if segment not in {row["id"] for row in self.cut_options(self.visual_ticket(ticket, state), scene)}:
            raise ValueError("Choose a caption boundary within the two adjacent scenes.")
        state.setdefault("cuts", {})[scene] = segment
        self.invalidate(state, "timeline", "fast")
        self.save(folder, state)

    def select(self, folder, state, scene, asset, *, swap_with=None):
        prior = self.selected(state, scene)
        if swap_with and not media.valid(folder, prior):
            raise ValueError("The current scene needs an image before it can be swapped.")
        if any(ident in state["jobs"] for ident in (scene, swap_with)):
            raise ValueError("Resume the saved ComfyUI job before changing this selection.")
        if not media.valid(folder, asset):
            raise ValueError("The selected image file is missing or changed.")
        selections = [(scene, asset), (swap_with, prior)] if swap_with else [(scene, asset)]
        for ident, selection in selections:
            versions = state["images"].setdefault(ident, {"versions": [], "selected": None})
            if selection not in versions["versions"]:
                versions["versions"].append(selection)
            versions.update(selected=versions["versions"].index(selection))
            state["overrides"].pop(ident, None)
        if state["status"] in {"completed", "waiting_for_review"}:
            self.invalidate(state, "images", "timeline", "fast")
        self.save(folder, state)

    def invalidate(self, state, *stages):
        if state["status"] == "completed":
            state["status"] = "pending"
        for stage in stages:
            if stage in state["stages"]:
                state["stages"][stage] = {"status": "pending"}

    def selected(self, state, scene):
        versions = state["images"].get(scene)
        if versions and versions["selected"] is not None:
            return versions["versions"][versions["selected"]]
        return None

    def request_scenes(self, folder, state, prompts):
        for scene, prompt in prompts.items():
            prior = state["overrides"].get(scene, {})
            state["overrides"][scene] = dict(prompt=prompt or prior.get("prompt"), seed=uuid4().int % (2**31))
        state["reviewed"] = False
        self.invalidate(state, "images", "timeline", "fast")
        state["status"] = "pending"
        self.save(folder, state)

    def start(self, ident, operation="produce", *, skip_review=False):
        with self.lock:
            folder, state = self.idle(ident)
            if operation not in {"produce", "rebuild", "native_export"}:
                raise ValueError("Unknown production operation.")
            if skip_review and state["status"] != "waiting_for_review":
                raise ValueError("Production is not waiting for review.")
            if operation != "produce" and "native" not in state["results"]:
                raise ValueError("Create an editable project first.")
            if skip_review:
                state.update(reviewed=True)
                state["stages"]["review"]["status"] = "skipped"
            elif not state["reviewed"] and state["stages"]["review"]["status"] == "waiting_for_review":
                state["stages"]["review"] = {"status": "pending"}
            status = "retrying" if state["status"] in {"interrupted", "failed", "cancelled"} else "queued"
            state.update(status=status, run_id=uuid4().hex, started_at=now(), finished_at=None, error=None,
                         operation=operation, stage=None)
            if operation == "native_export":
                state["stages"].setdefault("native_export", {"status": "pending"})
            self.save(folder, state)
            stop = self.jobs[ident] = Event()
            return self.worker.submit(self.run, folder, state, stop)

    def stop(self, ident):
        with self.lock:
            if ident not in self.jobs:
                raise ValueError("There is no queued or active run.")
            self.jobs[ident].set()

    def mark(self, folder, state, stage, status, **values):
        entry = None
        state["stage"] = stage
        row = state["stages"][stage]
        if status == "running" and row["status"] != "running":
            attempt = row.get("attempt", 0) + 1
            row.clear()
            row.update(started_at=now(), completed_units=0, total_units=None, cache_hits=0, attempt=attempt)
        row.update(status=status, last_confirmed_at=now(), **values)
        if status in DONE | {"failed", "cancelled"}:
            row["finished_at"] = now()
            entry = dict(stage=stage, status=status, at=now(), run_id=state["run_id"])
            if values.get("error"):
                entry["error_code"] = values["error"]["code"]
            state["history"].append(entry)
            del state["history"][:-100]
        self.save(folder, state)
        if entry:
            log = folder / "logs/activity.jsonl"
            log.parent.mkdir(exist_ok=True)
            try:
                with log.open("a", encoding="utf-8") as stream:
                    stream.write(json.dumps(entry) + "\n")
            except OSError:
                # The durable stage snapshot also retains recent events.
                pass

    def stage(self, folder, state, stop, name, callable_, **initial):
        self.mark(folder, state, name, "running", **initial)
        if stop.is_set():
            raise Stopped
        cached = callable_()
        self.mark(folder, state, name, "cached" if cached else "completed")

    def narration(self, folder, state, ticket):
        if state["audio"]:
            if not media.valid(folder, state["audio"]):
                raise ValueError("The locked recording is missing or changed. Restore the original bytes.")
            return True
        imported = list((folder / "assets").glob("narration-*"))
        if imported:
            if len(imported) != 1 or imported[0].stem != "narration-" + media.file_hash(imported[0]):
                raise ValueError("Restore the locked audio file before resuming.")
            state.update(audio={**media.record(folder, imported[0]), "source": "imported"}, tts="imported")
            self.save(folder, state)
            return True
        speech = folder / "assets/speech"
        speech.mkdir(parents=True, exist_ok=True)
        saved = list(speech.glob("speech-*.wav"))
        if saved:
            if len(saved) != 1:
                raise ValueError("More than one saved TTS response exists. Resolve the recording locally.")
            path = saved[0]
            lesson.read_pcm(path.read_bytes())
        else:
            if state["tts"] == "submitted":
                raise ValueError("A narration request may have reached the provider. Check it or import its recording.")
            if self.routes is None:
                raise ValueError("Import an existing recording. Live narration requires configured TTS routes and budget.")

            def submitted():
                state["tts"] = "submitted"
                self.save(folder, state)

            path, _ = lesson.speech_track(visual_story.speech_story(ticket), speech, None, state["tts_model"],
                                          routes=self.routes, before_request=submitted)
        state.update(audio={**media.record(folder, path), "source": "tts", "model": state["tts_model"]}, tts="saved")
        self.save(folder, state)
        return bool(saved)

    def align(self, folder, state, ticket):
        path = folder / "alignment.json"
        expected = media.identity([state["audio"]["sha256"], ticket["language"],
                                   [(s["id"], s["text"]) for s in ticket["segments"]]])
        cached = state.get("alignment")
        if cached and cached["input"] == expected and all(media.valid(folder, cached[key]) for key in ("data", "wav")):
            return True
        if not self.model_file.is_file():
            raise ValueError("Set --alignment-model to the existing local Whisper model checkpoint.")
        audio = folder / state["audio"]["file"]
        # Translation and delivery edits do not alter speech alignment.
        spoken = {**ticket, "segments": [{key: value for key, value in s.items() if key != "translation"}
                                         for s in ticket["segments"]]}
        result = visual_audio.prepare(spoken, folder, audio=audio, alignment_model=str(self.model_file),
                                      keep_source=True, progress=lambda _: None)
        state["alignment_warnings"] = {row["id"]: row["warnings"] for row in result["segments"] if row["warnings"]}
        state["alignment"] = dict(input=expected, data=media.record(folder, path), wav=media.record(folder, folder / "audio.wav"))
        self.save(folder, state)
        return False

    def images(self, folder, state, stop, ticket):
        hits = 0
        workflow = None
        total = len(ticket["visuals"])
        for index, scene in enumerate(ticket["visuals"]):
            ident = scene["id"]
            self.mark(folder, state, "images", "running", completed_units=index, total_units=total,
                      current_item_id=ident, operation="Checking illustration", cache_hits=hits, job_id=None)
            if stop.is_set():
                raise Stopped
            prior = self.selected(state, ident)
            override = state["overrides"].get(ident)
            if not override and media.valid(folder, prior):
                hits += 1
                continue
            if "reuse" in scene and not override and not prior:
                earlier = self.selected(state, scene["reuse"])
                self.select(folder, state, ident, {**earlier, "reused_from": scene["reuse"]})
                hits += 1
                continue
            prompt = (override or {}).get("prompt") or scene.get("generation_prompt")
            source = scene
            while not prompt and "reuse" in source:
                source = next(row for row in ticket["visuals"] if row["id"] == source["reuse"])
                prompt = source.get("generation_prompt")
            if prior and prior["source"] != "comfy" and not override:
                raise ValueError("An imported or existing image was changed. Restore or select it again.")
            if workflow is None:
                workflow = self.comfy.workflow.read_bytes()
            full_prompt = " ".join(filter(None, [ticket["style_guidance"], ticket.get("character_guidance"), prompt]))
            seed = override["seed"] if override else ticket["seed"] + index
            key = media.identity([digest(workflow), full_prompt, seed])
            cache = self.root / ".image-cache" / f"{key}.json"
            if cache.is_file() and media.valid(self.root, item := load(cache)):
                data = (self.root / item["file"]).read_bytes()
                hits += 1
            else:
                pending = state["jobs"].get(ident, {})
                if pending and pending["input"] != key:
                    raise ValueError("A previous ComfyUI job is unresolved. Restore its workflow and resume.")
                def checkpoint(job, operation):
                    if job is None:
                        state["jobs"].pop(ident, None)
                    else:
                        state["jobs"][ident] = {"input": key, "id": job}
                    self.mark(folder, state, "images", "running", job_id=job, operation=operation)
                data, job = self.comfy.generate(workflow, full_prompt, seed, pending.get("id"), checkpoint)
                item = media.save_image(self.root, data, source="comfy", prompt=full_prompt, seed=seed,
                                        input_hash=key, workflow_sha256=digest(workflow), job_id=job)
                dump(cache, item)
            metadata = {key: value for key, value in item.items() if key not in {"file", "sha256", "width", "height"}}
            state["jobs"].pop(ident, None)
            self.select(folder, state, ident, media.save_image(folder, data, **metadata))
        self.mark(folder, state, "images", "running", completed_units=total, total_units=total, cache_hits=hits,
                  operation="Illustrations saved", current_item_id=None, job_id=None)
        return hits == total

    def timeline(self, folder, state, ticket):
        selection = {scene["id"]: self.selected(state, scene["id"]) for scene in ticket["visuals"]}
        alignment = load(folder / state["alignment"]["data"]["file"])
        width, height = (1080, 1920) if state["portrait"] else (1920, 1080)
        timeline = compile_timeline(ticket, alignment, selection, width=width, height=height)
        if any(row["end_frame"] <= row["start_frame"] for row in timeline["caption_track"]):
            raise ValueError("An aligned caption is too short for the project frame rate.")
        key = media.identity([timeline, media.file_hash(self.caption_style)])
        cached = state.get("timeline")
        if cached and cached["input"] == key and all(media.valid(folder, row) for row in cached["files"]):
            return True
        dump(folder / "compiled_timeline.json", timeline)
        media.subtitles(folder, timeline, ticket)
        state["timeline"] = {"input": key, "files": [media.record(folder, folder / "compiled_timeline.json"),
                                                    *[media.record(folder, path) for path in (folder / "captions").glob("*.srt")]]}
        self.save(folder, state)
        return False

    def output(self, folder, state, ticket, target, *, rebuild=False):
        existing = state["results"].get(target)
        key = state["timeline"]["input"]
        if target == "native" and existing and not rebuild:
            path = folder / existing["file"]
            if not path.is_file():
                raise ValueError("The saved OpenShot project is missing. Restore or explicitly rebuild it.")
            media.verify_native(path, load(path.parent / "timeline.json"))
            return True
        if target == "fast" and existing and existing["input"] == key and media.valid(folder, existing):
            return True
        timeline = load(folder / "compiled_timeline.json")
        if target == "fast":
            output = folder / "exports" / f"fast-{state['run_id'][:12]}.mp4"
            output.parent.mkdir(exist_ok=True)
            def progress(operation, done, total):
                self.mark(folder, state, "fast", "running", operation=operation, completed_units=done,
                          total_units=total)
            media.fast.encode(timeline, media.caption_style(timeline, self.caption_style), output,
                              folder / timeline["audio"]["file"], root=folder, progress=progress)
        else:
            output = media.create_native(self.openshot, folder, folder / "editor" / state["run_id"][:12], ticket,
                                         timeline, self.caption_style)
        if existing:
            state.setdefault("previous_results", {}).setdefault(target, []).append(existing)
        state["results"][target] = {**media.record(folder, output), "input": key}
        self.save(folder, state)
        return False

    def export(self, folder, state):
        osp = folder / state["results"]["native"]["file"]
        signature = media.file_hash(osp)
        output = folder / "exports" / f"native-{state['run_id'][:12]}.mp4"
        output.parent.mkdir(exist_ok=True)
        partial = output.with_suffix(".partial.mp4")
        media.export_native(self.openshot, osp, partial)
        if media.file_hash(osp) != signature:
            raise ValueError("The saved OpenShot project changed during export. Close the edit and export again.")
        partial.replace(output)
        existing = state["results"].get("native_export")
        if existing:
            state.setdefault("previous_results", {}).setdefault("native_export", []).append(existing)
        state["results"]["native_export"] = {**media.record(folder, output), "input": signature}
        self.save(folder, state)
        return False

    def run(self, folder, state, stop):
        stage = "narration"
        state.update(status="running")
        try:
            ticket = self.ticket(folder, state)
            resolved = contract.runtime(self.visual_ticket(ticket, state), state["translations"],
                                        state["voices"], state["delivery"])
            if state["operation"] == "native_export":
                stage = "native_export"
                self.stage(folder, state, stop, stage, lambda: self.export(folder, state))
            else:
                for stage, action in (
                    ("narration", lambda: self.narration(folder, state, resolved)),
                    ("alignment", lambda: self.align(folder, state, resolved)),
                    ("images", lambda: self.images(folder, state, stop, resolved)),
                ):
                    self.stage(folder, state, stop, stage, action)
                stage = "review"
                if state["review"] and not state["reviewed"]:
                    state.update(status="waiting_for_review", finished_at=now())
                    self.mark(folder, state, stage, "waiting_for_review")
                    return
                if state["stages"][stage]["status"] != "completed":
                    self.mark(folder, state, stage, "skipped")
                stage = "timeline"
                self.stage(folder, state, stop, stage, lambda: self.timeline(folder, state, resolved))
                rebuild = state["operation"] == "rebuild"
                errors = []
                for target in (["native"] if rebuild else state["outputs"]):
                    stage = target
                    try:
                        self.stage(folder, state, stop, stage,
                                   lambda: self.output(folder, state, resolved, target, rebuild=rebuild))
                    except Stopped:
                        raise
                    except Exception as error:
                        errors.append(self.failure(folder, state, stage, error))
                if errors:
                    state.update(status="failed", error=errors[0], stage=errors[0]["stage"])
                    return
            state["status"] = "completed"
        except Stopped:
            state["status"] = "cancelled"
            self.mark(folder, state, stage, "cancelled")
        except Exception as error:
            state.update(status="failed", error=self.failure(folder, state, stage, error))
        finally:
            with self.lock:
                if state["status"] != "waiting_for_review":
                    state["finished_at"] = now()
                try:
                    self.save(folder, state)
                finally:
                    self.jobs.pop(state["id"], None)

    def failure(self, folder, state, stage, error):
        # Only curated messages are shown. Provider and subprocess payloads can contain private data.
        message = str(error) if isinstance(error, ValueError) and stage != "narration" else ""
        if stage == "narration":
            if state["tts"] == "submitted":
                message = "A narration request may have reached the provider. Check it or import its recording."
            elif isinstance(error, ValueError):
                message = str(error)
        if stage == "images" and not message:
            message = "Could not load an illustration or connect to local ComfyUI."
        if stage in {"native", "native_export"} and not message:
            message = "OpenShot could not complete this operation. Check the console setup and media links."
        error_record = dict(stage=stage, summary=(message or HINTS[stage])[:450], next_action=HINTS[stage],
                            code=type(error).__name__, item=state["stages"][stage].get("current_item_id"),
                            retryable=(stage != "narration" or state["tts"] != "submitted"
                                       or any((folder / "assets/speech").glob("speech-*.wav"))))
        self.mark(folder, state, stage, "failed", error=error_record)
        return error_record
