# Phase 1 — Compréhension du métier (Business Understanding)

> Méthodologie CRISP-DM, phase 1. Sujet 3 : *Job Search Portal* (mini-projet Machine Learning, RT4, 2026/2027).
> Structure suivant les 4 tâches officielles de la phase : objectifs métier → évaluation de la situation →
> objectifs data mining → plan de projet.

---

## 1. Objectifs métier

### 1.1 Contexte
En Tunisie, les offres d'emploi sont dispersées sur plusieurs sites spécialisés (Tanitjobs, Keejob, Farojob),
sur LinkedIn et dans des groupes Facebook. Chaque site a :
- sa **propre liste de catégories** (**169 catégories différentes** au total sur les trois sites : Keejob 35,
  Farojob 65, Tanitjobs 69 ; l'étude initiale des pages de catégories, `docs/research/site_categories.md`, en
  comptait 144, et 25 catégories Tanitjobs ne sont apparues qu'en scrapant les offres), souvent incohérentes entre elles : « Informatique / Multimédia »
  (Keejob), « Informatique » et « Technologie de l'information » (Tanitjobs), « Statistiques » (Farojob)… ;
- ses propres formats (lieu, type de contrat, date de publication) ;
- des offres **dupliquées** d'un site à l'autre.

Un chercheur d'emploi doit donc consulter plusieurs sites chaque jour, refaire les mêmes recherches avec des
filtres différents, et retrouve souvent la même offre plusieurs fois.

### 1.2 Problème métier
> **Comment permettre à un chercheur d'emploi tunisien de trouver, en un seul endroit et à jour, toutes les
> offres de son domaine, quel que soit le site d'origine ?**

La difficulté principale n'est pas seulement de collecter les offres, mais de les **ranger dans un même
référentiel de domaines métier**, alors que chaque site classe différemment (ou pas du tout) ses offres.

### 1.3 Parties prenantes (utilisateurs)
| Acteur | Besoin |
|---|---|
| **Chercheurs d'emploi** (jeunes diplômés, personnes en reconversion, étudiants cherchant un stage/PFE) | Voir toutes les offres d'un domaine en un seul endroit, filtrer par gouvernorat, type de contrat, date |
| **Établissements de formation / clubs étudiants** | Orienter les étudiants vers les domaines qui recrutent |
| **Recruteurs / observateurs du marché** (secondaire) | Voir quels domaines et quelles régions recrutent le plus |

### 1.4 Objectifs métier
1. **Centraliser** les offres des trois principaux sites tunisiens dans un portail unique.
2. **Uniformiser** leur classement en **15 domaines métier** communs (définis dans `docs/DATA_CONTRACT.md`).
3. **Maintenir le portail à jour** automatiquement (rafraîchissement périodique, offres expirées masquées).
4. **Faciliter la recherche** : mots-clés, filtres (domaine, gouvernorat, contrat, source, date), lien vers l'offre originale.
5. **Donner une vue du marché** : nombre d'offres par domaine, par région, entreprises qui recrutent le plus.

### 1.5 Critères de succès métier
| Critère | Cible |
|---|---|
| Couverture | Les 3 sites (Tanitjobs, Keejob, Farojob) sont collectés |
| Volume | ≥ 2 000 offres dans la base à la fin du projet |
| Fraîcheur | Rafraîchissement automatique au moins toutes les 6 h |
| Doublons | Une même offre publiée sur plusieurs sites n'apparaît qu'une fois dans le portail |
| Utilité | Un utilisateur trouve les offres de son domaine **en une seule recherche**, au lieu de 3 sites |
| Démonstration | Portail fonctionnel en démonstration live lors de la soutenance |

---

## 2. Évaluation de la situation

### 2.1 Ressources
- **Équipe** : 2 personnes pour le développement — Personne A (collecte, base de données, portail) et
  Personne B (Machine Learning) — et un 3ᵉ membre pour la présentation.
- **Données** : pages publiques des offres sur Tanitjobs, Keejob et Farojob (titre, entreprise, lieu,
  contrat, expérience, niveau d'études, catégorie du site, description, date).
- **Outils** : Python, requests/BeautifulSoup, Selenium (si nécessaire), SQLite, pandas, scikit-learn,
  XGBoost, Streamlit, GitHub (code, issues, tableau de projet). Google Colab (GPU) pour CamemBERT en bonus.
- **Temps** : ≈ 3 semaines.

### 2.2 Exigences, hypothèses et contraintes
- **Exigence pédagogique** : appliquer la méthodologie CRISP-DM ; soutenance de 10 minutes.
- **Hypothèse clé** : la catégorie affichée par chaque site (`site_category`) est un **indicateur fiable,
  quoique bruité**, du domaine de l'offre → elle peut servir d'étiquette « faible » pour l'apprentissage,
  ce qui évite d'annoter des milliers d'offres à la main.
- **Hypothèse** : le titre et la description suffisent pour prédire le domaine (y compris pour les offres
  sans catégorie, ou venant d'une nouvelle source).
- **Contraintes** :
  - collecte **respectueuse** : uniquement des pages publiques, 1–2 s entre les requêtes, pas de requêtes
    parallèles, respect du `robots.txt` ;
  - pas de données personnelles de candidats : on ne collecte que les offres (informations publiées par
    les entreprises) ;
  - textes majoritairement en **français**, parfois en anglais, rarement en arabe.

### 2.3 Risques et plans de contournement
| Risque | Impact | Plan de contournement |
|---|---|---|
| Un site bloque le scraping (anti-bot, Cloudflare) ou change sa structure HTML | Moins de données | Selenium ; garder les données déjà collectées ; les 2 autres sites suffisent pour l'entraînement |
| Étiquettes faibles bruitées (catégorie du site incorrecte ou trop large) | Modèle moins précis, évaluation faussée | Vérification manuelle de ≈ 200 offres (#11) ; catégories vagues (« Autres ») exclues de l'entraînement |
| Classes déséquilibrées (≈ 14 % pour Industrie contre ≈ 1,5 % pour RH) | Petites classes mal prédites | Métrique **F1 macro**, `class_weight="balanced"`, regroupement de classes si nécessaire |
| Offres multi-domaines (ex. « Commercial IT ») | Ambiguïté | Règle de priorité dans `src/ml/labels.py` ; seuil de confiance → `Autre` si le modèle hésite |
| Farojob donne un historique ancien très volumineux | Biais vers Farojob | Analyse par source en EDA (#12), équilibrage ou pondération si nécessaire |
| Manque de temps | Fonctionnalités incomplètes | Priorité au pipeline complet simple (TF-IDF + LogReg) ; CamemBERT seulement en bonus |

### 2.4 Terminologie
| Terme | Signification |
|---|---|
| **Offre** | Une annonce d'emploi ou de stage collectée sur un site |
| **Catégorie du site** (`site_category`) | La catégorie telle qu'affichée par le site d'origine |
| **Domaine** (`predicted_domain`) | L'une des 15 classes communes du projet, prédite par le modèle |
| **Étiquette faible** (*weak label*) | Domaine déduit automatiquement de la catégorie du site, sans vérification humaine |
| **Doublon inter-sites** | Même offre publiée sur plusieurs sites (même titre, entreprise et date) |
| **F1 macro** | Moyenne du F1-score de chaque classe, chaque classe comptant autant (adaptée aux classes déséquilibrées) |

### 2.5 Coûts et bénéfices
- **Coûts** : uniquement du temps de développement ; outils gratuits et open source, hébergement local
  (ou Streamlit Community Cloud, gratuit).
- **Bénéfices** : gain de temps pour les chercheurs d'emploi (1 portail au lieu de 3 sites), vision
  unifiée du marché de l'emploi tunisien, base réutilisable (ajout de nouvelles sources, alertes, recommandation).

---

## 3. Objectifs data mining (Machine Learning)

### 3.1 Tâche ML
> **Classification supervisée multiclasse de texte** : à partir du **titre** et de la **description** d'une
> offre, prédire son **domaine métier** parmi **15 classes**.

- **Entrée** : `title` + `description` (texte libre, surtout en français).
- **Sortie** : `predicted_domain` (1 des 15 classes) + `confidence` (probabilité entre 0 et 1).
- **Étiquettes d'entraînement** : étiquettes faibles issues de `site_category` (via `src/ml/labels.py`),
  vérifiées manuellement sur un échantillon.
- **Modèles comparés** : TF-IDF + Régression Logistique, Naive Bayes, Random Forest, XGBoost ;
  CamemBERT (modèle de langue français) en bonus.
- **Pourquoi un modèle et pas seulement la catégorie du site ?** Certaines offres n'ont pas de catégorie,
  ou une catégorie trop vague (« Autres ») ; les catégories des sites sont incohérentes entre elles ; et le
  modèle peut classer des offres venant de **nouvelles sources** (LinkedIn, Facebook) qui n'ont pas de catégorie.

### 3.2 Critères de succès data mining
| Critère | Cible |
|---|---|
| **F1 macro** sur l'échantillon vérifié manuellement | ≥ **0,70** |
| Accuracy | ≥ 0,75 |
| Comparaison à une baseline | Le meilleur modèle dépasse nettement la baseline « classe majoritaire » et une baseline par mots-clés |
| Qualité des étiquettes faibles | Mesurée sur ≈ 200 offres vérifiées (taux d'accord rapporté) |
| Confiance | Seuil choisi pour que les prédictions incertaines soient classées `Autre` plutôt que dans un mauvais domaine |
| Temps de prédiction | < 100 ms par offre (classification en temps réel dans le pipeline) |

---

## 4. Plan de projet

| Semaine | Phase CRISP-DM | Personne A (Fares) | Personne B (Idriss) |
|---|---|---|---|
| 1 | 1. Compréhension du métier, 2. Compréhension des données | Scrapers Keejob et Farojob, base SQLite | Compréhension du métier, référentiel des 15 domaines + correspondance des catégories, nettoyage du texte |
| 2 | 2. Données, 3. Préparation, 4. Modélisation, 5. Évaluation | Scraper Tanitjobs, pipeline (dédoublonnage + classification), rafraîchissement automatique | Vérification manuelle des étiquettes, EDA, entraînement et comparaison des modèles, évaluation |
| 3 | 6. Déploiement | Portail Streamlit (recherche, filtres, statistiques) | Sauvegarde du modèle + `predict()`, CamemBERT (bonus) |
| Fin | — | Rapport, slides et démonstration (les 2), présentation à 3 (10 min) | |

Suivi : issues et tableau de projet GitHub (un ticket par tâche, assigné à A ou B).

---

## Points clés pour la présentation (≈ 1,5 min, présentés par le 3ᵉ membre)
1. **Le problème** : offres d'emploi dispersées sur 3+ sites, 169 catégories incohérentes, doublons.
2. **Notre solution** : un portail unique qui collecte, dédoublonne et **classe automatiquement** chaque offre dans 15 domaines.
3. **Pour qui** : chercheurs d'emploi, étudiants (stages/PFE), établissements de formation.
4. **Objectif ML** : classification de texte en 15 classes, objectif F1 macro ≥ 0,70.
5. **Critères de succès** : 3 sites, ≥ 2 000 offres, mise à jour toutes les 6 h, démo live.
