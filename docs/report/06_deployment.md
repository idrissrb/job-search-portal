# Phase 6 — Déploiement (Deployment)

> Méthodologie CRISP-DM, phase 6. Structure suivant les 4 tâches officielles de la phase : plan de déploiement →
> surveillance et maintenance → bilan final → revue du projet.
> Personne A (Fares). Code : `src/scraping/`, `src/pipeline.py`, `src/scheduler.py`, `src/app/` (API), `frontend/`
> (site), `deploy/` (mise en production). Portail en ligne : **https://jobsearch.tail09ac93.ts.net**.

---

## 1. Plan de déploiement

### 1.1 Architecture d'ensemble

```
 Keejob · Farojob · Tanitjobs                     (sites d'origine)
          │  3 scrapers polis (robots.txt, 1,5 s entre deux requêtes)
          ▼
 pipeline  ── stocke ──► SQLite data/jobs.db ◄── lit (lecture seule) ── API FastAPI ──► site React
    │ classe chaque offre avec predict_top2() (modèle d'Idriss)                 │
    │ recalcule les doublons                                                    ▼
    └── CSV bruts data/raw/ ──► entraînement (Idriss)              https://jobsearch.tail09ac93.ts.net
 scheduler : relance le pipeline 4 fois par jour
```

Tout tourne sur un **serveur personnel** (vieux portable sous Ubuntu Server), dans **Docker**, et le site est publié
par **Tailscale** (HTTPS automatique, sans ouvrir de port sur la box ni exposer l'adresse IP de la maison).

### 1.2 Collecte automatique : trois scrapers, trois stratégies

| Site | Source utilisée | Particularité traitée | Offres |
|---|---|---|---|
| **Keejob** | `llms-full.txt` (une ligne par offre active) + version **Markdown** de chaque offre + **35 pages catégories** | le champ « Métiers » d'une offre ne donne souvent qu'un métier précis, pas la catégorie | 884 (917 aujourd'hui) |
| **Tanitjobs** | liste `/jobs/?page=N` + données **JSON-LD** `JobPosting` de chaque offre (sans Selenium) | expérience « 1 à 3 ans » à cheval sur deux tranches → règle de la borne basse (contrat v3.1) | 2 799 (2 987 aujourd'hui) |
| **Farojob** | liste `/jobs/page/N/` + page de l'offre | site en déclin, ~85 % des offres sans date limite → fenêtre de **90 jours** pour le portail (vérifiée : 771 sur 774 vieilles offres datées étaient expirées) | 28 récentes (+ archive de 4 565 pour l'entraînement) |

**Collecte responsable** : `robots.txt` de chaque site lu et respecté (y compris ses changements entre l'étude et le
scraping), 1,5 s entre deux requêtes, jamais deux requêtes en même temps sur un même site, User-Agent normal, aucun
cookie conservé. Toutes les valeurs sont converties vers les **valeurs fixes du contrat de données**
(`docs/DATA_CONTRACT.md`) : type de contrat, tranche d'expérience, niveau d'études, gouvernorat, dates.

### 1.3 Le pipeline : collecter, classer, dédoublonner

`python -m src.pipeline` enchaîne, pour chaque site : scraping → stockage dans SQLite → **classification** de chaque
offre nouvelle ou modifiée avec `predict_top2()` (domaine principal + domaine secondaire éventuel) → recalcul des
**doublons** (règle v3.2.1 : même entreprise, même titre nettoyé, publiées à 30 jours maximum, même gouvernorat).

| Choix | Pourquoi |
|---|---|
| **Run rapide** (`--quick`) : la page détail n'est téléchargée que pour les **nouvelles** offres ; un **run complet** chaque nuit met tous les champs à jour (contrat v3.1) | Keejob passe de **~25 min à 1 s** ; un rafraîchissement des 3 sites prend 1 à 3 min au lieu de ~1 h 45 |
| **Écriture offre par offre** (générateurs Python, CSV vidé sur le disque à chaque ligne) | décidé après avoir perdu 35 min de scraping lors d'un arrêt : un plantage ne perd plus que l'offre en cours |
| **Reclassification automatique** : chaque offre garde la version du modèle qui l'a classée | quand Idriss livre un nouveau modèle, toutes les offres sont reclassées sans re-scraper (vu en production : 3 711 offres reclassées en une passe) |
| **Verrou** « un seul run à la fois », journal horodaté, codes de sortie 0 / 1 / 2 | le run rapide de 6 h ne peut jamais chevaucher le run complet de la nuit (vérifié : 3 runs refusés proprement) |
| Un site en panne n'arrête pas les autres | une erreur est journalisée, le site suivant est traité |

### 1.4 Le portail : une API et un site

**API FastAPI** (`src/app/`) : les offres **visibles** (originales, non expirées, vues par un scraping depuis moins de
7 jours) sont chargées en mémoire depuis la base, **en lecture seule**, et rechargées dès que le pipeline la modifie.

| Route | Rôle |
|---|---|
| `/api/offers` | recherche sans accents ni majuscules (« ingenieur » trouve « Ingénieur »), filtres, tri (récentes / date limite / pertinence), pages de 20 |
| `/api/offers/{id}` | une offre complète, avec ses copies sur les autres sites (« aussi publiée sur Tanitjobs ») |
| `/api/filters` | les valeurs de chaque filtre avec le **nombre d'offres qu'elles donneraient** pour la recherche en cours (facettes) |
| `/api/stats`, `/api/meta` | chiffres de la page Statistiques, date de mise à jour, version du modèle |

Une recherche répond en **quelques millisecondes** (3 600 offres en mémoire) ; les facettes en ~45 ms.

**Site React + TypeScript + Tailwind CSS** (`frontend/`) :
- page **Offres** : bande de recherche (mot-clé, gouvernorat, expérience, domaine), filtres (contrat, mode de travail,
  études, site, date, « salaire indiqué »), **cartes colorées selon le domaine prédit**, panneau **Détails** avec la
  **confiance du modèle** (barre) et le domaine secondaire, lien « Postuler sur Keejob » ; les filtres sont dans
  l'adresse (une recherche se partage par un lien) ; version téléphone ;
- page **Statistiques** : chiffres clés, offres publiées par jour (Recharts), barres par domaine, site, contrat et
  gouvernorat, chacune cliquable vers les offres correspondantes.

**Choix technique** : un premier plan prévoyait Streamlit ; nous sommes passés à **FastAPI + React** (accord des deux
membres, aucune techno imposée par le sujet) pour un design sur mesure et une architecture API + site, plus proche
d'une vraie application. Les types TypeScript sont gardés identiques aux modèles de l'API par un test automatique.

### 1.5 Mise en production

| Élément | Choix |
|---|---|
| Conteneurs | projet Docker Compose `jobsearch` : **sidecar Tailscale** (`ts`), **portail** (`portal`), **scheduler** |
| Image | une seule image : Node 24 compile le site, Python 3.12 lance tout, **mêmes versions** que les machines des deux membres (`requirements.txt`) ; utilisateur non root |
| Publication | le sidecar est une machine à part du réseau Tailscale, `jobsearch` ; **Funnel** rend le site public en HTTPS ; balise `noindex` : public mais non référencé par les moteurs de recherche, puisqu'il republie le contenu d'autres sites (chaque offre renvoie vers son site d'origine) |
| Code sur le serveur | `git clone` avec une **clé de déploiement en lecture seule** |

**Cohabitation avec les autres services du serveur** (une application web, une messagerie Matrix, une caméra de
surveillance) : aucun port publié, pas de modification de leur configuration Tailscale, limites de mémoire et de CPU
(portail 350 Mo, scheduler 700 Mo, sidecar 96 Mo ; 0,5 CPU maximum ; priorité basse). Vérification **avant / après** :
leurs 8 conteneurs intacts, **+150 Mo** de RAM pour tout le projet (en usage normal : portail ~100 Mo, scheduler
~50 Mo, sidecar ~20 Mo).

**Incident et correction** : la première construction de l'image (installation de toutes les bibliothèques), faite en
soirée, a ralenti l'autre application du serveur pendant quelques minutes (un contrôle de santé en échec, aucun
redémarrage). Décision : **les constructions d'image se font désormais la nuit**, entre 5 h et 7 h.

---

## 2. Surveillance et maintenance

### 2.1 Ce qui tourne tout seul (heure de Tunis)

| Quand | Quoi |
|---|---|
| **03:00** | run complet du pipeline (tous les champs mis à jour) |
| **09:00, 15:00, 21:00** | runs rapides (nouvelles offres) → **au plus 6 h** entre deux mises à jour |
| **~02:00** | sauvegarde de la base (copie cohérente avec la fonction de sauvegarde de SQLite, compressée, 7 jours gardés) |
| **toutes les 15 min** | le serveur regarde s'il y a un nouveau commit sur GitHub ; il l'applique **la nuit** (5 h – 7 h), jamais pendant un run ; si le portail n'est pas en bonne santé ensuite, **retour automatique** à la version précédente |
| **toutes les 30 min** (PC de Fares) | si le fichier du modèle a changé, il est envoyé au serveur, **testé dans l'image** (chargement + prédiction, sans réseau) avant d'être installé, l'ancien étant gardé ; puis toutes les offres sont reclassées |

La synchronisation du modèle a fonctionné en conditions réelles le 2026-11-30 : le modèle final d'Idriss
(`tfidf-logreg-20261130-2231`) a été détecté, testé, installé et appliqué à toutes les offres en moins d'une minute.

### 2.2 Que se passe-t-il quand… ?

| Situation | Comportement |
|---|---|
| Idriss livre un nouveau modèle | copié sur le PC de Fares → en production dans les 30 min ; un fichier cassé est **refusé** (testé : fichier corrompu, empreinte fausse) |
| On modifie le code (portail, scraper…) | merge sur `main` → appliqué la nuit suivante ; une construction ratée laisse l'ancienne version en ligne |
| Un site change sa structure ou tombe | ce site échoue (journal + code de sortie 1), les autres continuent ; les tests du scraper, faits sur de vrais extraits de pages, aident à corriger vite |
| Le serveur redémarre | les conteneurs repartent seuls (`restart: unless-stopped`) ; un créneau manqué de moins d'une heure est rattrapé (une seule fois), sinon le suivant prend le relais |
| On veut un nouveau site | un scraper avec `iter_offers()`, sa ligne dans le pipeline, une modification du contrat (accord des deux membres), ses catégories dans `labels.py` ; le portail l'affiche ensuite sans autre changement |

### 2.3 Où regarder

`data/logs/pipeline.log` (chaque run), `scheduler.log`, `cron.log` (mises à jour, sauvegardes), `model-install.log`
(modèles) ; `docker compose -f deploy/compose.yaml ps` / `logs`. Mode d'emploi complet : `deploy/README.md`.

---

## 3. Bilan par rapport aux critères de succès métier (phase 1 § 1.5)

| Critère | Cible | Résultat | |
|---|---|---|---|
| Couverture | les 3 sites collectés | Keejob, Tanitjobs, Farojob | ✅ |
| Volume | ≥ 2 000 offres dans la base | **3 932** offres en base, **3 765** visibles (2026-11-30), sans compter l'archive | ✅ |
| Fraîcheur | rafraîchissement ≤ 6 h | runs à 03:00, 09:00, 15:00, 21:00 ; un run rapide prend 1 à 3 min | ✅ |
| Doublons | une offre multi-sites n'apparaît qu'une fois | **126** copies masquées (republications et paires entre sites), liens « aussi publiée sur… » | ✅ |
| Utilité | les offres d'un domaine en une seule recherche | 15 domaines prédits par le modèle sur les 3 sites, filtres à facettes, domaine secondaire pour **444** offres (11 %) | ✅ |
| Démonstration | portail fonctionnel en direct | **en ligne et public** : https://jobsearch.tail09ac93.ts.net | ✅ |

Côté data mining, le modèle en production est celui évalué en phase 5 (F1 macro **0,787** sur les offres vérifiées
à la main) ; une prédiction prend 1,7 ms, négligeable dans un run.

---

## 4. Revue du projet

**Ce qui a bien marché**
- **Le contrat de données** (v1 → v3.2.1) et la **boîte de messages** dans le dépôt : chaque changement d'interface
  entre les deux membres était écrit, discuté et validé par une revue de pull request.
- **Tester sur les vraies données à chaque étape** : la plupart des bugs ont été trouvés ainsi (descriptions Keejob
  coupées, titres arabes vidés — repéré par Idriss —, cookies Farojob provoquant des erreurs 400 après ~300 pages,
  règle des doublons qui ratait toutes les paires entre sites).
- **Des tests automatiques** (100 tests Python, sans réseau) et le même environnement sur les deux machines.

**Difficultés**
- Trois sites, trois structures, trois vocabulaires (169 catégories) et trois façons d'indiquer l'expérience ou le lieu.
- Un site en déclin (Farojob) : il a fallu séparer ce qui sert à l'entraînement (l'archive) de ce qui sert au portail
  (les offres récentes).
- Un serveur partagé et modeste (3,2 Go de RAM) : chaque choix de déploiement a été pensé pour ne pas gêner les autres
  services.

**Limites**
- Les scrapers dépendent de la structure HTML des sites : une refonte d'un site demande de mettre à jour son scraper.
- La fenêtre de 90 jours de Farojob est une estimation (le site n'indique pas toujours si une offre est encore ouverte).
- Le portail tourne sur une seule machine personnelle : sa disponibilité dépend du courant et de la connexion de la
  maison.

**Perspectives**
- D'autres sources (pages carrières d'entreprises, LinkedIn dans le respect de ses conditions), des **alertes**
  par e-mail pour un domaine et une ville, des comptes utilisateurs avec favoris.
- Réentraîner régulièrement le modèle avec les offres collectées chaque jour par le pipeline (elles s'ajoutent déjà
  aux CSV bruts).

---

## Points clés pour la présentation

1. ⭐ **Démo en direct** sur https://jobsearch.tail09ac93.ts.net : une recherche, un filtre par domaine, une carte,
   le panneau Détails avec la confiance du modèle, la page Statistiques.
2. ⭐ **Run rapide : 1 s au lieu de 25 min** pour Keejob, et **reclassification automatique** quand le modèle change.
3. **Tout est automatique** : scraping 4 fois par jour, sauvegardes, mises à jour du code la nuit avec retour arrière,
   nouveau modèle testé avant d'être mis en production.
4. **Déploiement réfléchi** : Docker + Tailscale sur un serveur partagé, isolé des autres services ; un incident
   (ralentissement pendant une construction) compris et corrigé.
5. **Critères de succès** : les 6 critères métier de la phase 1 sont atteints (3 932 offres, ≤ 6 h, doublons masqués,
   portail public).
