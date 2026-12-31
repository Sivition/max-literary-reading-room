"""Build a reproducible UI-only release and per-reader overlays without deploying."""

import argparse
import hashlib
import json
import re
import subprocess
import tempfile
from html.parser import HTMLParser
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REGISTRY = json.loads((ROOT / "release/readers.json").read_text(encoding="utf-8"))
SOURCES = {
    "reader-ui.js": "docs/shared/reader-ui.js",
    "reader-ui.css": "shared/reader-ui.css",
    "reader-ui.test.cjs": "shared/reader-ui.test.cjs",
}
PROTECTED_FUNCTIONS = (
    "load", "save", "rightsConfirmed", "textAvailable", "audioLinks", "telegramFiles",
    "openLink", "downloadEdition", "changeRoute", "route",
)
CHEKHOV_SITE_CHANGES = {
    "docs/app.js", "docs/index.html", "docs/shared/reader-ui.js", "docs/shared/reader-boot.js", "docs/sw.js",
    "docs/preview/telegram/index.html", "docs/preview/telegram/sw.js", "docs/preview/telegram/app.js",
}


def sha(content):
    return hashlib.sha256(content).hexdigest()


def git(directory, *args):
    return subprocess.check_output(["git", "-C", str(directory), *args])


def compare_file(directory, base, file):
    return git(directory, "show", f"{base}:{file}").decode("utf-8")


def require(condition, message):
    if not condition:
        raise ValueError(message)


