#!/usr/bin/env python3
"""Read-only inventory of the old public Chekhov reader. Never uses tokens."""
import hashlib
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

OLD = "https://chekhov-reading-room.melodicmandrill16.chatgpt.site/"
NEW = "https://sivition.github.io/max-literary-reading-room/"
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / ".migration-inventory"
LIMIT = 8 * 1024 * 1024
MAX_FILES = 32
HOST = urllib.parse.urlsplit(OLD).hostname

def digest(data):
    return hashlib.sha256(data).hexdigest()

def allowed(url, host):
    p = urllib.parse.urlsplit(url)
    return p.scheme == "https" and p.hostname == host and p.port in (None, 443) and not p.username and not p.password

class Redirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not allowed(newurl, urllib.parse.urlsplit(req.full_url).hostname):
            raise ValueError("Cross-origin redirect refused")
        return super().redirect_request(req, fp, code, msg, headers, newurl)

def get(url, host):
    if not allowed(url, host):
        raise ValueError("Non-allowlisted origin")
    req = urllib.request.Request(url, headers={"User-Agent":"ReaderMigrationInventory/1.0", "Accept":"*/*"})
    with urllib.request.build_opener(Redirect()).open(req, timeout=15) as response:
        data = response.read(LIMIT+1)
        if len(data)>LIMIT:
            raise ValueError("Response exceeds size limit")
        return data, response.headers.get_content_type()

class Assets(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = []
        self.images = []
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("script","img") and a.get("src"):
            self.urls.append(a["src"])
        if tag == "link" and a.get("href") and any(x in (a.get("rel") or "").lower().split() for x in ("stylesheet","icon","apple-touch-icon")):
            self.urls.append(a["href"])
        if tag == "img":
            self.images.append({"src":a.get("src",""),"alt":a.get("alt","")})

def clean_asset(value):
    if not isinstance(value,str) or not value or value.startswith(("data:","#","blob:")):
        return None
    url = urllib.parse.urljoin(OLD, value)
    if not allowed(url, HOST):
        return None
    p=urllib.parse.urlsplit(url)
    path=urllib.parse.unquote(p.path)
    if not re.fullmatch(r"/[A-Za-z0-9._/-]+", path) or ".." in path.split("/") or path.endswith("/"):
        return None
    if not re.search(r"\.(?:html?|js|css|json|jpg|jpeg|png|webp|svg|ico|woff2?)$",path,re.I):
        return None
    return urllib.parse.urlunsplit(("https",HOST,p.path,"","")),path.lstrip("/")

def catalog(data):
    a=json.loads(data)
    if not isinstance(a,list):
        raise ValueError("Catalog is not an array")
    result={}
    for b in a:
        i=b.get("id")
        if type(i) is not int or i<1 or i in result or not isinstance(b.get("title"),str):
            raise ValueError("Invalid catalog ID/title")
        result[i]=[b["title"],b.get("available"),b.get("category"),b.get("textPath")]
    return result

def main():
    OUT.mkdir(exist_ok=True)
    report={"old":OLD,"new":NEW,"assets":{},"catalog":{},"errors":{}}
    def capture(url,name):
        try:
            raw,mime=get(url,HOST)
            target=OUT/"old"/name
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes(raw)
            report["assets"][name]={"bytes":len(raw),"sha256":digest(raw),"mime":mime}
            return raw
        except Exception as e:
            report["errors"][name]=type(e).__name__+": "+str(e)[:160]
            return None
    home=capture(OLD,"index.html")
    pending=["styles.css","app.js","data/catalog.json","data/manifest.json"]
    if home:
        parser=Assets()
        parser.feed(home.decode("utf-8",errors="replace"))
        pending+=parser.urls
        # Do not log full data URLs, query strings, or arbitrary page text.
        report["image_paths"]=[p for item in parser.images if (p:=clean_asset(item["src"])) is not None]
        report["inline_image_count"]=sum(item["src"].startswith("data:") for item in parser.images)
    seen=set()
    while pending and len(seen)<MAX_FILES:
        entry=clean_asset(pending.pop(0))
        if not entry or entry[1] in seen or entry[1]=="index.html":
            continue
        url,name=entry
        seen.add(name)
        raw=capture(url,name)
        if raw and name.endswith(".css"):
            for value in re.findall(r"url\(\s*['\"]?([^)'\"\s]+)",raw.decode("utf-8",errors="replace")):
                pending.append(urllib.parse.urljoin(url,value))
    old=OUT/"old"/"data/catalog.json"
    try:
        if old.exists():
            a=catalog(old.read_bytes())
            b=catalog((ROOT/"docs/data/catalog.json").read_bytes())
            report["catalog"]={"old_count":len(a),"new_count":len(b),"old_available":sum(v[1] is True for v in a.values()),
                "new_available":sum(v[1] is True for v in b.values()),"same_ids":set(a)==set(b),
                "title_mismatch_ids":[i for i in sorted(set(a)&set(b)) if a[i][0]!=b[i][0]],
                "metadata_mismatch_ids":[i for i in sorted(set(a)&set(b)) if a[i]!=b[i]],
                "old_sha256":digest(old.read_bytes()),"new_sha256":digest((ROOT/"docs/data/catalog.json").read_bytes())}
    except Exception as e:
        report["errors"]["catalog_compare"]=type(e).__name__
    try:
        raw,mime=get(NEW,urllib.parse.urlsplit(NEW).hostname)
        report["new_site"]={"bytes":len(raw),"sha256":digest(raw),"html":mime=="text/html"}
        report["new_site"]["platform_adapter"] = b"platform.js" in raw
    except Exception as e:
        report["new_site"]={"error":type(e).__name__+": "+str(e)[:160]}
    (OUT/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print("MIGRATION_RESULT "+json.dumps(report,ensure_ascii=False,separators=(",",":")))
    # Inventory may legitimately find the old site unavailable; report it without modifying anything.
    return 0

if __name__=="__main__":
    sys.exit(main())
