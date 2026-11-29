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
    monkeypatch.setattr(pipeline.ml, "model_version", lambda: state["version"])
    return state


def fake_site(offers, crash_after=None):
    def iter_offers(limit=None):
        for i, o in enumerate(offers, 1):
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