class SiteTags(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.identity = []
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag in {"a", "img", "picture", "source"} or "id" in attributes:
            self.identity.append((tag, attributes))


def guard_chekhov():
    baseline = REGISTRY["chekhov"]["baseline"]
    changed = set(git(ROOT, "diff", "--name-only", baseline, "--", "docs", "editorial",
                      ".github/workflows/chekhov-daily.yml").decode().splitlines())
    new = set(git(ROOT, "ls-files", "--others", "--exclude-standard", "--", "docs",
                  "editorial").decode().splitlines())
    for file in (changed | new) - CHEKHOV_SITE_CHANGES:
        if file.startswith("docs/doyle/") or file.startswith("editorial/doyle"):
            continue  # separate Doyle reading room, does not share Chekhov's catalog or shell
        require(re.fullmatch(r"docs/reader-runtime/(?:current\.json|reader-[a-f0-9]{64}\.js)", file),
                f"Chekhov: protected file changed: {file}")
    catalog = (ROOT / "docs/data/catalog.json").read_bytes()
    require(sha(catalog) == REGISTRY["chekhov"]["catalog_sha256"], "Chekhov: catalog bytes changed")
    books = json.loads(catalog)
    require(len(books) == 621 and sum(book["available"] for book in books) == 620,
            "Chekhov: expected 621 entries and 620 texts")
    original = compare_file(ROOT, baseline, "docs/index.html")
    require(SiteTags(original).identity == SiteTags((ROOT / "docs/index.html").read_text(encoding="utf-8")).identity,
            "Chekhov: MAX links, IDs or artwork changed")


def guard_draft(directory, data, assets):
    draft, base = data["draft"], data["baseline"]
    require(git(directory, "rev-parse", "HEAD").decode().strip() == draft,
            f"{data['repo']}: checkout must be at {draft}")
    require(not git(directory, "status", "--porcelain"), f"{data['repo']}: checkout is dirty")
    git(directory, "merge-base", "--is-ancestor", base, draft)
    changed = set(git(directory, "diff", "--name-only", base, draft).decode().splitlines())
    allowed = {"app.js", "index.html"} | {f"shared/{name}" for name in assets}
    require(changed == allowed, f"{data['repo']}: unexpected draft paths {sorted(changed - allowed)}")
    original_app = compare_file(directory, base, "app.js")
    draft_app = compare_file(directory, draft, "app.js")
    for name in PROTECTED_FUNCTIONS:
        pattern = rf"^(?:async )?function {name}\(.*$"
        old, revised = re.findall(pattern, original_app, re.M), re.findall(pattern, draft_app, re.M)
        require(len(old) == 1 and old == revised, f"{data['repo']}: changed {name}")
    old_prefix = re.findall(r"^const prefix=.*$", original_app, re.M)
    require(len(old_prefix) == 1 and old_prefix == re.findall(r"^const prefix=.*$", draft_app, re.M),
            f"{data['repo']}: storage prefix changed")
    old_html = compare_file(directory, base, "index.html")
    html = compare_file(directory, draft, "index.html")
    require(SiteTags(old_html).identity == SiteTags(html).identity and data["channel"] in html,
            f"{data['repo']}: links, IDs or artwork changed")
    for extension in ("css", "js"):
        html, replacements = re.subn(rf"shared/reader-ui\.{extension}\?v=\d+",
                                     f"shared/reader-ui.{extension}?v={REGISTRY['version']}", html)
        require(replacements == 1, f"{data['repo']}: expected one {extension} asset reference")
    require(html.index(f"shared/reader-ui.js?v={REGISTRY['version']}") < html.index("app.js?v="),
            f"{data['repo']}: shared script must precede the app")
    html, count = re.subn(r'<script src="shared/reader-ui\.js\?v=\d+" defer></script>\n'
                         r'<script src="(app\.js\?v=[a-z0-9-]+)" defer></script>',
                         rf'<script src="shared/reader-boot.js?v=1" defer data-fallback="shared/reader-ui.js?v={REGISTRY["version"]}" '
                         r'data-app="\1" data-layout="editions"></script>', html)
    require(count == 1, f"{data['repo']}: could not wire the shared loader")
    return html.encode("utf-8")


def build(drafts, destination):
    require(not destination.exists(), f"Output already exists: {destination}")
    guard_chekhov()
    assets = {name: (ROOT / file).read_bytes().replace(b"\r\n", b"\n") for name, file in SOURCES.items()}
    version = REGISTRY["version"]
    index = (ROOT / "docs/index.html").read_text(encoding="utf-8")
    worker = (ROOT / "docs/sw.js").read_text(encoding="utf-8")
    require(f'shared/reader-ui.js?v={version}"' in index and f'shared/reader-ui.js?v={version}"' in worker,
            "Chekhov: shared asset version must match HTML and offline shell")
    files = {f"shared/{name}": content for name, content in assets.items()}
    files["shared/reader-boot.js"] = (ROOT / "docs/shared/reader-boot.js").read_bytes().replace(b"\r\n", b"\n")
    current = (ROOT / "docs/reader-runtime/current.json").read_bytes()
    asset = json.loads(current)["asset"]
    require(re.fullmatch(r"reader-[a-f0-9]{64}\.js", asset), "Invalid published asset name")
    files["runtime/current.json"] = current.replace(b"\r\n", b"\n")
    files["runtime/" + asset] = (ROOT / "docs/reader-runtime" / asset).read_bytes().replace(b"\r\n", b"\n")
    for name, directory in drafts.items():
        data = REGISTRY["telegram_drafts"][name]
        files[f"overlays/{name}/index.html"] = guard_draft(directory, data, assets)
        print(f"{name}: catalogs, media, rights gates, routes and storage prefix verified")
    manifest = {
        "registry": REGISTRY,
        "sha256": {name: sha(content) for name, content in sorted(files.items())},
    }
    files["manifest.json"] = (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as temp:
        assembled = Path(temp) / "assembled"
        for name, content in files.items():
            file = assembled / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(content)
        assembled.rename(destination)
    print(f"Release {version} assembled in {destination} (UI, overlays and manifest only)")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in REGISTRY["telegram_drafts"]:
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = vars(parser.parse_args())
    destination = args.pop("out").resolve()
    build(args, destination)


if __name__ == "__main__":
    main()
