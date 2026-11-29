"""Exercise the rendered Studio UI in an isolated Chromium and capture acceptance screenshots."""

import argparse
import base64
import json
from pathlib import Path
from threading import Event, Thread
from time import monotonic, sleep
from unittest.mock import Mock, patch
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright
from werkzeug.serving import make_server

from easylang_studio import create_app
import lesson
from pilots.studio_integration import seed
from studio_contract import ROOT
from studio_production import Projects
from visual_assets import load


def wait(projects, ident, expected):
    until = monotonic() + 180
    while ident in projects.jobs and monotonic() < until:
        sleep(0.25)
    _, state = projects.get(ident)
    assert state["status"] == expected, state.get("error")
    return state


def capture(page, path):
    page.evaluate("document.fonts.ready")
    assert page.evaluate("document.documentElement.scrollWidth === innerWidth"), path
    page.screenshot(path=path, animations="disabled")


def review_flow(page, base, projects, source, evidence):
    ident = seed(projects, source, "nature", ["fast"], review=True)
    projects.start(ident)
    first = wait(projects, ident, "waiting_for_review")
    page.goto(f"{base}/project/{ident}")
    expect(page.get_by_text("Waiting for review", exact=True)).to_have_count(2)
    capture(page, evidence / "review-1280x720.png")
    page.get_by_role("link", name="Review illustrations").click()
    expect(page.get_by_role("heading", name="Scenes")).to_be_visible()
    capture(page, evidence / "assets-1280x720.png")
    with page.expect_download() as downloaded:
        page.get_by_role("link", name="Export review package").click()
    package = evidence / "visual-review.zip"
    downloaded.value.save_as(package)
    with ZipFile(package) as archive:
        content = json.loads(archive.read("review.json"))
    edit = {"review_id": content["review_id"], "corrections": [
        {"scene_id": scene["scene_id"], "image_sha256": scene["image_sha256"],
         "prompt": ("Warm painted storybook art. A young woman wearing a green backpack walks on a misty "
                    "forest trail. Tall trees, muted forest greens and clear open foreground, no lettering.")}
        for scene in content["scenes"]]}
    corrections = evidence / "review-corrections.json"
    corrections.write_text(json.dumps(edit), encoding="utf-8")
    page.get_by_text("Import review corrections", exact=True).click()
    page.get_by_label("Correction JSON").set_input_files(corrections)
    page.get_by_role("button", name="Preview corrections").click()
    page.get_by_role("checkbox", name="v01", exact=False).check()
    page.get_by_role("button", name="Regenerate selected scenes").click()
    expect(page.locator("#current-stage")).to_have_text("Illustrations", timeout=35000)
    expect(page.locator("#units")).to_contain_text("0 / 2")
    expect(page.locator("#operation")).to_contain_text("Generating illustration")
    capture(page, evidence / "progress-1280x720.png")
    # Opening another tab and reloading must leave the job and its counters intact.
    running_id = projects.get(ident)[1]["run_id"]
    page.get_by_role("link", name="Assets & review").click()
    page.get_by_role("link", name="Production", exact=True).click()
    assert projects.get(ident)[1]["run_id"] == running_id
    wait(projects, ident, "waiting_for_review")
    page.reload()
    expect(page.get_by_text("Waiting for review", exact=True)).to_have_count(2)
    _, regenerated = projects.get(ident)
    first_image = projects.selected(first, "v01")
    changed_image = projects.selected(regenerated, "v01")
    assert changed_image["source"] == "comfy" and changed_image["job_id"]
    assert changed_image["sha256"] != first_image["sha256"]
    assert projects.selected(first, "v02") == projects.selected(regenerated, "v02")
    assert first["audio"] == regenerated["audio"]
    page.get_by_role("link", name="Review illustrations").click()
    page.get_by_text("Import review corrections", exact=True).click()
    page.get_by_label("Correction JSON").set_input_files(corrections)
    page.get_by_role("button", name="Preview corrections").click()
    expect(page.get_by_text("This review is stale.", exact=False)).to_be_visible()
    page.get_by_text("Replace or restore illustration", exact=True).click()
    page.get_by_label("Saved version").select_option("0")
    page.get_by_role("button", name="Restore selection").click()
    assert projects.selected(projects.get(ident)[1], "v01") == first_image
    page.get_by_label("Translation 1").fill(
        "Early on Saturday morning, I get up and head into the forest, where the tall trees "
        "and the calm path make the walk feel easy and familiar.")
    page.get_by_role("button", name="Save translations").click()
    expect(page.get_by_text("Translation saved.", exact=True)).to_be_visible()
    page.set_viewport_size({"width": 1920, "height": 1080})
    capture(page, evidence / "long-caption-1920x1080.png")
    page.get_by_role("button", name="Finish review").click()
    last = wait(projects, ident, "completed")
    assert set(last["results"]) == {"fast"}
    assert last["audio"] == first["audio"]
    assert last["stages"]["images"]["cache_hits"] == 2
    page.reload()
    page.get_by_role("link", name="Open outputs").click()
    expect(page.get_by_role("heading", name="Deliverables")).to_be_visible()
    capture(page, evidence / "fast-output-1920x1080.png")
    print("Local ComfyUI job:", changed_image["job_id"], "image", changed_image["sha256"])
    print("Review project:", ident)


