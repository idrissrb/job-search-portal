"""Weak labels: map each site's own category (`site_category`) to one of the 15 contract classes.
Owner: Person B (Idriss).

Starting point: Fares's survey `docs/research/site_categories.md` (2026-11-29).
The class codes and display names must match `docs/DATA_CONTRACT.md` (v3) — tests check it.

Usage:
    weak_label("keejob", "Informatique / Multimédia")            -> "info_telecom"
    weak_label("farojob", "Comptabilité | Finance")               -> "finance_compta"
    weak_label("tanitjobs", "Catégorie inconnue")                 -> None   (unlabelled, kept out of training)
"""
from __future__ import annotations

import re
import unicodedata
from collections import Counter

# ---- the 15 classes of the data contract (v3), in contract order ----
# The DB, the CSVs, the labels and the model use the stable CODE; only the portal/report show DISPLAY_NAMES.
INFO = "info_telecom"
COMM = "commercial_vente"
INDU = "industrie_production"
ELEC = "elec_meca"
FIN = "finance_compta"
MKT = "marketing_comm"
ADM = "admin_secretariat"
SVC = "service_client"
LOG = "logistique_transport"
BTP = "btp_immobilier"
SANTE = "sante_pharma"
HOT = "hotellerie_tourisme"
ENS = "enseignement_formation"
RH = "rh"
AUTRE = "autre"

CLASSES: list[str] = [INFO, COMM, INDU, ELEC, FIN, MKT, ADM, SVC, LOG, BTP, SANTE, HOT, ENS, RH, AUTRE]

DISPLAY_NAMES: dict[str, str] = {
    INFO: "Informatique & Télécom",
    COMM: "Commercial & Vente",
    INDU: "Industrie, Production & Qualité",
    ELEC: "Électricité, Électronique & Mécanique",
    FIN: "Finance, Comptabilité & Banque",
    MKT: "Marketing, Communication & Design",
    ADM: "Administration & Secrétariat",
    SVC: "Service Client & Call Center",
    LOG: "Logistique & Transport",
    BTP: "BTP, Architecture & Immobilier",
    SANTE: "Santé & Pharmacie",
    HOT: "Hôtellerie, Tourisme & Restauration",
    ENS: "Enseignement & Formation",
    RH: "Ressources Humaines",
    AUTRE: "Autre",
}

# Site categories that are too vague to be a training label: offers with only these stay unlabelled.
# (They are NOT mapped to "autre", otherwise "autre" becomes a bag of random offers.)
UNLABELLED = None

