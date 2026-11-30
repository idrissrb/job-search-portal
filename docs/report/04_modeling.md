# Phase 4 — Modélisation (Modeling)

> Méthodologie CRISP-DM, phase 4. Structure suivant les 4 tâches officielles de la phase : choix des
> techniques → protocole de test → construction des modèles → évaluation des modèles.
> Personne B (Idriss). Code : `src/ml/train.py`, `src/ml/baselines.py`. Reproduire : `python -m src.ml.train`
> (→ `reports/model_comparison.csv`, `reports/test_metrics.json`, `models/classifier.joblib`).

---

## 1. Choix des techniques

### 1.1 Représentation du texte : TF-IDF
Chaque offre devient un vecteur de **50 000 dimensions** : un poids par mot ou paire de mots.
| Paramètre | Valeur | Pourquoi |
|---|---|---|
| `ngram_range` | (1, 2) | les paires de mots portent le sens : « chef chantier », « service client », « contrôle qualité » |
| `min_df` | 2 | un mot vu dans une seule offre est du bruit (faute de frappe, nom propre) |
| `max_df` | 0,9 | un mot présent dans 90 % des offres ne distingue rien |
| `sublinear_tf` | oui | 1 + log(fréquence) : un mot répété 10 fois ne compte pas 10 fois plus |
| `max_features` | 50 000 | taille du vocabulaire gardé (modèle de 8 Mo) |

### 1.2 Deux baselines (le modèle doit faire mieux)
| Baseline | Principe |
|---|---|
| **Classe majoritaire** | prédit toujours la classe la plus fréquente (`DummyClassifier`) : le score « sans rien apprendre » |
| **Mots-clés** | règles écrites à la main : ≈ 15 mots-clés par domaine (« comptable », « chantier », « téléconseiller »…), le domaine avec le plus de mots trouvés gagne (`KeywordClassifier`). Répond à la question : *le ML vaut-il mieux que des règles simples ?* |

### 1.3 Quatre classifieurs
| Modèle | Réglages | Pourquoi l'essayer |
|---|---|---|
| **Régression logistique** | `C=5`, `class_weight="balanced"` | modèle linéaire de référence pour le texte, rapide, donne des probabilités utilisables (seuil de confiance, domaine secondaire) |
| **Naive Bayes** (Complement NB) | `alpha=0,3` | classique pour le texte, très rapide ; la variante *Complement* est faite pour les classes déséquilibrées |
| **Random Forest** | 300 arbres, `class_weight="balanced_subsample"` | non linéaire, robuste |
| **XGBoost** | 300 arbres, profondeur 6, `learning_rate=0,1` | gradient boosting, souvent le meilleur sur données tabulaires |

`class_weight="balanced"` donne plus de poids aux petites classes (RH, Autre), pour compenser le
déséquilibre ×10,6 vu en phase 2.

## 2. Protocole de test
1. **Découpage 80 / 20 stratifié** (graine 42) : 6 371 offres d'entraînement, **1 593 de test** mises de côté.
2. **Validation croisée stratifiée à 5 plis** sur l'entraînement pour comparer les modèles (moyenne ± écart-type).
3. Le meilleur modèle (hors baselines) est évalué **une seule fois** sur le test mis de côté.
4. Il est ensuite **réentraîné sur toutes les offres étiquetées** (7 964) et sauvegardé.
5. **Métrique principale : F1 macro** (moyenne des F1 des 15 classes, chacune comptant autant) ; accuracy en
   complément.

> **Limite de ce protocole** : le test est fait contre les **étiquettes faibles**, justes à 62,6 % seulement.
> Un modèle parfait n'y aurait pas 1,0 ! L'évaluation de référence se fait donc sur les **200 offres vérifiées à
> la main** (phase 5).

## 3. Construction des modèles
Chaque modèle est un **pipeline scikit-learn** complet : nettoyage (phase 3) → TF-IDF → classifieur. Le
pipeline entier est sauvegardé avec `joblib`, avec sa **version** (`tfidf-logreg-20261130-2231`) : le pipeline
de Fares la compare à celle de chaque offre et reclasse tout automatiquement quand un nouveau modèle arrive.

## 4. Résultats

### 4.1 Comparaison (validation croisée 5 plis, 6 371 offres, étiquettes faibles)
| Modèle | F1 macro | Accuracy | Temps (5 plis) |
|---|---|---|---|
| Baseline classe majoritaire | 0,018 | 0,154 | 37 s |
| Baseline mots-clés | 0,544 ± 0,021 | 0,561 | 37 s |
| **Régression logistique** | **0,692 ± 0,006** | **0,706** | 103 s |
| Naive Bayes | 0,647 ± 0,016 | 0,677 | 41 s |
| Random Forest | 0,648 ± 0,008 | 0,674 | 82 s |
| XGBoost | 0,650 ± 0,010 | 0,675 | **1 899 s (32 min)** |

**Modèle choisi : régression logistique.** Meilleur F1 macro, plus stable (écart-type 0,006), et 18 fois plus
rapide que XGBoost. Le texte en TF-IDF a beaucoup de dimensions et peu d'exemples par mot : un modèle linéaire
y est généralement plus fort que les arbres.

Sur le **test mis de côté** (1 593 offres, étiquettes faibles) : **F1 macro 0,681**, accuracy 0,699.

### 4.2 Ce que le modèle a appris (`reports/top_terms.csv`)
Mots avec le plus grand poids pour quelques classes (après nettoyage) :
| Domaine | Mots les plus caractéristiques |
|---|---|
| Informatique & Télécom | developpeur, informatique, web, solutions, applications |
| Finance, Comptabilité & Banque | comptable, comptabilite, finance, assurance, audit |
| Hôtellerie, Tourisme & Restauration | hotel, cuisine, restaurant, voyages, cuisinier |
| Service Client & Call Center | appels, televendeurs, teleconseiller, centre appels, televente |
| Ressources Humaines | rh, responsable rh, personnel, sourcing, talent |

Les mots appris sont ceux qu'un humain choisirait : le modèle est **interprétable**, ce qui a permis l'analyse
des erreurs de la phase 5.

### 4.3 Évolution au fil des itérations (test, étiquettes faibles)
| Étape | Données | F1 macro test |
|---|---|---|
| Premier essai | 200 offres d'échantillon | 0,52 |
| Keejob complet + échantillon Farojob | 984 | 0,49 |
| Catégories Keejob « par niveau » écartées | 984 | 0,59 |
| + Tanitjobs | 3 699 | 0,649 |
| + archive Farojob | 8 041 | 0,680 |
| + 200 étiquettes manuelles, règles sur le titre, doublons v3.2 | 7 964 | 0,681 |

Le plus grand gain vient de **plus de données** et de **meilleures étiquettes**, pas d'un modèle plus complexe.
Sur le test à étiquettes faibles, les derniers gains se voient peu : ils apparaissent sur les étiquettes
vérifiées à la main (phase 5).

## Points clés pour la présentation
1. **TF-IDF (mots + paires de mots) + 4 classifieurs**, comparés à 2 baselines, CV stratifiée à 5 plis.
2. **Régression logistique** : la meilleure (0,692), la plus stable, et rapide ; XGBoost 0,650 en 32 min.
3. Le modèle bat nettement les **mots-clés** (0,544) : le ML apporte quelque chose.
4. Le modèle a appris des **mots sensés** → interprétable.
