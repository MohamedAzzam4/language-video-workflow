import unittest

from visual_rank import rank


class Ranking(unittest.TestCase):
    def test_action_beats_generic_setting(self):
        scene = dict(description="Hand placing apples in a supermarket shopping cart",
                     search_queries=["shopping cart apples"])
        candidates = [
            dict(asset_id="exterior", description="Generic supermarket building exterior", width=1920, height=1080),
            dict(asset_id="action", description="Hand placing apples in a shopping cart", width=1280, height=800),
            dict(asset_id="watermark", description=scene["description"], tags=["watermark"]),
        ]
        self.assertEqual(rank(scene, candidates, set(), 42)[0]["asset_id"], "action")
        self.assertNotIn("watermark", [item["asset_id"] for item in rank(scene, candidates, set(), 42)])
