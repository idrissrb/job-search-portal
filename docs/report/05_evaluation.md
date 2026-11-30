# Phase 5 — Évaluation (Evaluation)

> Méthodologie CRISP-DM, phase 5. Structure suivant les 3 tâches officielles de la phase : évaluation des
> résultats par rapport aux objectifs → revue du processus → décision sur les étapes suivantes.
> Personne B (Idriss). Code : `src/ml/evaluate.py`. Reproduire : `python -m src.ml.evaluate` (comparaison) et
> `python -m src.ml.evaluate --analyse` (matrices de confusion, erreurs).

---

## 1. Évaluation sur les offres vérifiées à la main (« gold set »)

### 1.1 Pourquoi un autre test ?
Le test de la phase 4 compare le modèle à des étiquettes **justes à 62,6 %** : il mesure surtout si le modèle
reproduit les catégories des sites, erreurs comprises. L'évaluation de référence utilise les **200 offres
vérifiées à la main** (phase 3 § 3.3) :
- chaque modèle est entraîné sur **toutes les autres offres** (7 765, étiquettes faibles seulement) ;
- il n'a **jamais vu** les 200 offres vérifiées ;
- on compare ses prédictions aux étiquettes **humaines**.

On évalue aussi la **catégorie du site elle-même** comme si c'était un classifieur : c'est ce qu'un portail
sans ML afficherait.

### 1.2 Résultats (200 offres, étiquettes humaines — `reports/gold_eval.csv`)
| Classifieur | F1 macro | Accuracy |
|---|---|---|
| Baseline classe majoritaire | 0,006 | 0,050 |
| **Catégorie du site** (sans ML) | 0,584 | 0,595 |
| Baseline mots-clés | 0,650 | 0,655 |
| XGBoost | 0,714 | 0,735 |
| Random Forest | 0,725 | 0,745 |
| Naive Bayes | 0,753 | 0,760 |
| **Régression logistique** | **0,787** | **0,790** |

> ⭐ **Le modèle fait mieux que les étiquettes avec lesquelles il a appris** : 0,787 contre 0,584 pour les
> catégories des sites. Les erreurs des sites sont **dispersées** (chaque site se trompe à sa façon), alors que les
> bons exemples se ressemblent : en apprenant sur des milliers d'offres, le modèle retient la régularité et
> « lisse » le bruit. C'est l'idée de la **supervision faible**.

Le classement des modèles est le même que sur la validation croisée (phase 4) : le choix de la régression
logistique est confirmé.

### 1.3 Par domaine (régression logistique, `reports/gold_eval.json`)
| Domaine | F1 | Offres | | Domaine | F1 | Offres |
|---|---|---|---|---|---|---|
| Hôtellerie, Tourisme & Restauration | 1,00 | 5 | | BTP, Architecture & Immobilier | 0,74 | 11 |
| Ressources Humaines | 0,95 | 11 | | Informatique & Télécom | 0,73 | 10 |
| Service Client & Call Center | 0,92 | 20 | | Marketing, Communication & Design | 0,71 | 8 |
| Enseignement & Formation | 0,88 | 8 | | Autre | 0,67 | 5 |
| Finance, Comptabilité & Banque | 0,87 | 23 | | Santé & Pharmacie | 0,67 | 7 |
| Logistique & Transport | 0,84 | 16 | | Commercial & Vente | 0,65 | 20 |
| Électricité, Électronique & Mécanique | 0,80 | 24 | | Administration & Secrétariat | 0,62 | 10 |
| Industrie, Production & Qualité | 0,76 | 22 | | | | |

Avec 5 à 24 offres par domaine, ces F1 sont **indicatifs** (une offre de plus ou de moins change beaucoup le
score) ; le F1 macro sur les 200 offres est plus fiable.

## 2. Analyse des erreurs

