"""Drive the local Studio through visual review, imported audio and playback."""

import argparse
from pathlib import Path

from playwright.sync_api import sync_playwright


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument("ticket", type=Path)
    parser.add_argument("audio", type=Path)
    parser.add_argument("evidence", type=Path)
    args = parser.parse_args()
    args.evidence.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 1060})
        errors, statuses = [], []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("response", lambda response: statuses.append(response.status) if response.request.method == "POST" else None)
        page.goto(args.url)
        page.wait_for_load_state("networkidle")
        page.get_by_label("Renderer").select_option("slideshow")
        assert "visual_story_v1" in page.locator("#prompt").input_value()
        page.locator("#ticket").fill(args.ticket.read_text(encoding="utf-8-sig"))
        page.get_by_role("button", name="Validate ticket").click()
        page.get_by_text("Ticket is valid.").wait_for()
        page.locator('input[name="audio"]').set_input_files(args.audio)
        page.get_by_role("button", name="Review images").click()
        candidate = page.locator(".candidate img").first
        candidate.scroll_into_view_if_needed()
        page.wait_for_function("document.querySelector('.candidate img').naturalWidth > 0")
        page.locator(".review").scroll_into_view_if_needed()
        page.screenshot(path=args.evidence / "studio-review.png")
        page.locator('select[name="motion-v01"]').select_option("static")
        page.get_by_text("Highlight aligned words").check()
        page.locator("#render-button").click()
        try:
            page.locator("video").wait_for(timeout=150000)
            page.wait_for_function("document.querySelector('video')?.readyState >= 1")
        except Exception:
            print("POST status:", statuses, "browser errors:", errors)
            print(page.locator("body").inner_text()[-1800:])
            raise
        page.locator("video").evaluate("video => { video.muted = true; video.currentTime = 4; return video.play(); }")
        page.wait_for_function("document.querySelector('video')?.currentTime > 4.3")
        page.locator("video").evaluate("video => video.pause()")
        page.locator("#result").scroll_into_view_if_needed()
        page.screenshot(path=args.evidence / "studio-playback.png")
        assert page.get_by_role("link", name="Image credits").is_visible()
        assert page.get_by_role("link", name="Original recording").is_visible()
        assert statuses == [200, 200, 200], statuses
        assert not errors, errors
        print("Validated, previewed, generated and played the imported-audio lesson.")
        browser.close()


if __name__ == "__main__":
    main()
