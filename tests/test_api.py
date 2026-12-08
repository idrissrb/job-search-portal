"""Portal backend tests (data.py + api.py) on a small DB built for the test. No network, real DB untouched."""
from datetime import date, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from src import db
from src.app import data
from src.app.api import create_app

TODAY = date.today()


def day(n: int) -> str:
    """Date n days ago (contract DATE)."""
    return (TODAY - timedelta(days=n)).isoformat()


def seen(n: int) -> str:
    """Datetime n days ago (contract DATETIME)."""
    return (datetime.combine(TODAY, datetime.min.time()) + timedelta(hours=12) - timedelta(days=n)).isoformat()


OFFERS = [
    # id, overrides, prediction (domain, conf, secondary, secondary_conf), seen n days ago
    ("keejob:1", dict(title="Ingénieur Électrique (H/F)", company="SFBT", governorate="Tunis",
                      contract_type="CDI | SIVP", work_mode="Sur site", experience="2-5 ans",
                      education_level="Bac+5", salary="2500 TND", date_posted=day(0), date_expires=day(-30),
                      description="Maintenance des installations électriques."),
     ("elec_meca", 0.55, "industrie_production", 0.30), 0),
    ("tanitjobs:2", dict(source="tanitjobs", url="https://t.tn/2", title="Comptable confirmé(e) | Sousse",
                         company="Acme", governorate="Sousse", contract_type="CDD", date_posted=day(3),
                         date_expires=day(-5), description="Bilan, fiscalité, déclarations."),
     ("finance_compta", 0.9, None, None), 1),
    ("farojob:3", dict(source="farojob", url="https://f.tn/3", title="Développeur Python", company="DevCo",
                       governorate="Ariana", contract_type="Stage", work_mode="Télétravail", date_posted=day(10),
                       date_expires=None, description="Django, API REST. Ingénieur ou master."),
     ("info_telecom", 0.8, None, None), 2),
    # hidden: expired
    ("keejob:4", dict(title="Comptable expiré", company="Old", date_posted=day(40), date_expires=day(1)),
     ("finance_compta", 0.9, None, None), 0),
    # hidden: not seen for 8 days (no longer on the site)
    ("keejob:5", dict(title="Comptable disparu", company="Gone", date_posted=day(20), date_expires=None),
     ("finance_compta", 0.9, None, None), 8),
    # hidden: copy of tanitjobs:2 (same company + title, 1 day apart, same governorate) -> "also on Keejob"
    ("keejob:6", dict(title="Comptable confirmé(e)", company="ACME", governorate="Sousse", date_posted=day(2),
                      date_expires=day(-20)),
     ("finance_compta", 0.9, None, None), 0),
]


@pytest.fixture
def db_path(tmp_path):
    path = tmp_path / "jobs.db"
    conn = db.connect(path)
    for i, (offer_id, over, pred, seen_days) in enumerate(OFFERS):
        offer = {"id": offer_id, "source": "keejob", "url": f"https://k.tn/{offer_id}", **over}
        scraped = seen(seen_days + 1)[:-8] + f"{10 + i:02d}:00:00"   # scrape order = list order
        db.upsert_offer(conn, offer, now=scraped)
        conn.execute("UPDATE offers SET last_seen_at = ? WHERE id = ?", (seen(seen_days), offer_id))
        db.set_prediction(conn, offer_id, pred[0], pred[1], "v-test", pred[2], pred[3])
    db.recompute_duplicates(conn)
    conn.commit()
    conn.close()
    return path


@pytest.fixture
def store(db_path):
    s = data.OfferStore(db_path)
    s.refresh()
    return s


def ids(result):
    return [item["id"] for item in result["items"]]


# ---------------------------------------------------------------- data.py


def test_visible_offers_only(store):
    assert {o.data["id"] for o in store.offers} == {"keejob:1", "tanitjobs:2", "farojob:3"}
    assert store.meta["visible_offers"] == 3 and store.meta["model_version"] == "v-test"


def test_copies_are_listed_as_also_on(store):
    comptable = data.get_offer(store, "tanitjobs:2")
    assert [c["id"] for c in comptable["also_on"]] == ["keejob:6"]
    assert comptable["also_on"][0]["source_name"] == "Keejob"
    assert comptable["description"] == "Bilan, fiscalité, déclarations."
    assert data.get_offer(store, "keejob:6") is None   # copies have no page of their own


def test_search_ignores_accents_and_case(store):
    assert ids(data.search(store, data.Filters(q="ingenieur electrique"))) == ["keejob:1"]
    assert ids(data.search(store, data.Filters(q="COMPTABLE"))) == ["tanitjobs:2"]
    assert ids(data.search(store, data.Filters(q="ingenieur"))) == ["keejob:1", "farojob:3"]  # title or description
    assert ids(data.search(store, data.Filters(q="nieur"))) == []          # words must start the same way
    assert ids(data.search(store, data.Filters(q="python sousse"))) == []  # every word must be found


def test_filters(store):
    f = data.Filters
    assert ids(data.search(store, f(contracts=["SIVP"]))) == ["keejob:1"]            # inside "CDI | SIVP"
    assert ids(data.search(store, f(contracts=["Stage", "CDD"]))) == ["tanitjobs:2", "farojob:3"]
    assert ids(data.search(store, f(domains=["industrie_production"]))) == ["keejob:1"]  # secondary domain
    assert ids(data.search(store, f(governorates=["Sousse"]))) == ["tanitjobs:2"]
    assert ids(data.search(store, f(sources=["farojob"]))) == ["farojob:3"]
    assert ids(data.search(store, f(work_modes=["Télétravail"]))) == ["farojob:3"]
    assert ids(data.search(store, f(experiences=["2-5 ans"], education_levels=["Bac+5"]))) == ["keejob:1"]
    assert ids(data.search(store, f(salary_shown=True))) == ["keejob:1"]
    assert ids(data.search(store, f(posted_within_days=5))) == ["keejob:1", "tanitjobs:2"]


