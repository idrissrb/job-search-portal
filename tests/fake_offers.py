"""Synthetic offers in the data-contract CSV format — to test the training pipeline before real data.
NOT for the report: scores on this data mean nothing about the real task.

    python -m tests.fake_offers /tmp/fake --n 600      # writes keejob.csv, farojob.csv, tanitjobs.csv
"""
from __future__ import annotations

import random
from pathlib import Path

import pandas as pd

from src.ml import labels as L

COLUMNS = ["id", "source", "url", "title", "company", "location", "governorate", "contract_type", "work_mode",
           "experience", "education_level", "salary", "site_category", "description", "date_posted",
           "date_expires", "scraped_at"]

TITLES = {
    L.INFO: ["Développeur Full Stack JavaScript", "Ingénieur DevOps", "Data Scientist", "Développeur Java",
             "Administrateur réseaux et systèmes", "Ingénieur télécom", "Développeur mobile Flutter"],
    L.COMM: ["Commercial terrain", "Responsable des ventes", "Business Developer", "Conseiller de vente"],
    L.INDU: ["Responsable qualité", "Technicien de production", "Chef d'équipe textile", "Ingénieur méthodes"],
    L.ELEC: ["Électricien industriel", "Technicien électromécanique", "Ingénieur électronique", "Automaticien"],
    L.FIN: ["Comptable", "Auditeur financier", "Contrôleur de gestion", "Chargé de clientèle banque"],
    L.MKT: ["Community Manager", "Graphiste", "Chargé de communication", "Responsable marketing digital"],
    L.ADM: ["Assistante de direction", "Secrétaire", "Agent administratif", "Hôtesse d'accueil"],
    L.SVC: ["Téléconseiller francophone", "Agent call center", "Conseiller service client"],
    L.LOG: ["Chauffeur livreur", "Magasinier", "Responsable logistique", "Acheteur"],
    L.BTP: ["Conducteur de travaux", "Ingénieur génie civil", "Architecte", "Chef de chantier"],
    L.SANTE: ["Pharmacien", "Infirmier", "Délégué médical", "Technicien de laboratoire"],
    L.HOT: ["Réceptionniste hôtel", "Chef cuisinier", "Serveur restaurant", "Animateur touristique"],
    L.ENS: ["Enseignant d'anglais", "Formateur en informatique", "Professeur de mathématiques"],
    L.RH: ["Chargé de recrutement", "Responsable RH", "Gestionnaire de paie"],
    L.AUTRE: ["Juriste d'affaires", "Agent de sécurité", "Consultant en stratégie", "Coach sportif"],
}
DETAILS = {
    L.INFO: ["développement web React et Node.js", "API REST en Python", "cloud AWS et Docker", "bases SQL",
             "réseaux Cisco", "applications Android"],
    L.COMM: ["prospection de nouveaux clients", "atteinte du chiffre d'affaires", "négociation commerciale",
             "suivi du portefeuille clients"],
    L.INDU: ["contrôle qualité des lots", "amélioration continue lean", "suivi de la production en usine",
             "normes ISO 9001"],
    L.ELEC: ["maintenance des armoires électriques", "câblage industriel", "programmation d'automates",
             "dépannage mécanique"],
    L.FIN: ["tenue de la comptabilité", "déclarations fiscales", "clôture des bilans", "trésorerie et budget"],
    L.MKT: ["gestion des réseaux sociaux", "création de visuels", "campagnes publicitaires", "contenu SEO"],
    L.ADM: ["gestion de l'agenda", "classement et archivage", "saisie des documents", "accueil des visiteurs"],
    L.SVC: ["traitement des appels entrants", "satisfaction client", "support hotline", "relation client"],
    L.LOG: ["livraison des commandes", "gestion du stock", "approvisionnement fournisseurs", "transit et douane"],
    L.BTP: ["suivi des travaux du chantier", "plans de bâtiment", "métré et devis", "topographie"],
    L.SANTE: ["délivrance des médicaments", "soins aux patients", "visites médicales", "analyses de laboratoire"],
    L.HOT: ["accueil des clients de l'hôtel", "préparation des plats", "service en salle", "animation"],
    L.ENS: ["préparation des cours", "encadrement des élèves", "sessions de formation", "pédagogie active"],
    L.RH: ["recrutement des talents", "gestion de la paie", "administration du personnel", "SIRH"],
    L.AUTRE: ["rédaction de contrats", "surveillance du site", "missions de conseil", "entraînement sportif"],
}
SHARED = ["travail en équipe", "bonne communication", "maîtrise de l'anglais", "rigueur et organisation",
          "esprit d'initiative", "outils bureautiques"]
