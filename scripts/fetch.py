#!/usr/bin/env python
"""Télécharge des fichiers dans un dossier dédié : data/raw/<nom>/.

La provenance (URL, date, taille, sha256) est enregistrée dans _provenance.json.

Usage :
    python -I scripts/fetch.py <nom> <url> [<url> ...] [--unzip] [--force]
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

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
CHUNK = 1 << 16
UA = "projet-dataviz/1.0"


def safe_name(url, resp):
    """Nom de fichier tiré de l'en-tête HTTP ou de l'URL, nettoyé."""
    cd = resp.headers.get("content-disposition", "")
    if "filename=" in cd:
        raw = cd.split("filename=")[-1].split(";")[0]
    else:
        raw = os.path.basename(unquote(urlparse(url).path))
    raw = os.path.basename(raw.strip().strip('"\''))
    keep = "".join(c for c in raw if c.isalnum() or c in "-._")
    return keep.lstrip(".") or "fichier.bin"


def human(n):
    for unit in ("o", "Ko", "Mo", "Go"):
        if n < 1024 or unit == "Go":
            return f"{n:.1f} {unit}" if unit != "o" else f"{n} o"
        n /= 1024


def download(url, dest_dir, force=False):
    with requests.get(url, stream=True, timeout=120,
                      headers={"User-Agent": UA}) as r:
        r.raise_for_status()
        name = safe_name(url, r)
        path = dest_dir / name
        if path.exists() and not force:
            print(f"  = {name} déjà présent ({human(path.stat().st_size)}), ignoré")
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
    """Extrait une archive zip dans <dossier>/extracted/."""
    if not zipfile.is_zipfile(path):
        return
    out = dest_dir / "extracted"
    out.mkdir(exist_ok=True)
    with zipfile.ZipFile(path) as z:
        for m in z.namelist():
            p = Path(m)
            # on refuse les chemins qui sortiraient du dossier
            if p.is_absolute() or ".." in p.parts:
                print(f"  ! fichier refusé dans l'archive : {m}")
                continue
            z.extract(m, out)
    print(f"  > extrait dans {out.relative_to(ROOT)}/")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("name", help="nom court du jeu, par exemple catnat-gaspar")
    ap.add_argument("urls", nargs="+")
    ap.add_argument("--unzip", action="store_true")
    ap.add_argument("--force", action="store_true", help="retélécharger les fichiers existants")
    a = ap.parse_args()

    slug = "".join(c for c in a.name if c.isalnum() or c in "-_")
    if not slug:
        sys.exit("nom de jeu invalide")
    dest = RAW / slug
    dest.mkdir(parents=True, exist_ok=True)
    print(f"-> {dest}")

    metas = []
    for url in a.urls:
        try:
            path, meta = download(url, dest, force=a.force)
        except Exception as e:
            print(f"  ! {url}\n    ÉCHEC : {type(e).__name__} : {e}")
            continue
        if meta:
            metas.append(meta)
        if a.unzip:
            unzip(path, dest)

    if metas:
        mf = dest / "_provenance.json"
        old = json.loads(mf.read_text("utf-8")) if mf.exists() else []
        mf.write_text(json.dumps(old + metas, indent=2, ensure_ascii=False), "utf-8")
        print(f"-> provenance écrite dans {mf.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
