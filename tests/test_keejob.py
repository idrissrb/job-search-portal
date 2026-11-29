"""Keejob parsing tests on real snippets (2026-11-29). No network."""
import csv

from src.scraping import common, keejob

LIST_TXT = """# Keejob : offres d'emploi actives en Tunisie

> 884 offres actives au 2026-11-29.

- [Conseiller(ère) clientèle & showroom](https://www.keejob.com/offres-emploi/250476/conseiller%C3%A8re-client%C3%A8le-showroom.md): DS NEGOCE · El Menzah, Tunis, Tunisie · CDI, CDD, SIVP, Indépendant/Freelance · Sur site · publiée le 2026-11-29
- [Agents Back-office](https://www.keejob.com/offres-emploi/250463/agents-back-office.md): OUTSOURCIA · Tunis, Ariana, Tunisie · CDI · publiée le 2026-11-29
- [Responsable Fabrication (France)](https://www.keejob.com/offres-emploi/249601/responsable-fabrication-france.md): PARTNER RECRUITMENT · France, France · CDI · Sur site · publiée le 2026-11-29
- [Opérateur](https://www.keejob.com/offres-emploi/249000/operateur.md): Entreprise Anonyme · Bir Mcherga, Zaghouan, Tunisie · publiée le 2026-11-20
"""

OFFER_MD = """# Agents Back-office

- **Entreprise** : [OUTSOURCIA](https://www.keejob.com/offres-emploi/entreprises/225/outsourcia/)
- **Lieu** : Tunis, Ariana, Tunisie
- **Type de contrat** : CDI, Stage/PFE
- **Niveau d'études** : Bac + 1
- **Expérience** : Entre 1 et 2 ans
- **Salaire** : 800 - 1000 TND Mois
- **Métiers** : Call Center / Télévente, Téléconseiller, Téléconseiller
- **Date de publication** : 2026-11-29
- **Date d'expiration** : 2026-12-29
- **Référence Keejob** : 250463
- **Statut** : Offre active

## Description

###### **Description:**

Nous recrutons des "Téléconseillers Service Client Back-Office".

**Vos missions:**

\\- Gérer les réclamations clients,

  * Garantir un haut niveau de satisfaction client.



Plus d'infos sur [notre site](https://example.com).

## Postuler

Postulez directement sur Keejob : https://www.keejob.com/offres-emploi/250463/agents-back-office/

---
Source : Keejob.com, le site de l'emploi en Tunisie.
"""

CATEGORY_INDEX_HTML = """
<a href="/offres-emploi/metiers/recrutement-commercial-vente-distribution/">Offres d'emploi Commercial / Vente / Distribution (127)</a>
<a href="/offres-emploi/metiers/recrutement-call-center-televente/">Offres d'emploi Call Center / Télévente (40)</a>
<a href="/offres-emploi/metiers/recrutement-call-center-televente/">Call Center / Télévente</a>
"""

CATEGORY_PAGE_HTML = """
<div class="flex-1 min-w-0"><a href="/offres-emploi/250463/agents-back-office/">Agents Back-office</a></div>
<div class="mt-4"><a href="/offres-emploi/250463/agents-back-office/">Voir l'offre</a></div>
<div class="flex-1 min-w-0"><a href="https://www.keejob.com/offres-emploi/249858/technicien/">Technicien</a></div>
<nav><a href="?page=2">2</a><a href="?page=3">3</a><a href="?page=10">10</a></nav>
"""


def test_parse_list():
    items = keejob.parse_list(LIST_TXT)
    assert len(items) == 4
    first = items[0]
    assert first["source_id"] == "250476"
    assert first["url"] == "https://www.keejob.com/offres-emploi/250476/conseiller%C3%A8re-client%C3%A8le-showroom/"
    assert first["company"] == "DS NEGOCE"
    assert first["location"] == "El Menzah, Tunis, Tunisie"
    assert first["contracts"] == "CDI, CDD, SIVP, Indépendant/Freelance"
    assert first["work_mode"] == "Sur site"
    assert first["date_posted"] == "2026-11-29"
    assert items[1]["work_mode"] is None and items[1]["location"] == "Tunis, Ariana, Tunisie"
    assert items[3]["contracts"] is None and items[3]["location"] == "Bir Mcherga, Zaghouan, Tunisie"