# ---- per-site mapping: site category (as shown on the site) -> class ----
SITE_CATEGORY_MAP: dict[str, dict[str, str | None]] = {
    "tanitjobs": {
        "Informatique": INFO,
        "Technologie de l'information": INFO,
        "Télécommunications": INFO,
        "Commerce": COMM,
        "Vente": COMM,
        "Commerce de détail": COMM,
        "Developpement des affaires": COMM,
        "Industrie": INDU,
        "Agroalimentaire": INDU,
        "Textile": INDU,
        "Constrution métallique": INDU,
        "Controle Qualite": INDU,
        "Ingenierie": ELEC,
        "Mécanique": ELEC,
        "Electricité": ELEC,
        "Electronique": ELEC,
        "Automobile": ELEC,
        "Installation-Entretien-Reparation": ELEC,
        "Automatisme": ELEC,
        "Mécatronique": ELEC,
        "Comptabilité": FIN,
        "Finance": FIN,
        "Gestion": FIN,
        "Marketing": MKT,
        "Digital Marketing": MKT,
        "Design": MKT,
        "Administration": ADM,
        "Centres d'appels": SVC,
        "Services à la clientèle": SVC,
        "Achat - Approvisionnement": LOG,
        "Distribution": LOG,
        "Transport": LOG,
        "Supply chain": LOG,
        "Construction": BTP,
        "Immobilier": BTP,
        "Architecture d'intérieur": BTP,
        "Santé": SANTE,
        "Pharmaceutiques": SANTE,
        "Hôtellerie et Tourisme": HOT,
        "Enseignement": ENS,
        "Formation": ENS,
        "Ressources humaines": RH,
        "Consulting": AUTRE,
        "Agriculture": AUTRE,
        # added 2026-11-29 from the full run (F14, 25 categories missing, 337 mentions)
        "Assurances": FIN,
        "Banque": FIN,
        "Audit Interne": FIN,
        "Chimie": INDU,
        "Pétrolière": INDU,
        "Domotique": ELEC,
        "Restauration": HOT,
        "Biotechnologie": SANTE,
        "Services veterinaires": SANTE,
        "Media-Journalisme": MKT,
        "Recherche et Analyse de données": INFO,
        "Documentation": ADM,
        "Archive": ADM,
        "Education Physique": ENS,
        "Esthétique": AUTRE,
        "Juridique": AUTRE,
        "Sécurité": AUTRE,          # guards; a cybersecurity offer also has "Informatique", which wins over autre
        "Environnement": AUTRE,
        "Sport et Fitness": AUTRE,
        # too vague to be a label (another category of the offer decides)
        "Stage": UNLABELLED,        # a contract type, not a domain
        "Bureau d'études": UNLABELLED,  # mechanical, electrical or civil engineering
        "Stratégie-Planification": UNLABELLED,
        "Science": UNLABELLED,
        "Recherche": UNLABELLED,
        "Maison": UNLABELLED,
    },
    "keejob": {
        "Informatique / Multimédia": INFO,
        "Télécoms / Réseaux": INFO,
        "Commercial / Vente / Distribution": COMM,
        "Export / Transit": COMM,
        "Textile / Cuir": INDU,
        # Keejob groups these two by SENIORITY, not by domain (they contain technico-commercial, IT support,
        # hotliner… offers): too vague to be a label. With another category, that one decides.
        # Measured on 984 offers (2026-11-29): logreg test macro F1 0.49 -> 0.59.
        "Technicien / Industrie / Production": UNLABELLED,
        "Agent Polyvalent / Ouvrier Spécialisé": INDU,
        "Maintenance / Qualité": INDU,
        "Cosmétique / Parfumerie / Luxe": INDU,
        "Ingénieur / Industrie / Production": UNLABELLED,  # see "Technicien / Industrie / Production"
        "Électronique / Électricité / Énergie": ELEC,
        "Automobile / Moteurs / Engins Mécaniques": ELEC,
        "Comptabilité / Gestion Finance / Audit": FIN,
        "Banque / Assurances / Finance Marché": FIN,
        "Marketing / Publicité / Communication": MKT,
        "Journalisme / Traduction / Édition": MKT,
        "Culture / Audiovisuel": MKT,
        "Administration / Secrétariat": ADM,
        "Call Center / Télévente": SVC,
        "Achats / Logistique": LOG,
        "Transport / Livraison / Manutention": LOG,
        "Bâtiment Travaux Public Btp": BTP,
        "Architecture / Immobilier": BTP,
        "Santé / Paramédical / Optique": SANTE,
        "Chimie / Biologie / Physique": SANTE,
        "Tourisme / Hôtellerie / Restauration / Loisirs": HOT,
        "Enseignement / Formation": ENS,
        "Ressources Humaines / Social": RH,
        "Consultant / Étude / Conseil": AUTRE,
        "Direction / Management / Stratégie": AUTRE,
        "Agricuture / Agro-Alimentaire / Environnement": AUTRE,
        "Aéronautique / Aviation / Voyages": AUTRE,
        "Artisanat / Métiers De L'Art": AUTRE,
        "Droit / Fiscalité / Juridique": AUTRE,
        "Gardiennage / Sécurité": AUTRE,
    },
    "farojob": {
        "Informatique": INFO,
        "Statistiques": INFO,
        "Telecommunication": INFO,
        "Commerce": COMM,
        "Import / Export": COMM,
        "Agro-alimentaire": INDU,
        "Textile": INDU,
        "Confection": INDU,
        "Plasturgie": INDU,
        "Industrie Métalliques": INDU,
        "Production": INDU,
        "Maintenance industrielle": INDU,
        "Chimie": INDU,
        "Cosmétique": INDU,
        "Automobile": ELEC,
        "Industrie électro-mécaniques": ELEC,
        "Génie électrique": ELEC,
        "Energie": ELEC,
        "Aéronautique": ELEC,
        "Aviation": ELEC,
        "Hydraulique": ELEC,
        "Comptabilité": FIN,
        "Finance": FIN,
        "Gestion": FIN,
        "Audit": FIN,
        "Fiscalité": FIN,
        "Banque": FIN,
        "Assurances": FIN,
        "Economie": FIN,
        "Marketing": MKT,
        "Communication": MKT,
        "Audiovisuel": MKT,
        "Journalisme": MKT,
        "Rédaction": MKT,
        "Traduction": MKT,
        "Animation": MKT,
        "Décor": MKT,
        "Administratif": ADM,
        "Assistante de direction": ADM,
        "Documentation": ADM,
        "Call Center": SVC,
        "Langues": SVC,
        "Transport": LOG,
        "Logistique": LOG,
        "Immobilier": BTP,
        "Génie civil": BTP,
        "Architecture": BTP,
        "Santé": SANTE,
        "Biologie": SANTE,
        "Tourisme": HOT,
        "Cuisine": HOT,
        "Enseignement": ENS,
        "Formation": ENS,
        "Ressources Humaines": RH,
        "Psychologie": RH,
        "Consulting": AUTRE,
        "Management": AUTRE,
        "Agriculture": AUTRE,
        "Artisanat": AUTRE,
        "Droit": AUTRE,
        "Sécurité": AUTRE,
        "Sport": AUTRE,
        "Fonction Publique": AUTRE,
        "Physique": AUTRE,
        "Autres": UNLABELLED,  # Farojob's catch-all: no information about the domain
    },
}

