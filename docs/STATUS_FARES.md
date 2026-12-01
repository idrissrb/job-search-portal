# État du projet — côté Fares (Person A)

Résumé pour reprendre le travail dans une nouvelle session Claude Code (ou un autre compte).
À lire avec `CLAUDE.md`, `docs/PLAN.md`, `docs/DATA_CONTRACT.md` et les deux boîtes `docs/handoff/`.
Dernière mise à jour : 2026-12-01.

## ▶ Reprendre ici (session suivante)

État au 2026-12-01 : **le portail est déployé et public** sur le serveur maison `tandhim` :
**https://jobsearch.tail09ac93.ts.net** (Tailscale Funnel, ouvert depuis le 2026-11-30 ; `noindex`, pas de
référencement). Projet Compose `jobsearch` dans `~/jobsearch` (sidecar
Tailscale `ts`, `portal`, `scheduler`), aucun port publié, limites mémoire/CPU. Détails : `deploy/README.md`.
- **Automatique** : runs du scheduler (complet 03:00, rapides 09/15/21) ; `deploy/cron.sh` (cron, toutes les 15 min) :
  sauvegarde de la base vers 2 h (7 gardées), mises à jour du code **appliquées la nuit entre 5 h et 7 h** avec retour
  arrière si le portail n'est pas sain ; tâche Windows `jobsearch-sync-model` sur le PC de Fares : un nouveau
  `models\classifier.joblib` est envoyé, testé dans l'image puis installé (ancien gardé en `.prev`).
- **Incident du 2026-11-30** : la construction de l'image en journée a ralenti Tandhim quelques minutes (un contrôle de
  santé en échec, aucun redémarrage) → les constructions se font désormais la nuit. Vérification avant/après : les
  8 conteneurs de tandhim/messenger/camera intacts, `tailscale serve` du serveur inchangé, +150 Mo de RAM.

