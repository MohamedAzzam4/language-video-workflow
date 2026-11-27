import copy
import json
import unittest
from pathlib import Path

import visual_story


class Tickets(unittest.TestCase):
    def test_sample_tickets_and_invalid_references(self):
        for name in ("shopping", "nature", "overthinking"):
            ticket = json.loads(Path(f"pilots/{name}.json").read_text(encoding="utf-8-sig"))
            visual_story.validate(ticket)
            for collection, field, replacement, message in [
                ("segments", "speaker", "unknown", "unknown speaker"),
                ("visuals", "from_segment", "unknown", "unknown segment"),
                ("visuals", "motion", "random", "motion"),
                ("visuals", "transition", "spin", "transition"),
                ("visuals", "start_ms", 1, "start_ms"),
                ("visuals", "reuse", "v01", "earlier visual"),
            ]:
                invalid = copy.deepcopy(ticket)
                invalid[collection][0][field] = replacement
                with self.assertRaisesRegex(ValueError, message):
                    visual_story.validate(invalid)
            with self.assertRaisesRegex(ValueError, "visual_style"):
                visual_story.validate({**ticket, "visual_style": "unknown"})
