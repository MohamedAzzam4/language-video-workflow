"""Exercise a byte-range resume without depending on the Hub."""

from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from download import parallel_fetch


class DownloadTest(unittest.TestCase):
    def test_contiguous_prefix_is_preserved(self):
        with tempfile.TemporaryDirectory() as folder, patch("download.urlopen") as open_url:
            staging = Path(folder) / "weight.safetensors.part"
            staging.write_bytes(b"abc")
            response = open_url.return_value.__enter__.return_value
            response.status = 206
            response.headers = {"Content-Range": "bytes 3-5/6"}
            response.read.side_effect = [b"def", b""]
            parallel_fetch("https://example.test/weight?download=true", staging, 6, 2)
            self.assertEqual(staging.read_bytes(), b"abcdef")
            self.assertEqual(open_url.call_args.args[0].headers["Range"], "bytes=3-5")


if __name__ == "__main__":
    unittest.main()
