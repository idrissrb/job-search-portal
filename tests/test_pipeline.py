"""Pipeline tests with a fake site and a fake model. No network."""
import csv
import types

import pytest

from src import db, pipeline


def offer(n, **overrides):
    o = {"id": f"fake:{n}", "source": "fake", "url": f"https://fake.tn/{n}", "title": f"Comptable {n}",
         "company": "Acme", "description": "Tenue de la comptabilité", "date_posted": "2026-11-28",
         "scraped_at": "2026-11-29T10:00:00"}
    o.update(overrides)
    return o


@pytest.fixture
def conn(tmp_path):
    c = db.connect(tmp_path / "jobs.db")
    yield c
    c.close()


@pytest.fixture
def fake_model(monkeypatch):
    """predict() -> ("finance_compta", 0.9) with a model called "v1" (changeable through state)."""
    state = {"version": "v1", "domain": "finance_compta"}
    monkeypatch.setattr(pipeline.ml, "predict", lambda title, description=None: (state["domain"], 0.9))
    monkeypatch.delattr(pipeline.ml, "predict_top2", raising=False)  # tests never load the real model
    monkeypatch.setattr(pipeline.ml, "model_version", lambda: state["version"])
    return state


def fake_site(offers, crash_after=None):
    def iter_offers(limit=None, known=None):
        for i, o in enumerate(offers, 1):
            if known and o["id"] in known:  # like the real scrapers: list fields only
                o = {"id": o["id"], "source": o["source"], "url": o["url"], "title": o["title"],
                     "company": o["company"], "partial": True}
            yield o
            if crash_after and i == crash_after:
                raise ConnectionError("site down")
    return types.SimpleNamespace(iter_offers=iter_offers)


def count(conn):
    return conn.execute("SELECT COUNT(*) FROM offers").fetchone()[0]


def test_store_and_classify(conn, fake_model):
    counts = pipeline.store_offers(conn, [offer(1), offer(2)])
    assert counts == {"offers": 2, "classified": 2}
    row = conn.execute("SELECT * FROM offers WHERE id = 'fake:1'").fetchone()
    assert row["predicted_domain"] == "finance_compta" and row["model_version"] == "v1"
    assert row["scraped_at"] == "2026-11-29T10:00:00"  # the offer's own scrape time
    # same offers again: nothing to classify; changed description: classified again
    assert pipeline.store_offers(conn, [offer(1), offer(2)])["classified"] == 0
    assert pipeline.store_offers(conn, [offer(1, description="Audit")])["classified"] == 1


def test_reclassify_when_the_model_changes(conn, fake_model):
    pipeline.store_offers(conn, [offer(1), offer(2)])
    assert pipeline.reclassify(conn) == 0
    fake_model.update(version="v2", domain="rh")
    assert pipeline.reclassify(conn) == 2
    rows = conn.execute("SELECT predicted_domain, model_version FROM offers").fetchall()
    assert {tuple(r) for r in rows} == {("rh", "v2")}
    assert pipeline.reclassify(conn) == 0


def test_run_source_writes_offer_by_offer(conn, fake_model, monkeypatch, tmp_path):
    monkeypatch.setattr(pipeline, "RAW_DIR", tmp_path)
    monkeypatch.setitem(pipeline.SOURCES, "fake", fake_site([offer(1), offer(2), offer(3)], crash_after=2))
    with pytest.raises(ConnectionError):
        pipeline.run_source(conn, "fake", "v1")
    conn.commit()  # what main() does after a failed site
    # the 2 offers scraped before the crash are kept, in the DB and in the CSV
    assert count(conn) == 2
    with open(tmp_path / "fake.csv", encoding="utf-8", newline="") as f:
        assert [r["id"] for r in csv.DictReader(f)] == ["fake:1", "fake:2"]


def test_run_source_counts(conn, fake_model, monkeypatch, tmp_path):
    monkeypatch.setattr(pipeline, "RAW_DIR", tmp_path)
    monkeypatch.setitem(pipeline.SOURCES, "fake", fake_site([offer(1), offer(2)]))
    assert pipeline.run_source(conn, "fake", "v1") == {"offers": 2, "classified": 2, "new_in_csv": 2}
    assert pipeline.run_source(conn, "fake", "v1") == {"offers": 2, "classified": 0, "new_in_csv": 0}


def test_read_csv_empty_cells_are_none(tmp_path):
    path = tmp_path / "x.csv"
    path.write_text("id,title,company\nfake:1,Comptable,\n", encoding="utf-8")
    assert pipeline.read_csv(path) == [{"id": "fake:1", "title": "Comptable", "company": None}]


