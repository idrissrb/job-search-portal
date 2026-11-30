# Phase 3 — Préparation des données (Data Preparation)

> Méthodologie CRISP-DM, phase 3. Structure suivant les 5 tâches officielles de la phase : sélection →
> nettoyage → construction (étiquettes, texte) → intégration (3 sites, doublons) → formatage.
> Nettoyage à la source (scrapers, contrat de données) : Personne A (Fares). Préparation pour le modèle :
> Personne B (Idriss), code dans `src/ml/` (`labels.py`, `preprocess.py`, `train.py`, `label_app.py`).

---

## 1. Sélection des données

| Étape | Offres | Retirées |
|---|---|---|
| Lignes lues dans les 4 CSV (`data/raw/*.csv`) | 8 348 | |
| Offres uniques (même `id` dans deux fichiers retiré) | 8 248 | 100 |
| Après retrait des **doublons** (règle du contrat v3.2.1) | 8 117 | 131 |
| Avec une **étiquette** utilisable et un texte non vide | **7 964** | 153 |

- **Entrées gardées** : `title` et `description` seulement (cf. phase 2 § 2.1).
- **Offres retirées de l'entraînement** : les copies (une même offre ne doit pas être à la fois dans
  l'entraînement et dans le test), et les offres **sans étiquette** (catégorie trop vague ou absente). Ces
  offres ne sont pas perdues pour le portail : le modèle les classe comme les autres.
- Une classe avec moins de 5 offres serait écartée (impossible à valider) : aucune n'est concernée.

## 2. Nettoyage du texte (`src/ml/preprocess.py`)

Nettoyage à la source par les scrapers (Fares) : HTML → texte (retours à la ligne gardés), valeurs vides et
mentions sans contenu (« Entreprise Anonyme », « Confidentiel », « - ») → NULL, conversion vers les **valeurs fixes
du contrat** (types de contrat, tranches d'expérience, niveaux d'études, 24 gouvernorats + « Étranger », dates au
format `AAAA-MM-JJ`), correction des descriptions coupées et des titres entièrement en arabe pris pour des valeurs
vides (bug repéré par Idriss pendant la vérification des données, `insights.md` point 22).

Nettoyage pour le modèle, dans l'ordre :
1. **Normalisation Unicode** (NFKC), minuscules, ligatures (œ → oe, æ → ae), accents retirés.
2. **Suppression du bruit propre aux offres** : URL, adresses e-mail, numéros de téléphone tunisiens, mentions
   « (H/F) ».
3. **Termes techniques protégés** avant la suppression de la ponctuation, sinon ils disparaissent ou se
   confondent : `c++` → `cplusplus`, `c#` → `csharp`, `.net` → `dotnet`, `node.js` → `nodejs`,
   `power bi` → `powerbi`, `call center` → `callcenter`, `génie civil` → `geniecivil`…
4. **Arabe gardé et normalisé** (diacritiques retirés ; أ إ آ → ا, ى → ي, ة → ه) : 1,7 % des offres en contiennent.
   Une première version supprimait l'arabe et laissait certaines offres **vides**.
