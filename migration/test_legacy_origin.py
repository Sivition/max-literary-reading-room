"""Check that the Telegram candidate reads saved data from its existing origin."""

import functools
import http.server
import json
import shutil
import subprocess
import tempfile
import threading
from pathlib import Path

from playwright.sync_api import expect, sync_playwright
from runtime_fixture import HUB, LABEL, connect


ROOT = Path(__file__).resolve().parents[1]


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def verify(browser, base):
    context = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    remote_asset = connect(context)
    context.route("https://telegram.org/**", lambda route: route.abort())
    context.route(base + "old-reader-test", lambda route: route.fulfill(
        content_type="text/html", body="<!doctype html><title>Old reader origin test</title>"))
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(base + "old-reader-test")
    saved = {"chekhov-saved": "[225]", "chekhov-font-size": "24", "chekhov-last-book": "225",
             "chekhov-progress-225": "350"}
    page.evaluate("entries => Object.entries(entries).forEach(([key,value]) => localStorage.setItem(key,value))", saved)

    page.goto(base + "?book=225")
    expect(page.locator("#readerTitle")).to_have_text("Жалобная книга")
    expect(page.locator("#bookmarkButton")).to_have_text("♥")
    expect(page.locator("#markRead")).to_have_text(LABEL)
    expect(page.locator("html")).to_have_attribute("data-reader-release", remote_asset)
    expect(page.locator("#readerBody")).to_have_css("font-size", "24px")
    page.wait_for_function('document.querySelector("#reader").scrollTop === 350')
    assert page.evaluate("ReaderPlatform.platform") == "telegram"
    assert page.evaluate("new URL(ReaderPlatform.bookLink(225)).hostname") == "chekhov-reading-room.melodicmandrill16.chatgpt.site"
    assert page.evaluate("localStorage.getItem('chekhov-saved')") == saved["chekhov-saved"]
    assert page.locator(".preview-notice").count() == 0
    expect(page.locator("#offlineStatus")).to_contain_text("сохранён на устройстве")
    page.wait_for_function("!!navigator.serviceWorker.controller")
    context.unroute(HUB + "**")
    context.set_offline(True)
    page.reload(wait_until="domcontentloaded")
    expect(page.locator("#readerTitle")).to_have_text("Жалобная книга")
    expect(page.locator("#bookmarkButton")).to_have_text("♥")
    expect(page.locator("html")).to_have_attribute("data-reader-release", "local")
    context.set_offline(False)

    page.goto(base + "?tgWebAppStartParam=section_audio")
    expect(page.locator(".audio-card a")).to_have_count(4)
    assert {link.removeprefix("https://t.me/chehov_books/") for link in
            page.locator(".audio-card a").evaluate_all("links => links.map(link => link.href)")} == {"13", "22", "25", "28"}
    assert not errors, errors
    context.close()


def main():
    with tempfile.TemporaryDirectory() as work:
        output = Path(work) / "site"
        subprocess.run(["node", str(ROOT / "migration/build-preview.mjs"), "--legacy-dir", str(output)], check=True)
        source = ROOT / "docs/data/catalog.json"
        assert (output / "data/catalog.json").read_bytes() == source.read_bytes()
        for book in json.loads(source.read_text(encoding="utf-8")):
            if book["available"]:
                path = Path(book["textPath"])
                assert (output / path).read_bytes() == (ROOT / "docs" / path).read_bytes(), path
        handler = functools.partial(Quiet, directory=str(output))
        with http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
            worker = threading.Thread(target=server.serve_forever, daemon=True)
            worker.start()
            try:
                with sync_playwright() as playwright:
                    chrome = shutil.which("google-chrome") or shutil.which("chromium")
                    browser = playwright.chromium.launch(executable_path=chrome)
                    verify(browser, f"http://127.0.0.1:{server.server_port}/")
                    browser.close()
            finally:
                server.shutdown()
                worker.join()
    print("Existing Telegram origin: catalog/text bytes, old bookmark, font, scroll position, cached reading and audio links passed")


if __name__ == "__main__":
    main()