def test_quick_run_known_offers(conn, fake_model, monkeypatch, tmp_path):
    monkeypatch.setattr(pipeline, "RAW_DIR", tmp_path)
    monkeypatch.setitem(pipeline.SOURCES, "fake", fake_site([offer(1), offer(2)]))
    pipeline.run_source(conn, "fake", "v1")
    # quick run: offer 1 renamed on the list page, offer 3 is new
    monkeypatch.setitem(pipeline.SOURCES, "fake",
                        fake_site([offer(1, title="Comptable senior"), offer(2), offer(3)]))
    counts = pipeline.run_source(conn, "fake", "v1", quick=True)
    assert counts == {"offers": 3, "classified": 2, "new_in_csv": 1}  # 1 renamed + 3 new
    row = conn.execute("SELECT * FROM offers WHERE id = 'fake:1'").fetchone()
    assert row["title"] == "Comptable senior"
    assert row["description"] == "Tenue de la comptabilité"  # kept: detail page not fetched


def test_mark_seen_updates_list_fields_only(conn):
    db.upsert_offer(conn, offer(1, salary="2000 DT"), now="2026-11-29T10:00:00")
    changed = db.mark_seen(conn, {"id": "fake:1", "source": "fake", "url": "https://fake.tn/1",
                                  "title": "Comptable 1", "company": "Acme SA", "salary": None},
                           now="2026-11-29T16:00:00")
    assert not changed
    row = conn.execute("SELECT * FROM offers WHERE id = 'fake:1'").fetchone()
    assert row["company"] == "Acme SA" and row["salary"] == "2000 DT"  # NULL in the list: kept
    assert row["scraped_at"] == "2026-11-29T10:00:00" and row["last_seen_at"] == "2026-11-29T16:00:00"
    with pytest.raises(KeyError):
        db.mark_seen(conn, {"id": "fake:404", "title": "x"})


def test_run_lock_one_run_at_a_time(tmp_path):
    first, second = pipeline.RunLock(tmp_path / "pipeline.lock"), pipeline.RunLock(tmp_path / "pipeline.lock")
    assert first.acquire()
    assert not second.acquire()  # another run holds it
    first.release()
    assert second.acquire()      # free again once the first run ends
    second.release()


def test_main_exit_codes_and_log_file(fake_model, monkeypatch, tmp_path):
    monkeypatch.setattr(pipeline, "RAW_DIR", tmp_path)
    monkeypatch.setitem(pipeline.SOURCES, "keejob", fake_site([offer(1), offer(2)]))
    monkeypatch.setitem(pipeline.SOURCES, "farojob", fake_site([offer(3)], crash_after=1))
    args = ["--db", str(tmp_path / "jobs.db"), "--log-file", str(tmp_path / "pipeline.log")]

    # farojob crashes after 1 offer: keejob is still stored, exit code SITE_FAILED
    assert pipeline.main(args + ["--sources", "keejob", "farojob"]) == pipeline.SITE_FAILED
    assert pipeline.main(args + ["--sources", "keejob"]) == pipeline.OK
    log = (tmp_path / "pipeline.log").read_text(encoding="utf-8")
    assert "farojob FAILED: ConnectionError: site down" in log
    assert "pipeline: end OK" in log and log[:4].isdigit()  # lines start with the date

    # a run already in progress -> nothing done
    lock = pipeline.RunLock(tmp_path / "pipeline.lock")
    assert lock.acquire()
    try:
        assert pipeline.main(args + ["--sources", "keejob"]) == pipeline.ALREADY_RUNNING
    finally:
        lock.release()


def test_secondary_domain_from_predict_top2(conn, fake_model, monkeypatch):
    # before B adds predict_top2(): no secondary domain
    pipeline.store_offers(conn, [offer(1)])
    assert conn.execute("SELECT secondary_domain FROM offers").fetchone()[0] is None
    # with predict_top2() (contract v3.2): both domains are stored
    monkeypatch.setattr(pipeline.ml, "predict_top2",
                        lambda title, description=None: ("elec_meca", 0.48, "industrie_production", 0.31),
                        raising=False)
    fake_model["version"] = "v2"
    assert pipeline.reclassify(conn) == 1
    row = conn.execute("SELECT * FROM offers WHERE id = 'fake:1'").fetchone()
    assert (row["predicted_domain"], row["secondary_domain"], row["secondary_confidence"]) ==         ("elec_meca", "industrie_production", 0.31)
