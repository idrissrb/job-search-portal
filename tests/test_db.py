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
    assert len(cols) == 22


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
    assert db.duplicate_key("Dev", None, "2026-11-28") is None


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
    # same title + company but another date -> not a duplicate
    db.upsert_offer(conn, make_offer(
        id="tanitjobs:10", source="tanitjobs", url="https://tanitjobs.com/10", date_posted="2026-11-01",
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
