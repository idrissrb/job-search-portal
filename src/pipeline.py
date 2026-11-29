"""scrape → store → classify → dedupe. Owner: Person A (Fares).

The pipeline is the bridge between the scrapers (Person A) and the classifier (Person B):
every offer is stored in data/jobs.db (docs/DATA_CONTRACT.md), and each new or changed offer is
classified with B's `predict()` so the portal can filter offers by domain.

Usage (step 1): python -m src.pipeline --from-csv data/raw/keejob.csv [more CSVs]
"""
from __future__ import annotations

import argparse
import csv
import sqlite3
from pathlib import Path

from src import db
from src.ml.predict import MODEL_VERSION, predict
from src.scraping.common import log


def store_offers(conn: sqlite3.Connection, offers, now: str | None = None) -> dict[str, int]:
    """Store offers in the DB and classify the new / changed ones. Returns counters.

    For each offer:
      1. upsert it (contract rule "Re-scraping": new row, or update of the site fields);
      2. if it is new or its title/description changed -> predict() its domain and store the result.
    `now` = time of the scrape. When None (CSV import), each offer's own `scraped_at` is used.
    """
    counts = {"offers": 0, "classified": 0}
    for offer in offers:
        seen_at = now or offer.get("scraped_at") or db.now_tunis()
        needs_classification = db.upsert_offer(conn, offer, seen_at)
        if needs_classification:
            domain, confidence = predict(offer["title"], offer.get("description"))
            db.set_prediction(conn, offer["id"], domain, confidence, MODEL_VERSION)
            counts["classified"] += 1
        counts["offers"] += 1
    conn.commit()
    return counts


def finish(conn: sqlite3.Connection) -> int:
    """End of a run: recompute cross-site duplicates for the whole table (contract "Cross-site duplicates")."""
    copies = db.recompute_duplicates(conn)
    conn.commit()
    return copies


def read_csv(path: str | Path) -> list[dict]:
    """Raw CSV (contract format) -> offers; empty cells become None (contract "Missing values")."""
    with open(path, newline="", encoding="utf-8") as f:
        return [{k: (v if v != "" else None) for k, v in row.items()} for row in csv.DictReader(f)]


def main() -> None:
    parser = argparse.ArgumentParser(description="Store + classify offers into data/jobs.db")
    parser.add_argument("--from-csv", nargs="+", metavar="CSV", required=True,
                        help="import raw CSVs (contract format) instead of scraping")
    parser.add_argument("--db", default=db.DB_PATH, help="SQLite file (default: data/jobs.db)")
    args = parser.parse_args()

    conn = db.connect(args.db)
    for path in args.from_csv:
        offers = read_csv(path)
        counts = store_offers(conn, offers)  # now=None: keep each offer's own scrape time
        log(f"pipeline: {path}: {counts['offers']} offers stored, {counts['classified']} classified")
    copies = finish(conn)
    total = conn.execute("SELECT COUNT(*) FROM offers").fetchone()[0]
    log(f"pipeline: {total} offers in the DB, {copies} marked as cross-site copies (model {MODEL_VERSION})")
    conn.close()


if __name__ == "__main__":
    main()