SEPARATOR = " | "  # contract: several site categories are joined with " | " in site order


def normalize(text: str) -> str:
    """Lowercase, strip accents, unify apostrophes/dashes, collapse spaces — so small spelling
    differences between scrapes ("Electricité" vs "Électricité", extra spaces) still match."""
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = text.lower().replace("’", "'").replace("–", "-")
    return re.sub(r"\s+", " ", text).strip()


_NORMALIZED_MAP: dict[str, dict[str, str | None]] = {
    source: {normalize(cat): cls for cat, cls in cats.items()}
    for source, cats in SITE_CATEGORY_MAP.items()
}


def map_category(source: str, category: str) -> str | None:
    """Class of ONE site category, or None if unknown / too vague."""
    return _NORMALIZED_MAP.get(source, {}).get(normalize(category))


# Title rules (error analysis #13, 2026-11-30): some site categories mix domains, so a few clear job titles
# override the site's label. Matched on normalize(title) (lowercase, no accents).
#  - maintenance: Keejob "Maintenance / Qualité" -> industrie, but maintenance technicians are elec_meca
#    (11 of the 48 errors on the hand-checked offers). IT maintenance is left alone.
#  - graphic design: Keejob "Informatique / Multimédia" puts graphic designers in info_telecom, while the
#    contract puts Design in marketing_comm.
TITLE_RULES: list[tuple[re.Pattern, str]] = [
    (re.compile(r"\bmaintenance\b(?!\s+(informatique|reseaux?|it|logicielle?s?|applicative|systemes?)\b)"
                r"|\bmecanicien|\belectromecanici|\belectricien"), ELEC),
    (re.compile(r"\b(info)?graphiste|\bgraphic designer|\bdesigner graphique|\bmotion design"), MKT),
]


def title_rule(title) -> str | None:
    """Class forced by a clear job title (TITLE_RULES), else None."""
    if not isinstance(title, str):
        return None
    t = normalize(title)
    return next((cls for pattern, cls in TITLE_RULES if pattern.search(t)), None)


def weak_label(source: str | None, site_category: str | None, title: str | None = None) -> str | None:
    """Weak label of an offer from its `site_category` (possibly several joined with " | ").

    Rule when an offer has several categories:
      1. keep only the categories we can map;
      2. ignore "autre" if at least one specific class is present;
      3. take the most frequent class; on a tie, the one whose category comes first on the site.
    Returns None when nothing can be mapped (the offer is left out of training / sent to manual check).
    If `title` is given and matches a TITLE_RULES pattern, that class wins over the site category.
    """
    forced = title_rule(title)
    if forced:
        return forced
    if not isinstance(source, str) or not isinstance(site_category, str) or not site_category.strip():
        return None  # None, or NaN from pandas (empty CSV cell)
    classes = [c for c in (map_category(source, part) for part in site_category.split("|")) if c]
    if not classes:
        return None
    specific = [c for c in classes if c != AUTRE]
    if specific:
        classes = specific
    counts = Counter(classes)
    best = max(counts.values())
    return next(c for c in classes if counts[c] == best)


def unknown_categories(source: str, site_categories) -> Counter:
    """Count site categories that are not in the mapping (to spot new categories in scraped data)."""
    missing: Counter = Counter()
    for value in site_categories:
        if not isinstance(value, str):
            continue
        for part in value.split("|"):
            part = part.strip()
            if part and normalize(part) not in _NORMALIZED_MAP.get(source, {}):
                missing[part] += 1
    return missing
