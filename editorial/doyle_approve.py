# -*- coding: utf-8 -*-
"""Publish (or withdraw) Doyle editions from the encrypted vault into the public reader.

The vault (vault/e/<edition>.bin) holds gzip-compressed, AES-256-GCM encrypted
edition payloads; its key lives only in the DOYLE_VAULT_KEY secret and is never
stored in the repository. Nothing is decrypted until an owner explicitly approves
an edition for publication.

Usage:
  python editorial/doyle_approve.py --list
  python editorial/doyle_approve.py --approve 838053,838000-838010,work:2
  python editorial/doyle_approve.py --revoke 838053
"""
import argparse
import base64
import collections
import gzip
import hashlib
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VAULT = ROOT / "vault"
DATA = ROOT / "docs/doyle/data"
CATALOG = DATA / "catalog.json"
ED_DIR = DATA / "editions"
MAGIC = b"DVA1"


def require(cond, msg):
    if not cond:
        raise SystemExit(msg)


def read_catalog():
    return json.loads(CATALOG.read_text(encoding="utf-8"))


def write_catalog(catalog):
    for work in catalog["works"]:
        for ed in work["editions"]:
            ed["readable"] = bool(ed.get("textPath"))
        work["readableCount"] = sum(1 for ed in work["editions"] if ed.get("readable"))
        work["available"] = work["readableCount"] > 0
    CATALOG.write_text(
        json.dumps(catalog, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"
    )


def read_index():
    path = VAULT / "index.json"
    require(path.is_file(), "vault/index.json is missing")
    data = json.loads(path.read_text(encoding="utf-8"))
    return data["editions"]


def find_edition(catalog, eid):
    for work in catalog["works"]:
        for ed in work["editions"]:
            if ed["id"] == eid:
                return work, ed
    return None, None


def resolve(catalog, index, tokens):
    """Expand edition ids, numeric ranges (838000-838010) and work:<id> tokens."""
    by_work = collections.defaultdict(list)
    for work in catalog["works"]:
        for ed in work["editions"]:
            if ed["id"] in index:
                by_work[work["id"]].append(ed["id"])
    numeric = sorted(index, key=int)
    out = []
    for raw in re.split(r"[\s,;]+", tokens or ""):
        tok = raw.strip().lower()
        if not tok:
            continue
        if tok.startswith("work:"):
            wid = tok[5:]
            require(wid.isdigit() and int(wid) in by_work, f"Unknown work token: {tok}")
            out.extend(by_work[int(wid)])
            continue
        if tok == "approved":
            out.extend(
                ed["id"]
                for work in catalog["works"]
                for ed in work["editions"]
                if ed.get("status") == "approved"
            )
            continue
        m = re.fullmatch(r"(\d+)-(\d+)", tok)
        if m:
            a, b = int(m.group(1)), int(m.group(2))
            require(a <= b, f"Bad range: {tok}")
            picked = [eid for eid in numeric if a <= int(eid) <= b]
            require(picked, f"No vault editions in range: {tok}")
            out.extend(picked)
            continue
        require(tok in index, f"Unknown or non-vault edition: {tok}")
        out.append(tok)
    seen = set()
    uniq = []
    for eid in out:
        if eid not in seen:
            seen.add(eid)
            uniq.append(eid)
    return uniq


def vault_key():
    value = os.environ.get("DOYLE_VAULT_KEY", "").strip()
    require(value, "DOYLE_VAULT_KEY is not set (add it as a repository secret)")
    try:
        key = base64.b64decode(value, validate=True)
    except Exception:
        raise SystemExit("DOYLE_VAULT_KEY is not valid base64")
    require(len(key) == 32, "DOYLE_VAULT_KEY must be 32 bytes (base64)")
    return key


def decrypt(index, key, eid):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM

    path = VAULT / "e" / f"{eid}.bin"
    require(path.is_file(), f"Vault blob missing: {eid}")
    blob = path.read_bytes()
    require(
        hashlib.sha256(blob).hexdigest() == index[eid]["sha256"],
        f"Vault blob checksum mismatch: {eid}",
    )
    require(blob[:4] == MAGIC and len(blob) > 4 + 12 + 16, f"Bad vault blob: {eid}")
    nonce, ciphertext = blob[4:16], blob[16:]
    try:
        raw = AESGCM(key).decrypt(nonce, ciphertext, None)
    except Exception:
        raise SystemExit(f"Cannot decrypt edition {eid}: wrong DOYLE_VAULT_KEY or damaged vault")
    data = json.loads(gzip.decompress(raw).decode("utf-8"))
    require(data.get("id") == eid and isinstance(data.get("blocks"), list) and data["blocks"],
            f"Corrupt edition payload: {eid}")
    return data


def approve(catalog, index, key, tokens):
    ids = resolve(catalog, index, tokens)
    require(ids, "Nothing to approve")
    ED_DIR.mkdir(parents=True, exist_ok=True)
    changed, written = [], 0
    for eid in ids:
        work, ed = find_edition(catalog, eid)
        require(ed is not None, f"Edition {eid} is not in the catalogue")
        data = decrypt(index, key, eid)
        payload = collections.OrderedDict()
        payload["id"] = eid
        payload["title"] = ed.get("displayTitle") or ed.get("title") or data.get("title") or ""
        payload["lang"] = ed.get("lang") or data.get("lang") or "ru"
        payload["translator"] = ed.get("translator") or data.get("translator") or ""
        payload["blocks"] = data["blocks"]
        if data.get("toc"):
            payload["toc"] = data["toc"]
        target = ED_DIR / f"{eid}.json"
        body = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
        if not target.exists() or target.read_text(encoding="utf-8") != body:
            target.write_text(body, encoding="utf-8")
            written += 1
        if ed.get("status") != "approved" or ed.get("textPath") != f"data/editions/{eid}.json":
            changed.append(eid)
        ed["status"] = "approved"
        ed["textPath"] = f"data/editions/{eid}.json"
        ed["readable"] = True
        ed["source"] = "fb2"
    write_catalog(catalog)
    print(f"Approved {len(ids)} edition(s) for publication; {written} text file(s) written; {len(changed)} catalogue change(s).")
    return ids


def revoke(catalog, tokens):
    ids = resolve(catalog, read_index(), tokens)
    require(ids, "Nothing to revoke")
    removed = 0
    for eid in ids:
        work, ed = find_edition(catalog, eid)
        require(ed is not None, f"Edition {eid} is not in the catalogue")
        require(ed.get("status") != "wikisource", f"Edition {eid} belongs to Wikisource and cannot be revoked here")
        target = ED_DIR / f"{eid}.json"
        if target.exists():
            target.unlink()
            removed += 1
        ed["status"] = "vault"
        ed["textPath"] = None
        ed["readable"] = False
    write_catalog(catalog)
    print(f"Revoked {len(ids)} edition(s) back to the closed vault; {removed} text file(s) removed.")


def show_list(catalog, index):
    vault_ed = sum(1 for w in catalog["works"] for e in w["editions"] if e["id"] in index)
    approved = [e["id"] for w in catalog["works"] for e in w["editions"] if e.get("status") == "approved"]
    works = [w for w in catalog["works"] if any(e["id"] in index for e in w["editions"])]
    print(f"Vault editions: {vault_ed}; published from vault: {len(approved)}")
    if approved:
        print("Published:", ",".join(approved))
    for w in works:
        total = sum(1 for e in w["editions"] if e["id"] in index)
        open_n = sum(1 for e in w["editions"] if e["id"] in index and e.get("status") == "approved")
        print(f"  work:{w['id']:<4} {open_n}/{total} published  {w['title']}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--list", action="store_true", help="show vault / publication status")
    ap.add_argument("--approve", metavar="IDS", help="comma-separated edition ids, ranges (a-b) or work:<id>")
    ap.add_argument("--revoke", metavar="IDS", help="withdraw editions back into the vault")
    args = ap.parse_args(argv)
    catalog = read_catalog()
    index = read_index()
    if args.list or (not args.approve and not args.revoke):
        show_list(catalog, index)
        return 0
    if args.approve:
        approve(catalog, index, vault_key(), args.approve)
    if args.revoke:
        revoke(catalog, args.revoke)
    return 0


if __name__ == "__main__":
    sys.exit(main())
