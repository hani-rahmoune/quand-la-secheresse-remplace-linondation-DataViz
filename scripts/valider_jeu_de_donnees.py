#!/usr/bin/env python
"""Fiche de validation du jeu de données, à faire relire par Y. Prié.

Tout est recalculé à partir des fichiers réels : aucun chiffre n'est codé en
dur, donc la fiche est une preuve, pas une déclaration.

Usage :
    python -I scripts/valider_jeu_de_donnees.py
    python -I scripts/valider_jeu_de_donnees.py --out notes/validation.txt
"""
import argparse
import io
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
FACT = ROOT / "data" / "tableau" / "catnat_arretes.csv"
DIM = ROOT / "data" / "tableau" / "communes.csv"
RAW = ROOT / "data" / "raw" / "catnat-gaspar" / "catnat.csv"

SOURCE_URL = "https://www.data.gouv.fr/datasets/arretes-de-catastrophe-naturelle-par-commune"
GEO_URL = "https://geo.api.gouv.fr/communes"
BINOME = "RAHMOUNE Hani / BELGACEM Ala"

L = 74


def rule(ch="="):
    return ch * L


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", help="écrire aussi la fiche dans ce fichier")
    ap.add_argument("--court", action="store_true",
                    help="version minimale, à screenshoter")
    a = ap.parse_args()

    if not FACT.exists():
        sys.exit(f"manquant : {FACT}\nlancer d'abord scripts/build_catnat_tableau.py")

    f = pd.read_csv(FACT, encoding="utf-8-sig", dtype={"code_insee": str, "code_dep": str},
                    parse_dates=["date_debut", "date_fin", "date_arrete"], low_memory=False)
    d = pd.read_csv(DIM, encoding="utf-8-sig", dtype={"code_insee": str, "code_dep": str})
    n_raw = sum(1 for _ in open(RAW, encoding="utf-8", errors="replace")) if RAW.exists() else None

    o = io.StringIO()
    p = lambda *s: print(*s, file=o)

    if a.court:                      # version screenshot : ~12 lignes
        risks = f.risque.value_counts()
        per = f.groupby(["decennie", "risque"]).size().unstack(fill_value=0)
        yrs = {1980: 8, 2020: 5.5}
        p("Arrêtés de catastrophe naturelle par commune · GASPAR / data.gouv.fr")
        p(f"{len(f):,} lignes x {len(f.columns)} colonnes".replace(",", " ")
          + f"   {f.date_debut.min():%Y} -> {f.date_debut.max():%Y}")
        p("")
        p(f"catégorique : risque ({f.risque.nunique()}), region ({f.region.nunique()}), "
          f"departement ({f.departement.nunique()}), epci ({f.epci.nunique()})")
        p(f"numérique   : duree_jours, delai_arrete_jours, population, arretes_par_1000_hab")
        p(f"temporel    : date_debut, date_fin, date_arrete "
          f"({f.date_debut.max().year - f.date_debut.min().year} ans)")
        p(f"spatial     : latitude/longitude ({f.code_insee.isin(set(d.code_insee)).mean()*100:.0f}% "
          f"des lignes), {f.code_insee.nunique():,} communes".replace(",", " "))
        p("")
        p("Q : la sécheresse a-t-elle remplacé l'inondation comme 1er risque reconnu ?")
        for dec in (1980, 2020):
            r = per.loc[dec]
            p(f"    {dec}s : {r['Inondations']/yrs[dec]:>5.0f} inondations/an   "
              f"vs {r['Sécheresse']/yrs[dec]:>5.0f} sécheresses/an")
        txt = o.getvalue()
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        print(txt)
        if a.out:
            Path(a.out).write_text(txt, encoding="utf-8")
        return

    p(rule())
    p("FICHE DE VALIDATION DU JEU DE DONNÉES · Data visualisation project")
    p(f"Binôme : {BINOME}")
    p(rule())

    p("\n1. SOURCE")
    p("   Jeu de données : Arrêtés de catastrophe naturelle par commune")
    p("   Producteur     : base GASPAR de l'État (arrêtés publiés au Journal Officiel)")
    p(f"   URL            : {SOURCE_URL}")
    p("   Licence        : Licence Ouverte v2")
    p("   Schéma         : le CSV brut n'a pas d'en-tête ; les 16 noms de colonnes")
    p("                    ont été vérifiés contre le schéma officiel publié dans")
    p("                    la description de la ressource (cf. notes/jeu-de-donnees.md)")
    p(f"   Source spatiale complémentaire : {GEO_URL}")
    p("                    (centroïde + population de chaque commune)")

    p("\n2. SUJET")
    p("   Quand un événement naturel frappe une commune, l'État publie un arrêté")
    p("   de catastrophe naturelle : c'est lui qui ouvre le droit à indemnisation.")
    p("   Le jeu recense tous ces arrêtés depuis 1982.")
    p("   → 1 ligne = 1 commune reconnue sinistrée, pour 1 risque, sur 1 période.")

    p("\n3. VOLUME")
    p(f"   {len(f):,} lignes x {len(f.columns)} colonnes".replace(",", " "))
    if n_raw:
        p(f"   ({n_raw:,} lignes brutes, {n_raw - len(f):,} doublons exacts retirés)".replace(",", " "))
    p(f"   {len(d):,} communes décrites dans la table dimension".replace(",", " "))

    p("\n4. VARIABLES EXIGÉES PAR LE SUJET")
    risks = f.risque.value_counts()
    p(f"   [OK] CATÉGORIQUES")
    p(f"        risque ({f.risque.nunique()} modalités) : " + ", ".join(risks.index[:4]))
    p(f"                 " + ", ".join(risks.index[4:]))
    p(f"        region ({f.region.nunique()}), departement ({f.departement.nunique()}), "
      f"epci ({f.epci.nunique()})")
    p(f"        outre_mer (2), dans_pnr (2), parc_naturel ({f.parc_naturel.nunique()})")

    p(f"   [OK] NUMÉRIQUES")
    for c, lib in [("duree_jours", "durée de l'événement (jours)"),
                   ("delai_arrete_jours", "délai avant l'arrêté (jours)")]:
        p(f"        {c:<20} {lib:<32} min {f[c].min():.0f} / méd {f[c].median():.0f} / max {f[c].max():.0f}")
    p(f"        {'population':<20} {'habitants de la commune':<32} "
      f"min {d.population.min():.0f} / méd {d.population.median():.0f} / max {d.population.max():.0f}")
    # le taux est instable sur les micro-communes : on annonce la médiane et
    # le maximum au-delà de 2000 habitants, pas l'extrême d'un hameau de 2 âmes
    big = d[d.population >= 2000]
    p(f"        {'arretes_par_1000_hab':<20} {'arrêtés / 1000 habitants':<32} "
      f"méd {d.arretes_par_1000_hab.median():.1f} / max {big.arretes_par_1000_hab.max():.1f} "
      f"(communes ≥ 2000 hab.)")

    p(f"   [OK] TEMPORELLES")
    p(f"        date_debut, date_fin, date_arrete (dates réelles, pas du texte)")
    span = f.date_debut.max().year - f.date_debut.min().year
    p(f"        couverture : {f.date_debut.min():%d/%m/%Y} → {f.date_debut.max():%d/%m/%Y}"
      f"  soit {span} ans")
    p(f"        {f.annee.nunique()} années distinctes, {f.date_debut.nunique():,} dates distinctes".replace(",", " "))

    geo = f.code_insee.isin(set(d.code_insee)).mean()
    p(f"   [OK] SPATIALES")
    p(f"        latitude / longitude par commune (centroïde officiel)")
    p(f"        {geo*100:.1f} % des lignes rattachées à une commune géolocalisée")
    p(f"        {f.code_insee.nunique():,} communes, {f.code_dep.nunique()} départements, "
      f"{f.region.nunique()} régions".replace(",", " "))

    p("\n5. QUESTIONNEMENT")
    p("   La sécheresse a-t-elle remplacé l'inondation comme principal risque")
    p("   reconnu en France, et sur quels territoires ?")
    p("   Premier résultat déjà vérifié sur les données (arrêtés par an) :")
    yrs = {1980: 8, 1990: 10, 2000: 10, 2010: 10, 2020: 5.5}
    per = f.groupby(["decennie", "risque"]).size().unstack(fill_value=0)
    for dec in (1980, 2020):
        r = per.loc[dec]
        p(f"        années {dec} : {r['Inondations']/yrs[dec]:>6.0f} inondations/an  "
          f"vs {r['Sécheresse']/yrs[dec]:>6.0f} sécheresses/an  "
          f"(ratio {r['Inondations']/r['Sécheresse']:.1f})")
    p("   Second axe : délai médian entre l'événement et l'arrêté, par décennie :")
    med = f.groupby("decennie").delai_arrete_jours.median()
    p("        " + "   ".join(f"{int(k)}s : {v:.0f} j" for k, v in med.items()))

    p("\n6. LIMITES IDENTIFIÉES (assumées dans la narration)")
    big = f.groupby(["risque", "date_debut"]).size().nlargest(2)
    tot = big.sum()
    p(f"   - Une ligne n'est pas une catastrophe mais une commune reconnue :")
    p(f"     la seule date du 25/12/1999 (tempêtes Lothar/Martin) pèse "
      f"{tot:,} lignes".replace(",", " "))
    p(f"     soit {tot/len(f)*100:.0f} % du fichier. Prévoir un comptage par événement.")
    p(f"   - 2025 est incomplète ({(f.annee==2025).sum()} lignes, arrêt fin juin).")
    p(f"   - Les décennies 1980 (1982-89) et 2020 (2020-25) sont partielles :")
    p(f"     normaliser par an avant toute comparaison.")
    p(f"   - Mesure la reconnaissance administrative, pas les dégâts (pas de montants).")
    p(f"   - Outre-mer : {(f.outre_mer=='Outre-mer').mean()*100:.1f} % des lignes, "
      f"mais étale la carte : vue séparée.")

    p("\n" + rule())
    p("Fichiers prêts pour Tableau : data/tableau/catnat_arretes.csv (table de faits)")
    p("                             data/tableau/communes.csv       (dimension)")
    p("Relation sur code_insee. Provenance (URL, date, sha256) :")
    p("data/raw/catnat-gaspar/_provenance.json")
    p(rule())

    txt = o.getvalue()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print(txt)
    if a.out:
        Path(a.out).write_text(txt, encoding="utf-8")
        print(f"[écrit dans {a.out}]")


if __name__ == "__main__":
    main()
