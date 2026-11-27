#!/usr/bin/env python
"""Download dataset files into their own isolated folder: data/raw/<name>/.

Each dataset gets a dedicated directory. Nothing is ever downloaded next to the
scripts, and provenance (URL, timestamp, size, sha256) is recorded so the
dataset can be cited and re-fetched later.

Usage:
    python -I scripts/fetch.py <name> <url> [<url> ...] [--unzip] [--force]

Example:
    python -I scripts/fetch.py accidents-2023 https://www.data.gouv.fr/.../caract-2023.csv
"""
import argparse
import hashlib
import json
import os
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import unquote, urlparse

import requests

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
CHUNK = 1 << 16
UA = "dataviz-student-project/1.0 (+coursework)"


def safe_name(url, resp):
    cd = resp.headers.get("content-disposition", "")
    if "filename=" in cd:
        raw = cd.split("filename=")[-1].split(";")[0]
    else:
        raw = os.path.basename(unquote(urlparse(url).path))
    raw = os.path.basename(raw.strip().strip('"\''))
    keep = "".join(c for c in raw if c.isalnum() or c in "-._")
    return keep.lstrip(".") or "download.bin"


def human(n):
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.1f} {unit}" if unit != "B" else f"{n} B"
        n /= 1024


def download(url, dest_dir, force=False):
    with requests.get(url, stream=True, timeout=120,
                      headers={"User-Agent": UA}) as r:
        r.raise_for_status()
        name = safe_name(url, r)
        path = dest_dir / name
        if path.exists() and not force:
            print(f"  = {name} already present ({human(path.stat().st_size)}), skipping")
            return path, None
        h = hashlib.sha256()
        size = 0
        with open(path, "wb") as fh:
            for chunk in r.iter_content(CHUNK):
                fh.write(chunk)
                h.update(chunk)
                size += len(chunk)
        meta = {
            "file": name,
            "url": url,
            "final_url": r.url,
            "content_type": r.headers.get("content-type"),
            "bytes": size,
            "sha256": h.hexdigest(),
            "downloaded_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
        print(f"  + {name}  {human(size)}  {meta['content_type']}")
        return path, meta


def unzip(path, dest_dir):
    """Extract a zip into <dir>/extracted/, refusing unsafe member paths."""
    if not zipfile.is_zipfile(path):
        return
    out = dest_dir / "extracted"
    out.mkdir(exist_ok=True)
    with zipfile.ZipFile(path) as z:
        for m in z.namelist():
            p = Path(m)
            if p.is_absolute() or ".." in p.parts:
                print(f"  ! refused unsafe zip member: {m}")
                continue
            z.extract(m, out)
    print(f"  > extracted into {out.relative_to(ROOT)}/")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("name", help="short dataset slug, e.g. accidents-2023")
    ap.add_argument("urls", nargs="+")
    ap.add_argument("--unzip", action="store_true")
    ap.add_argument("--force", action="store_true", help="re-download existing files")
    a = ap.parse_args()

    slug = "".join(c for c in a.name if c.isalnum() or c in "-_")
    if not slug:
        sys.exit("bad dataset name")
    dest = RAW / slug
    dest.mkdir(parents=True, exist_ok=True)
    print(f"-> {dest}")

    metas = []
    for url in a.urls:
        try:
            path, meta = download(url, dest, force=a.force)
        except Exception as e:
            print(f"  ! {url}\n    FAILED: {type(e).__name__}: {e}")
            continue
        if meta:
            metas.append(meta)
        if a.unzip:
            unzip(path, dest)

    if metas:
        mf = dest / "_provenance.json"
        old = json.loads(mf.read_text("utf-8")) if mf.exists() else []
        mf.write_text(json.dumps(old + metas, indent=2, ensure_ascii=False), "utf-8")
        print(f"-> provenance written to {mf.relative_to(ROOT)}")
    print("\nNext: python -I scripts/profile_dataset.py " + str(dest.relative_to(ROOT)).replace("\\", "/") + "/<file>")


if __name__ == "__main__":
    main()
