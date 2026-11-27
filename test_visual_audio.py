import tempfile
import unittest
from pathlib import Path

import visual_assets
import visual_audio


class Audio(unittest.TestCase):
    def test_demo_alignment_cache(self):
        ticket = visual_assets.load(Path("pilots/shopping.json"))
        with tempfile.TemporaryDirectory() as folder:
            first = visual_audio.prepare(ticket, Path(folder), demo=True)
            second = visual_audio.prepare(ticket, Path(folder), demo=True)
            self.assertEqual(first, second)
            self.assertEqual(len(first["segments"]), len(ticket["segments"]))
            self.assertGreater(first["segments"][1]["start_sample"], first["segments"][0]["end_sample"])
