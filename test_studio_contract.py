import copy
from pathlib import Path
import unittest

import studio_contract


class MasterContractTests(unittest.TestCase):
    def setUp(self):
        self.ticket = studio_contract.read(
            Path("studio_examples/nature.json").read_text(encoding="utf-8"))

    def test_examples_and_portable_schema(self):
        from jsonschema import Draft202012Validator
        import visual_assets
        Draft202012Validator.check_schema(visual_assets.load(studio_contract.SCHEMA))
        for path in Path("studio_examples").glob("*.json"):
            studio_contract.read(path.read_text(encoding="utf-8"))

    def test_malformed_unknown_duplicate_and_gap(self):
        for text in ("{", '{"schema_version":"v2"}', '{"segments":[],"segments":[]}'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                studio_contract.read(text)
        for change in (
            lambda ticket: ticket.update(shell="ffmpeg"),
            lambda ticket: ticket["segments"][1].update(id=ticket["segments"][0]["id"]),
            lambda ticket: ticket["visuals"][0].update(through_segment="missing"),
            lambda ticket: ticket["visuals"][1].update(reuse="v02"),
            lambda ticket: ticket["visuals"][0].update(start_ms=100),
        ):
            broken = copy.deepcopy(self.ticket)
            change(broken)
            with self.assertRaises(ValueError):
                studio_contract.validate(broken)
