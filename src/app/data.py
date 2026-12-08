"""Portal data layer: which offers are visible, search, filters, sort, stats. Owner: Person A (Fares).

No web code here (see api.py): everything can be tested on its own.

The ~3 600 visible offers are loaded in memory from data/jobs.db (read-only) and reloaded automatically when
the file changes (the pipeline ran). Search and filters then run in Python, in a few milliseconds.

Visible offer (docs/DATA_CONTRACT.md, "Expired offers" + "Cross-site duplicates"):
  an original (`duplicate_of` NULL), not expired (`date_expires` NULL or >= today),
  seen by a scrape in the last 7 days (`last_seen_at`).
"""
from __future__ import annotations

import sqlite3
import threading
from collections import Counter
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path

from src import db
from src.ml.labels import CLASSES, DISPLAY_NAMES

SEEN_DAYS = 7          # contract: hidden when not seen by a scrape for 7 days
PAGE_SIZE = 20
MULTI = " | "           # contract: several values of one field joined with " | "

SOURCE_NAMES = {"keejob": "Keejob", "farojob": "Farojob", "tanitjobs": "Tanitjobs"}

# Card fields sent in search results (the description is only sent by get_offer()).
CARD_FIELDS = [
    "id", "source", "url", "title", "company", "location", "governorate", "contract_type", "work_mode",
    "experience", "education_level", "salary", "date_posted", "date_expires",
    "predicted_domain", "confidence", "secondary_domain", "secondary_confidence",
]


def split_values(value: str | None) -> list[str]:
    """"CDI | SIVP" -> ["CDI", "SIVP"]; None -> []."""
    return [v.strip() for v in value.split(MULTI)] if value else []


def search_text(*parts: str | None) -> str:
    """Normalized text for search: lowercase, no accents, no punctuation ("Ingénieur" ~ "ingenieur")."""
    return " " + " ".join(db.normalize(p) or "" for p in parts) + " "


# ---------------------------------------------------------------- loading


@dataclass
class Offer:
    data: dict                     # card fields
    title_text: str                # normalized, for search and relevance
    company_text: str
    full_text: str                 # title + company + location + description, normalized
    copies: list[dict] = field(default_factory=list)   # the same offer on other sites ("also on…")

    def domains(self) -> set[str]:
        return {d for d in (self.data["predicted_domain"], self.data.get("secondary_domain")) if d}


class OfferStore:
    """The visible offers, in memory, reloaded when the DB file changes."""

    def __init__(self, path: str | Path = db.DB_PATH):
        self.path = Path(path)
        self.offers: list[Offer] = []
        self.by_id: dict[str, Offer] = {}
        self.meta: dict = {}
        self.history: dict = {}
        self._loaded_key = None
        self._lock = threading.Lock()   # FastAPI may call us from several threads

    def _file_key(self):
        """Changes whenever the DB is written: file time + size + SQLite's own "file change counter"
        (bytes 24-27 of the header, incremented by every write transaction). Time and size alone can miss
        a small update made in the same instant."""
        st = self.path.stat()
        with open(self.path, "rb") as f:
            header = f.read(28)
        return (st.st_mtime_ns, st.st_size, header[24:28])

    def refresh(self, today: date | None = None) -> None:
        """Reload if the DB file changed since the last load (or if `today` is given: always, for tests)."""
        with self._lock:
            key = self._file_key()
            if today is None and key == self._loaded_key:
                return
            self._load(today or date.today())
            self._loaded_key = key

    def _load(self, today: date) -> None:
        # read-only: the portal can never modify the database
        conn = sqlite3.connect(f"file:{self.path.as_posix()}?mode=ro", uri=True)
        conn.row_factory = sqlite3.Row
        try:
            columns = {r["name"] for r in conn.execute("PRAGMA table_info(offers)")}
            has_secondary = "secondary_domain" in columns   # contract v3.2 (older DBs: no such column)
            seen_after = (datetime.combine(today, datetime.min.time()) - timedelta(days=SEEN_DAYS)).isoformat()
            rows = conn.execute(
                """SELECT * FROM offers
                   WHERE (date_expires IS NULL OR date_expires >= ?) AND last_seen_at >= ?""",
                (today.isoformat(), seen_after),
            ).fetchall()
            last_seen = conn.execute("SELECT MAX(last_seen_at) FROM offers").fetchone()[0]
            versions = Counter(r["model_version"] for r in rows if r["model_version"])
            # history since the first collection (every offer ever stored, expired or not)
            total, first, copies_total = conn.execute(
                "SELECT COUNT(*), MIN(scraped_at), COALESCE(SUM(duplicate_of IS NOT NULL), 0) FROM offers"
            ).fetchone()
            first_day = first[:10] if first else None
            new_since = conn.execute(
                "SELECT COUNT(*) FROM offers WHERE substr(scraped_at, 1, 10) > ?", (first_day,)
            ).fetchone()[0] if first_day else 0
        finally:
            conn.close()

        offers, copies = [], []
        for r in rows:
            row = dict(r)
            if not has_secondary:
                row["secondary_domain"] = row["secondary_confidence"] = None
            card = {k: row.get(k) for k in CARD_FIELDS}
            offer = Offer(
                data=card,
                title_text=search_text(row["title"]),
                company_text=search_text(row["company"]),
                full_text=search_text(row["title"], row["company"], row["location"], row["description"]),
            )
            offer.data["_description"] = row["description"]
            (copies if row["duplicate_of"] else offers).append((offer, row["duplicate_of"]))

        self.offers = [o for o, _ in offers]
        self.by_id = {o.data["id"]: o for o in self.offers}
        for copy, original_id in copies:        # "also on Tanitjobs": link copies to their visible original
            original = self.by_id.get(original_id)
            if original is not None:
                original.copies.append({"id": copy.data["id"], "source": copy.data["source"],
                                        "url": copy.data["url"]})
        self.meta = {
            "visible_offers": len(self.offers),
            "last_update": last_seen,
            "model_version": versions.most_common(1)[0][0] if versions else None,
            "today": today.isoformat(),
        }
        self.history = {
            "collected_total": total,          # offers stored since the first collection
            "collected_since": first_day,      # date of the first collection
            "collected_new": new_since,        # found after that first day
            "duplicates_found": copies_total,  # copies of another offer (same site or across sites)
        }


