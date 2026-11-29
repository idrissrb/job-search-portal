"""Tests for src/ml/labels.py — run with: python -m pytest -q"""
import re
from pathlib import Path

from src.ml.labels import AUTRE, CLASSES, SITE_CATEGORY_MAP, unknown_categories, weak_label

ROOT = Path(__file__).resolve().parents[1]


def test_classes_match_data_contract():
    contract = (ROOT / "docs" / "DATA_CONTRACT.md").read_text(encoding="utf-8")
    contract_classes = re.findall(r"^\| \d+ \| `([^`]+)`", contract, flags=re.M)
    assert CLASSES == contract_classes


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
    assert weak_label("keejob", "Informatique / Multimédia") == "Informatique & Télécom"


def test_normalization_accents_case_spaces():
    assert weak_label("tanitjobs", "  électricité ") == weak_label("tanitjobs", "Electricité")


def test_multi_category_majority_and_order():
    assert weak_label("farojob", "Comptabilité | Finance") == "Finance, Comptabilité & Banque"
    # tie -> first in site order
    assert weak_label("farojob", "Marketing | Informatique") == "Marketing, Communication & Design"
    # Autre is ignored when a specific class exists
    assert weak_label("farojob", "Management | Informatique") == "Informatique & Télécom"
    assert weak_label("farojob", "Management") == AUTRE


def test_unknown_and_vague_give_none():
    assert weak_label("farojob", "Autres") is None
    assert weak_label("tanitjobs", "Catégorie inconnue") is None
    assert weak_label("keejob", None) is None
    assert weak_label("unknown-site", "Informatique") is None


def test_unknown_categories_report():
    found = unknown_categories("keejob", ["Informatique / Multimédia | Nouveau", None, "Nouveau"])
    assert found == {"Nouveau": 2}
