import base64
from copy import deepcopy
from io import BytesIO
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from threading import Event
import unittest
from unittest.mock import Mock, patch
from zipfile import ZipFile

from PIL import Image

from easylang_studio import create_app
import lesson
import studio_media as media
from studio_production import Projects
import studio_review
from visual_assets import load


def picture(color):
    buffer = BytesIO()
    Image.new("RGB", (1024, 576), color).save(buffer, "PNG")
    return buffer.getvalue()


class ProductionTests(unittest.TestCase):
    def setUp(self):
        root = TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.projects = Projects(root.name, routes=Mock(reserve=Mock(return_value="secret-tts-test-key")))
        self.addCleanup(lambda: self.projects.close())
        self.text = Path("studio_examples/nature.json").read_text(encoding="utf-8")
        self.ident = self.projects.create(self.text, ["fast"])
        self.folder, self.state = self.projects.get(self.ident)
        self.ticket = self.projects.ticket(self.folder, self.state)

    def test_single_request_and_immutable_recovery(self):
        audio = lesson.tone_wav("martin")
        reply = {"data": base64.b64encode(audio).decode()}
        with patch.object(lesson, "gemini", return_value=reply) as submit:
            self.assertFalse(self.projects.narration(self.folder, self.state, self.runtime()))
            saved = deepcopy(self.state["audio"])
            self.assertTrue(self.projects.narration(self.folder, self.state, self.runtime()))
            self.assertEqual(self.state["audio"], saved)
            self.assertEqual(submit.call_count, 1)
            self.assertEqual(len(submit.call_args.kwargs["input"][0]["content"]), len(self.ticket["segments"]))
            with self.assertRaisesRegex(ValueError, "locked"):
                self.projects.import_audio(self.folder, self.state, audio, ".wav")

    def runtime(self):
        from studio_contract import runtime
        self.state["run_id"] = "test"
        return runtime(self.ticket, self.state["translations"], self.state["voices"], self.state["delivery"])

    def test_uncertain_tts_refuses_duplicate_after_reopen(self):
        self.projects.align = Mock(side_effect=AssertionError("Unexpected alignment"))
        with patch.object(lesson, "gemini", side_effect=RuntimeError("secret-tts-test-key")) as submit:
            self.projects.start(self.ident)
            self.projects.close()
            _, state = self.projects.get(self.ident)
            self.assertFalse(state["error"]["retryable"])
            self.assertNotIn("secret-tts-test-key", json.dumps(state))
            # Simulate a process stopping with the request still in flight.
            state.update(status="running", stage="narration")
            self.projects.save(self.folder, state)
            self.projects = Projects(self.projects.root, routes=self.projects.routes)
            _, state = self.projects.get(self.ident)
            self.assertEqual(state["status"], "interrupted")
            with self.assertRaisesRegex(ValueError, "may have reached"):
                self.projects.narration(self.folder, state, self.runtime())
            self.assertEqual(submit.call_count, 1)
            self.projects.import_audio(self.folder, state, lesson.tone_wav("martin"), ".wav")
            self.assertTrue(self.projects.narration(self.folder, state, self.runtime()))
            self.assertEqual(submit.call_count, 1)

    def test_review_versions_cache_and_job_resume(self):
        for row in self.ticket["visuals"]:
            self.projects.select(self.folder, self.state, row["id"], media.save_image(
                self.folder, picture("green"), source="imported"))
        current = studio_review.context(self.projects, self.folder, self.state, self.ticket)
        first, second = [scene["id"] for scene in self.ticket["visuals"]]
        originals = {ident: self.projects.selected(self.state, ident) for ident in (first, second)}
        with ZipFile(studio_review.package(self.projects, self.folder, self.state, self.ticket)) as archive:
            self.assertIn("REVIEW_SCHEMA.json", archive.namelist())
            self.assertEqual(len([name for name in archive.namelist() if name.startswith("images/")]), 2)
        proposal = dict(review_id=current["review_id"], corrections=[
            dict(scene_id=first, image_sha256=originals[first]["sha256"], prompt="A misty green forest.")])
        self.assertEqual(studio_review.corrections(self.projects, self.folder, self.state, self.ticket, proposal),
                         {first: "A misty green forest."})
        self.projects.request_scenes(self.folder, self.state, {first: "A misty green forest."})

        def fail(workflow, prompt, seed, job, checkpoint):
            self.assertIsNone(job)
            checkpoint("job-1", "Illustration queued")
            raise ConnectionError("Local endpoint interrupted")

        self.projects.comfy.generate = Mock(side_effect=fail)
        with self.assertRaises(ConnectionError):
            self.projects.images(self.folder, self.state, Event(), self.runtime())
        self.assertEqual(load(self.folder / "project_state.json")["jobs"][first]["id"], "job-1")
        _, self.state = self.projects.get(self.ident)
        self.projects.comfy.generate = Mock(return_value=(picture("gold"), "job-1"))
        self.projects.images(self.folder, self.state, Event(), self.runtime())
        self.assertEqual(self.projects.comfy.generate.call_args.args[3], "job-1")
        self.assertEqual(self.projects.selected(self.state, second), originals[second])
        self.assertNotEqual(self.projects.selected(self.state, first), originals[first])
        with self.assertRaisesRegex(ValueError, "stale"):
            studio_review.corrections(self.projects, self.folder, self.state, self.ticket, proposal)
        self.projects.select(self.folder, self.state, first, originals[first])
        self.assertEqual(self.projects.selected(self.state, first), originals[first])
        self.projects.comfy.generate.reset_mock()
        self.assertTrue(self.projects.images(self.folder, self.state, Event(), self.runtime()))
        self.projects.comfy.generate.assert_not_called()

    def test_invalid_import_never_starts_job(self):
        app = create_app(self.projects)
        with app.test_client() as browser:
            response = browser.get("/new")
            token = re.search(rb'name="token" value="([^"]+)', response.data)[1].decode()
            with patch.object(self.projects, "start") as start:
                rejected = browser.post("/new", data={"token": token, "ticket": '{"schema_version":"v2"}',
                                                       "outputs": "fast", "action": "start"})
                self.assertEqual(rejected.status_code, 400)
                self.assertIn(b"schema_version", rejected.data)
                start.assert_not_called()
            self.assertEqual(browser.post("/new", data={"ticket": self.text}).status_code, 403)

    def test_open_project_launches_the_gui_with_the_saved_path(self):
        editor_folder = self.projects.root / "OpenShot Video Editor"
        editor_folder.mkdir()
        self.projects.openshot = editor_folder / "openshot-qt-cmd.exe"
        editor = editor_folder / "openshot-qt.exe"
        editor.touch()
        project = self.folder / "Saved lesson.osp"
        project.touch()
        self.state["results"]["native"] = {"file": project.name}
        self.projects.save(self.folder, self.state)
        with create_app(self.projects).test_client() as browser:
            token = re.search(rb'name="token" value="([^"]+)', browser.get("/new").data)[1].decode()
            route = f"/project/{self.ident}/action"
            form = {"token": token, "action": "open_project"}
            with patch("easylang_studio.subprocess.Popen") as launch:
                self.assertEqual(browser.post(route, data=form).status_code, 303)
                launch.assert_called_once_with([str(editor), str(project)], cwd=editor_folder)
                self.projects.openshot = editor_folder / "missing" / "openshot-qt-cmd.exe"
                launch.reset_mock()
                response = browser.post(route, data=form, follow_redirects=True)
                self.assertIn(b"Set --openshot", response.data)
                launch.assert_not_called()

    def test_native_only_never_calls_fast_or_export(self):
        ident = self.projects.create(self.text, ["native"])
        self.projects.narration = Mock(return_value=True)
        self.projects.align = Mock(return_value=True)
        self.projects.images = Mock(return_value=True)
        self.projects.timeline = Mock(return_value=True)
        self.projects.output = Mock(return_value=False)
        self.projects.export = Mock()
        self.projects.start(ident)
        self.projects.worker.shutdown()
        self.assertEqual(self.projects.output.call_args.args[3], "native")
        self.projects.export.assert_not_called()
        self.assertEqual(self.projects.get(ident)[1]["status"], "completed")

    def test_partial_output_is_visible_and_resumable(self):
        ident = self.projects.create(self.text, ["fast", "native"])
        self.projects.narration = Mock(return_value=True)
        self.projects.align = Mock(return_value=True)
        self.projects.images = Mock(return_value=True)
        self.projects.timeline = Mock(return_value=True)

        def output(folder, state, ticket, target, **options):
            if target == "native":
                raise RuntimeError("Native command failure")
            state["results"]["fast"] = {"file": "test.mp4"}
            return False

        self.projects.output = output
        self.projects.start(ident)
        self.projects.worker.shutdown()
        _, state = self.projects.get(ident)
        self.assertEqual(state["status"], "failed")
        self.assertEqual(state["stages"]["fast"]["status"], "completed")
        self.assertEqual(state["stages"]["native"]["status"], "failed")
        self.assertIn("fast", state["results"])

    def test_portrait_caption_fits_and_cut_keeps_spoken_ids(self):
        from slideshow_presentation_experiment.render import caption_box
        style = media.caption_style({"width": 1080}, media.CAPTIONS)
        translation = ("Early on Saturday morning, I get up and head into the forest, where the tall trees "
                       "and the calm path make the walk feel easy and familiar.")
        box, lines = caption_box({"text": self.ticket["segments"][0]["text"], "translation": translation}, style)
        self.assertLessEqual(box.width, style["max_width"])
        self.assertEqual(" ".join(lines[1]), translation)

        self.projects.change_cut(self.folder, self.state, self.ticket, "v02", "s03")
        resolved = self.projects.visual_ticket(self.ticket, self.state)
        self.assertEqual(resolved["visuals"][0]["through_segment"], "s02")
        self.assertEqual(resolved["visuals"][1]["from_segment"], "s03")
        self.assertEqual(resolved["segments"], self.ticket["segments"])
        self.assertEqual(self.projects.ticket(self.folder, self.state), self.ticket)

    def test_reopen_invalidates_a_missing_completed_export(self):
        output = self.folder / "render.mp4"
        output.write_bytes(b"completed-render")
        self.state.update(status="completed", run_id="finished")
        self.state["results"]["fast"] = media.record(self.folder, output)
        self.projects.save(self.folder, self.state)
        self.projects.close()
        output.unlink()
        self.projects = Projects(self.projects.root)
        _, reopened = self.projects.get(self.ident)
        self.assertEqual(reopened["status"], "failed")
        self.assertEqual(reopened["stages"]["fast"]["status"], "failed")
        self.assertTrue(reopened["error"]["retryable"])