# ---------------------------------------------------------------- search


@dataclass
class Filters:
    """What the user asked for. Empty list / None = no filter on that field."""
    q: str = ""
    domains: list[str] = field(default_factory=list)          # main OR secondary domain
    governorates: list[str] = field(default_factory=list)
    contracts: list[str] = field(default_factory=list)        # offer matches if it has ANY of them
    sources: list[str] = field(default_factory=list)
    experiences: list[str] = field(default_factory=list)
    education_levels: list[str] = field(default_factory=list)
    work_modes: list[str] = field(default_factory=list)
    posted_within_days: int | None = None                     # 1 = last 24 h
    salary_shown: bool = False
    sort: str = "recent"                                      # recent | deadline | relevance


SORTS = ("recent", "deadline", "relevance")


def _matches(o: Offer, f: Filters, words: list[str], today: date) -> bool:
    d = o.data
    if words and not all(f" {w}" in o.full_text for w in words):   # every word, at the start of a word
        return False
    if f.domains and not (o.domains() & set(f.domains)):
        return False
    if f.governorates and d["governorate"] not in f.governorates:
        return False
    if f.contracts and not (set(split_values(d["contract_type"])) & set(f.contracts)):
        return False
    if f.sources and d["source"] not in f.sources:
        return False
    if f.experiences and d["experience"] not in f.experiences:
        return False
    if f.education_levels and d["education_level"] not in f.education_levels:
        return False
    if f.work_modes and d["work_mode"] not in f.work_modes:
        return False
    if f.salary_shown and not d["salary"]:
        return False
    if f.posted_within_days is not None:
        since = (today - timedelta(days=f.posted_within_days)).isoformat()
        if not d["date_posted"] or d["date_posted"] < since:
            return False
    return True


def _relevance(o: Offer, words: list[str]) -> int:
    """Title words count most, then company, then the rest of the text."""
    return sum(3 * (f" {w}" in o.title_text) + 2 * (f" {w}" in o.company_text) + 1 for w in words)


