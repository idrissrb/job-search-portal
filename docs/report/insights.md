# Constats et réflexions à citer (rapport + présentation)

> Réserve de points montrant notre démarche d'analyse, classés par phase CRISP-DM. Chaque point : le constat,
> les chiffres, la source (pour le retrouver) et ce qu'il montre. **[A]** = partie Fares (collecte, pipeline,
> portail), **[B]** = partie Idriss (modèle) — on peut citer un point [B], mais c'est Idriss qui le détaille.
> Chiffres du 2026-11-29/30 (valeurs [B] mises à jour avec le modèle final, handoff I15). ⭐ = sélection proposée pour la présentation.

---

## 1. Business Understanding

1. ⭐ **Le ML est justifié par les données.** Sur 200 offres vérifiées à la main, la catégorie du site (traduite
   dans nos 15 domaines) n'est juste que dans **62,6 %** des cas. Le modèle final atteint un macro F1 de **0,787**
   (exactitude 79,0 %), contre
   **0,58** pour les catégories des sites et **0,65** pour des règles par mots-clés. [B]
   *Source : `reports/gold_eval.json`.* → Le modèle fait mieux que les sites eux-mêmes : c'est la valeur ajoutée du projet.
2. **Objectif de volume atteint avec des offres actuelles seulement** : **3 627 offres visibles** sur le portail
   (objectif ≥ 2 000), sans compter l'archive. [A] *Source : `data/jobs.db`.*

## 2. Data Understanding

3. **Collecte éthique, robots.txt lus et respectés** pour les 3 sites. Celui de Tanitjobs est très détaillé et
   commenté ; celui de Farojob **a changé entre notre étude et le scraping** (`Disallow: /*?` passé en commentaire)
   → on revérifie les règles avant chaque scraper. [A] *Source : `docs/research/sites_robots.md`.*
4. ⭐ **Keejob publie un `llms-full.txt`** (une ligne par offre active) et une version **Markdown** de chaque offre :
   une nouvelle tendance des sites, pensée pour les IA, qui nous a donné la source la plus propre. Son total
   (**884** offres) a été recoupé avec le compteur du site (« 884 offres d'emploi trouvées »). [A]
5. **Des volumes très inégaux** : Tanitjobs **2 799** offres disponibles, Keejob **884**, Farojob **28** sur les
   90 derniers jours. [A]
6. ⭐ **Farojob est en déclin** : ≥ 1 344 offres publiées en 2020 (année incomplète dans notre archive), puis 667
   (2021), 538, 369, 283, 105, et **60 en 2026** (≈ -95 %). Source historique plutôt qu'actuelle : utile pour
   **l'entraînement** (4 565 offres d'archive), presque inutile pour le **portail**. On ne voit que les offres
   publiées, pas le trafic des visiteurs. [A] *Source : `data/raw/farojob.csv` ; figure `reports/figures/eda_over_time.png` [B].*
7. ⭐ **169 catégories différentes pour décrire les mêmes métiers** : Keejob 35, Farojob 65, Tanitjobs 69.
   L'étude initiale en comptait 144 ; **25 catégories Tanitjobs** n'apparaissaient qu'en scrapant les offres
   (absentes des pages de catégories). [A][B] *Source : `src/ml/labels.py`, handoff F14.*
8. **Plusieurs catégories par offre, parfois contradictoires** : 1,95 en moyenne sur Keejob, 1,73 sur Tanitjobs,
   1,11 sur Farojob (ex. une offre Tanitjobs à la fois « Design, Marketing, Vente, Services à la clientèle,
   Digital Marketing »). [A]
9. ⭐ **Le champ « Métiers » de Keejob** ne liste souvent que des métiers précis (« Technicien Production ») et pas
   la catégorie. Sans correction, beaucoup d'offres n'auraient eu aucune étiquette → le scraper parcourt les
   **35 pages catégories** pour retrouver la catégorie de chaque offre. [A]
10. **Des durées de validité différentes** : Keejob et Tanitjobs ferment les offres **30 jours** après publication ;
    Farojob n'a **pas de date limite pour ~85 %** de ses offres, qui restent « postulables » sur le site pour
    toujours (même celles de 2019). [A]
11. ⭐ **La fenêtre de 90 jours pour Farojob est vérifiée** : sur 774 offres de plus de 90 jours ayant une date limite,
    **771 sont expirées** ; 3 sont « ouvertes », dont 2 avec des dates limites fantaisistes (2027). Rattraper la
    dernière demanderait de parcourir 784 pages à chaque run → limite connue et assumée. [A]
