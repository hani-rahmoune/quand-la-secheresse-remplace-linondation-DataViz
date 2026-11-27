#!/usr/bin/env python
"""Preuve minimale pour la validation : 4 types de variables + volume.

Tient en une capture d'écran.
Usage : python -I scripts/preuve_pandas.py
"""
import sys
import pandas as pd

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
pd.set_option("display.width", 130, "display.max_columns", 20)

f = pd.read_csv("data/tableau/catnat_arretes.csv", encoding="utf-8-sig",
                dtype={"code_insee": str}, parse_dates=["date_debut"], low_memory=False)
d = pd.read_csv("data/tableau/communes.csv", encoding="utf-8-sig",
                dtype={"code_insee": str})

print(">>> f.shape")
print(f.shape)

print("\n>>> CATÉGORIQUE : f.risque.value_counts()")
print(f.risque.value_counts().to_string())

print("\n>>> TEMPOREL : f.date_debut.agg(['min','max'])")
print(f.date_debut.agg(["min", "max"]).to_string())

print("\n>>> NUMÉRIQUE : f[['duree_jours','delai_arrete_jours']].describe()")
print(f[["duree_jours", "delai_arrete_jours"]].describe().loc[["mean", "min", "max"]].round(0))

print("\n>>> SPATIAL : d[['commune','latitude','longitude','population']].head(3)")
print(d[["commune", "latitude", "longitude", "population"]].head(3).to_string(index=False))
print(f"({len(d):,} communes géolocalisées)".replace(",", " "))
