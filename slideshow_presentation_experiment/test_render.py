from pathlib import Path
import unittest

from slideshow_presentation_experiment import render
import visual_assets as assets
from visual_timeline import compile_timeline


class Presentation(unittest.TestCase):
    def test_caption_box_follows_rendered_width_and_wrapping(self):
        style = assets.load(render.HERE / "caption_style.json")
        ticket = assets.load(render.HERE / "story_ticket.json")
        captions = {c["id"]: c for c in ticket["segments"]}
        short, medium, wrapped = (render.caption_box(captions[key], style) for key in ("s41", "s27", "s08"))
        self.assertLess(short[0].width, medium[0].width)
        self.assertEqual(short[0].height, medium[0].height)
        self.assertGreater(wrapped[0].height, medium[0].height)
        self.assertEqual([2, 2], list(map(len, wrapped[1])))
        self.assertLessEqual(wrapped[0].width, style["max_width"])
        self.assertEqual(short[0].getpixel((0, 0))[3], 0)

    def test_frame_schedule_uses_audio_boundaries_and_keeps_illustrations_in_gaps(self):
        ticket = {
            "seed": 42,
            "segments": [dict(id=f"s{i}", speaker="narrator", text="Hallo.", translation="Hello.") for i in range(3)],
            "visuals": [dict(id=key, from_segment=segment, motion="static", transition="cut")
                        for key, segment in (("a", "s0"), ("b", "s2"))],
        }
        alignment = dict(sample_rate=24000, samples=72001, wav_sha256="narration",
                         segments=[dict(id=f"s{i}", start_sample=start, end_sample=end, words=[])
                                   for i, (start, end) in enumerate(((4801, 24001), (24001, 50400), (55201, 69600)))])
        selected = {key: dict(file=Path(key).as_posix(), sha256=key) for key in ("a", "b")}
        timeline = compile_timeline(ticket, alignment, selected)
        runs = [(start, end, scene["id"], cue and cue["segment"])
                for start, end, scene, cue in render.schedule(timeline)]
        self.assertEqual(runs, [(0, 7, "a", None), (7, 31, "a", "s0"), (31, 63, "a", "s1"),
                                (63, 70, "a", None), (70, 87, "b", "s2"), (87, 91, "b", None)])
