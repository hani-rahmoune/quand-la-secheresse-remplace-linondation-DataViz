# Quand la sécheresse remplace l'inondation

**40 ans d'arrêtés de catastrophe naturelle en France (1982-2024)**

Projet de data visualisation réalisé avec Tableau Public.
**RAHMOUNE Hani · BELGACEM Ala**

👉 **[Voir la narration interactive sur Tableau Public](https://public.tableau.com/app/profile/hani.rahmoune/viz/Quandlascheresseremplacelinondation/Histoire)** (accessible sans compte)

![Narration](assets/0-histoire.png)

## La question

Quand une inondation ou une sécheresse frappe une commune, l'État publie un **arrêté de catastrophe naturelle**, qui ouvre le droit à indemnisation. Nous avons analysé les 244 000 arrêtés publiés depuis 1982 pour répondre à une question :

> **La sécheresse est-elle en train de remplacer les inondations, et où ?**

## Ce que montrent les données

### 1. La sécheresse rattrape les inondations
Dans les années 1980, on comptait près de **10 arrêtés inondation pour 1 arrêté sécheresse**. Dans les années 2020, la sécheresse est passée devant. Le pic de 1999 correspond aux tempêtes Lothar et Martin : un seul événement, plus de 50 000 arrêtés.

![Évolution](assets/1-evolution.png)

### 2. L'Est bascule, l'Ouest résiste
Depuis 2010, la sécheresse s'impose au centre et à l'est du pays. L'Ouest et le Nord restent marqués par les inondations.

![Carte](assets/2-carte.png)

### 3. Un basculement en une génération
En Bourgogne-Franche-Comté, la sécheresse est passée de **1 % à 68 %** des arrêtés. Même bascule en Auvergne-Rhône-Alpes (3 % → 58 %) et dans le Grand Est (1 % → 55 %). La Bretagne n'a presque pas bougé (0 % → 4 %).

![Régions](assets/3-regions.png)

### 4. Deux risques très différents
Une inondation reconnue dure 3 jours en médiane. Une sécheresse couvre une saison entière (91 jours).

![Durée](assets/4-duree.png)

### 5. Un délai trompeur
Tous risques confondus, le délai avant l'arrêté passe de 34 à 276 jours. Pourtant, séparés par risque, les arrêtés sécheresse sont devenus **trois fois plus rapides** et ceux pour inondation restent stables. La moyenne monte seulement parce que les sécheresses, longues à évaluer, sont devenues majoritaires (paradoxe de Simpson).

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
scripts/     pipeline Python : téléchargement, profilage, nettoyage, vérification
notes/       description du jeu, schéma des colonnes, fiche de validation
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

# 4. fiche de validation et preuve pandas
python -I scripts/valider_jeu_de_donnees.py
python -I scripts/preuve_pandas.py
```

Le classeur `tableau/*.twbx` s'ouvre directement avec Tableau Public (Desktop), sans relancer les scripts.

## Limites

- Les arrêtés mesurent une **reconnaissance officielle**, pas les dégâts réels.
- Une ligne correspond à une commune, pas à un événement : la seule date du 25/12/1999 représente 22 % du fichier.
- 86 % des épisodes de sécheresse commencent le premier jour d'un trimestre (enregistrement administratif), d'où l'absence d'analyse de saisonnalité.
- L'année 2025, incomplète, est exclue des graphiques.
