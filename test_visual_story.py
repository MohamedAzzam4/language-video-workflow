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

    def test_english_and_spanish_tickets_preserve_original_text(self):
        ticket = json.loads(Path("pilots/garden-es.json").read_text(encoding="utf-8-sig"))
        visual_story.validate(ticket)
        self.assertIn("está", visual_story.speech_story(ticket)["turns"][-1]["text"])
        ticket.update(language="en-US", level="C2")
        ticket["segments"][-1]["text"] = "The soil’s dry, so I’ll water the lavender."
        visual_story.validate(ticket)
        self.assertIn("soil’s", visual_story.speech_story(ticket)["turns"][-1]["text"])
