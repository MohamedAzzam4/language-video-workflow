"""Load UI templates in the actual Comfy frontend and compare converted API graphs."""

import argparse
from pathlib import Path

from playwright.sync_api import sync_playwright

from workflows import ROOT, read_json


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--url", default="http://127.0.0.1:8189")
    cli.add_argument("model", nargs="+")
    args = cli.parse_args()
    log = ROOT / "logs"
    log.mkdir(exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page(viewport={"width": 1600, "height": 900})
        page.route("**/*", lambda route: route.continue_()
                   if route.request.url.startswith(args.url.rstrip("/") + "/") else route.abort())
        page.goto(args.url)
        page.wait_for_load_state("networkidle")
        for model in args.model:
            workflow = read_json(ROOT / ("BEST_WORKFLOW.json" if model == "BEST" else f"workflows/{model}.json"))
            actual = page.evaluate("""async workflow => {
                const {app} = await import('/scripts/app.js');
                await app.loadGraphData(workflow);
                const prompt = await app.graphToPrompt();
                return prompt.output;
            }""", workflow)
            expected = read_json(ROOT / ("BEST_API_WORKFLOW.json" if model == "BEST" else f"workflows/{model}_api.json"))
            for node, definition in expected.items():
                assert actual[node]["class_type"] == definition["class_type"], (model, node)
                for key, value in definition["inputs"].items():
                    assert actual[node]["inputs"][key] == value, (model, node, key, actual[node]["inputs"].get(key), value)
            print(f"{model}: canvas imported and reproduced every API node and input.", flush=True)
            page.screenshot(path=log / f"import-{model}.png")
        browser.close()


if __name__ == "__main__":
    main()
