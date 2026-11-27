#!/usr/bin/env python
"""Profile a dataset against the assignment's richness requirement.

The brief demands categorical + numeric + temporal + spatial variables and
"enough data points". This prints a per-column profile and a verdict you can
show to Y. Prie before committing to a dataset.

Usage:
    python -I scripts/profile_dataset.py <file.csv|file.xlsx> [--rows 200000] [--sep ';']
"""
import argparse
import re
import sys
from pathlib import Path

import pandas as pd

if hasattr(sys.stdout, "reconfigure"):      # Windows console defaults to cp1252
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

MIN_ROWS = 1000          # below this, "enough data points" is a hard sell
MAX_CAT_CARD = 60        # more distinct values than this = not a usable category
MAX_NULL = 0.80          # emptier than this and the column cannot carry a viz

SPATIAL_RE = re.compile(
    r"lat|lon|lng|geo|coord|x_wgs|y_wgs|insee|commune|departement|département|"
    r"dept|region|région|ville|city|pays|country|state|zip|postal|adresse|"
    r"address|geometry|iso[_-]?3|code[_-]?geo|epci|canton|arrondissement",
    re.I)
DATE_RE = re.compile(
    r"date|year|annee|année|an$|mois|month|jour|day|time|heure|hour|periode|"
    r"période|timestamp|dt_|_dt|saison|season",
    re.I)
ID_RE = re.compile(r"^(id|num|no|code)([_-]|$)|_id$|identifiant|uuid|siret|siren", re.I)


def load(path, sep=None, rows=None):
    """Read CSV/Excel, coping with French separators and legacy encodings."""
    if path.suffix.lower() in (".xlsx", ".xls", ".xlsm"):
        return pd.read_excel(path, nrows=rows), "excel"
    last = None
    for enc in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            if sep is None:
                # sniff the separator (data.gouv.fr files are often ';')
                df = pd.read_csv(path, sep=None, engine="python", encoding=enc,
                                 nrows=rows, on_bad_lines="warn")
            else:
                # explicit separator: use the fast C engine for big files
                df = pd.read_csv(path, sep=sep, encoding=enc, nrows=rows,
                                 on_bad_lines="warn", low_memory=False)
            return df, f"csv/{enc}"
        except Exception as e:
            last = e
    raise SystemExit(f"could not read {path}: {last}")


def try_dates(s):
    """Fraction of non-null values that parse as a date."""
    sample = s.dropna().astype(str).head(400)
    if sample.empty:
        return 0.0
    # decimal numbers written the French way ("48,866386") are not dates
    if sample.str.fullmatch(r"-?\d+[.,]\d+").mean() > 0.9:
        return 0.0
    # "48.04897, -1.61757" coordinate pairs are not dates
    if sample.str.fullmatch(r"\s*-?\d+\.\d+\s*,\s*-?\d+\.\d+\s*").mean() > 0.9:
        return 0.0
    # pure 4-digit years count as temporal
    if sample.str.fullmatch(r"(19|20)\d{2}(\.0)?").mean() > 0.9:
        return 1.0
    parsed = pd.to_datetime(sample, errors="coerce", format="mixed", dayfirst=True)
    return float(parsed.notna().mean())


def looks_like_coord(s):
    num = pd.to_numeric(s.dropna().head(500), errors="coerce").dropna()
    if len(num) < 10:
        return False
    return bool(num.between(-180, 180).mean() > 0.98 and num.abs().mean() > 0.5)


def classify(name, s):
    kinds = []
    nun = s.nunique(dropna=True)
    is_num = pd.api.types.is_numeric_dtype(s)

    if pd.api.types.is_datetime64_any_dtype(s) or (
            not is_num and try_dates(s) > 0.8) or (
            DATE_RE.search(name) and try_dates(s) > 0.6):
        kinds.append("temporal")

    if SPATIAL_RE.search(name) or (is_num and re.search(r"lat|lon|^x$|^y$", name, re.I)
                                   and looks_like_coord(s)):
        kinds.append("spatial")

    # a coordinate is spatial, not a "numeric measure": counting it as one
    # would let a dataset pass the numeric requirement with no real measure
    is_coord = re.search(r"lat|lon|lng|coord|_wgs|^x$|^y$", name, re.I)
    if (is_num and not ID_RE.match(name) and nun > 15
            and "temporal" not in kinds and not is_coord):
        kinds.append("numeric")

    if 1 < nun <= MAX_CAT_CARD and not ID_RE.match(name) and "numeric" not in kinds:
        kinds.append("categorical")

    return kinds or ["other"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--rows", type=int, default=None, help="read only N rows (big files)")
    ap.add_argument("--sep", default=None, help="force separator, e.g. ';'")
    a = ap.parse_args()

    path = Path(a.path)
    if not path.exists():
        sys.exit(f"no such file: {path}")
    df, how = load(path, sep=a.sep, rows=a.rows)
    df.columns = [str(c).lstrip("﻿").strip() for c in df.columns]

    print(f"\nFILE   {path.name}  ({path.stat().st_size/1e6:.1f} MB, read as {how})")
    print(f"SHAPE  {len(df):,} rows x {len(df.columns)} columns"
          + ("  [TRUNCATED SAMPLE]" if a.rows else ""))

    found = {"categorical": [], "numeric": [], "temporal": [], "spatial": [], "other": []}
    unusable = {k: [] for k in found}   # right kind, but too empty to plot
    print(f"\n{'column':<28} {'kind':<22} {'uniq':>7} {'null%':>6}  example")
    print("-" * 100)
    for c in df.columns:
        s = df[c]
        kinds = classify(str(c), s)
        nullfrac = s.isna().mean()
        for k in kinds:
            (found if nullfrac <= MAX_NULL else unusable)[k].append(str(c))
        ex = s.dropna().astype(str).head(1)
        ex = ex.iloc[0][:26] if len(ex) else ""
        print(f"{str(c)[:27]:<28} {'+'.join(kinds):<22} {s.nunique(dropna=True):>7} "
              f"{s.isna().mean()*100:>5.1f}%  {ex}")

    print("\n" + "=" * 60)
    print("VERDICT vs assignment requirements")
    print("=" * 60)
    ok = True
    for k in ("categorical", "numeric", "temporal", "spatial"):
        hit = found[k]
        flag = "PASS" if hit else "FAIL"
        ok &= bool(hit)
        print(f"  {k:<12} {flag:<5} {len(hit):>3} col(s)  {', '.join(hit[:5])}"
              + (" ..." if len(hit) > 5 else ""))
        if unusable[k]:
            print(f"  {'':<12} {'':<5}     (ignored, >{MAX_NULL:.0%} empty: "
                  f"{', '.join(unusable[k][:4])})")
    nrows = len(df)
    rflag = "PASS" if nrows >= MIN_ROWS else "WEAK"
    ok &= nrows >= MIN_ROWS
    print(f"  {'volume':<12} {rflag:<5} {nrows:,} rows (threshold {MIN_ROWS:,})")
    print(f"\n  => {'SUITABLE - worth proposing to Y. Prie' if ok else 'NOT SUFFICIENT on its own: fix the FAIL/WEAK lines above (join another source, or pick a different dataset)'}\n")


if __name__ == "__main__":
    main()