5. **Mots vides** retirés (546) : français, anglais, arabe, lieux (« tunis », « sfax »…), et formules
   communes à toutes les offres (« sens », « rigueur », « maîtrise », « esprit d'équipe », « outils »…) qui ne
   disent rien du domaine. Des mots courants mais **utiles** sont gardés : « formation », « gestion »,
   « conseil », « commercial ».
6. Chiffres et mots d'une lettre retirés.

**Pondération du titre** : le titre est répété **3 fois** devant la description (`TITLE_WEIGHT = 3`), car il dit
souvent le plus sur le domaine. Exemple réel :

> Entrée : *« Développeur C++ / .NET (H/F) »* + *« Maîtrise de Node.js et Power BI. Contact : rh@x.tn,
> +216 22 333 444. سوسة »*
> Sortie : `developpeur cplusplus dotnet` ×3 + `nodejs powerbi سوسه`

Le nettoyage fait **partie du modèle sauvegardé** (première étape du pipeline scikit-learn) : `predict()`
reçoit le texte brut et le nettoie exactement comme à l'entraînement.

## 3. Construction des étiquettes

### 3.1 Étiquettes faibles (`src/ml/labels.py`)
Il n'existe pas d'étiquettes « officielles » : on construit la cible à partir de la **catégorie du site**.
- **Table de correspondance** des **169 catégories** des 3 sites vers les **15 domaines** du contrat
  (point de départ : l'étude de Fares, `docs/research/site_categories.md`). La comparaison ignore les majuscules,
  les accents et les espaces en trop.
- **9 catégories trop vagues** ne donnent **pas** d'étiquette (au lieu d'être mises dans `autre`, qui deviendrait
  un fourre-tout) : « Autres » (Farojob), « Stage », « Bureau d'études », « Science »… et les catégories Keejob
  **« Ingénieur / Industrie / Production »** et **« Technicien / Industrie / Production »**, qui regroupent par
  **niveau** et non par domaine (on y trouve des technico-commerciaux, du support informatique…). Les retirer
  a fait passer le F1 macro de test de **0,49 à 0,59** (984 offres, 2026-11-29).
- **Plusieurs catégories pour une offre** : on garde celles qu'on sait traduire, on ignore `autre` s'il existe
  un domaine précis, puis on prend le domaine le plus fréquent (en cas d'égalité, celui que le site affiche en
  premier).

### 3.2 Règles sur le titre (ajoutées après l'analyse des erreurs, phase 5)
Certaines catégories mélangent deux domaines. Un **titre clair** l'emporte alors sur la catégorie :
- titre contenant **« maintenance »** (sauf maintenance informatique/réseaux), « mécanicien », « électricien »
  → Électricité, Électronique & Mécanique (Keejob range la maintenance dans « Maintenance / Qualité » = Industrie) ;
- **« graphiste », « infographiste », « graphic designer »** → Marketing, Communication & Design (Keejob les range
  dans « Informatique / Multimédia »).

**305 étiquettes** changent (148 Industrie → Élec/Méca, 101 Informatique → Marketing). Effet mesuré en phase 5.

### 3.3 Vérification manuelle de 200 offres (`src/ml/label_app.py`)
- Petite application Streamlit : pour chaque offre, ✅ si l'étiquette faible est juste, sinon clic sur le bon
  domaine (ou « incertain »). Chaque réponse est enregistrée aussitôt dans `data/processed/labels_checked.csv`.
- **Échantillon stratifié de 200 offres**, fixé une fois pour toutes (graine 42) : au moins 10 offres par classe,
  **5 de plus** pour les classes que le premier modèle confondait (Industrie, Élec/Méca, Commercial, Service
  client, Finance), et 10 offres **sans étiquette faible**.
- Résultat : **119 confirmées, 81 corrigées**, aucune « incertaine » → étiquettes faibles justes à **62,6 %**.
- Ces 200 étiquettes servent **deux fois** : elles **remplacent** l'étiquette faible à l'entraînement du modèle
  final, et elles forment l'**ensemble de test de référence** (le modèle évalué dessus est entraîné **sans** elles,
  phase 5).

## 4. Intégration des 3 sources et doublons
- Les 3 CSV ont exactement les **mêmes colonnes** (contrat de données) : on les concatène directement.
- **Doublons** : `train.mark_duplicates()` appelle la **même fonction que le pipeline du portail**
  (`src/db.py::recompute_duplicates`, sur une base SQLite en mémoire). Il n'existe donc **qu'une seule
  implémentation** de la règle, partagée par l'entraînement, l'EDA et le portail. Règle v3.2.1 : même entreprise,
  même titre nettoyé (sans « (H/F) », sans le « | Ville » que Tanitjobs ajoute ; `+` et `#` gardés : « C++ » ≠ « C# »),
  dates à 30 jours maximum, même gouvernorat (ou inconnu) ; l'offre collectée en premier est l'originale.
  Résultat : **131 copies** retirées.
- **Pourquoi la règle a changé** (v3 → v3.2.1) : la règle exacte (même titre, même date) ratait **toutes** les paires
  Keejob/Tanitjobs (16 trouvées à la main : titres différents, dates à 1-3 semaines d'écart), et sans la condition sur
  le gouvernorat, **21 annonces pour deux villes différentes** auraient été fusionnées (`insights.md` point 18).
- Les règles du contrat (v1 → v3.2.1) ont été discutées et validées par les deux membres via le dépôt
  (`docs/handoff/`, revue de chaque pull request touchant le contrat).

## 5. Formatage pour scikit-learn
- `text` = titre ×3 + description (texte brut) ; `label` = code de classe stable (`info_telecom`,
  `elec_meca`…). Les noms affichés (« Informatique & Télécom ») ne servent qu'au portail et aux figures.
- **Découpage** : 80 % entraînement / 20 % test, **stratifié** par classe, graine 42 → **6 371 / 1 593** offres.

## Points clés pour la présentation
1. **Nettoyage adapté aux offres tunisiennes** : termes techniques protégés (C++, .NET), arabe gardé, formules
   génériques retirées, titre pondéré ×3.
2. **Étiquettes faibles** : 169 catégories → 15 domaines, catégories vagues écartées (+0,10 de F1).
3. **200 offres vérifiées à la main** : 62,6 % des étiquettes justes → base de l'évaluation honnête.
4. **Une seule règle de doublons** partagée avec le portail : 131 copies retirées.
