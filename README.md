# Quand la sécheresse rattrape l'inondation

**40 ans d'arrêtés de catastrophe naturelle en France (1982-2024)**

Projet de datavisualisation réalisé avec Tableau Public.
**RAHMOUNE Hani · BELGACEM Ala**

**[Voir la narration sur Tableau Public](https://public.tableau.com/app/profile/hani.rahmoune/viz/Quandlascheresseremplacelinondation/Histoire)** (accessible sans compte)

![Narration](assets/0-histoire.png)

## La question

Quand une inondation ou une sécheresse frappe une commune, l'État publie un **arrêté de catastrophe naturelle**, qui ouvre le droit à indemnisation. Nous avons analysé les 244 000 arrêtés publiés depuis 1982 pour répondre à une question :

> **La sécheresse est-elle en train de remplacer les inondations, et où ?**

## Ce que montrent les données

### 1. La sécheresse rattrape les inondations
Les arrêtés sécheresse n'apparaissent qu'à la fin des années 1980. Entre 1989 et 1998, la sécheresse représentait **27 %** des arrêtés sécheresse et inondation. Entre 2020 et 2024, elle en représente **53 %**. Les inondations baissent un peu (environ 2 700 puis 1 950 arrêtés par an), mais c'est surtout la sécheresse qui augmente (environ 1 000 puis 2 200 par an). Le pic de 1999 correspond aux tempêtes Lothar et Martin : un seul événement, plus de 26 000 arrêtés inondation.

![Évolution](assets/1-evolution.png)

### 2. Une diagonale de la sécheresse
Entre 2010 et 2024, la sécheresse domine sur une diagonale du Nord-Est au Sud-Ouest. Les côtes, les montagnes et le Nord sont dominés par les inondations. Les arrêtés sécheresse concernent surtout les maisons fissurées sur les sols argileux : la carte reflète donc aussi la géologie.

![Carte](assets/2-carte.png)

### 3. Région par région
Entre 1989-1998 et 2010-2024, la sécheresse devient majoritaire dans 4 régions : Bourgogne-Franche-Comté (**5 % à 68 %**), Auvergne-Rhône-Alpes (8 % à 58 %), Grand Est (3 % à 55 %) et Occitanie (32 % à 54 %). Elle recule en Centre-Val de Loire (82 % à 57 %) et en Île-de-France (57 % à 35 %). La Bretagne n'a presque pas bougé (0 % à 4 %).

![Régions](assets/3-regions.png)

### 4. Deux risques très différents
Un arrêté inondation couvre 3 jours en médiane. Un arrêté sécheresse couvre en général un trimestre (91 jours), car la sécheresse est reconnue saison par saison.

![Durée](assets/4-duree.png)

### 5. Un délai trompeur
Tous risques confondus, le délai avant l'arrêté passe de 34 à 276 jours. Pourtant, séparés par risque, le délai des arrêtés sécheresse passe de **plus de 3 ans** (années 1990) à **environ 15 mois** (années 2010) et celui des inondations reste stable. Le délai global monte seulement parce que les sécheresses, longues à évaluer, sont devenues majoritaires (paradoxe de Simpson).

![Délai](assets/5-delai.png)

## Données

| Source | Contenu |
|---|---|
| [Arrêtés de catastrophe naturelle par commune](https://www.data.gouv.fr/datasets/arretes-de-catastrophe-naturelle-par-commune) (base GASPAR, data.gouv.fr, Licence Ouverte v2) | 260 601 arrêtés, 1982-2025 |
| [geo.api.gouv.fr](https://geo.api.gouv.fr/communes) | centroïde et population des 34 969 communes |

Nettoyage effectué (`scripts/build_catnat_tableau.py`) :
- le CSV brut n'a **pas d'en-tête** : les 16 colonnes ont été nommées puis vérifiées contre le schéma officiel publié sur data.gouv.fr
- **16 582 doublons** exacts retirés (244 019 lignes conservées)
- codes région de l'outre-mer réparés (écrits sans le zéro initial dans la source)
- jointure spatiale avec les communes : **100 %** des lignes géolocalisées
- deux tables pour Tableau (arrêtés + communes) reliées par `code_insee`, pour ne pas compter la population une fois par arrêté

## Structure du dépôt

```
assets/      captures des tableaux de bord (exportées depuis Tableau Public)
tableau/     classeur Tableau (.twbx, données incluses)
scripts/     scripts Python : téléchargement, profilage, nettoyage
notes/       description du jeu et des colonnes
data/raw/    provenance du jeu (URL, date, sha256), données non versionnées
```

## Reproduire

Python 3.12 avec pandas et requests (`requirements.txt`).

```bash
# 1. télécharger le jeu (dans data/raw/catnat-gaspar/)
python -I scripts/fetch.py catnat-gaspar "https://static.data.gouv.fr/resources/arretes-de-catastrophe-naturelle-par-commune/20260720-124514/catnat.csv"

# 2. nettoyer et produire les tables pour Tableau (data/tableau/)
python -I scripts/build_catnat_tableau.py

# 3. vérifier que le jeu contient les 4 types de variables demandés
python -I scripts/profile_dataset.py data/tableau/catnat_arretes.csv
```

Le classeur `tableau/*.twbx` s'ouvre directement avec Tableau Public (Desktop), sans relancer les scripts.

## Limites

- Les arrêtés mesurent une **reconnaissance officielle**, pas les dégâts réels.
- Une ligne correspond à une commune, pas à un événement : la seule date du 25/12/1999 représente 22 % du fichier.
- 86 % des épisodes de sécheresse commencent le premier jour d'un trimestre (enregistrement administratif), d'où l'absence d'analyse de saisonnalité.
- 1999 est exclue des comparaisons à cause des tempêtes. 2023 et 2024 sont incomplètes pour la sécheresse et 2025 est exclue.