### 2.1 Matrice de confusion
*Figures : `reports/figures/confusion_test.png` (1 593 offres de test) et `reports/figures/confusion_gold.png`
(200 offres vérifiées).* Confusions les plus fréquentes sur le test (`reports/top_confusions.csv`) :
| Vrai domaine → prédit | Offres | % du vrai domaine |
|---|---|---|
| Électricité/Mécanique → Industrie | 22 | 15 % |
| Informatique → Marketing | 18 | 7 % |
| Industrie → Électricité/Mécanique | 17 | 11 % |
| Administration → Finance | 14 | 11 % |
| Informatique → Commercial | 14 | 6 % |

### 2.2 Les causes, offre par offre (`reports/gold_errors.csv`)
1. **Domaines voisins, frontières floues** : Électricité/Mécanique ↔ Industrie est la paire la plus confondue.
   Cause trouvée en lisant les erreurs : les offres de **maintenance**. Keejob les range dans « Maintenance /
   Qualité » (→ Industrie) alors que l'humain les classe en Électricité/Mécanique. Le modèle apprenait donc
   « maintenance = Industrie » : c'était un problème **d'étiquettes**, pas de modèle.
2. **Catégories de site trop larges** : « Informatique / Multimédia » (Keejob) contient des graphistes ; le modèle
   avait appris « graphiste, designer, infographiste » comme des mots de l'informatique, alors que le contrat
   met le design dans Marketing.
3. **Le secteur de l'employeur l'emporte sur le métier** : « Clinique du centre recrute Assistante
   administrative » → prédit Santé. Le mot « clinique » pèse plus que le métier.
4. **Des titres trop courts ou génériques** (« Ouvrier », « Directeur général ») : peu d'information, confiance
   faible.
5. Sur 42 erreurs : dans **7**, le modèle a répété la mauvaise catégorie du site (il a appris le bruit) ; dans
   **14**, sa confiance était faible (< 0,4).

### 2.3 Itération : corriger les données, puis réévaluer
Les causes 1 et 2 viennent des étiquettes : on est **revenu à la phase 3** (règles sur le titre, phase 3 § 3.2),
puis on a réentraîné et réévalué sur les mêmes 200 offres :

| Régression logistique, 200 offres vérifiées | F1 macro | Accuracy | F1 Élec/Méca |
|---|---|---|---|
| Avant (étiquettes faibles seules) | 0,779 | 0,760 | 0,54 |
| Après les règles sur le titre | 0,782 | 0,785 | |
| Modèle final (+ doublons v3.2) | **0,787** | **0,790** | **0,80** |

Naive Bayes progresse aussi (0,707 → 0,753) et Random Forest (0,665 → 0,725) : l'amélioration vient bien des
**données**, pas d'un modèle en particulier. Sur le test à étiquettes faibles (phase 4), ce gain ne se voyait
presque pas : sans le gold set, on ne l'aurait pas mesuré.

## 3. Deux règles de décision choisies sur les données

### 3.1 Seuil de confiance → `autre`
Quand la probabilité du domaine prédit est **inférieure à 0,25**, `predict()` renvoie `autre` plutôt que de
deviner (la confiance réelle est gardée, et le portail peut l'afficher). Mesuré sur les 200 offres vérifiées :
| Seuil | Offres envoyées en `autre` | Exactitude sur les offres gardées | F1 macro global |
|---|---|---|---|
| aucun | 0 % | 74,5 % | 0,754 |
| 0,20 | 2 % | 76 % | 0,761 |
| **0,25** | **4 %** | **77 %** | **0,764** (meilleur) |
| 0,40 | 17,5 % | 81 % | 0,715 |
| 0,50 | 32 % | 85 % | 0,674 |

Au-delà de 0,40, trop de bonnes prédictions partent dans `autre` et le portail perd en utilité.

### 3.2 Domaine secondaire (contrat v3.2)
Constat : la classe principale est juste dans **78,5 %** des cas, mais la vraie classe est dans le **top 2 dans
93,5 %** ; **30 des 43 erreurs** sont des « presque bonnes réponses » (vraie classe = 2ᵉ choix du modèle).
Beaucoup d'offres sont réellement à cheval sur deux domaines (« Commercial technique en solutions
informatiques »). D'où `predict_top2()` : un **2ᵉ domaine** quand sa probabilité est **≥ 0,25**.
| Seuil | Offres avec un 2ᵉ domaine | 2ᵉ domaine = vrai domaine (erreurs rattrapées) | 2ᵉ domaine faux |
|---|---|---|---|
| 0,20 | 20 % | 19 | 21 |
| **0,25** | **9,5 %** | **11** | **8** |
| 0,30 | 4 % | 5 | 3 |