Suite possible :
1. **Rapport** : les 6 phases sont écrites (phase 6 : `docs/report/06_deployment.md`, chiffres validés par Idriss, F21).
2. **Présentation** (issues #17, #19, #20), en cours le 2026-12-01. Équipe de présentation à 3 :
   - partie 1 : **introduction, contexte, objectif et motivation** (en préparation avec Fares) ;
   - le ML : Idriss (#19) ;
   - **le portail et le déploiement : Dhiya (Person C)**, 3ᵉ membre de l'équipe ;
   - Fares choisit les points de `docs/report/insights.md` à garder (sélection ⭐ = proposition).
   Puis la répétition de la démo à trois.
3. Idriss réentraîne parfois : rien à faire, la synchronisation du modèle est automatique.

**Lancer le portail en local :** `uvicorn src.app.api:app` (http://127.0.0.1:8000) ou `cd frontend && npm run dev`.

## Ce qui est terminé (tout est mergé dans `main`)

| Partie | Fichiers | PR |
|---|---|---|
| Base SQLite (table `offers`, upsert, prédictions, doublons, `mark_seen`) | `src/db.py` | #28, #39 |
| Scraper Keejob (`llms-full.txt` + pages catégories + Markdown des offres) | `src/scraping/keejob.py` | #30 |
| Scraper Farojob (liste `/jobs/page/N/` + page offre ; 90 jours par défaut, `--all` = archive) | `src/scraping/farojob.py` | #32 |
| Scraper Tanitjobs (liste `/jobs/?page=N` + JSON-LD JobPosting ; pas de Selenium) | `src/scraping/tanitjobs.py` | #36 |
| Outils partagés (session polie sans cookies, gouvernorats, HTML→texte, CSV au fil de l'eau, logs) | `src/scraping/common.py` | — |
| Pipeline : scrape → stocke → classe (`predict()` d'Idriss) → doublons ; reclassification ; run rapide `--quick` ; verrou ; log ; codes de sortie 0/1/2 | `src/pipeline.py` | #39 |
| Scheduler : 03:00 run complet, 09/15/21 runs rapides (`--quick-runs`), heure de Tunis, un processus neuf par run | `src/scheduler.py` | #40 |
| Portail : API FastAPI (offres visibles en mémoire, recherche sans accents, filtres à facettes, stats) + site React/Vite/TS/Tailwind (style job board : bande de recherche noire, cartes pastel par domaine, filtres, panneau Détails, page Statistiques avec Recharts) | `src/app/`, `frontend/` | (PR du portail) |
| Contrat v3.1 (validé par Idriss) : expérience = borne basse ; runs rapides + run complet quotidien | `docs/DATA_CONTRACT.md` | #38 |
| Échantillons commités pour Idriss | `data/sample/*_sample.csv` | #33, #40 |

Tests : `pytest` (75 tests, sans réseau). Issues fermées : #2, #3, #4, #8, #9, #10.

## Données sur le PC de Fares (git-ignorées, déjà envoyées à Idriss)

| Fichier | Offres | Remarque |
|---|---|---|
| `data/raw/keejob.csv` | 884 | toutes les offres actives du 2026-11-29 |
| `data/raw/tanitjobs.csv` | 2 799 | toutes les offres disponibles du 2026-11-29 |
| `data/raw/farojob.csv` | 4 565 | **archive arrêtée volontairement** à 4 565 (toutes les offres 2021–2026 + une partie de 2019–2020) |

`data/jobs.db` contient pour l'instant les 884 offres Keejob, classées par un **modèle de test local**
(`models/classifier.joblib`, entraîné avec `python -m src.ml.train --data data/raw/keejob.csv --models logreg`).
Idriss réentraîne le vrai modèle sur les 3 CSV.

## Décisions prises (et pourquoi)

- **Objectif ≥ 2 000 offres** : atteint avec les seules offres actives (~3 700 : Keejob 884 + Tanitjobs 2 799 + Farojob ~20).
- **Archive Farojob = données d'entraînement seulement.** Farojob publie très peu (~15 offres en 2 mois).
  Proposition en attente de validation : **ne pas l'importer dans la base du portail**, sinon des offres de 2019
  seraient affichées comme actuelles pendant 7 jours (leur `last_seen_at` serait la date d'import).
- **Doublons** : la règle du contrat marque aussi les re-publications sur un même site (6 sur Keejob) ; le portail
  n'affiche que les originaux.
- **Hébergement** : sur le serveur maison de Fares (`tandhim`, Ubuntu Server, Docker, Tailscale ; détails dans son
  repo homelab, `homelab/camera/README.md`). Deux conteneurs : scheduler (`--quick-runs`) et portail.
  Portail publié avec `tailscale serve` sur un **nouveau port (proposé : 8446)**. Ne jamais toucher aux projets
  compose `tandhim` et `messenger` ni aux ports 443, 8448, 8443, 8445. Le serveur n'a que 4 Go de RAM :
  limites mémoire (~400 Mo pipeline, ~300 Mo portail) et priorité CPU basse.

## Bugs trouvés et corrigés (utile pour le rapport, partie collecte)

- Keejob : descriptions coupées quand elles contenaient leurs propres titres `##` (20 offres).
- `clean()` prenait un texte entièrement en arabe pour un placeholder et le mettait à NULL (signalé par Idriss, I9).
- Farojob : un cookie par offre consultée (`noo_jobs_<id>`) → en-tête trop gros → HTTP 400 après ~300 pages.
  La session n'envoie plus de cookies.
- Le scheduler `--run-now` lançait un run complet même en mode rapide.
- Éthique : une requête accidentelle vers `/jobs/feed/` (interdit par le robots.txt de Farojob) pendant l'exploration ;
  les scrapers filtrent maintenant ces URL.

## Prochaine étape : le portail (issue #14)

**Décision 2026-11-29 : React + Vite + TypeScript + Tailwind CSS** pour le frontend (`frontend/`), **FastAPI** pour
l'API (`src/app/api.py` + `src/app/data.py`). Aucune techno imposée par le sujet ; Idriss d'accord. Un seul serveur :
FastAPI sert `/api/...` et le site compilé (`frontend/dist`). Docker multi-étapes (Node compile, Python sert).
Réponses de Fares : avatars de métiers dans l'esprit de l'image, mais **pas une copie** (proposé : collection libre
Open Peeps, CC0, recolorée en vert, dans des cercles) ; tuiles Télétravail / Stage & SIVP / Nouvelles offres (24 h) ;
archive Farojob hors de la base du portail ; filtres en plus : expérience, niveau d'études, mode de travail,
« salaire indiqué », tri (récentes / date limite / pertinence).

Ancien plan Streamlit (remplacé par le plan React ci-dessus, garder pour l'historique) :

Plan validé dans les grandes lignes (rien n'est codé) :
0. Remplir la base : `python -m src.pipeline --from-csv data/raw/tanitjobs.csv`, puis `python -m src.pipeline --sources farojob`
   (90 jours). Keejob y est déjà → ~3 700 offres.
1. `src/app/data.py` : offres visibles (originaux, pas expirées, `last_seen_at` < 7 jours), recherche sans accents,
   filtres, doublons « aussi sur… » ; connexion SQLite en lecture seule ; cache 10 min.
2. Page **Offres** (`src/app/app.py`) : recherche, filtres (domaine via `DISPLAY_NAMES`, gouvernorat, contrat, site,
   date), cartes d'offres (lien vers le site, description dépliable), 20 par page.
3. Page **Statistiques** : chiffres clés, dernière mise à jour, version du modèle, graphiques par domaine / site /
   gouvernorat / contrat / jour.
4. Tests (`tests/test_app.py`, dont `streamlit.testing.AppTest`). 5. Essai dans le navigateur.

**Style voulu par Fares** : style « néo-brutaliste » d'un visuel de référence (un template ThemeHunk — on reprend le
**style**, jamais leur nom, leurs illustrations ni leurs textes) : fond blanc cassé, gros titres vert foncé très gras,
blocs lavande et jaune à coins arrondis, bordure noire et ombre noire décalée. Réalisation : `.streamlit/config.toml`
(thème clair) + `src/app/style.css`, polices Google (titres type « Archivo Black », texte « Inter »).
En-tête « Trouvez l'offre qui vous correspond » + recherche ; 3 tuiles colorées qui filtrent les vraies données.

**Questions encore ouvertes (à poser à Fares avant de coder) :**
1. Illustration de l'en-tête : SVG original simple, ou pas d'illustration ?
2. Les 3 tuiles : Télétravail / Stage & SIVP / Nouvelles offres (24 h) — ou d'autres raccourcis ?
3. Garder l'archive Farojob hors de la base du portail ? (recommandé)
4. Ajouter des filtres expérience / niveau d'études (présents sur Keejob et Tanitjobs, pas sur Farojob) ?

## Après le portail
- Déploiement sur `tandhim` (Dockerfile, compose, `tailscale serve` port 8446, scheduler `--quick-runs --run-now`).
- Partie de Fares dans le rapport CRISP-DM (collecte des données, déploiement) — à voir plus tard.

## Façon de travailler avec Fares
- Expliquer **avant** de coder, puis coder **étape par étape** en expliquant chaque étape (il veut comprendre).
- Quand il dit « ne code rien », seulement expliquer.
- Réponses en français.