12. **Des champs hétérogènes** : Farojob n'a ni expérience, ni niveau d'études, ni mode de travail, et son « type »
    est souvent « Secteur privé » (pas un contrat) ; Tanitjobs mélange contrat et temps de travail
    (« CDI, Temps plein ») et cite le « Contrat al Karama » (aide à l'emploi) → règles de conversion vers les valeurs
    fixes du contrat de données. [A]
13. **Des tranches d'expérience incompatibles** : « 1 à 3 ans » (Tanitjobs) chevauche nos tranches `1-2 ans` et
    `2-5 ans` → règle de la **borne basse** (contrat v3.1, accord des deux membres) : **901 offres** passent de NULL
    à `1-2 ans`. [A]
14. **Des lieux en texte libre** (surtout Farojob) : adresses, arabe (« سوسة »), « Toute la Tunisie », plusieurs
    gouvernorats dans un même champ → règles d'extraction du gouvernorat (NULL si plusieurs). [A]
15. **Une forte concentration géographique** : sur Keejob, Tunis + Ariana + Ben Arous = **66 %** des offres
    (68 % avec La Manouba). [A][B] *Figure : `reports/figures/eda_governorates.png`.*
16. **Des informations souvent cachées** : salaire absent pour **44 %** des offres Keejob et **80 %** des offres
    Tanitjobs (souvent « Confidentiel ») ; **12 %** des entreprises Keejob sont « Entreprise Anonyme ». [A]
17. **Des doublons à l'intérieur d'un même site** : **6** republications sur Keejob et **37** sur Tanitjobs (même
    offre, même description) → marquées comme copies, affichées une seule fois. [A]
18. ⭐ **Des doublons entre sites ratés par la règle stricte** : **16 paires** Keejob/Tanitjobs non détectées, car
    Tanitjobs ajoute « (H/F) | Ville » au titre et la même offre est publiée à 1-3 semaines d'écart → nouvelle
    règle (titre nettoyé + même entreprise + moins de 30 jours d'écart) proposée dans le contrat v3.2. [A]
19. **Des classes déséquilibrées** : 592 offres visibles en industrie contre **42** en RH ; l'archive Farojob est
    dominée par l'informatique. [B] *Figure : `reports/figures/eda_domains.png`.*
20. **Plusieurs langues** : surtout du français, un peu d'anglais, et des offres **entièrement en arabe**. [A][B]
20b. **Les recruteurs publient en semaine** : sur les 30 derniers jours, l'histogramme « offres publiées par jour »
    du portail montre un creux net chaque week-end (ex. 7-8, 14-15, 21-22 novembre) et des pics à ~150-200 offres
    par jour ouvré. [A] *Source : page Statistiques du portail (`/api/stats`).*

## 3. Data Preparation (qualité des données — bugs trouvés et corrigés)

21. **Descriptions Keejob coupées** quand elles contenaient leurs propres titres `##` : **20 offres** sans
    description → corrigé, testé, offres re-téléchargées. [A]
22. ⭐ **Un texte entièrement en arabe était pris pour un placeholder** (« - », « N/A ») et mis à NULL → titres
    vides. Repéré par **Idriss** en vérifiant les données (handoff I9) : bug commun aux 3 scrapers → bon exemple
    de contrôle croisé entre les deux membres. [A][B]
23. ⭐ **Les cookies de Farojob** : le site pose un cookie par offre consultée ; gardés, ils gonflent l'en-tête
    jusqu'à une **erreur HTTP 400 après ~300 pages** (1 744 échecs sur 2 050). Diagnostic : la même page répondait
    200 sans cookies → la session n'envoie plus de cookies. [A]
24. **Normalisation des valeurs manquantes** : « Entreprise Anonyme », « Confidentiel », « - »… → NULL
    (règle du contrat). [A]
25. **Un contrat de données entre les deux membres** : versions v1 → v3.2, codes de classe stables, règles écrites
    (NULL, formats de date, doublons, reclassification), et une **boîte de messages** dans le repo pour chaque
    échange. [A][B] *Source : `docs/DATA_CONTRACT.md` (changelog), `docs/handoff/`.*

## 4. Modeling / Evaluation

26. **Supervision faible** : le modèle apprend sur des étiquettes bruitées (63 % justes) mais fait mieux qu'elles :
    les erreurs des sites sont dispersées, les bons exemples se ressemblent. [B]
27. **Seuil de confiance 0,25** choisi sur les 200 offres vérifiées : ~4 % des offres passent en `autre`, macro F1
    0,754 → 0,764. [B]
28. ⭐ **Limite « une seule classe par offre »** : des offres sont réellement à cheval sur deux domaines
    (`elec_meca` / `industrie_production`, la paire la plus faible : F1 0,54 et 0,65) → **domaine secondaire**
    (contrat v3.2). [A][B]
29. **Catégories trop vagues écartées** : « Ingénieur / Industrie / Production » et « Technicien / Industrie /
    Production » ne servent plus d'étiquette → 853 offres Keejob étiquetées sur 884. [B]
30. **Pistes d'amélioration** : plus d'étiquettes manuelles, nettoyage des étiquettes douteuses (« confident
    learning »), n-grammes de caractères, poids du titre, CamemBERT. [A][B]
31. ⭐ **Top 2** : la classe principale est juste dans **78,5 %** des cas, mais la vraie classe est dans le **top 2
    dans 93,5 %** ; **30 des 43 erreurs** sont des « presque bonnes réponses » (vraie classe = 2ᵉ). Seuil du
    domaine secondaire 0,25 : 2ᵉ domaine sur ~10 % des offres (à 0,20 il serait plus souvent faux qu'utile, à 0,30
    il n'apparaîtrait presque jamais). [B] *Source : handoff I12.*
32. **Règles sur les titres** pour les catégories mélangées (« maintenance » → `elec_meca`, « graphic design » →
    `marketing_comm`) : macro F1 0,779 → **0,787** (modèle final), F1 d'Électricité/Mécanique **0,54 → 0,80**. [B]
33. **Figures d'EDA et matrices de confusion** prêtes : `reports/figures/eda_*.png`, `confusion_gold.png`,
    `confusion_test.png`. [B]

## 5. Deployment (architecture et choix techniques)

34. **Scraping poli et mesuré** : 1,5 s entre deux requêtes, jamais en parallèle sur un même site ; un run complet
    des 3 sites ≈ 1 h 45. [A]
35. ⭐ **Run rapide / run complet** : Keejob en **1 s au lieu de 25 min** en ne téléchargeant la page détail que pour
    les nouvelles offres ; un run complet chaque nuit garde tous les champs à jour (contrat v3.1). [A]
36. **Robustesse** : écriture offre par offre (décidée après avoir **perdu 35 min** de scraping), verrou « un seul
    run à la fois » (vu en vrai : 3 runs refusés proprement), logs horodatés, codes de sortie 0/1/2. [A]
37. ⭐ **Reclassification automatique** : un nouveau modèle est reconnu par sa version et toutes les offres sont
    reclassées sans re-scraping (884 offres Keejob reclassées en une passe à l'arrivée du modèle final). [A][B]
38. **Scheduler** : run complet à 03:00, runs rapides à 09:00, 15:00, 21:00 (heure de Tunis), chaque run dans un
    **nouveau processus** → le dernier modèle est toujours chargé, un plantage n'arrête pas le scheduler. [A]
39. **Choix du frontend** : de Streamlit vers **FastAPI + React / TypeScript / Tailwind CSS**, pour un design sur
    mesure et une architecture API + frontend (accord des deux membres, aucune techno imposée par le sujet). [A]
40. **Hébergement sur un serveur personnel** (Docker + Tailscale : accès privé et chiffré), avec des contraintes
    réelles : 4 Go de RAM partagés avec d'autres services, ports réservés. [A]
41. **Transparence éthique** : pendant l'exploration, une requête accidentelle vers une URL interdite par le
    robots.txt de Farojob (`/jobs/feed/`) ; le scraper filtre maintenant ces URL. [A]

---

### Sélection pour la présentation (⭐)
1 (le ML bat les sites) · 4 (`llms-full.txt`) · 6 (déclin de Farojob) · 7 (169 catégories) · 9 (« Métiers » Keejob) ·
11 (fenêtre de 90 jours vérifiée) · 18 (doublons entre sites) · 22 (bug de l'arabe trouvé par le coéquipier) ·
23 (cookies Farojob) · 28 + 31 (domaine secondaire, top 2 = 93,5 %) · 35 (1 s au lieu de 25 min) ·
37 (reclassification automatique).
