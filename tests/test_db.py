import pytest

from src import db


def make_offer(**overrides):
    offer = {
        "id": "keejob:101",
        "source": "keejob",
        "url": "https://www.keejob.com/offres-emploi/101/",
        "title": "Développeur Python",
        "company": "Acme SARL",
        "location": "Tunis",
        "governorate": "Tunis",
        "description": "Ligne 1\nLigne 2",
        "date_posted": "2026-11-28",
    }
    offer.update(overrides)
    return offer


@pytest.fixture
def conn(tmp_path):
    c = db.connect(tmp_path / "jobs.db")
    yield c
    c.close()


def get(conn, offer_id):
    return conn.execute("SELECT * FROM offers WHERE id = ?", (offer_id,)).fetchone()


def test_table_has_contract_columns(conn):
    cols = [r["name"] for r in conn.execute("PRAGMA table_info(offers)")]
    assert cols == db.COLUMNS
    assert len(cols) == 24  # contract v3.2: + secondary_domain, secondary_confidence


def test_insert_new_offer(conn):
    assert db.upsert_offer(conn, make_offer(salary="  ", company=""), now="2026-11-29T10:00:00")
    row = get(conn, "keejob:101")
    assert row["scraped_at"] == row["last_seen_at"] == "2026-11-29T10:00:00"
    assert row["salary"] is None and row["company"] is None  # empty -> NULL
    assert row["description"] == "Ligne 1\nLigne 2"  # line breaks kept
    assert row["duplicate_of"] is None and row["model_version"] is None


def test_rescrape_keeps_scraped_at_and_updates_fields(conn):
    db.upsert_offer(conn, make_offer(), now="2026-11-29T10:00:00")
    db.set_prediction(conn, "keejob:101", "info_telecom", 0.9, "v1")
    # same title/description, other field changed -> no reclassification
    assert not db.upsert_offer(conn, make_offer(salary="2000 DT"), now="2026-11-29T16:00:00")
    row = get(conn, "keejob:101")
    assert row["scraped_at"] == "2026-11-29T10:00:00"
    assert row["last_seen_at"] == "2026-11-29T16:00:00"
    assert row["salary"] == "2000 DT"
    assert row["predicted_domain"] == "info_telecom"  # prediction kept


def test_rescrape_with_changed_text_needs_reclassification(conn):
    db.upsert_offer(conn, make_offer())
    assert db.upsert_offer(conn, make_offer(description="Nouveau texte"))
    assert db.upsert_offer(conn, make_offer(title="Développeur Django"))


def test_required_fields(conn):
    with pytest.raises(ValueError):
        db.upsert_offer(conn, make_offer(title="  "))


def test_ids_to_reclassify(conn):
    db.upsert_offer(conn, make_offer(id="keejob:1"))
    db.upsert_offer(conn, make_offer(id="keejob:2"))
    db.upsert_offer(conn, make_offer(id="keejob:3"))
    db.set_prediction(conn, "keejob:1", "autre", 0.0, "none")
    db.set_prediction(conn, "keejob:2", "autre", 0.0, "v1")
    assert db.ids_to_reclassify(conn, "v1") == ["keejob:1", "keejob:3"]


def test_normalize():
    assert db.normalize("  Développeur   PYTHON ") == "developpeur python"
    assert db.normalize("   ") is None
    assert db.duplicate_key("Dev", None) is None
    assert db.normalize_title("Chargé(e) de recouvrement (H/F) | Ariana", "tanitjobs") == "charge e de recouvrement"
    assert db.normalize_title("Backoffice Specialist | ITALIANO B2", "keejob") == "backoffice specialist italiano b2"
    assert db.normalize("Développeur C++") != db.normalize("Développeur C#")
    assert db.normalize_title("HRBP H/F") == "hrbp" and db.normalize_title("Chef/Fille") == "chef fille"


def test_cross_site_duplicates(conn):
    db.upsert_offer(conn, make_offer(), now="2026-11-29T10:00:00")
    db.upsert_offer(conn, make_offer(
        id="farojob:55", source="farojob", url="https://farojob.net/55",
        title="developpeur  python", company="ACME sarl",
    ), now="2026-11-29T10:05:00")
    # same title but no company -> never a duplicate
    db.upsert_offer(conn, make_offer(
        id="tanitjobs:9", source="tanitjobs", url="https://tanitjobs.com/9", company=None,
    ), now="2026-11-29T10:10:00")
    # same title + company but posted 58 days earlier -> not a duplicate (more than 30 days apart)
    db.upsert_offer(conn, make_offer(
        id="tanitjobs:10", source="tanitjobs", url="https://tanitjobs.com/10", date_posted="2026-10-01",
    ), now="2026-11-29T10:10:00")

    assert db.recompute_duplicates(conn) == 1
    assert get(conn, "keejob:101")["duplicate_of"] is None
    assert get(conn, "farojob:55")["duplicate_of"] == "keejob:101"
    assert get(conn, "tanitjobs:9")["duplicate_of"] is None
    assert get(conn, "tanitjobs:10")["duplicate_of"] is None

    # the copy changes its title -> no longer a duplicate after recompute
    db.upsert_offer(conn, make_offer(
        id="farojob:55", source="farojob", url="https://farojob.net/55", title="Data engineer",
    ))
    assert db.recompute_duplicates(conn) == 0
    assert get(conn, "farojob:55")["duplicate_of"] is None


def test_now_tunis_format():
    import re
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}", db.now_tunis())


