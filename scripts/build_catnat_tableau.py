#!/usr/bin/env python
"""Prépare les arrêtés de catastrophe naturelle (base GASPAR) pour Tableau.

Produit deux tables reliées par code_insee :
  data/tableau/catnat_arretes.csv   une ligne par arrêté et par commune
  data/tableau/communes.csv         une ligne par commune (population, coordonnées)

La population est gardée dans une table à part pour ne pas être comptée
une fois par arrêté quand on fait une somme dans Tableau.

Usage : python -I scripts/build_catnat_tableau.py
"""
import csv
import sys
from pathlib import Path

import pandas as pd
import requests

def nb(n):
    """Nombre avec espace comme séparateur de milliers (244 019)."""
    return f"{n:,}".replace(",", " ")


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "catnat-gaspar" / "catnat.csv"
INTERIM = ROOT / "data" / "interim"
OUT = ROOT / "data" / "tableau"

# le fichier brut n'a pas d'en-tête, noms vérifiés avec le schéma publié sur data.gouv.fr
COLS = ["id", "insee", "commune", "siren_epci", "epci", "dep_code", "dep_nom",
        "reg_code", "territoire", "petr", "pnr_code", "pnr_nom", "risque",
        "date_debut", "date_fin", "date_arrete"]

# codes région INSEE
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
    """Centroïde et population des communes, mis en cache après le premier appel."""
    cache = INTERIM / "communes_api.csv"
    if cache.exists():
        return pd.read_csv(cache, dtype={"code_insee": str, "code_dep": str})
    r = requests.get(GEO_API, timeout=180,
                     params={"fields": "nom,code,codeDepartement,codeRegion,centre,population",
                             "format": "json"},
                     headers={"User-Agent": "projet-dataviz/1.0"})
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
        sys.exit(f"fichier manquant : {RAW} (lancer d'abord scripts/fetch.py)")
    OUT.mkdir(parents=True, exist_ok=True)

    df = load_raw()
    print(f"{nb(len(df))} lignes brutes lues")

    # doublons exacts
    cle = ["insee", "risque", "date_debut", "date_fin"]
    nb_doublons = int(df.duplicated(cle).sum())
    df = df.drop_duplicates(cle)
    print(f"  {nb(nb_doublons)} doublons retirés")

    dates_illisibles = int(df.date_debut.isna().sum())
    fin_avant_debut = int((df.date_fin < df.date_debut).sum())
    print(f"  dates illisibles : {nb(dates_illisibles)}, fin avant début : {nb(fin_avant_debut)}")

    # colonnes calculées
    df["annee"] = df.date_debut.dt.year
    df["mois"] = df.date_debut.dt.month
    df["decennie"] = (df.annee // 10 * 10)
    df["duree_jours"] = (df.date_fin - df.date_debut).dt.days
    df["delai_arrete_jours"] = (df.date_arrete - df.date_debut).dt.days
    df.loc[df.duree_jours < 0, "duree_jours"] = pd.NA
    df.loc[df.delai_arrete_jours < 0, "delai_arrete_jours"] = pd.NA
    # les codes région de l'outre-mer sont écrits sans le zéro ("1" au lieu de "01")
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

    # table des communes présentes dans les arrêtés
    g = load_communes()
    dim = (g[g.code_insee.isin(set(fact.code_insee))]
           [["code_insee", "commune", "code_dep", "population", "latitude", "longitude"]]
           .copy())
    counts = fact.groupby("code_insee").size().rename("nb_arretes")
    dim = dim.merge(counts, on="code_insee", how="left")
    dim["nb_arretes"] = dim.nb_arretes.fillna(0).astype(int)
    # quelques communes ont 0 habitant (villages détruits de Verdun) : pas de taux
    taux = dim.nb_arretes / dim.population.where(dim.population > 0) * 1000
    dim["arretes_par_1000_hab"] = taux.round(2)

    rattache = fact.code_insee.isin(set(dim.code_insee)).mean()
    print(f"  jointure spatiale : {rattache*100:.1f} % des lignes rattachées à une commune")

    f_out, d_out = OUT / "catnat_arretes.csv", OUT / "communes.csv"
    # utf-8-sig pour que Tableau lise bien les accents sous Windows
    fact.to_csv(f_out, index=False, encoding="utf-8-sig", date_format="%Y-%m-%d")
    dim.to_csv(d_out, index=False, encoding="utf-8-sig")

    print(f"\n{f_out.relative_to(ROOT)} : {nb(len(fact))} lignes, {len(fact.columns)} colonnes "
          f"({f_out.stat().st_size/1e6:.1f} Mo)")
    print(f"{d_out.relative_to(ROOT)} : {nb(len(dim))} lignes, {len(dim.columns)} colonnes "
          f"({d_out.stat().st_size/1e6:.1f} Mo)")
    print("\nDans Tableau : relier les deux fichiers sur code_insee (relation, pas jointure).")


if __name__ == "__main__":
    main()
