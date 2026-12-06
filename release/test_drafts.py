"""Exercise both Telegram overlays in Chromium with invented test texts."""

import argparse
import json
import shutil
import sys
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

from prepare import REGISTRY

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "migration"))
from runtime_fixture import LABEL, connect


BOOK = {
    "id": 99001, "title": "Открытый тестовый текст", "original": "Example",
    "category": "stories", "available": True, "textPath": "data/texts/99001.txt",
    "rights": {"status": "verified", "source": "Synthetic browser test"},
}
BLOCKED = {**BOOK, "id": 99002, "title": "Издание без подтверждения",
           "textPath": "data/texts/99002.txt", "rights": {"status": "unknown"}}
TEXT = "Синтетический абзац для проверки открытия текста и прокрутки.\n\n" * 45
ORIGIN = "https://reader.test/"


def test_draft(browser, author, directory, bundle):
    context = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    errors, requests = [], []

    def serve(route):
        url = urlsplit(route.request.url)
        if route.request.url == "https://telegram.org/js/telegram-web-app.js":
            return route.fulfill(content_type="application/javascript", body="window.Telegram={WebApp:{ready(){}}};")
        if url.netloc != "reader.test":
            return route.abort()
        paths = {"/": bundle / "overlays" / author / "index.html"}
        for path in ("app.js", "edition-reader.js", "styles.css"):
            paths["/" + path] = directory / path
        for path in ("reader-ui.js", "reader-ui.css", "reader-boot.js"):
            paths["/shared/" + path] = bundle / "shared" / path
        if url.path in paths and paths[url.path].is_file():
            return route.fulfill(path=paths[url.path])
        if url.path == "/data/catalog.json":
            return route.fulfill(content_type="application/json", body=json.dumps([BOOK, BLOCKED]))
        if url.path == "/" + BOOK["textPath"]:
            return route.fulfill(content_type="text/plain; charset=utf-8", body=TEXT)
        return route.fulfill(status=404, body="Unavailable in this test fixture")

    context.route("**/*", serve)
    remote_asset = connect(context)
    page = context.new_page()
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("request", lambda request: requests.append(urlsplit(request.url).path))
    page.goto(ORIGIN)
    expect(page.locator(".reader-ui-stats")).to_contain_text("0 из 2")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), author
    expect(page.locator("#channel")).to_have_attribute("href", REGISTRY["telegram_drafts"][author]["channel"])
    page.get_by_role("button", name="Случайное непрочитанное").click()
    expect(page.locator("#book-text")).to_contain_text("Синтетический абзац")
    expect(page.locator(".reader-ui-progress")).to_be_visible()
    expect(page.locator(".reader-ui-finish button")).to_have_text(LABEL)
    expect(page.locator("html")).to_have_attribute("data-reader-release", remote_asset)
    page.locator(".reader-ui-finish button").click()
    expect(page.locator("#book-details [data-reader-read-id]")).to_have_attribute("aria-pressed", "true")
    page.goto(ORIGIN + "?book=99001")
    expect(page.locator(".reader-ui-finish button")).to_have_attribute("aria-pressed", "true")
    page.locator(".reader-ui-finish button").click()
    expect(page.locator("#book-details [data-reader-read-id]")).to_have_attribute("aria-pressed", "false")
    page.goto(ORIGIN + "?book=99002")
    expect(page.locator("#book-details h2")).to_have_text(BLOCKED["title"])
    expect(page.locator("#reader-controls")).to_be_hidden()
    assert "/" + BLOCKED["textPath"] not in requests, (author, "requested an unverified text")
    assert not errors, (author, errors)
    print(f"{author}: mobile layout, channel link, stats, random selection, reading, old URLs, marks and rights gate passed")
    context.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in REGISTRY["telegram_drafts"]:
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument("--bundle", type=Path, required=True)
    args = vars(parser.parse_args())
    bundle = args.pop("bundle")
    with sync_playwright() as playwright:
        chrome = shutil.which("google-chrome") or shutil.which("chromium")
        browser = playwright.chromium.launch(executable_path=chrome)
        for author, directory in args.items():
            test_draft(browser, author, directory, bundle)
        browser.close()


if __name__ == "__main__":
    main()
