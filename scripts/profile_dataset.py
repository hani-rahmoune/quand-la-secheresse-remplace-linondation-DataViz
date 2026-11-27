#!/usr/bin/env python
"""Vérifie qu'un jeu de données répond aux critères du sujet.

Le sujet demande des variables catégoriques, numériques, temporelles et
spatiales, et suffisamment de lignes. Le script affiche le type de chaque
colonne puis un verdict critère par critère.

Usage :
    python -I scripts/profile_dataset.py <fichier.csv|fichier.xlsx> [--rows 200000] [--sep ';']
"""
import argparse
import re
import sys
from pathlib import Path

import pandas as pd

def nb(n):
    """Nombre avec espace comme séparateur de milliers (244 019)."""
    return f"{n:,}".replace(",", " ")


# la console Windows est en cp1252 par défaut
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

MIN_LIGNES = 1000     # nombre de lignes minimum
MAX_MODALITES = 60    # au-delà, trop de valeurs pour une variable catégorique
MAX_VIDE = 0.80       # colonne ignorée si elle est plus vide que ça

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
COORD_RE = re.compile(r"lat|lon|lng|coord|_wgs|^x$|^y$", re.I)

TYPES = ("catégorique", "numérique", "temporel", "spatial")


def load(path, sep=None, rows=None):
    """Lit un CSV ou un Excel, en testant plusieurs encodages."""
    if path.suffix.lower() in (".xlsx", ".xls", ".xlsm"):
        return pd.read_excel(path, nrows=rows), "excel"
    erreur = None
    for enc in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            if sep is None:
                # séparateur détecté automatiquement
                df = pd.read_csv(path, sep=None, engine="python", encoding=enc,
                                 nrows=rows, on_bad_lines="warn")
            else:
                df = pd.read_csv(path, sep=sep, encoding=enc, nrows=rows,
                                 on_bad_lines="warn", low_memory=False)
            return df, f"csv/{enc}"
        except Exception as e:
            erreur = e
    raise SystemExit(f"lecture impossible de {path} : {erreur}")


def part_de_dates(s):
    """Part des valeurs non vides reconnues comme des dates."""
    sample = s.dropna().astype(str).head(400)
    if sample.empty:
        return 0.0
    # nombres décimaux (48,866386) : pas des dates
    if sample.str.fullmatch(r"-?\d+[.,]\d+").mean() > 0.9:
        return 0.0
    # paires de coordonnées (48.04, -1.61) : pas des dates
    if sample.str.fullmatch(r"\s*-?\d+\.\d+\s*,\s*-?\d+\.\d+\s*").mean() > 0.9:
        return 0.0
    # années sur 4 chiffres
    if sample.str.fullmatch(r"(19|20)\d{2}(\.0)?").mean() > 0.9:
        return 1.0
    parsed = pd.to_datetime(sample, errors="coerce", format="mixed", dayfirst=True)
    return float(parsed.notna().mean())


def ressemble_coordonnee(s):
    num = pd.to_numeric(s.dropna().head(500), errors="coerce").dropna()
    if len(num) < 10:
        return False
    return bool(num.between(-180, 180).mean() > 0.98 and num.abs().mean() > 0.5)


def classify(name, s):
    types = []
    nb_valeurs = s.nunique(dropna=True)
    est_num = pd.api.types.is_numeric_dtype(s)

    if pd.api.types.is_datetime64_any_dtype(s) or (
            not est_num and part_de_dates(s) > 0.8) or (
            DATE_RE.search(name) and part_de_dates(s) > 0.6):
        types.append("temporel")

    if SPATIAL_RE.search(name) or (est_num and re.search(r"lat|lon|^x$|^y$", name, re.I)
                                   and ressemble_coordonnee(s)):
        types.append("spatial")

    # une coordonnée compte comme spatiale, pas comme mesure numérique
    if (est_num and not ID_RE.match(name) and nb_valeurs > 15
            and "temporel" not in types and not COORD_RE.search(name)):
        types.append("numérique")

    if 1 < nb_valeurs <= MAX_MODALITES and not ID_RE.match(name) and "numérique" not in types:
        types.append("catégorique")

    return types or ["autre"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--rows", type=int, default=None, help="ne lire que N lignes (gros fichiers)")
    ap.add_argument("--sep", default=None, help="forcer le séparateur, par exemple ';'")
    a = ap.parse_args()

    path = Path(a.path)
    if not path.exists():
        sys.exit(f"fichier introuvable : {path}")
    df, lecture = load(path, sep=a.sep, rows=a.rows)
    df.columns = [str(c).lstrip("﻿").strip() for c in df.columns]

    print(f"\nFICHIER  {path.name}  ({path.stat().st_size/1e6:.1f} Mo, lu en {lecture})")
    print(f"TAILLE   {nb(len(df))} lignes x {len(df.columns)} colonnes"
          + ("  [ÉCHANTILLON]" if a.rows else ""))

    trouve = {t: [] for t in TYPES + ("autre",)}
    trop_vide = {t: [] for t in trouve}
    print(f"\n{'colonne':<28} {'type':<24} {'valeurs':>7} {'vide':>6}  exemple")
    print("-" * 100)
    for c in df.columns:
        s = df[c]
        types = classify(str(c), s)
        vide = s.isna().mean()
        for t in types:
            (trouve if vide <= MAX_VIDE else trop_vide)[t].append(str(c))
        ex = s.dropna().astype(str).head(1)
        ex = ex.iloc[0][:26] if len(ex) else ""
        print(f"{str(c)[:27]:<28} {'+'.join(types):<24} {s.nunique(dropna=True):>7} "
              f"{vide*100:>5.1f}%  {ex}")

    print("\n" + "=" * 60)
    print("VERDICT (critères du sujet)")
    print("=" * 60)
    ok = True
    for t in TYPES:
        cols = trouve[t]
        ok &= bool(cols)
        print(f"  {t:<12} {'OK' if cols else 'ÉCHEC':<6} {len(cols):>3} col.  {', '.join(cols[:5])}"
              + (" ..." if len(cols) > 5 else ""))
        if trop_vide[t]:
            print(f"  {'':<12} {'':<6}      (ignorées, plus de {MAX_VIDE:.0%} vides : "
                  f"{', '.join(trop_vide[t][:4])})")
    n = len(df)
    ok &= n >= MIN_LIGNES
    print(f"  {'volume':<12} {'OK' if n >= MIN_LIGNES else 'FAIBLE':<6} {nb(n)} lignes (minimum {nb(MIN_LIGNES)})")
    if ok:
        print("\n  => le jeu de données convient\n")
    else:
        print("\n  => insuffisant en l'état, voir les lignes ÉCHEC ou FAIBLE ci-dessus\n")


if __name__ == "__main__":
    main()
