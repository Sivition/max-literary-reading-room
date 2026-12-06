"""Serve the real release protocol with a visibly changed label for browser tests."""

import base64
import hashlib
import json
from pathlib import Path
from urllib.parse import urlsplit


HUB = "https://sivition.github.io/max-literary-reading-room/reader-runtime/"
LABEL = "Отметить прочитанным · проверка единого выпуска"
RUNTIME = Path(__file__).resolve().parents[1] / "docs/reader-runtime"


def connect(context, *, broken=False):
    current = json.loads((RUNTIME / "current.json").read_bytes())
    payload = (RUNTIME / current["asset"]).read_bytes().replace(b"\r\n", b"\n")
    payload = payload.replace('"Отметить прочитанным"'.encode(), json.dumps(LABEL, ensure_ascii=False).encode(), 1)
    integrity = "sha384-" + base64.b64encode(hashlib.sha384(payload).digest()).decode()
    release = {**current, "asset": f"reader-{hashlib.sha256(payload).hexdigest()}.js", "integrity": integrity}
    headers = {"Access-Control-Allow-Origin": "*"}

    def serve(route):
        assert "referer" not in route.request.headers
        file = urlsplit(route.request.url).path.split("/")[-1]
        if file == "current.json":
            return route.fulfill(json=release, headers=headers)
        if file == release["asset"]:
            return route.fulfill(content_type="application/javascript", headers=headers,
                                 body=payload + (b"\n/* corrupt */" if broken else b""))
        return route.abort()

    context.route(HUB + "**", serve)
    return release["asset"]
