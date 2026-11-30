# Phase 2 — Compréhension des données (Data Understanding)

> Méthodologie CRISP-DM, phase 2. Structure suivant les 4 tâches officielles de la phase : collecte initiale →
> description → exploration → qualité des données.
> Collecte : Personne A (Fares). Exploration et qualité des étiquettes : Personne B (Idriss).
> Chiffres du 2026-11-30, reproductibles avec `python -m src.ml.eda` (→ `reports/eda_summary.json`, `reports/figures/eda_*.png`).
> Constats détaillés et sources : `docs/report/insights.md` (points 3 à 20).

---

## 1. Collecte initiale des données

| Site | Méthode (résumé — détails dans la partie de Fares) | Offres | Période |
|---|---|---|---|
| **Tanitjobs** | liste `/jobs/?page=N` + données JSON-LD `JobPosting` de chaque offre | 2 799 | offres en ligne le 2026-11-29 |
| **Keejob** | fichier `llms-full.txt` (une ligne par offre) + version Markdown de chaque offre + les 35 pages catégories (le champ « Métiers » d'une offre ne donne souvent que des métiers précis, pas sa catégorie) | 884 | offres en ligne le 2026-11-29 |
| **Farojob** | liste `/jobs/page/N/` + page de l'offre ; **archive** (arrêtée volontairement à 4 565 offres) pour l'entraînement ; le portail ne garde que les 90 derniers jours (28 offres) | 4 565 | 2019-06 → 2026-11 |
| **Total** | | **8 248** | |

- Collecte respectueuse : `robots.txt` lu et respecté, 1,5 s entre deux requêtes, jamais deux requêtes en parallèle
  sur un même site, User-Agent normal, aucun cookie gardé (cf. `insights.md` points 3, 23, 34).
- Format commun défini dans le **contrat de données** (`docs/DATA_CONTRACT.md`) : les mêmes colonnes pour les
  3 sites (titre, entreprise, gouvernorat, contrat, expérience, catégorie du site, description, dates…). Les CSV bruts
  (`data/raw/<site>.csv`) servent à l'entraînement ; la base SQLite `data/jobs.db` sert au portail.
- **Pourquoi l'archive Farojob ?** Le site est en déclin (≥ 1 344 offres publiées en 2020, **60 en 2026**,
  cf. `insights.md` point 6) : presque inutile pour le portail, mais **4 565 offres étiquetées** pour l'entraînement.

## 2. Description des données

### 2.1 Les champs utilisés par le modèle
| Champ | Rôle | Remplissage |
|---|---|---|
| `title` | **entrée** du modèle (pondérée ×3, cf. phase 3) | 100 % |
| `description` | **entrée** du modèle | 100 % (0 description vide après correction des scrapers) |
| `site_category` | source de l'**étiquette faible** (cible d'entraînement) | 99,8 % |
| `company`, `date_posted`, `governorate`, `source` | **détection des doublons** (pas des entrées du modèle) | variable, cf. § 4.2 |

Le modèle n'utilise **que le texte** (titre + description) : il doit pouvoir classer une offre venant d'un
site sans catégorie (LinkedIn, Facebook…) et ne pas dépendre des champs que certains sites n'affichent pas.

### 2.2 Volume et longueur des textes
- **8 248 offres uniques** (après suppression des offres présentes dans deux fichiers) ; médiane de
  **162 mots** par description.
- Descriptions plus courtes sur Farojob (médiane **140** mots) que sur Keejob (**191**) et Tanitjobs (**185**).
  *Figure : `reports/figures/eda_text_length.png`.*
- **Langues** : surtout du français, un peu d'anglais ; **1,7 %** des offres contiennent de l'arabe (certaines
  entièrement) → l'arabe est gardé et normalisé dans le nettoyage (phase 3).

