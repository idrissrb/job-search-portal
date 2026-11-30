"""Tests for src/ml/labels.py — run with: python -m pytest -q"""
import re
from pathlib import Path

from src.ml.labels import AUTRE, CLASSES, DISPLAY_NAMES, SITE_CATEGORY_MAP, unknown_categories, weak_label

ROOT = Path(__file__).resolve().parents[1]


def _contract_classes():
    contract = (ROOT / "docs" / "DATA_CONTRACT.md").read_text(encoding="utf-8")
    return re.findall(r"^\| \d+ \| `([^`]+)` \| ([^|]+?) \|", contract, flags=re.M)


def test_classes_match_data_contract():
    assert CLASSES == [code for code, _ in _contract_classes()]


def test_display_names_match_data_contract():
    assert list(DISPLAY_NAMES) == CLASSES
    for code, display in _contract_classes():
        # the contract may add a short description in brackets, e.g. "Autre (management, droit…)"
        assert display.split(" (")[0] == DISPLAY_NAMES[code], code


def test_every_mapped_value_is_a_contract_class():
    for source, cats in SITE_CATEGORY_MAP.items():
        for cat, cls in cats.items():
            assert cls is None or cls in CLASSES, (source, cat, cls)


def test_every_surveyed_category_is_mapped():
    survey = (ROOT / "docs" / "research" / "site_categories.md").read_text(encoding="utf-8")
    rows = re.findall(r"^\| (Tanitjobs|Keejob|Farojob) \| (.+?) \| \d+ \|", survey, flags=re.M)
    assert rows
    for site, cat in rows:
        assert cat in SITE_CATEGORY_MAP[site.lower()], (site, cat)


def test_single_category():
    assert weak_label("keejob", "Informatique / Multimédia") == "info_telecom"


def test_normalization_accents_case_spaces():
    assert weak_label("tanitjobs", "  électricité ") == weak_label("tanitjobs", "Electricité")


def test_multi_category_majority_and_order():
    assert weak_label("farojob", "Comptabilité | Finance") == "finance_compta"
    # tie -> first in site order
    assert weak_label("farojob", "Marketing | Informatique") == "marketing_comm"
    # Autre is ignored when a specific class exists
    assert weak_label("farojob", "Management | Informatique") == "info_telecom"
    assert weak_label("farojob", "Management") == AUTRE


def test_unknown_and_vague_give_none():
    assert weak_label("farojob", "Autres") is None
    assert weak_label("keejob", "Ingénieur / Industrie / Production") is None  # seniority, not domain
    assert weak_label("keejob", "Technicien / Industrie / Production | Maintenance / Qualité") == "industrie_production"
    assert weak_label("tanitjobs", "Catégorie inconnue") is None
    assert weak_label("keejob", None) is None
    assert weak_label("unknown-site", "Informatique") is None


def test_unknown_categories_report():
    found = unknown_categories("keejob", ["Informatique / Multimédia | Nouveau", None, "Nouveau"])
    assert found == {"Nouveau": 2}


def test_tanitjobs_sample_has_no_unknown_category():
    import pandas as pd

    from src.ml.labels import unknown_categories
    df = pd.read_csv("data/sample/tanitjobs_sample.csv")
    assert not unknown_categories("tanitjobs", df["site_category"])


def test_title_rules_override_mixed_site_categories():
    from src.ml.labels import title_rule
    assert weak_label("keejob", "Maintenance / Qualité", "Technicien en maintenance mécanique") == "elec_meca"
    assert weak_label("keejob", "Maintenance / Qualité", "Responsable qualité") == "industrie_production"
    assert weak_label("keejob", "Informatique / Multimédia", "Infographiste confirmé") == "marketing_comm"
    assert weak_label("keejob", None, "Mécanicien poids lourds") == "elec_meca"   # labels an unlabelled offer
    assert title_rule("Technicien maintenance informatique") is None             # IT maintenance stays IT
    assert title_rule("Développeur Java") is None and title_rule(None) is None
