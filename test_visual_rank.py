import unittest

from visual_rank import rank, rerank


class Ranking(unittest.TestCase):
    def test_semantic_order_is_optional_and_respects_source(self):
        visual = {"description": "apple"}
        source = [
            {"asset_id": "b", "source": "generated"},
            {"asset_id": "a", "source": "generated"},
        ]
        def scorer(description, candidates):
            self.assertEqual(description, "apple")
            return {"b": 0.36, "a": 0.27}
        self.assertEqual(rerank(visual, source, [], scorer, 2)[0]["asset_id"], "b")
        source[0]["source"] = "pexels"
        self.assertEqual(rerank(visual, source, [], scorer, 2), [])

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
