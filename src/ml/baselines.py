"""Baselines and model wrappers for training. Owner: Person B (Idriss).

- KeywordClassifier: hand-written keyword rules per class — the "is ML worth it?" baseline
  promised in the business understanding (docs/report/01_business_understanding.md §3.2).
- LabelEncodedXGB: XGBoost needs integer labels; this wrapper keeps our string class codes
  (classes_, predict, predict_proba) so the saved pipeline works unchanged with predict().
"""
from __future__ import annotations

import numpy as np
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.preprocessing import LabelEncoder

from src.ml import labels as L

# Keywords are matched on CLEANED text (lowercase, no accents, see preprocess.clean_text).
KEYWORDS: dict[str, list[str]] = {
    L.INFO: ["developpeur", "developpement", "informatique", "logiciel", "web", "java", "python", "javascript",
             "php", "dotnet", "react", "angular", "nodejs", "fullstack", "frontend", "backend", "devops", "data",
             "datascience", "machinelearning", "reseau", "reseaux", "telecom", "cloud", "cybersecurite", "sql",
             "mobile", "android", "ios", "si", "erp", "odoo", "testeur", "qa"],
    L.COMM: ["commercial", "commerciale", "vente", "ventes", "vendeur", "vendeuse", "business", "prospection",
             "chiffre", "affaires", "negociation", "export", "import", "showroom", "magasin", "conseiller"],
    L.INDU: ["production", "qualite", "industrie", "industriel", "usine", "operateur", "operatrice", "textile",
             "agroalimentaire", "maintenance", "methodes", "lean", "process", "controle", "chimie", "plasturgie"],
    L.ELEC: ["electricite", "electrique", "electronique", "electromecanique", "mecanique", "mecanicien",
             "automatisme", "automaticien", "energie", "cablage", "soudeur", "automobile", "mecatronique"],
    L.FIN: ["comptable", "comptabilite", "finance", "financier", "financiere", "audit", "auditeur", "fiscal",
            "fiscale", "fiscalite", "banque", "bancaire", "assurance", "tresorerie", "gestion", "controleur"],
    L.MKT: ["marketing", "communication", "digital", "graphiste", "designer", "design", "community", "manager",
            "contenu", "redacteur", "seo", "publicite", "photographe", "video", "montage", "evenementiel"],
    L.ADM: ["administratif", "administrative", "assistante", "assistant", "secretaire", "secretariat",
            "accueil", "standardiste", "archivage", "saisie", "bureau", "direction"],
    L.SVC: ["callcenter", "teleconseiller", "televente", "serviceclient", "relation", "appels", "hotline",
            "support", "satisfaction", "francophone", "italophone", "germanophone", "anglophone"],
    L.LOG: ["logistique", "transport", "chauffeur", "livreur", "livraison", "magasinier", "stock", "achat",
            "achats", "approvisionnement", "supplychain", "transit", "douane", "entrepot"],
    L.BTP: ["btp", "chantier", "geniecivil", "architecte", "architecture", "batiment", "conducteur", "travaux",
            "topographe", "immobilier", "dessinateur", "metreur"],
    L.SANTE: ["pharmacien", "pharmacie", "medecin", "infirmier", "infirmiere", "sante", "medical", "medicale",
              "laboratoire", "biologie", "paramedical", "dentaire", "clinique", "delegue"],
    L.HOT: ["hotel", "hotellerie", "tourisme", "restaurant", "restauration", "cuisinier", "chef", "serveur",
            "reception", "receptionniste", "patissier", "barman", "animateur", "voyage"],
    L.ENS: ["enseignant", "enseignante", "professeur", "formateur", "formatrice", "enseignement", "ecole",
            "cours", "pedagogique", "educateur", "tuteur"],
    L.RH: ["rh", "recruteur", "recrutement", "paie", "talent", "talents", "humaines", "sirh", "personnel"],
    L.AUTRE: ["juriste", "avocat", "juridique", "droit", "consultant", "conseil", "agent", "securite",
              "gardiennage", "agriculture", "agricole", "sport", "coach"],
}


class KeywordClassifier(BaseEstimator, ClassifierMixin):
    """Predicts the class whose keywords appear most often in the (cleaned) text.
    Ties / no match -> the most frequent class seen in training."""

    def __init__(self, keywords: dict[str, list[str]] | None = None):
        self.keywords = keywords

    def fit(self, X, y):
        kw = self.keywords or KEYWORDS
        y = np.asarray(y)
        self.classes_ = np.unique(y)
        values, counts = np.unique(y, return_counts=True)
        self.majority_ = values[counts.argmax()]
        self.kw_ = {c: set(kw.get(c, [])) for c in self.classes_}
        return self

    def _scores(self, X) -> np.ndarray:
        scores = np.zeros((len(X), len(self.classes_)))
        for i, text in enumerate(X):
            tokens = text.split()
            for j, c in enumerate(self.classes_):
                scores[i, j] = sum(t in self.kw_[c] for t in tokens)
        return scores

    def predict(self, X):
        scores = self._scores(X)
        best = scores.argmax(axis=1)
        out = self.classes_[best].astype(object)
        out[scores.max(axis=1) == 0] = self.majority_
        return out

    def predict_proba(self, X):
        scores = self._scores(X) + 1e-9
        return scores / scores.sum(axis=1, keepdims=True)


class LabelEncodedXGB(BaseEstimator, ClassifierMixin):
    """XGBClassifier that accepts and returns string labels."""

    def __init__(self, n_estimators=300, max_depth=6, learning_rate=0.1, subsample=0.9,
                 colsample_bytree=0.5, n_jobs=-1, random_state=42):
        self.n_estimators = n_estimators
        self.max_depth = max_depth
        self.learning_rate = learning_rate
        self.subsample = subsample
        self.colsample_bytree = colsample_bytree
        self.n_jobs = n_jobs
        self.random_state = random_state

    def fit(self, X, y, sample_weight=None):
        from xgboost import XGBClassifier

        self.encoder_ = LabelEncoder().fit(y)
        self.classes_ = self.encoder_.classes_
        self.model_ = XGBClassifier(
            n_estimators=self.n_estimators, max_depth=self.max_depth, learning_rate=self.learning_rate,
            subsample=self.subsample, colsample_bytree=self.colsample_bytree, n_jobs=self.n_jobs,
            random_state=self.random_state, tree_method="hist", eval_metric="mlogloss",
        )
        self.model_.fit(X, self.encoder_.transform(y), sample_weight=sample_weight)
        return self

    def predict_proba(self, X):
        return self.model_.predict_proba(X)

    def predict(self, X):
        return self.encoder_.inverse_transform(self.model_.predict(X))
