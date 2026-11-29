"""SQLite access for the `offers` table. Owner: Person A (Fares).

Implements the table and rules of docs/DATA_CONTRACT.md (v3):
- missing values stored as NULL,
- re-scrape: site fields updated, `id` and `scraped_at` kept, `last_seen_at` = now,
- cross-site duplicates kept and marked with `duplicate_of`,
- re-classification of rows produced by an older model.
"""
from __future__ import annotations

import re
import sqlite3
import unicodedata
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

DB_PATH = Path(__file__).resolve().parents[1] / "data" / "jobs.db"
TUNIS = ZoneInfo("Africa/Tunis")

# Columns filled from the site by the scrapers (everything except bookkeeping and ML columns).
SITE_COLUMNS = [
    "source", "url", "title", "company", "location", "governorate", "contract_type",
    "work_mode", "experience", "education_level", "salary", "site_category",
    "description", "date_posted", "date_expires",
]
ML_COLUMNS = ["predicted_domain", "confidence", "model_version"]
COLUMNS = ["id", *SITE_COLUMNS, "scraped_at", "last_seen_at", "duplicate_of", *ML_COLUMNS]

_SCHEMA = """
CREATE TABLE IF NOT EXISTS offers (
    id               TEXT PRIMARY KEY,
    source           TEXT NOT NULL,
    url              TEXT NOT NULL,
    title            TEXT NOT NULL,
    company          TEXT,
    location         TEXT,
    governorate      TEXT,
    contract_type    TEXT,
    work_mode        TEXT,
    experience       TEXT,
    education_level  TEXT,
    salary           TEXT,
    site_category    TEXT,
    description      TEXT,
    date_posted      TEXT,
    date_expires     TEXT,
    scraped_at       TEXT NOT NULL,
    last_seen_at     TEXT NOT NULL,
    duplicate_of     TEXT,
    predicted_domain TEXT,
    confidence       REAL,
    model_version    TEXT
);
CREATE INDEX IF NOT EXISTS idx_offers_source ON offers(source);
CREATE INDEX IF NOT EXISTS idx_offers_domain ON offers(predicted_domain);
CREATE INDEX IF NOT EXISTS idx_offers_last_seen ON offers(last_seen_at);
"""


def now_tunis() -> str:
    """Current time as a contract DATETIME: `YYYY-MM-DDTHH:MM:SS`, Tunis local time, no suffix."""
    return datetime.now(TUNIS).strftime("%Y-%m-%dT%H:%M:%S")