def test_sort_and_pages(store):
    assert ids(data.search(store, data.Filters())) == ["keejob:1", "tanitjobs:2", "farojob:3"]   # recent first
    assert ids(data.search(store, data.Filters(sort="deadline"))) == ["tanitjobs:2", "keejob:1", "farojob:3"]
    relevance = data.search(store, data.Filters(q="ingenieur", sort="relevance"))
    assert ids(relevance) == ["keejob:1", "farojob:3"]   # in the title beats in the description
    page2 = data.search(store, data.Filters(), page=2, page_size=2)
    assert ids(page2) == ["farojob:3"] and page2["pages"] == 2 and page2["total"] == 3


def test_filter_options_and_stats(store):
    options = data.filter_options(store)
    domains = {d["value"]: d["count"] for d in options["domains"]}
    assert len(domains) == 15 and domains["industrie_production"] == 1 and domains["finance_compta"] == 1
    assert {"value": "SIVP", "label": None, "count": 1} in options["contracts"]
    stats = data.stats(store, days=7)
    assert len(stats["per_day"]) == 7 and stats["per_day"][-1] == {"date": day(0), "count": 1}
    assert stats["with_secondary_domain"] == 1


def test_filter_counts_follow_the_search(store):
    """Facets: each group is counted with the other filters only, every value stays listed."""
    contracts = lambda o: {c["value"]: c["count"] for c in o["contracts"]}  # noqa: E731
    with_search = data.filter_options(store, data.Filters(q="comptable"))
    assert contracts(with_search) == {"Stage": 0, "CDD": 1, "CDI": 0, "SIVP": 0}   # same values, new numbers
    # ticking CDD does not set the other contracts to 0 (own group not applied)…
    ticked = data.filter_options(store, data.Filters(contracts=["CDD"]))
    assert contracts(ticked)["CDI"] == 1 and contracts(ticked)["Stage"] == 1
    # …but it does filter the other groups
    assert {s["value"]: s["count"] for s in ticked["sources"]} == {"keejob": 0, "tanitjobs": 1, "farojob": 0}
    assert ticked["salary_shown"] == 0


def test_reloads_when_the_db_changes(db_path, store):
    conn = db.connect(db_path)
    conn.execute("UPDATE offers SET last_seen_at = ? WHERE id = 'keejob:5'", (seen(0),))  # seen again
    conn.commit()
    conn.close()
    store.refresh()
    assert "keejob:5" in store.by_id


# ---------------------------------------------------------------- api.py


@pytest.fixture
def client(db_path, tmp_path):
    return TestClient(create_app(db_path=db_path, dist_dir=tmp_path / "no-dist"))


def test_api_routes(client):
    assert client.get("/api/health").json() == {"status": "ok", "database": True}
    assert client.get("/api/meta").json()["visible_offers"] == 3
    page = client.get("/api/offers", params={"q": "comptable", "governorate": "Sousse"}).json()
    assert page["total"] == 1 and page["items"][0]["domain_name"] == "Finance, Comptabilité & Banque"
    both = client.get("/api/offers", params=[("contract", "Stage"), ("contract", "CDD")]).json()
    assert both["total"] == 2
    detail = client.get("/api/offers/keejob:1").json()
    assert detail["secondary_domain"] == "industrie_production" and "description" in detail
    assert client.get("/api/filters").json()["salary_shown"] == 1
    facets = client.get("/api/filters", params={"q": "python"}).json()
    assert {s["value"]: s["count"] for s in facets["sources"]}["farojob"] == 1
    assert len(client.get("/api/stats", params={"days": 14}).json()["per_day"]) == 14


def test_stats_since_launch(client):
    """History since the first collection counts every stored offer: expired, gone and copies included."""
    s = client.get("/api/stats").json()
    assert s["visible_offers"] == 3                  # visible now
    assert s["collected_total"] == 6                 # all 6 offers of the test DB
    assert s["collected_since"] == day(9)            # keejob:5, scraped first (seen 8 days ago + 1)
    assert s["collected_new"] == 5                   # the 5 others were found on later days
    assert s["duplicates_found"] == 1                # keejob:6, copy of tanitjobs:2


def test_api_errors(client, tmp_path):
    assert client.get("/api/offers", params={"page": 0}).status_code == 422
    assert client.get("/api/offers", params={"sort": "random"}).status_code == 422
    assert client.get("/api/offers/keejob:4").status_code == 404      # expired: not visible
    assert client.get("/api/unknown").status_code == 404
    assert client.get("/").status_code == 503                         # portal not built in this test
    no_db = TestClient(create_app(db_path=tmp_path / "missing.db", dist_dir=tmp_path))
    assert no_db.get("/api/offers").status_code == 503


def test_api_serves_the_built_portal(db_path, tmp_path):
    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<html>portal</html>", encoding="utf-8")
    (dist / "assets" / "app.js").write_text("console.log(1)", encoding="utf-8")
    c = TestClient(create_app(db_path=db_path, dist_dir=dist))
    assert c.get("/").text == "<html>portal</html>"
    assert c.get("/stats").text == "<html>portal</html>"          # React handles its own pages
    assert c.get("/assets/app.js").text == "console.log(1)"
    assert c.get("/../../etc/passwd").text == "<html>portal</html>"  # never a file outside dist
