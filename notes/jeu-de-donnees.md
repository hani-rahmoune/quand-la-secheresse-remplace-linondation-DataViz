# Jeu de données retenu — Arrêtés de catastrophe naturelle par commune

## Provenance
- **Source primaire** : base **GASPAR** (Gestion ASsistée des Procédures
  Administratives relatives aux Risques), qui centralise les arrêtés
  interministériels de reconnaissance de l'état de catastrophe naturelle
  publiés au Journal Officiel.
- **Publication** : data.gouv.fr — « Arrêtés de catastrophe naturelle par commune »
  https://www.data.gouv.fr/datasets/arretes-de-catastrophe-naturelle-par-commune
- **Licence** : Licence Ouverte v2 (lov2) — mise à jour du 20/07/2026
- **Complément spatial** : API officielle Découpage administratif
  https://geo.api.gouv.fr/communes (centroïde + population par commune)
- URLs exactes, dates et sha256 : `data/raw/catnat-gaspar/_provenance.json`

## De quoi ça parle
Une ligne = un arrêté reconnaissant une commune comme sinistrée pour un
risque donné. C'est ce qui déclenche l'indemnisation assurantielle. Donc la
donnée mesure **la reconnaissance officielle** d'une catastrophe, pas la
catastrophe elle-même — nuance à assumer dans la narration.

- 244 019 lignes après dédoublonnage (260 601 brutes)
- 34 598 communes — soit presque toutes les communes de France
- 101 départements, 18 régions, 1 256 EPCI
- période 1982 → 2025 (43 ans)

## Vérification des critères du sujet
| critère | statut | colonnes |
|---|---|---|
| catégorique | OK | `risque` (8 modalités), `departement`, `region`, `epci`, `outre_mer`, `dans_pnr` |
| numérique | OK | `duree_jours`, `delai_arrete_jours`, `population`, `nb_arretes`, `arretes_par_1000_hab` |
| temporel | OK | `date_debut`, `date_fin`, `date_arrete`, `annee`, `mois`, `decennie` |
| spatial | OK | `latitude`/`longitude` (centroïde), `code_insee`, `code_dep`, `region` |
| volume | OK | 244 019 lignes |

Jointure spatiale testée : **100 %** des lignes trouvent un centroïde de commune.

## Questionnement
**La sécheresse a-t-elle remplacé l'inondation comme principal risque
reconnu en France, et où ?**

Pistes déjà vérifiées sur les données (arrêtés par an, décennies comparables) :
- années 1980 : **9,7** arrêtés inondation pour 1 arrêté sécheresse
- années 2020 : **0,9** — la sécheresse est passée devant
- délai médian entre le début de l'événement et l'arrêté : 4 jours (1990s)
  → 276 jours (2020s) tous risques confondus — **mais c'est un effet de
  composition (paradoxe de Simpson), vérifié** :

  | délai médian (jours) | Inondations | Sécheresse |
  |---|---|---|
  | 1980s | 45 | 1264 |
  | 1990s | 16 | 1276 |
  | 2000s | 72 | 875 |
  | 2010s | 51 | 444 |
  | 2020s | 35 | 385 |

  Les inondations restent stables (1-2 mois) ; les arrêtés sécheresse sont
  devenus **plus rapides** (3,5 ans → 1 an). La moyenne globale monte
  uniquement parce que les arrêtés sécheresse, lents par nature (il faut
  attendre la fin de l'épisode pour l'évaluer), sont devenus majoritaires.
  Les « 4 jours » des années 1990 sont l'effet des tempêtes de 1999.

## Limites à annoncer
- Les décennies 1980 (1982-89) et 2020 (2020-mi-2025) sont incomplètes :
  normaliser par an avant toute comparaison.
- 16 582 lignes en doublon exact (commune, risque, dates) retirées ; la page
  de discussion data.gouv.fr signale aussi des dates décalées d'un jour.
- **Le jeu est dominé par quelques mégaévénements.** Vérifié : la date du
  25/12/1999 (tempêtes Lothar et Martin) produit à elle seule 26 716 arrêtés
  « mouvements de terrain » + 26 174 « inondations », soit ~22 % de tout le
  fichier sur une seule date. C'est l'explication du pic des années 1990.
  Conséquence : **une ligne n'est pas une catastrophe**, c'est une commune
  reconnue. Compter les lignes mesure l'étendue administrative, pas le nombre
  d'événements. Prévoir une vue « par événement » (risque + date de début)
  en plus de la vue « par arrêté ».
- L'année 2025 est partielle (494 lignes, arrêt fin juin) : à exclure ou à
  signaler explicitement sur les graphiques temporels.
- L'outre-mer ne pèse que 0,6 % des lignes mais étale la carte sur tout le
  globe : filtrer ou faire une vue séparée.
- Le centroïde de commune est un point, pas la zone réellement sinistrée.

## Correspondance des colonnes (schéma officiel → nos noms)
Le CSV brut n'a **aucune ligne d'en-tête**. Les noms ont d'abord été déduits du
contenu, puis **vérifiés** contre le schéma publié dans la description de la
ressource sur data.gouv.fr : les 16 colonnes correspondent, dans l'ordre.

| # | nom officiel | notre nom | gardé ? |
|---|---|---|---|
| 1 | `index` | `id` | oui |
| 2 | `code_geographique` | `code_insee` | oui |
| 3 | `libelle_geographique` | `commune` | oui |
| 4 | `epci` (code SIREN) | `siren_epci` | retiré |
| 5 | `libelle_epci` | `epci` | oui |
| 6 | `departement` (code) | `code_dep` | oui |
| 7 | `libelle_departement` | `departement` | oui |
| 8 | `region` (code) | `reg_code` → décodé en `region` | décodé |
| 9 | `ept` | `territoire` | retiré |
| 10 | `libelle_petr` | `petr` | retiré |
| 11 | `code_pnr` | `pnr_code` | retiré |
| 12 | `libelle_pnr` | `parc_naturel` | oui |
| 13 | `type_catastrophe` | `risque` | oui |
| 14 | `date_debut` | `date_debut` | oui |
| 15 | `date_fin` | `date_fin` | oui |
| 16 | `date_arrete` | `date_arrete` | oui |

⚠️ Une collision de sens à signaler : dans le schéma officiel `departement`
désigne le **code**, chez nous il désigne le **nom** (le code est dans
`code_dep`). Même remarque pour `epci` : officiellement le code SIREN, chez
nous le libellé.

Note : la documentation officielle signale elle-même un défaut d'encodage
lié au champ `libelle_petr` quand il contient une virgule — c'est la raison
pour laquelle la lecture du CSV se fait avec `quoting=QUOTE_NONE`.