def connect(path: str | Path = DB_PATH) -> sqlite3.Connection:
    """Open the database (creating the file and the `offers` table if needed)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(_SCHEMA)
    return conn


def _clean(value):
    """Contract rule "Missing values": empty / whitespace-only strings become NULL."""
    if isinstance(value, str):
        value = value.strip()
        return value or None
    return value


def upsert_offer(conn: sqlite3.Connection, offer: dict, now: str | None = None) -> bool:
    """Insert a new offer or update an existing one (contract rule "Re-scraping").

    `offer` must contain `id` and the SITE_COLUMNS (missing keys are stored as NULL).
    Returns True when the offer must be (re)classified: it is new, or its title/description changed.
    Does not commit; does not compute duplicates (see `recompute_duplicates`).
    """
    now = now or now_tunis()
    data = {col: _clean(offer.get(col)) for col in SITE_COLUMNS}
    offer_id = _clean(offer.get("id"))
    if not offer_id or not data["title"] or not data["url"] or not data["source"]:
        raise ValueError(f"offer needs id, source, url and title: {offer!r}")

    old = conn.execute(
        "SELECT title, description FROM offers WHERE id = ?", (offer_id,)
    ).fetchone()

    if old is None:
        cols = ["id", *SITE_COLUMNS, "scraped_at", "last_seen_at"]
        conn.execute(
            f"INSERT INTO offers ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})",
            [offer_id, *data.values(), now, now],
        )
        return True

    sets = ", ".join(f"{col} = ?" for col in SITE_COLUMNS)
    conn.execute(
        f"UPDATE offers SET {sets}, last_seen_at = ? WHERE id = ?",
        [*data.values(), now, offer_id],
    )
    return (old["title"], old["description"]) != (data["title"], data["description"])


def known_ids(conn: sqlite3.Connection, source: str) -> set[str]:
    """Ids of the offers of one site already in the DB."""
    return {row["id"] for row in conn.execute("SELECT id FROM offers WHERE source = ?", (source,))}


def mark_seen(conn: sqlite3.Connection, offer: dict, now: str | None = None) -> bool:
    """Quick run: an offer already in the DB seen again on the site's LIST page (detail page not fetched).

    Only the fields the list page gives (non-NULL values of `offer`) are updated, plus `last_seen_at`;
    description, categories, dates… keep their values until the next full run.
    Returns True when the title changed (the offer must be classified again). Does not commit.
    """
    now = now or now_tunis()
    old = conn.execute("SELECT title FROM offers WHERE id = ?", (offer["id"],)).fetchone()
    if old is None:
        raise KeyError(f"mark_seen: {offer['id']} is not in the DB")
    data = {col: _clean(offer.get(col)) for col in SITE_COLUMNS if _clean(offer.get(col)) is not None}
    sets = "".join(f"{col} = ?, " for col in data)
    conn.execute(f"UPDATE offers SET {sets}last_seen_at = ? WHERE id = ?", [*data.values(), now, offer["id"]])
    return "title" in data and data["title"] != old["title"]


def set_prediction(
    conn: sqlite3.Connection, offer_id: str, domain: str, confidence: float, model_version: str
) -> None:
    """Store the result of B's `predict()` for one offer. Does not commit."""
    conn.execute(
        "UPDATE offers SET predicted_domain = ?, confidence = ?, model_version = ? WHERE id = ?",
        (domain, float(confidence), model_version, offer_id),
    )


def ids_to_reclassify(conn: sqlite3.Connection, model_version: str) -> list[str]:
    """Ids of offers never classified or classified by another model (contract "Re-classification")."""
    rows = conn.execute(
        "SELECT id FROM offers WHERE model_version IS NULL OR model_version != ? ORDER BY id",
        (model_version,),
    )
    return [row["id"] for row in rows]


def normalize(text: str | None) -> str | None:
    """Lowercase, remove accents and extra spaces (used by the duplicate rule)."""
    if text is None:
        return None
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = re.sub(r"\s+", " ", text.lower()).strip()
    return text or None


def duplicate_key(title: str | None, company: str | None, date_posted: str | None) -> tuple | None:
    """Key of the contract duplicate rule, or None when the offer can never be a duplicate."""
    key = (normalize(title), normalize(company), date_posted)
    return None if None in key else key


def recompute_duplicates(conn: sqlite3.Connection) -> int:
    """Recompute `duplicate_of` for the whole table (contract rule "Cross-site duplicates").

    Offers with the same normalized title + company + date_posted are duplicates; the one scraped
    first (ties broken by id) is the original. Returns the number of rows marked as copies.
    Does not commit.
    """
    rows = conn.execute(
        "SELECT id, title, company, date_posted, duplicate_of FROM offers ORDER BY scraped_at, id"
    ).fetchall()
    originals: dict[tuple, str] = {}
    changes, copies = [], 0
    for row in rows:
        key = duplicate_key(row["title"], row["company"], row["date_posted"])
        original = None
        if key is not None:
            original = originals.setdefault(key, row["id"])
            if original == row["id"]:
                original = None
        copies += original is not None
        if original != row["duplicate_of"]:
            changes.append((original, row["id"]))
    conn.executemany("UPDATE offers SET duplicate_of = ? WHERE id = ?", changes)
    return copies
