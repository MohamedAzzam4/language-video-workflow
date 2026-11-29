import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import wave

from native_video_editor_experiment.adapter import digest, project_commands, verify_narration, wait_for_export


class AdapterTest(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.media = self.root / "source"
        self.media.write_bytes(b"existing asset")
        self.hash = digest(self.media)
        self.segment = {"id": "s1", "text": "Guten Morgen", "translation": "Good morning"}
        self.ticket = {"visuals": [{"id": "v1"}], "segments": [self.segment]}
        self.timeline = {
            "fps": 30, "frame_count": 30,
            "audio": {"start_sample": 0, "end_sample": 24_000, "sample_rate": 24_000,
                      "file": "source", "sha256": self.hash},
            "visual_track": [
                {"id": "v1", "image": "source", "sha256": self.hash, "motion": "static",
                 "transition": "cut", "start_frame": 0, "end_frame": 30},
            ],
            "caption_track": [dict(self.segment, segment="s1", start_frame=1, end_frame=14)],
        }

    def commands(self):
        return project_commands(self.ticket, self.timeline, self.root, self.root,
                                [1, 2, 3, 4], 24, 1080, 1920)

    def test_resampling_uses_frame_boundaries_and_preserves_audio(self):
        operations, captions, layers = self.commands()
        self.assertEqual(operations[0]["params"], {"width": 1080, "height": 1920, "fps_num": 24})
        self.assertEqual(operations[2]["params"]["end"], 1.0)
        self.assertEqual(captions, [(1 / 24, 11 / 24, "Guten Morgen", "Good morning")])
        self.assertEqual(layers, (3, 4))

    def test_different_source_bytes_are_rejected(self):
        self.media.write_bytes(b"replacement asset")
        with self.assertRaisesRegex(ValueError, "hash mismatch"):
            self.commands()

    def test_incomplete_visual_track_is_rejected(self):
        self.timeline["visual_track"][0]["end_frame"] = 29
        with self.assertRaisesRegex(ValueError, "entire narration"):
            self.commands()

    def saved_project(self, media, start=0, end=1):
        def curve(value):
            return {"Points": [{"co": {"X": 1, "Y": value}}]}

        clip = {
            "layer": 1, "file_id": "master", "position": 0, "start": start, "end": end,
            "volume": curve(1), "has_audio": curve(-1), "has_video": curve(0),
            "reader": {"path": media}, "effects": [],
        }
        return {"layers": [{"number": 1, "label": "Narration", "lock": True}],
                "clips": [clip], "files": [{"id": "master", "path": media}],
                "fps": {"num": 30, "den": 1}}

    def test_export_rejects_timing_changes(self):
        project = self.root / "saved.osp"
        data = self.saved_project("source")
        project.write_text(json.dumps(data), encoding="utf-8")
        verify_narration(project, self.timeline)
        data["clips"][0]["position"] = 0.04
        project.write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "timing changed"):
            verify_narration(project, self.timeline)


    def test_export_accepts_final_frame_padding_at_wav_eof_only(self):
        audio = self.root / "source.wav"
        with wave.open(str(audio), "wb") as stream:
            stream.setparams((1, 2, 24_000, 0, "NONE", "not compressed"))
            stream.writeframes(bytes(2 * 23_900))
        self.timeline["audio"].update(end_sample=23_900, sha256=digest(audio))
        project = self.root / "saved.osp"
        project.write_text(json.dumps(self.saved_project(audio.name)), encoding="utf-8")
        verify_narration(project, self.timeline)
        self.timeline["audio"]["end_sample"] = 23_899
        with self.assertRaisesRegex(ValueError, "timing changed"):
            verify_narration(project, self.timeline)


    def test_export_resumes_same_job_after_windows_status_file_lock(self):
        problem = RuntimeError("[Errno 13] Permission denied: status.json")
        done = {"state": "completed"}
        with patch("native_video_editor_experiment.adapter.sleep"), \
                patch("native_video_editor_experiment.adapter.cli", side_effect=(problem, done)) as invoke:
            self.assertIs(wait_for_export("openshot-cmd", "session", "job"), done)
        self.assertEqual([call.args[1:4] for call in invoke.call_args_list],
                         [("export", "status", "job"), ("export", "status", "job")])


if __name__ == "__main__":
    unittest.main()
