"""Helpers shared by the scrapers. Owner: Person A (Fares).

- PoliteSession: one request at a time, 1-2 s apart, normal User-Agent, a few retries.
- Normalisation to the fixed values of docs/DATA_CONTRACT.md (governorate, missing values).
- Raw CSV export in the contract format.
"""
from __future__ import annotations

import csv
import re
import sys
import time
import unicodedata
from pathlib import Path

import requests

RAW_DIR = Path(__file__).resolve().parents[2] / "data" / "raw"

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
)
SEPARATOR = " | "  # contract: several values of one field joined with " | "

# Contract "Raw CSV exports": columns, in this order.
CSV_COLUMNS = [
    "id", "source", "url", "title", "company", "location", "governorate", "contract_type",
    "work_mode", "experience", "education_level", "salary", "site_category", "description",
    "date_posted", "date_expires", "scraped_at",
]


def log(msg: str) -> None:
    print(msg, file=sys.stderr, flush=True)


class PoliteSession:
    """requests.Session that waits `delay` seconds between requests and retries on errors."""

    def __init__(self, delay: float = 1.5, retries: int = 3, timeout: float = 30):
        self.delay = delay
        self.retries = retries
        self.timeout = timeout
        self._last = 0.0
        self._session = requests.Session()
        self._session.headers.update({
            "User-Agent": USER_AGENT,
            "Accept-Language": "fr-FR,fr;q=0.9,en;q=0.8",
        })

    def get_text(self, url: str) -> str:
        """GET `url` and return its text. Raises requests.HTTPError after the last retry."""
        for attempt in range(1, self.retries + 1):
            wait = self._last + self.delay - time.monotonic()
            if wait > 0:
                time.sleep(wait)
            self._last = time.monotonic()
            try:
                resp = self._session.get(url, timeout=self.timeout)
                if resp.status_code < 500 and resp.status_code != 429:
                    resp.raise_for_status()  # 4xx: not worth retrying
                    resp.encoding = resp.encoding or "utf-8"
                    if resp.encoding.lower() == "iso-8859-1":  # requests' default when no charset
                        resp.encoding = "utf-8"
                    return resp.text
                error: Exception = requests.HTTPError(f"{resp.status_code} for {url}", response=resp)
            except requests.HTTPError:
                raise
            except requests.RequestException as exc:
                error = exc
            if attempt < self.retries:
                time.sleep(self.delay * 2 * attempt)  # back off before retrying
        raise error


# ---------------------------------------------------------------- text normalisation

def strip_accents(text: str) -> str:
    text = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in text if not unicodedata.combining(ch))


def norm_key(text: str) -> str:
    """Lowercase, no accents, punctuation -> spaces, single spaces. For lookups only."""
    text = strip_accents(text).lower()
    text = re.sub(r"[^a-z0-9+<>]+", " ", text)
    return text.strip()


PLACEHOLDERS = {"", "-", "--", "n a", "na", "non specifie", "non precise", "non communique", "aucun", "null", "none"}


def clean(value: str | None) -> str | None:
    """Strip spaces; site placeholders ("-", "N/A", "Non spécifié"…) become None (contract "Missing values")."""
    if value is None:
        return None
    value = re.sub(r"[ \t ]+", " ", value).strip()
    return None if norm_key(value) in PLACEHOLDERS else value


def join_unique(values) -> str | None:
    """Join values with " | ", dropping empties and repeats, keeping the first-seen order."""
    seen: list[str] = []
    for v in values:
        v = clean(v)
        if v and v not in seen:
            seen.append(v)
    return SEPARATOR.join(seen) or None


# ---------------------------------------------------------------- governorates

GOVERNORATES = [
    "Ariana", "Béja", "Ben Arous", "Bizerte", "Gabès", "Gafsa", "Jendouba", "Kairouan", "Kasserine",
    "Kébili", "Le Kef", "Mahdia", "La Manouba", "Médenine", "Monastir", "Nabeul", "Sfax", "Sidi Bouzid",
    "Siliana", "Sousse", "Tataouine", "Tozeur", "Tunis", "Zaghouan",
]
ABROAD = "Étranger"
_GOV_BY_KEY = {norm_key(g): g for g in GOVERNORATES}
_GOV_BY_KEY.update({
    "kef": "Le Kef", "el kef": "Le Kef", "manouba": "La Manouba", "kebeli": "Kébili",
    "medenin": "Médenine", "zaghouen": "Zaghouan",
})


def to_governorate(name: str | None) -> str | None:
    """Fixed governorate value for one place name (governorate written with or without accents)."""
    if not name:
        return None
    return _GOV_BY_KEY.get(norm_key(name))


# ---------------------------------------------------------------- raw CSV

def append_csv(offers: list[dict], path: str | Path) -> int:
    """Append offers whose `id` is not yet in the CSV (contract "Raw CSV exports"). Returns rows added."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    known: set[str] = set()
    if path.exists() and path.stat().st_size:
        with path.open(newline="", encoding="utf-8") as f:
            known = {row["id"] for row in csv.DictReader(f)}
    write_header = not path.exists() or path.stat().st_size == 0
    added = 0
    with path.open("a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS, extrasaction="ignore")
        if write_header:
            writer.writeheader()
        for offer in offers:
            if offer["id"] in known:
                continue
            writer.writerow({col: ("" if offer.get(col) is None else offer[col]) for col in CSV_COLUMNS})
            known.add(offer["id"])
            added += 1
    return added
