"""scrape → store → classify → dedupe. Owner: Person A (Fares).

The pipeline is the bridge between the scrapers (Person A) and the classifier (Person B):
every offer is stored in data/jobs.db (docs/DATA_CONTRACT.md), and each new or changed offer is
classified with B's `predict()` so the portal can filter offers by domain.

Usage:
    python -m src.pipeline                              # scrape the 3 sites, store, classify, dedupe
    python -m src.pipeline --quick                      # detail pages only for new offers (every 6 h)
    python -m src.pipeline --sources keejob --limit 5   # one site, a few offers (testing)
    python -m src.pipeline --from-csv data/raw/keejob.csv   # import raw CSVs instead of scraping
"""
from __future__ import annotations

import argparse
import csv
import os
import sqlite3
import sys
import time
from pathlib import Path

from src import db
from src.ml import predict as ml
from src.scraping import farojob, keejob, tanitjobs
from src.scraping.common import LOG_DIR, LOGGER, RAW_DIR, RawCsv, log, log_to_file

BATCH = 25  # commit every BATCH offers (a crash loses at most BATCH offers in the DB; the CSV keeps them)
SOURCES = {"keejob": keejob, "farojob": farojob, "tanitjobs": tanitjobs}
LOG_FILE = LOG_DIR / "pipeline.log"

# Exit codes, read by the scheduler
OK, SITE_FAILED, ALREADY_RUNNING = 0, 1, 2


class RunLock:
    """Only one pipeline run at a time (the 6-hourly quick run must not overlap the nightly full run).

    Uses the operating system's file lock (fcntl on Linux, msvcrt on Windows): it is released
    automatically when the process ends, even after a crash or a reboot, so a lock is never left behind.
    """

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self._file = None

    def acquire(self) -> bool:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        f = open(self.path, "a+")
        try:
            if os.name == "nt":
                import msvcrt
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:  # another run holds the lock
            f.close()
            return False
        f.seek(0)
        f.truncate()
        f.write(f"pid {os.getpid()} since {db.now_tunis()}\n")  # for humans: who holds the lock
        f.flush()
        self._file = f
        return True

    def release(self) -> None:
        if self._file is None:
            return
        if os.name == "nt":
            import msvcrt
            self._file.seek(0)
            msvcrt.locking(self._file.fileno(), msvcrt.LK_UNLCK, 1)
        self._file.close()  # on Linux, closing the file releases the flock
        self._file = None



def current_model_version() -> str:
    """Version of the model predict() uses right now ("none" without model).

    Asked at every run (not the MODEL_VERSION constant, read once at import — handoff I7).
    """
    return ml.model_version()


def predict_with_secondary(title: str, description: str | None) -> tuple[str, float, str | None, float | None]:
    """B's `predict_top2()` (contract v3.2) when it exists, else `predict()` with no secondary domain.

    Lets the pipeline run before and after B adds `predict_top2()`.
    """
    top2 = getattr(ml, "predict_top2", None)
    if top2 is not None:
        return top2(title, description)
    domain, confidence = ml.predict(title, description)
    return domain, confidence, None, None


def classify(conn: sqlite3.Connection, offer_id: str, title: str, description: str | None, version: str) -> str:
    """Classify one offer with B's model and store the result. Returns the predicted (main) class code."""
    domain, confidence, secondary, secondary_conf = predict_with_secondary(title, description)
    db.set_prediction(conn, offer_id, domain, confidence, version, secondary, secondary_conf)
    return domain


def reclassify(conn: sqlite3.Connection, version: str | None = None) -> int:
    """Re-run predict() on every offer classified by another model (contract "Re-classification").

    No scraping: title and description are read from the DB. Returns the number of offers re-classified.
    """
    version = version or current_model_version()
    ids = db.ids_to_reclassify(conn, version)
    for i, offer_id in enumerate(ids, 1):
        row = conn.execute("SELECT title, description FROM offers WHERE id = ?", (offer_id,)).fetchone()
        classify(conn, offer_id, row["title"], row["description"], version)
        if i % BATCH == 0:
            conn.commit()
    conn.commit()
    return len(ids)


def store_offers(conn: sqlite3.Connection, offers, now: str | None = None,
                 version: str | None = None) -> dict[str, int]:
    """Store offers in the DB and classify the new / changed ones. Returns counters.

    For each offer:
      1. upsert it (contract rule "Re-scraping": new row, or update of the site fields);
      2. if it is new or its title/description changed -> predict() its domain and store the result.
    `now` = time of the scrape. When None (CSV import), each offer's own `scraped_at` is used.
    """
    version = version or current_model_version()
    counts = {"offers": 0, "classified": 0}
    for offer in offers:
        seen_at = now or offer.get("scraped_at") or db.now_tunis()
        if offer.get("partial"):
            # quick run, offer already known: list fields + last_seen_at only
            if db.mark_seen(conn, offer, seen_at):  # title changed -> classify with the stored description
                row = conn.execute("SELECT description FROM offers WHERE id = ?", (offer["id"],)).fetchone()
                classify(conn, offer["id"], offer["title"], row["description"], version)
                counts["classified"] += 1
        elif db.upsert_offer(conn, offer, seen_at):  # new, or title/description changed
            classify(conn, offer["id"], offer["title"], offer.get("description"), version)
            counts["classified"] += 1
        counts["offers"] += 1
        if counts["offers"] % BATCH == 0:
            conn.commit()
    conn.commit()
    return counts