def test_duplicates_v32_tanitjobs_title_and_dates(conn):
    """Contract v3.2: "(H/F) | City" ignored, dates up to 30 days apart, never the copy of a copy."""
    db.upsert_offer(conn, make_offer(id="keejob:1", title="Chargé(e) de Recouvrement francophone",
                                     company="FINOPTI TN", date_posted="2026-11-29"), now="2026-11-29T10:00:00")
    db.upsert_offer(conn, make_offer(id="tanitjobs:2", source="tanitjobs", url="https://t.tn/2",
                                     title="Chargé(e) de recouvrement francophone (H/F) | Ariana",
                                     company="Finopti TN", date_posted="2026-11-05"), now="2026-11-29T11:00:00")
    # 25 days after the copy but 49 days after the original: a new original, not the copy of a copy
    db.upsert_offer(conn, make_offer(id="keejob:3", title="Chargé(e) de recouvrement francophone",
                                     company="FINOPTI TN", date_posted="2026-12-30"), now="2026-11-29T12:00:00")
    assert db.recompute_duplicates(conn) == 1
    assert get(conn, "tanitjobs:2")["duplicate_of"] == "keejob:1"
    assert get(conn, "keejob:3")["duplicate_of"] is None


def test_secondary_prediction_and_migration(tmp_path):
    import sqlite3
    path = tmp_path / "old.db"
    old = sqlite3.connect(path)  # a DB created before contract v3.2 (22 columns)
    old.execute("CREATE TABLE offers (id TEXT PRIMARY KEY, source TEXT, url TEXT, title TEXT, company TEXT, "
                "location TEXT, governorate TEXT, contract_type TEXT, work_mode TEXT, experience TEXT, "
                "education_level TEXT, salary TEXT, site_category TEXT, description TEXT, date_posted TEXT, "
                "date_expires TEXT, scraped_at TEXT, last_seen_at TEXT, duplicate_of TEXT, "
                "predicted_domain TEXT, confidence REAL, model_version TEXT)")
    old.commit()
    old.close()
    conn = db.connect(path)  # migrated: the 2 new columns are added
    assert [r["name"] for r in conn.execute("PRAGMA table_info(offers)")] == db.COLUMNS
    db.upsert_offer(conn, make_offer())
    db.set_prediction(conn, "keejob:101", "elec_meca", 0.48, "v1", "industrie_production", 0.31)
    row = get(conn, "keejob:101")
    assert (row["secondary_domain"], row["secondary_confidence"]) == ("industrie_production", 0.31)
    db.set_prediction(conn, "keejob:101", "rh", 0.9, "v2")  # sure: no secondary domain
    assert get(conn, "keejob:101")["secondary_domain"] is None
    conn.close()


def test_duplicates_same_ad_for_two_cities_are_two_jobs(conn):
    # scraped first, unknown governorate: must not gather the ads of two different cities
    db.upsert_offer(conn, make_offer(id="keejob:3", title="Adjoint chef de centre", governorate=None),
                    now="2026-11-29T09:00:00")
    db.upsert_offer(conn, make_offer(id="tanitjobs:1", source="tanitjobs", url="https://t.tn/1",
                                     title="Adjoint chef de centre (H/F) | Gabès", governorate="Gabès"),
                    now="2026-11-29T10:00:00")
    db.upsert_offer(conn, make_offer(id="tanitjobs:2", source="tanitjobs", url="https://t.tn/2",
                                     title="Adjoint chef de centre (H/F) | Radès", governorate="Ben Arous"),
                    now="2026-11-29T11:00:00")
    assert db.recompute_duplicates(conn) == 1
    assert get(conn, "tanitjobs:1")["duplicate_of"] == "keejob:3"  # the original now "is" in Gabès
    assert get(conn, "tanitjobs:2")["duplicate_of"] is None        # Radès: another job


def test_duplicates_keejob_suffix_is_kept(conn):
    """On Keejob the part after " | " can be a language: two different jobs at the same call centre."""
    db.upsert_offer(conn, make_offer(id="keejob:1", title="Backoffice Specialist | ITALIANO B2", company="CC"))
    db.upsert_offer(conn, make_offer(id="keejob:2", title="Backoffice Specialist | ESPAÑOL B2", company="CC"))
    db.upsert_offer(conn, make_offer(id="keejob:3", title="Développeur C++", company="Dev"))
    db.upsert_offer(conn, make_offer(id="keejob:4", title="Développeur C#", company="Dev"))
    assert db.recompute_duplicates(conn) == 0


def test_recompute_duplicates_on_a_minimal_table():
    """Idriss's train.mark_duplicates() fills only these columns of an in-memory DB (handoff I13)."""
    conn = db.connect(":memory:")
    cols = "id, source, url, title, company, governorate, date_posted, scraped_at, last_seen_at"
    conn.executemany(f"INSERT INTO offers ({cols}) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", [
        ("keejob:1", "keejob", "", "Comptable", "Acme", "Sousse", "2026-11-20", "2026-11-20", "2026-11-20"),
        ("tanitjobs:2", "tanitjobs", "", "Comptable (H/F) | Sousse", "ACME", None, "2026-11-25", "2026-11-25",
         "2026-11-25"),
    ])
    assert db.recompute_duplicates(conn) == 1
    assert conn.execute("SELECT duplicate_of FROM offers WHERE id = 'tanitjobs:2'").fetchone()[0] == "keejob:1"