### 2.3 Les catégories des sites : 169 façons de décrire les mêmes métiers
- Keejob **35** catégories, Farojob **65**, Tanitjobs **69** ; souvent incohérentes entre sites
  (« Informatique / Multimédia », « Technologie de l'information », « Statistiques »…).
- **Plusieurs catégories par offre** (1,95 en moyenne sur Keejob, 1,73 sur Tanitjobs, 1,11 sur Farojob),
  parfois contradictoires.
- **25 catégories Tanitjobs** n'apparaissaient qu'en scrapant les offres (absentes des pages de catégories) :
  la fonction `unknown_categories()` (`src/ml/labels.py`) les a détectées, elles ont été ajoutées à la table de
  correspondance.

## 3. Exploration des données

### 3.1 Répartition par domaine : classes déséquilibrées
*Figure : `reports/figures/eda_domains.png` (offres par domaine, empilées par site).*

| Domaine (étiquette faible) | Offres | | Domaine | Offres |
|---|---|---|---|---|
| Informatique & Télécom | 1 241 | | Service Client & Call Center | 394 |
| Commercial & Vente | 1 105 | | Santé & Pharmacie | 341 |
| Industrie, Production & Qualité | 789 | | Hôtellerie, Tourisme & Restauration | 337 |
| Finance, Comptabilité & Banque | 743 | | BTP, Architecture & Immobilier | 305 |
| Électricité, Électronique & Mécanique | 734 | | Logistique & Transport | 276 |
| Administration & Secrétariat | 662 | | Enseignement & Formation | 248 |
| Marketing, Communication & Design | 559 | | Autre | 236 |
| | | | Ressources Humaines | **117** |

- Rapport **10,6** entre la plus grande classe (Informatique) et la plus petite (RH).
- **Conséquences** : métrique **F1 macro** (chaque classe compte autant), `class_weight="balanced"` et
  validation croisée **stratifiée** (phase 4).
- **Biais par site** : l'archive Farojob est dominée par l'informatique, Tanitjobs par l'industrie et
  l'électricité/mécanique → on mélange les trois sites dans l'entraînement et le test.

### 3.2 Répartition dans le temps
*Figure : `reports/figures/eda_over_time.png`.* Keejob et Tanitjobs ne montrent que les offres **en ligne
aujourd'hui** (toutes publiées en 2026) ; Farojob est une **archive** (1 199 offres en 2019, 1 344 en 2020, puis
une baisse continue jusqu'à 105 en 2025). Les offres d'entraînement couvrent donc 7 ans : le vocabulaire des
métiers change peu, mais c'est une limite à garder en tête (§ 5 de la phase 5).

### 3.3 Répartition géographique
*Figure : `reports/figures/eda_governorates.png`.* Le gouvernorat est connu pour **90 %** des offres ;
le **Grand Tunis** (Tunis, Ariana, Ben Arous, La Manouba) en concentre **67,9 %** ; puis Sousse (713), Sfax (455),
Nabeul (318), Monastir (258) ; 205 offres sont à l'**étranger**.

## 4. Qualité des données

### 4.1 Valeurs manquantes (% de valeurs vides par site — `reports/eda_missing.csv`)
| Colonne | Keejob | Farojob | Tanitjobs |
|---|---|---|---|
| `title`, `description`, `date_posted` | 0 | 0 | 0 |
| `company` | 12,0 | 6,0 | 0 |
| `contract_type` | 0,8 | 94,6 | 8,0 |
| `experience` | 0 | 100 | 20,5 |
| `education_level` | 0,2 | 100 | 33,6 |
| `salary` | 43,8 | 99,1 | 80,0 |

Les champs nécessaires au **modèle** (titre, description) sont complets ; les champs du **portail**
(contrat, expérience, salaire) sont très inégaux selon le site — c'est une des raisons de n'utiliser que le
texte comme entrée.

### 4.2 Doublons
- **131 copies** sur 8 248 offres (1,6 %) avec la règle du contrat v3.2.1 : même entreprise, même titre nettoyé
  (sans « (H/F) », sans le « | Ville » de Tanitjobs), dates à **30 jours** maximum et même gouvernorat.
  L'ancienne règle (titre, entreprise et date **identiques**) n'en trouvait que **46** : elle ratait toutes les
  paires Keejob/Tanitjobs. Il existe aussi des republications **à l'intérieur d'un même site**.
- Les copies sont **retirées de l'entraînement** (sinon la même offre peut se retrouver à la fois dans
  l'entraînement et dans le test, ce qui gonfle les scores).

### 4.3 Qualité des étiquettes faibles — le constat central
- **98 %** des offres reçoivent une étiquette faible grâce à la table de correspondance (Keejob 96,7 %, Farojob
  97,4 %, Tanitjobs 99,5 %).
- Mais une étiquette n'est pas forcément **juste**. Vérification manuelle de **200 offres** (application
  `src/ml/label_app.py`, échantillon stratifié avec plus d'offres dans les classes confondues) :
  **seulement 62,6 %** des étiquettes faibles sont correctes (119 sur 190 offres qui en avaient une).
- Erreurs les plus fréquentes : offres de **maintenance** classées Industrie au lieu d'Électricité/Mécanique,
  Commercial au lieu de Finance ou de Service client, et des catégories trop larges (« Informatique /
  Multimédia » contient aussi des graphistes).
- **Conséquence pour la suite** : on ne peut pas évaluer le modèle seulement contre les étiquettes faibles.
  Les 200 offres vérifiées deviennent l'**ensemble de test de référence** (« gold set », phase 5).

## Points clés pour la présentation
1. **8 248 offres** de 3 sites, **169 catégories** différentes pour les mêmes métiers.
2. Classes **déséquilibrées** (×10,6) → F1 macro, poids équilibrés, CV stratifiée.
3. Les catégories des sites ne sont justes que dans **62,6 %** des cas → étiquettes « faibles » et bruitées.
4. **131 doublons** détectés (46 avec la règle stricte) et retirés de l'entraînement.
