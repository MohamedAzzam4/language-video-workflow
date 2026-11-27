import io
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError

from PIL import Image

import visual_assets as assets


class Sources(unittest.TestCase):
    def test_missing_credentials_and_network_errors(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(ValueError, "PEXELS_API_KEY"):
                assets.search("pexels", "apples", 10, Path(folder), {})
        url = "https://pixabay.com/api/?key=secret-fixture"
        for error, text in [(HTTPError(url, 429, "rate limit", {"Retry-After": "60"}, None), "HTTP 429"),
                            (URLError("private detail"), "network request failed")]:
            with patch("visual_assets.build_opener") as opener:
                opener.return_value.open.side_effect = error
                with self.assertRaisesRegex(ValueError, text) as outcome:
                    assets.fetch(url, "pixabay")
                self.assertNotIn("secret-fixture", str(outcome.exception))

    def test_image_integrity_and_library_duplicates(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            image = folder / "test.png"
            Image.new("RGB", (960, 540), "navy").save(image)
            metadata = dict(asset_id="test", description="Blue", tags=[], source="local", source_url="",
                            style="watercolor", license="test-only", attribution="fixture")
            index = folder / "index.json"
            first = assets.import_image(index, image, metadata)
            self.assertEqual(first, assets.import_image(index, image, metadata))
            self.assertEqual(len(assets.local_assets(index)), 1)
            with self.assertRaises(OSError):
                assets.inspect_image(b"invalid")
            small = io.BytesIO()
            Image.new("RGB", (60, 60)).save(small, "PNG")
            with self.assertRaisesRegex(ValueError, "resolution"):
                assets.inspect_image(small.getvalue())

    def test_provider_contract_and_cache(self):
        fixture = {
            "pexels": b'{"photos":[{"id":1,"alt":"hand picking apples","photographer":"A","url":"https://www.pexels.com/photo/1/","src":{"large2x":"https://images.pexels.com/photos/1.jpg"},"width":1200,"height":800}]}',
            "pixabay": b'{"hits":[{"id":2,"tags":"apples, hand","user":"B","pageURL":"https://pixabay.com/photos/2/","largeImageURL":"https://pixabay.com/get/2.jpg","imageWidth":1200,"imageHeight":800}]}',
        }
        for name, response in fixture.items():
            with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, {assets.PROVIDERS[name][1]: "fixture"}):
                stats = dict(search_requests=0, search_cache_hits=0)
                with patch("visual_assets.fetch", return_value=response) as fetch:
                    result = assets.search(name, "Red Apples", 10, Path(folder), stats)
                    self.assertEqual(result[0]["source"], name)
                    self.assertTrue(result[0]["license"])
                    self.assertIn("red+apples", fetch.call_args.args[0])
                    self.assertEqual(result, assets.search(name, " red apples ", 10, Path(folder), stats))
                    fetch.assert_called_once()
                self.assertEqual(stats, dict(search_requests=1, search_cache_hits=1))
