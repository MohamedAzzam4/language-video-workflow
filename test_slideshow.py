import io
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image

import slideshow
import visual_assets as assets


class Slideshow(unittest.TestCase):
    def test_fade_then_crossfade_preserves_middle_scene_and_audio(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            ticket = assets.load(Path("pilots/nature.json"))
            ticket["segments"] = ticket["segments"][:9]
            ticket["visuals"] = ticket["visuals"][:3]
            for color, scene in zip(("red", "lime", "blue"), ticket["visuals"]):
                photo = folder / f"{color}.png"
                Image.new("RGB", (960, 540), color).save(photo)
                assets.import_image(folder / "library.json", photo,
                                    dict(asset_id=color, description=scene["description"], tags=[],
                                         style=ticket["visual_style"], source="local", source_url="",
                                         license="test fixture", attribution="test"))
            output = folder / "render"
            video = slideshow.render(ticket, output, demo=True, library=folder / "library.json",
                                     width=640, height=360, font_size=24)
            timeline = assets.load(output / "timeline.json")
            slideshow.check_frames(video, timeline["frame_count"])
            frame = subprocess.check_output(["ffmpeg", "-v", "error", "-ss", "6", "-i", str(video),
                                             "-frames:v", "1", "-c:v", "png", "-f", "image2pipe", "-"])
            with Image.open(io.BytesIO(frame)) as image:
                r, g, b = image.getpixel((320, 80))
                self.assertGreater(g, max(r, b) + 100)
            with patch.object(slideshow, "encode", side_effect=AssertionError("Repeated completed render")):
                self.assertEqual(video, slideshow.render(ticket, output, demo=True, library=folder / "library.json",
                                                         width=640, height=360, font_size=24))
            (output / timeline["visual_track"][1]["image"]).unlink()
            with self.assertRaisesRegex(ValueError, "selected image is missing"):
                slideshow.render(ticket, output, resolved=True, width=640, height=360)

