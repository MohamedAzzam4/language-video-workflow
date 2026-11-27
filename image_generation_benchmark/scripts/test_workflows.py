"""Check prompt counts, graph structure and canvas/API link correspondence."""

import unittest

from export_workflows import PORTS
from workflows import MODELS, canvas, graph, jobs, prompt_for


class Workflows(unittest.TestCase):
    def test_rounds(self):
        model_ids = list(MODELS)
        self.assertEqual(len(list(jobs(1, model_ids, 1024, "flat"))), len(model_ids) * 12)
        self.assertEqual(len(list(jobs(2, model_ids[:2], 1024, "flat"))), 48)
        self.assertEqual(len(list(jobs(3, model_ids[:1], 1024, "flat"))), 9)
        run = list(jobs(4, model_ids[:1], 1024, "flat"))
        self.assertEqual(len({prompt_for(job) for job in run}), 20)
        self.assertEqual(len({job["seed"] for job in run}), 20)

    def test_ui_template_reproduces_api_links(self):
        info = {name: dict(input_order={"required": inp.split()}, input={},
                           output=out.split(), output_name=out.split())
                for name, (inp, out) in PORTS.items()}
        for model, settings in MODELS.items():
            job = next(jobs(1, [model], 1024, "flat"))
            api, positions = graph(settings, prompt_for(job), 768, 432, 58231)
            ui = canvas(api, positions, info)
            self.assertEqual(ui["nodes"][-1]["type"], "SaveImage")
            for link, upstream, slot, dest, dest_slot, kind in ui["links"]:
                node_input = ui["nodes"][dest - 1]["inputs"][dest_slot]
                self.assertEqual(node_input["link"], link)
                self.assertEqual(api[str(dest)]["inputs"][node_input["name"]], [str(upstream), slot])
                self.assertEqual(ui["nodes"][upstream - 1]["outputs"][slot]["type"], kind)


if __name__ == "__main__":
    unittest.main()
