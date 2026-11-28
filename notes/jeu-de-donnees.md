# Jeu de données

## Source
- Arrêtés de catastrophe naturelle par commune (base GASPAR), data.gouv.fr, Licence Ouverte v2
  https://www.data.gouv.fr/datasets/arretes-de-catastrophe-naturelle-par-commune
- Centroïde et population des communes : https://geo.api.gouv.fr/communes
- URL, date et sha256 du fichier téléchargé : `data/raw/catnat-gaspar/_provenance.json`

Une ligne correspond à une commune reconnue en état de catastrophe naturelle pour un risque et une période.

## Volume
- 260 601 lignes brutes, 244 019 après retrait des doublons
- 34 598 communes, 101 départements, 18 régions
- de 1982 à 2025

## Variables
| type | colonnes |
|---|---|
| catégorique | `risque`, `region`, `departement`, `epci`, `outre_mer`, `dans_pnr` |
| numérique | `duree_jours`, `delai_arrete_jours`, `population`, `nb_arretes` |
| temporel | `date_debut`, `date_fin`, `date_arrete`, `annee`, `decennie` |
| spatial | `latitude`, `longitude`, `code_insee`, `code_dep` |

## Délai médian avant l'arrêté (jours)
| décennie | Inondations | Sécheresse |
|---|---|---|
| 1980 | 45 | 1264 |
| 1990 | 16 | 1276 |
| 2000 | 72 | 875 |
| 2010 | 51 | 444 |
| 2020 | 35 | 385 |

Tous risques confondus, le délai médian passe de 34 à 276 jours. C'est un effet de composition : la sécheresse, plus lente à reconnaître, est devenue majoritaire.

## Limites
- Les arrêtés mesurent une reconnaissance officielle, pas les dégâts.
- La date du 25/12/1999 (tempêtes Lothar et Martin) représente 22 % du fichier.
- Les décennies 1980 et 2020 sont incomplètes. 2025 est exclue des graphiques.
- Le centroïde de la commune n'est pas la zone réellement touchée.

## Colonnes
Le CSV brut n'a pas d'en-tête. Les noms viennent du schéma publié sur data.gouv.fr.

| # | nom officiel | nom utilisé |
|---|---|---|
| 1 | `index` | `id` |
| 2 | `code_geographique` | `code_insee` |
| 3 | `libelle_geographique` | `commune` |
| 4 | `epci` | `siren_epci` (retiré) |
| 5 | `libelle_epci` | `epci` |
| 6 | `departement` | `code_dep` |
| 7 | `libelle_departement` | `departement` |
| 8 | `region` | `region` (code converti en nom) |
| 9 | `ept` | retiré |
| 10 | `libelle_petr` | retiré |
| 11 | `code_pnr` | retiré |
| 12 | `libelle_pnr` | `parc_naturel` |
| 13 | `type_catastrophe` | `risque` |
| 14 | `date_debut` | `date_debut` |
| 15 | `date_fin` | `date_fin` |
| 16 | `date_arrete` | `date_arrete` |

Le champ `libelle_petr` contient parfois des guillemets mal fermés, d'où la lecture avec `quoting=QUOTE_NONE`.