def import_failure_flow(page, base, evidence):
    page.goto(f"{base}/new")
    page.get_by_label("Paste JSON").fill('{"schema_version":"unknown"}')
    page.get_by_role("button", name="Start production").click()
    expect(page.get_by_role("alert")).to_contain_text("schema_version")
    expect(page.get_by_label("Paste JSON")).to_have_value('{"schema_version":"unknown"}')
    ticket = load(ROOT / "studio_examples/nature.json")
    ticket["title"] = "A Quiet Morning in the Forest — German Listening Practice"
    page.get_by_label("Paste JSON").fill(json.dumps(ticket, ensure_ascii=False))
    page.get_by_role("button", name="Validate ticket").click()
    expect(page.get_by_role("status")).to_contain_text("2 scenes")
    capture(page, evidence / "new-project-1280x720.png")
    page.get_by_role("button", name="Start production").click()
    expect(page.get_by_role("alert")).to_contain_text("Live narration requires", timeout=20000)
    expect(page.locator("#technical")).not_to_have_attribute("open", "")
    capture(page, evidence / "failure-1280x720.png")
    page.get_by_text("Technical details", exact=True).click()
    page.get_by_role("button", name="Copy diagnostics").click()
    expect(page.locator("#copy-result")).to_contain_text("Copied.")
    assert "Live narration requires configured TTS routes" in page.evaluate("navigator.clipboard.readText()")
    page.reload()
    expect(page.get_by_role("alert")).to_contain_text("Live narration requires")
    page.set_viewport_size({"width": 390, "height": 844})
    page.keyboard.press("Tab")
    expect(page.get_by_role("link", name="Skip to content")).to_be_focused()
    capture(page, evidence / "keyboard-390x844.png")


def tts_status_flow(page, base, projects, evidence):
    release = Event()
    response = {"data": base64.b64encode(lesson.tone_wav("martin")).decode()}

    def submit(*args, **kwargs):
        assert release.wait(25)
        return response

    projects.routes = Mock(reserve=Mock(return_value="test-key-never-sent"))
    text = (ROOT / "studio_examples/nature.json").read_text(encoding="utf-8")
    ident = projects.create(text, ["fast"])
    with patch.object(lesson, "gemini", side_effect=submit) as mocked:
        projects.start(ident)
        try:
            page.goto(f"{base}/project/{ident}")
            expect(page.locator("#current-stage")).to_have_text("Narration")
            expect(page.locator("#progress")).to_be_visible()
            assert page.locator("#progress").get_attribute("value") is None
            expect(page.locator("#elapsed")).to_contain_text("Elapsed")
            capture(page, evidence / "tts-indeterminate-1920x1080.png")
            page.get_by_role("button", name="Stop after current work").click()
            expect(page.get_by_text("Stopping at the next safe boundary…")).to_be_visible()
        finally:
            release.set()
        saved = wait(projects, ident, "cancelled")
        assert saved["audio"]["source"] == "tts" and mocked.call_count == 1
    projects.routes = None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--comfy-port", type=int, default=8191)
    parser.add_argument("--completed-app", help="URL of an isolated app serving the completed fixtures")
    args = parser.parse_args()
    args.evidence.mkdir(parents=True, exist_ok=True)
    projects = Projects(args.root, port=args.comfy_port)
    app = create_app(projects)
    server = make_server("127.0.0.1", 0, app, threaded=True)
    worker = Thread(target=server.serve_forever, daemon=True)
    worker.start()
    base = f"http://127.0.0.1:{server.server_port}"
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            context = browser.new_context(viewport={"width": 1280, "height": 720},
                                          permissions=["clipboard-read", "clipboard-write"])
            page = context.new_page()
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(base)
            expect(page.get_by_role("heading", name="Projects", exact=True)).to_be_visible()
            capture(page, args.evidence / "projects-1280x720.png")
            import_failure_flow(page, base, args.evidence)
            page.set_viewport_size({"width": 1280, "height": 720})
            review_flow(page, base, projects, args.source, args.evidence)
            if args.completed_app:
                page.goto(args.completed_app)
                capture(page, args.evidence / "projects-1920x1080.png")
                page.get_by_role("link", name="Warum denken wir zu viel nach?").click()
                capture(page, args.evidence / "both-outputs-1920x1080.png")
                page.get_by_role("link", name="All projects").click()
                page.get_by_role("link", name="Ein Tag in der Natur").click()
                expect(page.get_by_role("button", name="Open in OpenShot")).to_be_visible()
                expect(page.get_by_role("link", name="Open video")).to_have_count(0)
                capture(page, args.evidence / "native-only-1920x1080.png")
            skip = seed(projects, args.source, "nature", ["fast"], review=True)
            projects.start(skip)
            wait(projects, skip, "waiting_for_review")
            page.goto(f"{base}/project/{skip}")
            page.get_by_role("button", name="Skip review").click()
            assert wait(projects, skip, "completed")["stages"]["review"]["status"] == "skipped"
            tts_status_flow(page, base, projects, args.evidence)
            page.goto(f"{base}/settings")
            expect(page.get_by_role("heading", name="Dependencies")).to_be_visible()
            assert not errors, errors
            browser.close()
    finally:
        server.shutdown()
        projects.close()


if __name__ == "__main__":
    main()
