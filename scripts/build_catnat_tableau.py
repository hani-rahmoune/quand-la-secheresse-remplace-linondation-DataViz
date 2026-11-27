#!/usr/bin/env python
"""Turn the raw GASPAR catnat export into Tableau-ready CSVs.

Output is a two-table model, which is what Tableau wants:

  data/tableau/catnat_arretes.csv   fact table   - one row per (commune, event)
  data/tableau/communes.csv         dimension    - one row per commune

Why two files and not one flat one: population and coordinates belong to the
commune, not to the decree. Flattened into every row, any SUM(population) in
Tableau counts a commune once per decree it ever received - Bordeaux would
appear to hold millions of people. Related on `code_insee`, Tableau aggregates
each side correctly and per-capita measures come out right.

Usage:  python -I scripts/build_catnat_tableau.py
"""
import csv
import sys
from pathlib import Path

import pandas as pd
import requests

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "catnat-gaspar" / "catnat.csv"
INTERIM = ROOT / "data" / "interim"
OUT = ROOT / "data" / "tableau"

# the raw export ships with no header row
COLS = ["id", "insee", "commune", "siren_epci", "epci", "dep_code", "dep_nom",
        "reg_code", "territoire", "petr", "pnr_code", "pnr_nom", "risque",
        "date_debut", "date_fin", "date_arrete"]

# INSEE region codes -> names (the export carries only the code)
REGIONS = {
    "01": "Guadeloupe", "02": "Martinique", "03": "Guyane", "04": "La Réunion",
    "06": "Mayotte", "11": "Île-de-France", "24": "Centre-Val de Loire",
    "27": "Bourgogne-Franche-Comté", "28": "Normandie", "32": "Hauts-de-France",
    "44": "Grand Est", "52": "Pays de la Loire", "53": "Bretagne",
    "75": "Nouvelle-Aquitaine", "76": "Occitanie", "84": "Auvergne-Rhône-Alpes",
    "93": "Provence-Alpes-Côte d'Azur", "94": "Corse",
}

GEO_API = "https://geo.api.gouv.fr/communes"


def load_raw():
    df = pd.read_csv(RAW, sep=";", header=None, names=COLS,
                     quoting=csv.QUOTE_NONE, encoding="utf-8",
                     dtype=str, low_memory=False)
    for c in ("date_debut", "date_fin", "date_arrete"):
        df[c] = pd.to_datetime(df[c], errors="coerce")
    return df


def load_communes():
    """Commune centroid + population, cached locally after the first call."""
    cache = INTERIM / "communes_api.csv"
    if cache.exists():
        return pd.read_csv(cache, dtype={"code_insee": str, "code_dep": str})
    r = requests.get(GEO_API, timeout=180,
                     params={"fields": "nom,code,codeDepartement,codeRegion,centre,population",
                             "format": "json"},
                     headers={"User-Agent": "dataviz-coursework/1.0"})
    r.raise_for_status()
    g = pd.DataFrame([{
        "code_insee": c["code"],
        "commune": c["nom"],
        "code_dep": c.get("codeDepartement"),
        "population": c.get("population"),
        "longitude": (c.get("centre") or {}).get("coordinates", [None, None])[0],
        "latitude": (c.get("centre") or {}).get("coordinates", [None, None])[1],
    } for c in r.json()])
    INTERIM.mkdir(parents=True, exist_ok=True)
    g.to_csv(cache, index=False, encoding="utf-8")
    return g


def main():
    if not RAW.exists():
        sys.exit(f"missing {RAW} - run scripts/fetch.py first")
    OUT.mkdir(parents=True, exist_ok=True)

    df = load_raw()
    n0 = len(df)
    print(f"read {n0:,} raw rows")

    # --- data quality, reported rather than silently swallowed ---
    dup_key = ["insee", "risque", "date_debut", "date_fin"]
    dups = int(df.duplicated(dup_key).sum())
    df = df.drop_duplicates(dup_key)
    print(f"  dropped {dups:,} duplicate (commune, risk, start, end) rows")

    bad_dates = int(df.date_debut.isna().sum())
    neg = int((df.date_fin < df.date_debut).sum())
    print(f"  unparseable start dates: {bad_dates:,} | end before start: {neg:,}")

    # --- derived fields ---
    df["annee"] = df.date_debut.dt.year
    df["mois"] = df.date_debut.dt.month
    df["decennie"] = (df.annee // 10 * 10)
    df["duree_jours"] = (df.date_fin - df.date_debut).dt.days
    df["delai_arrete_jours"] = (df.date_arrete - df.date_debut).dt.days
    df.loc[df.duree_jours < 0, "duree_jours"] = pd.NA
    df.loc[df.delai_arrete_jours < 0, "delai_arrete_jours"] = pd.NA
    # GASPAR writes overseas region codes unpadded ("1" for Guadeloupe, not "01")
    df["region"] = df.reg_code.str.zfill(2).map(REGIONS).fillna("Inconnue")
    df["outre_mer"] = df.dep_code.str.startswith(("97", "98")).map({True: "Outre-mer",
                                                                    False: "Métropole"})
    df["dans_pnr"] = df.pnr_nom.notna().map({True: "Oui", False: "Non"})

    fact = df.rename(columns={"insee": "code_insee", "dep_code": "code_dep",
                              "dep_nom": "departement", "pnr_nom": "parc_naturel"})[[
        "id", "code_insee", "commune", "code_dep", "departement", "region",
        "outre_mer", "epci", "parc_naturel", "dans_pnr", "risque",
        "date_debut", "date_fin", "date_arrete", "annee", "mois", "decennie",
        "duree_jours", "delai_arrete_jours"]]

    # --- dimension table: only communes that appear, plus geo + population ---
    g = load_communes()
    dim = (g[g.code_insee.isin(set(fact.code_insee))]
           [["code_insee", "commune", "code_dep", "population", "latitude", "longitude"]]
           .copy())
    counts = fact.groupby("code_insee").size().rename("nb_arretes")
    dim = dim.merge(counts, on="code_insee", how="left")
    dim["nb_arretes"] = dim.nb_arretes.fillna(0).astype(int)
    # the 6 "villages détruits" of Verdun have 0 inhabitants: no rate, not infinity
    rate = dim.nb_arretes / dim.population.where(dim.population > 0) * 1000
    dim["arretes_par_1000_hab"] = rate.round(2)

    matched = fact.code_insee.isin(set(dim.code_insee)).mean()
    print(f"  spatial join: {matched*100:.1f}% of decree rows match a commune centroid")

    f_out, d_out = OUT / "catnat_arretes.csv", OUT / "communes.csv"
    # utf-8-sig: Tableau on Windows needs the BOM to read accents correctly
    fact.to_csv(f_out, index=False, encoding="utf-8-sig", date_format="%Y-%m-%d")
    dim.to_csv(d_out, index=False, encoding="utf-8-sig")

    print(f"\nwrote {f_out.relative_to(ROOT)}  {len(fact):,} rows x {len(fact.columns)} cols "
          f"({f_out.stat().st_size/1e6:.1f} MB)")
    print(f"wrote {d_out.relative_to(ROOT)}  {len(dim):,} rows x {len(dim.columns)} cols "
          f"({d_out.stat().st_size/1e6:.1f} MB)")
    print("\nIn Tableau: connect to catnat_arretes.csv, add communes.csv, "
          "relate them on code_insee (relationship, not join).")


if __name__ == "__main__":
    main()