Sur les offres réelles du portail, **≈ 9–12 %** reçoivent un 2ᵉ domaine (surtout Élec/Méca ↔ Industrie) ; le
filtre par domaine du portail cherche aussi dans ce 2ᵉ domaine. Les deux seuils font partie de la version du
modèle (`…+t0.25+s0.25`) : les changer reclasse automatiquement toutes les offres.

## 4. Bilan par rapport aux critères de succès (phase 1 § 3.2)
| Critère | Cible | Résultat | |
|---|---|---|---|
| F1 macro sur l'échantillon vérifié | ≥ 0,70 | **0,787** | ✅ |
| Accuracy | ≥ 0,75 | **0,790** | ✅ |
| Meilleur que les baselines | nettement | 0,787 vs 0,650 (mots-clés) et 0,006 (majoritaire) | ✅ |
| Qualité des étiquettes faibles | mesurée | **62,6 %** justes sur 200 offres | ✅ |
| Prédictions incertaines → `autre` | seuil choisi | **0,25** (4 % des offres) | ✅ |
| Temps de prédiction | < 100 ms / offre | **1,7 ms** (domaine + 2ᵉ domaine) | ✅ |

## 5. Revue du processus et limites
- **Le gold set est petit** (200 offres, 5 à 24 par domaine) : le F1 macro est fiable à quelques points près,
  les F1 par domaine beaucoup moins. Les 200 offres ont été vérifiées par **une seule personne**.
- **Le bruit des étiquettes limite tous les modèles** : 37 % d'étiquettes faibles fausses à l'entraînement.
  Les gains les plus nets sont venus de meilleures données (catégories vagues écartées, règles sur le titre),
  pas de modèles plus complexes (XGBoost < régression logistique).
- **Une seule classe par offre** est parfois artificielle → atténué par le domaine secondaire.
- **Données dans le temps** : 55 % des offres d'entraînement viennent de l'archive Farojob (2019–2026) ; le
  vocabulaire des métiers évolue (IA, nouveaux outils) → réentraîner régulièrement avec les nouvelles offres
  collectées par le pipeline.

## 6. Étapes suivantes
1. **Déploiement** (phase 6, Fares) : le modèle final `tfidf-logreg-20261130-2231` est en production dans le
   pipeline et le portail, avec le domaine secondaire.
2. **Plus d'étiquettes manuelles**, en priorité dans les domaines les plus faibles (Administration, Commercial)
   et sur les offres où le modèle hésite (apprentissage actif).
3. **Nettoyer automatiquement les étiquettes douteuses** (offres où le modèle contredit fortement le site,
   *confident learning*), puis réentraîner.
4. **CamemBERT** (bonus) : un modèle de langue français qui comprend le contexte (« maintenance informatique »
   ≠ « technicien de maintenance ») ; à comparer sur le même gold set.

## Points clés pour la présentation
1. ⭐ **0,787 de F1 macro** sur 200 offres vérifiées, contre **0,584** pour les catégories des sites : le modèle
   fait mieux que ses propres étiquettes d'entraînement. Objectif 0,70 dépassé.
2. **Analyse des erreurs → correction des données → réévaluation** : Élec/Méca passe de 0,54 à 0,80 de F1
   (une vraie itération CRISP-DM).
3. **Deux règles choisies sur les données** : seuil de confiance 0,25 et domaine secondaire (top 2 juste à 93,5 %).
4. Limites : gold set petit, étiquettes bruitées → plus d'étiquettes manuelles, CamemBERT.
