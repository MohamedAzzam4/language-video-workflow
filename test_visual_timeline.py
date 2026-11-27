from pathlib import Path
import unittest

import visual_assets
from visual_timeline import compile_timeline


class Timeline(unittest.TestCase):
    def test_audio_master_and_gaps(self):
        ticket = visual_assets.load(Path("pilots/nature.json"))
        timings = [dict(id=s["id"], start_sample=i * 24001 + 123, end_sample=i * 24001 + 16000, words=[])
                   for i, s in enumerate(ticket["segments"])]
        alignment = dict(sample_rate=24000, samples=19 * 24000 + 8, segments=timings, wav_sha256="audio")
        selection = {v["id"]: dict(file=v["id"], sha256=v["id"]) for v in ticket["visuals"]}
        timeline = compile_timeline(ticket, alignment, selection)
        track = timeline["visual_track"]
        self.assertEqual(track[0]["start_frame"], 0)
        self.assertEqual(track[-1]["end_frame"], 571)
        self.assertEqual(track[0]["end_frame"], timeline["caption_track"][3]["start_frame"])
        self.assertTrue(all(a["end_frame"] == b["start_frame"] for a, b in zip(track, track[1:])))
        self.assertEqual(timeline, compile_timeline(ticket, alignment, selection))