def run_source(conn: sqlite3.Connection, name: str, version: str, limit: int | None = None,
               quick: bool = False) -> dict[str, int]:
    """Scrape one site and store each offer as soon as it is scraped.

    Every offer goes (1) to data/raw/<site>.csv if its id is new there (for B's training), and
    (2) to the DB, classified if new or changed. Nothing is kept in memory until the end, so a
    crash in the middle loses almost nothing.
    `quick`: the detail page is fetched only for offers not yet in the DB (the others: list fields only).
    """
    module = SOURCES[name]
    known = db.known_ids(conn, name) if quick else None
    new_in_csv = 0
    with RawCsv(RAW_DIR / f"{name}.csv") as raw:
        def offers():
            nonlocal new_in_csv
            for offer in module.iter_offers(limit=limit, known=known):
                if not offer.get("partial"):  # a CSV row is a full snapshot of the offer
                    new_in_csv += raw.add(offer)
                yield offer
        counts = store_offers(conn, offers(), version=version)  # each offer keeps its own scraped_at
    counts["new_in_csv"] = new_in_csv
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


def run(args: argparse.Namespace) -> int:
    """One pipeline run. Returns OK, or SITE_FAILED if at least one site failed."""
    started = time.monotonic()
    failed: list[str] = []
    mode = "csv import" if args.from_csv else ("quick" if args.quick else "full")
    log(f"pipeline: start ({mode} run)")
    conn = db.connect(args.db)
    version = current_model_version()
    # 1. offers classified by an older model -> re-classify them first (no scraping)
    redone = reclassify(conn, version)
    log(f"pipeline: model {version}: {redone} offers re-classified")
    # 2. new offers: from CSV files, or scraped site by site
    if args.from_csv:
        for path in args.from_csv:
            counts = store_offers(conn, read_csv(path), version=version)  # keep each offer's own scrape time
            log(f"pipeline: {path}: {counts['offers']} offers stored, {counts['classified']} classified")
    else:
        for name in args.sources:
            try:
                counts = run_source(conn, name, version, limit=args.limit, quick=args.quick)
            except Exception as exc:  # one site down must not stop the others
                conn.commit()         # keep what was stored before the error
                log(f"pipeline: {name} FAILED: {type(exc).__name__}: {exc}")
                failed.append(name)
                continue
            log(f"pipeline: {name}: {counts['offers']} offers seen, {counts['new_in_csv']} new, "
                f"{counts['classified']} classified")
    # 3. duplicates
    copies = finish(conn)
    total = conn.execute("SELECT COUNT(*) FROM offers").fetchone()[0]
    log(f"pipeline: {total} offers in the DB, {copies} marked as cross-site copies "
        f"({time.monotonic() - started:.0f} s)")
    conn.close()
    if failed:
        log(f"pipeline: end with errors (failed: {', '.join(failed)})")
        return SITE_FAILED
    log("pipeline: end OK")
    return OK


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Scrape, store and classify job offers into data/jobs.db")
    parser.add_argument("--sources", nargs="+", choices=list(SOURCES), default=list(SOURCES),
                        help="sites to scrape (default: all three)")
    parser.add_argument("--limit", type=int, help="at most N offers per site (testing)")
    parser.add_argument("--quick", action="store_true",
                        help="detail pages only for new offers (a few minutes); default: full run, every field updated")
    parser.add_argument("--from-csv", nargs="+", metavar="CSV",
                        help="import raw CSVs (contract format) instead of scraping")
    parser.add_argument("--db", type=Path, default=db.DB_PATH, help="SQLite file (default: data/jobs.db)")
    parser.add_argument("--log-file", type=Path, default=LOG_FILE, help="log file (default: data/logs/pipeline.log)")
    args = parser.parse_args(argv)

    handler = log_to_file(args.log_file)
    lock = RunLock(args.db.parent / "pipeline.lock")
    try:
        if not lock.acquire():
            log(f"pipeline: another run is in progress ({lock.path}), nothing done")
            return ALREADY_RUNNING
        try:
            return run(args)
        finally:
            lock.release()
    finally:
        LOGGER.removeHandler(handler)
        handler.close()


if __name__ == "__main__":
    sys.exit(main())