def search(store: OfferStore, f: Filters, page: int = 1, page_size: int = PAGE_SIZE) -> dict:
    """Filtered, sorted, paginated offers: {"total", "page", "page_size", "pages", "items"}."""
    today = date.fromisoformat(store.meta["today"])
    words = (db.normalize(f.q) or "").split()
    found = [o for o in store.offers if _matches(o, f, words, today)]

    recent_key = lambda o: (o.data["date_posted"] or "", o.data["id"])  # noqa: E731
    if f.sort == "deadline":   # soonest deadline first, offers without deadline last
        found.sort(key=recent_key, reverse=True)
        found.sort(key=lambda o: (o.data["date_expires"] is None, o.data["date_expires"] or ""))
    elif f.sort == "relevance" and words:
        found.sort(key=recent_key, reverse=True)
        found.sort(key=lambda o: _relevance(o, words), reverse=True)
    else:
        found.sort(key=recent_key, reverse=True)

    page = max(1, page)
    start = (page - 1) * page_size
    return {
        "total": len(found),
        "page": page,
        "page_size": page_size,
        "pages": max(1, -(-len(found) // page_size)),
        "items": [card(o) for o in found[start:start + page_size]],
    }


def card(o: Offer) -> dict:
    """An offer as sent in search results: card fields + display names + copies on other sites."""
    d = {k: v for k, v in o.data.items() if not k.startswith("_")}
    d["domain_name"] = DISPLAY_NAMES.get(d["predicted_domain"] or "", None)
    d["secondary_domain_name"] = DISPLAY_NAMES.get(d["secondary_domain"] or "", None)
    d["source_name"] = SOURCE_NAMES.get(d["source"], d["source"])
    d["also_on"] = [{**c, "source_name": SOURCE_NAMES.get(c["source"], c["source"])} for c in o.copies]
    return d


def get_offer(store: OfferStore, offer_id: str) -> dict | None:
    """One visible offer with its description, or None."""
    o = store.by_id.get(offer_id)
    if o is None:
        return None
    return {**card(o), "description": o.data["_description"]}


# ---------------------------------------------------------------- filters and stats


def _count(values) -> list[dict]:
    """[{"value", "count"}] sorted by count, unknown (None) left out."""
    return [{"value": v, "count": n} for v, n in Counter(v for v in values if v).most_common()]


# Filter groups counted as facets: (Filters attribute, values of one offer, key in the response)
_FACETS = [
    ("domains", lambda o: o.domains(), "domains"),
    ("governorates", lambda o: {o.data["governorate"]}, "governorates"),
    ("contracts", lambda o: set(split_values(o.data["contract_type"])), "contracts"),
    ("sources", lambda o: {o.data["source"]}, "sources"),
    ("experiences", lambda o: {o.data["experience"]}, "experiences"),
    ("education_levels", lambda o: {o.data["education_level"]}, "education_levels"),
    ("work_modes", lambda o: {o.data["work_mode"]}, "work_modes"),
]


def filter_options(store: OfferStore, f: Filters | None = None) -> dict:
    """Every value of every filter, with the number of offers it would give (facets).

    Each group is counted with all the OTHER active filters, not its own: ticking "CDI" must not set "CDD"
    to 0, otherwise several contracts could not be ticked. Every value seen in the visible offers is listed,
    in a fixed order (by total number of offers), with count 0 when the current search gives none.
    """
    from dataclasses import replace

    f = f or Filters()
    today = date.fromisoformat(store.meta["today"])
    words = (db.normalize(f.q) or "").split()
    out: dict = {"sorts": list(SORTS)}
    for attr, values_of, key in _FACETS:
        totals = Counter(v for o in store.offers for v in values_of(o) if v)
        others = replace(f, **{attr: []})                      # every filter except this group
        counts = Counter(v for o in store.offers if _matches(o, others, words, today)
                         for v in values_of(o) if v)
        if key == "domains":
            order = CLASSES
        else:
            order = [v for v, _ in totals.most_common()]
        out[key] = [{"value": v, "label": _label(key, v), "count": counts.get(v, 0)} for v in order]
    no_salary_filter = replace(f, salary_shown=False)
    out["salary_shown"] = sum(1 for o in store.offers
                              if o.data["salary"] and _matches(o, no_salary_filter, words, today))
    return out


def _label(key: str, value: str) -> str | None:
    if key == "domains":
        return DISPLAY_NAMES.get(value)
    if key == "sources":
        return SOURCE_NAMES.get(value, value)
    return None


def stats(store: OfferStore, days: int = 30) -> dict:
    """Numbers for the statistics page."""
    offers = [o.data for o in store.offers]
    today = date.fromisoformat(store.meta["today"])
    since = (today - timedelta(days=days - 1)).isoformat()
    per_day = Counter(o["date_posted"] for o in offers if o["date_posted"] and o["date_posted"] >= since)
    main_domains = Counter(o["predicted_domain"] for o in offers)
    return {
        **store.meta,
        **store.history,
        "by_domain": [{"value": c, "label": DISPLAY_NAMES[c], "count": main_domains.get(c, 0)} for c in CLASSES],
        "by_source": [{"value": s, "label": SOURCE_NAMES.get(s, s), "count": n}
                      for s, n in Counter(o["source"] for o in offers).most_common()],
        "by_governorate": _count(o["governorate"] for o in offers),
        "by_contract": _count(v for o in offers for v in split_values(o["contract_type"])),
        "per_day": [{"date": (today - timedelta(days=i)).isoformat(),
                     "count": per_day.get((today - timedelta(days=i)).isoformat(), 0)}
                    for i in range(days - 1, -1, -1)],
        "with_secondary_domain": sum(1 for o in offers if o.get("secondary_domain")),
        "average_confidence": round(sum(o["confidence"] or 0 for o in offers) / len(offers), 3) if offers else None,
    }