COMPANIES = ["Sofrecom", "Vermeg", "Poulina", "Délice", "Ooredoo", "Telnet", "Sartex", "Amen Bank", "Hôtel Riu",
             "Clinique Pasteur", "Teleperformance", "SNCFT", "Groupe Chimique", None]
CITIES = ["Tunis", "Ariana", "Sfax", "Sousse", "Nabeul", "Monastir", "Ben Arous"]


def _category_for(source: str, label: str, rng: random.Random) -> str:
    cats = [c for c, cls in L.SITE_CATEGORY_MAP[source].items() if cls == label]
    if not cats or rng.random() < 0.05:
        return rng.choice(["Catégorie inconnue", "Divers"])  # unmapped → unlabelled
    cat = rng.choice(cats)
    if rng.random() < 0.15:  # several categories, " | "-joined
        cat += " | " + rng.choice(list(L.SITE_CATEGORY_MAP[source]))
    return cat


def make_offers(n: int = 600, seed: int = 0) -> pd.DataFrame:
    rng = random.Random(seed)
    sources = ["keejob", "farojob", "tanitjobs"]
    rows = []
    for i in range(n):
        label = rng.choice(L.CLASSES)
        source = rng.choice(sources)
        title = rng.choice(TITLES[label]) + rng.choice(["", " (H/F)", " confirmé", " junior"])
        details = rng.sample(DETAILS[label], 2) + rng.sample(SHARED, 2)
        if rng.random() < 0.1:  # noise: a detail from another domain
            details.append(rng.choice(DETAILS[rng.choice(L.CLASSES)]))
        description = None if rng.random() < 0.05 else (
            f"Nous recrutons pour {rng.choice(COMPANIES) or 'notre client'} à {rng.choice(CITIES)}.\n"
            f"Missions : {', '.join(details)}.\nEnvoyez votre CV à jobs{i}@example.tn")
        rows.append({
            "id": f"{source}:{1000 + i}", "source": source, "url": f"https://{source}.example/{1000 + i}",
            "title": title, "company": rng.choice(COMPANIES), "location": rng.choice(CITIES),
            "governorate": None, "contract_type": rng.choice(["CDI", "CDD", "SIVP", "Stage"]), "work_mode": None,
            "experience": None, "education_level": None, "salary": None,
            "site_category": _category_for(source, label, rng), "description": description,
            "date_posted": f"2026-11-{rng.randint(1, 28):02d}", "date_expires": None,
            "scraped_at": f"2026-11-29 {rng.randint(0, 23):02d}:00:00",
        })
    df = pd.DataFrame(rows, columns=COLUMNS)
    # cross-site copies (same title + company + date on another site)
    copies = df.sample(frac=0.05, random_state=seed).copy()
    copies["source"] = "tanitjobs"
    copies["id"] = [f"tanitjobs:copy{k}" for k in range(len(copies))]
    copies["scraped_at"] = "2026-11-29 23:59:00"
    return pd.concat([df, copies], ignore_index=True)


def write_csvs(out_dir: Path, n: int = 600, seed: int = 0) -> Path:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    df = make_offers(n, seed)
    for source, part in df.groupby("source"):
        part.to_csv(out_dir / f"{source}.csv", index=False)
    return out_dir


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("out_dir")
    ap.add_argument("--n", type=int, default=600)
    a = ap.parse_args()
    print(write_csvs(Path(a.out_dir), a.n))