def test_parse_offer_md_and_build():
    item = keejob.parse_list(LIST_TXT)[1]
    detail = keejob.parse_offer_md(OFFER_MD)
    assert detail["title"] == "Agents Back-office"
    offer = keejob.build_offer(item, detail, ["Call Center / Télévente"], "2026-11-29T10:00:00")
    assert offer["id"] == "keejob:250463"
    assert offer["company"] == "OUTSOURCIA"
    assert offer["governorate"] == "Ariana"
    assert offer["contract_type"] == "CDI | Stage"
    assert offer["work_mode"] is None
    assert offer["experience"] == "1-2 ans"
    assert offer["education_level"] == "Bac+1"
    assert offer["salary"] == "800 - 1000 TND Mois"
    assert offer["site_category"] == "Call Center / Télévente"
    assert offer["date_posted"] == "2026-11-29" and offer["date_expires"] == "2026-12-29"
    assert offer["scraped_at"] == "2026-11-29T10:00:00"


def test_description_text():
    desc = keejob.parse_offer_md(OFFER_MD)["description"]
    assert desc.startswith("Description:\n\nNous recrutons")
    assert "- Gérer les réclamations clients," in desc
    assert "- Garantir un haut niveau" in desc
    assert "Plus d'infos sur notre site." in desc
    assert "**" not in desc and "\\" not in desc and "\n\n\n" not in desc
    assert "Postulez" not in desc


def test_description_with_its_own_headings():
    md = OFFER_MD.replace("###### **Description:**", "## Superviseur / Team Leader (H/F)")
    desc = keejob.parse_offer_md(md)["description"]
    assert desc.startswith("Superviseur / Team Leader (H/F)\n\nNous recrutons")
    assert "Postulez" not in desc


def test_fallbacks_without_detail_page():
    item = keejob.parse_list(LIST_TXT)[3]
    offer = keejob.build_offer(item, None, [], "2026-11-29T10:00:00")
    assert offer["title"] == "Opérateur"
    assert offer["company"] is None  # "Entreprise Anonyme" is a placeholder
    assert offer["governorate"] == "Zaghouan"
    assert offer["description"] is None and offer["site_category"] is None
    assert offer["date_posted"] == "2026-11-20"


def test_site_category_falls_back_to_metiers():
    item = keejob.parse_list(LIST_TXT)[1]
    offer = keejob.build_offer(item, keejob.parse_offer_md(OFFER_MD), [], "t")
    assert offer["site_category"] == "Call Center / Télévente | Téléconseiller"


def test_fixed_values():
    assert keejob.map_contracts("CDI, CDD, SIVP, Indépendant/Freelance") == "CDI | CDD | SIVP | Freelance"
    assert keejob.map_contracts("Contrat bizarre") == "Autre"
    assert keejob.map_experience("Aucune expérience") == "Aucune"
    assert keejob.map_experience("Moins d'un an") == "< 1 an"
    assert keejob.map_experience("Plus que 10 ans") == "> 10 ans"
    assert keejob.map_education("Formations professionnelles") == "Formation professionnelle"
    assert keejob.map_education("Bac") == "Bac"
    assert keejob.map_education("Inconnu") is None
    assert keejob.governorate_of("Paris, île de france, France") == "Étranger"
    assert keejob.governorate_of("Beja Nord, Béja, Tunisie") == "Béja"
    assert keejob.governorate_of("Gabes, Tunisie") == "Gabès"
    assert keejob.governorate_of("Tunisie") is None


def test_category_pages():
    cats = keejob.parse_category_index(CATEGORY_INDEX_HTML)
    assert cats == [
        ("Commercial / Vente / Distribution",
         "https://www.keejob.com/offres-emploi/metiers/recrutement-commercial-vente-distribution/"),
        ("Call Center / Télévente", "https://www.keejob.com/offres-emploi/metiers/recrutement-call-center-televente/"),
    ]
    ids, last = keejob.parse_category_page(CATEGORY_PAGE_HTML)
    assert ids == ["250463", "249858"] and last == 10


def test_common_clean_and_join():
    assert common.clean("  Non spécifié ") is None
    assert common.clean(" -- ") is None
    assert common.clean("عمال و عاملات في الانتاج") == "عمال و عاملات في الانتاج"  # Arabic is not a placeholder
    assert common.clean(" A  B ") == "A B"
    assert common.join_unique(["CDI", "", "CDI", "SIVP"]) == "CDI | SIVP"
    assert common.join_unique([]) is None
    assert common.to_governorate("manouba") == "La Manouba"


def test_append_csv(tmp_path):
    path = tmp_path / "keejob.csv"
    a = {"id": "keejob:1", "source": "keejob", "title": "A", "description": "l1\nl2, \"x\"", "salary": None}
    b = {"id": "keejob:2", "source": "keejob", "title": "B"}
    assert common.append_csv([a], path) == 1
    assert common.append_csv([a, b, b], path) == 1
    with path.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert list(rows[0]) == common.CSV_COLUMNS
    assert [r["id"] for r in rows] == ["keejob:1", "keejob:2"]
    assert rows[0]["description"] == "l1\nl2, \"x\"" and rows[0]["salary"] == ""
