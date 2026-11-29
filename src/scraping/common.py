"""Helpers shared by the scrapers. Owner: Person A (Fares).

- PoliteSession: one request at a time, 1-2 s apart, normal User-Agent, a few retries.
- Normalisation to the fixed values of docs/DATA_CONTRACT.md (governorate, missing values).
- Raw CSV export in the contract format.
"""
from __future__ import annotations

import csv
import logging
import re
import sys
import time
import unicodedata
from logging.handlers import RotatingFileHandler
from pathlib import Path

import requests

RAW_DIR = Path(__file__).resolve().parents[2] / "data" / "raw"
LOG_DIR = Path(__file__).resolve().parents[2] / "data" / "logs"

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


LOGGER = logging.getLogger("jobportal")
if not LOGGER.handlers:  # messages go to the terminal; the pipeline also adds a log file
    _console = logging.StreamHandler(sys.stderr)
    _console.setFormatter(logging.Formatter("%(message)s"))
    LOGGER.addHandler(_console)
    LOGGER.setLevel(logging.INFO)
    LOGGER.propagate = False


def log(msg: str) -> None:
    LOGGER.info(msg)


def log_to_file(path: str | Path) -> logging.Handler:
    """Also write log messages, with date and time, to a rotating file (5 x 1 MB max)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    handler = RotatingFileHandler(path, maxBytes=1_000_000, backupCount=4, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(message)s", datefmt="%Y-%m-%dT%H:%M:%S"))
    LOGGER.addHandler(handler)
    return handler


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
            # No cookies: we never log in, and Farojob sets one cookie per offer viewed
            # ("noo_jobs_<id>"); kept, they grow the Cookie header until the server answers 400.
            self._session.cookies.clear()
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
    key = norm_key(value)  # Latin letters only: Arabic text gives "" here but is NOT a placeholder
    if key in PLACEHOLDERS and (key or not re.search(r"[^\W_]", value)):
        return None
    return value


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


# Frequent cities / districts found in free-text locations -> governorate.
_CITY_GOV = {
    "la marsa": "Tunis", "carthage": "Tunis", "jardin de carthage": "Tunis", "berges du lac": "Tunis",
    "lac 1": "Tunis", "lac 2": "Tunis", "la goulette": "Tunis", "le bardo": "Tunis", "bardo": "Tunis",
    "centre urbain nord": "Tunis", "el manar": "Tunis", "montplaisir": "Tunis",
    "ennasr": "Ariana", "la soukra": "Ariana", "raoued": "Ariana", "mnihla": "Ariana", "ghazela": "Ariana",
    "megrine": "Ben Arous", "rades": "Ben Arous", "ezzahra": "Ben Arous", "hammam lif": "Ben Arous",
    "mourouj": "Ben Arous", "fouchana": "Ben Arous", "hammamet": "Nabeul", "grombalia": "Nabeul",
    "korba": "Nabeul", "soliman": "Nabeul", "khzema": "Sousse", "khezama": "Sousse", "sahloul": "Sousse",
    "msaken": "Sousse", "hammam sousse": "Sousse", "enfidha": "Sousse", "menzel bourguiba": "Bizerte",
    "mateur": "Bizerte", "djerba": "Médenine", "zarzis": "Médenine", "moknine": "Monastir",
    "ksar hellal": "Monastir", "bir mcherga": "Zaghouan",
    # Arabic spellings ("تونس" is left out: it means both Tunis and Tunisia)
    "سوسة": "Sousse", "صفاقس": "Sfax", "أريانة": "Ariana", "اريانة": "Ariana",
    "بنزرت": "Bizerte", "نابل": "Nabeul", "المنستير": "Monastir", "بن عروس": "Ben Arous",
}
_COUNTRIES = re.compile(
    r" (france|maroc|algerie|libye|egypte|qatar|emirats|dubai|arabie|saoudite|koweit|oman|bahrein|canada|"
    r"allemagne|belgique|suisse|italie|espagne|portugal|luxembourg|senegal|mauritanie|cameroun|"
    r"cote d ivoire|royaume uni|angleterre|usa|etats unis|turquie|malte) "
)


def names_foreign_country(text: str | None) -> bool:
    """True when the text names a foreign country (offer abroad -> governorate "Étranger")."""
    return bool(text) and bool(_COUNTRIES.search(f" {norm_key(text)} "))


_WHOLE_TUNISIA = re.compile(r"toute la tunisie|tout le territoire|plusieurs (villes|regions|gouvernorats)")


def find_governorate(text: str | None) -> str | None:
    """Governorate mentioned in a free-text location, or None when unknown or several governorates.

    Governorate names win over city names: one governorate named -> it; several -> None;
    none -> the governorate of the cities named, if they all agree. "Tunisie" (the country) is ignored.
    """
    if not text:
        return None
    key = f" {norm_key(text)} "
    if _WHOLE_TUNISIA.search(key):
        return None
    named = {gov for k, gov in _GOV_BY_KEY.items() if f" {k} " in key}
    if named:
        return named.pop() if len(named) == 1 else None
    cities = {gov for city, gov in _CITY_GOV.items()
              if (f" {norm_key(city)} " in key if norm_key(city) else city in text)}
    return cities.pop() if len(cities) == 1 else None


# ---------------------------------------------------------------- HTML / dates

_BLOCK_TAGS = ["p", "div", "li", "ul", "ol", "h1", "h2", "h3", "h4", "h5", "h6", "tr", "table", "section",
               "article", "blockquote", "pre"]


def html_to_text(element) -> str | None:
    """BeautifulSoup element -> plain text: tags removed, line breaks kept (contract "Description text")."""
    if element is None:
        return None
    from copy import copy
    el = copy(element)
    for tag in el.find_all(["script", "style", "noscript"]):
        tag.decompose()
    # Line breaks in the HTML source are not real line breaks: only tags (<br>, <p>, <li>…) make them.
    for s in el.find_all(string=True):
        if s.find_parent("pre") is None:
            s.replace_with(re.sub(r"\s+", " ", str(s)))
    for br in el.find_all("br"):
        br.replace_with("\n")
    for li in el.find_all("li"):
        li.insert(0, "- ")
    for tag in el.find_all(_BLOCK_TAGS):
        tag.insert_after("\n")
    text = el.get_text("")
    lines = [re.sub(r"[ \t ]+", " ", line).strip() for line in text.splitlines()]
    text = "\n".join(lines)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    text = re.sub(r"(?m)^(- .*)\n\n(?=- )", r"\1\n", text)  # <li><p>…</p></li>: no blank line between items
    text = re.sub(r"(?m)^(- .*)\n\n(?=- )", r"\1\n", text)  # second pass for consecutive items
    return text or None


FRENCH_MONTHS = {
    "janvier": 1, "fevrier": 2, "mars": 3, "avril": 4, "mai": 5, "juin": 6, "juillet": 7,
    "aout": 8, "septembre": 9, "octobre": 10, "novembre": 11, "decembre": 12,
}


def parse_french_date(text: str | None) -> str | None:
    """"31 décembre 2026" -> "2026-12-31" (contract DATE); None if no such date in the text."""
    if not text:
        return None
    m = re.search(r"(\d{1,2})(?:er)? ([a-z]+) (\d{4})", norm_key(text))
    if not m or m.group(2) not in FRENCH_MONTHS:
        return None
    return f"{int(m.group(3)):04d}-{FRENCH_MONTHS[m.group(2)]:02d}-{int(m.group(1)):02d}"


# ---------------------------------------------------------------- raw CSV

class RawCsv:
    """Raw CSV of one site, written offer by offer (contract "Raw CSV exports").

    Only offers whose `id` is not yet in the file are appended; each row is flushed to disk at once,
    so a crash in the middle of a run loses nothing already scraped. Use as a context manager.
    """

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.known: set[str] = set()
        if self.path.exists() and self.path.stat().st_size:
            with self.path.open(newline="", encoding="utf-8") as f:
                self.known = {row["id"] for row in csv.DictReader(f)}
        write_header = not self.path.exists() or self.path.stat().st_size == 0
        self._file = self.path.open("a", newline="", encoding="utf-8")
        self._writer = csv.DictWriter(self._file, fieldnames=CSV_COLUMNS, extrasaction="ignore")
        if write_header:
            self._writer.writeheader()
            self._file.flush()

    def add(self, offer: dict) -> bool:
        """Append the offer if its id is new. Returns True when a row was written."""
        if offer["id"] in self.known:
            return False
        self._writer.writerow({col: ("" if offer.get(col) is None else offer[col]) for col in CSV_COLUMNS})
        self._file.flush()
        self.known.add(offer["id"])
        return True

    def close(self) -> None:
        self._file.close()

    def __enter__(self) -> "RawCsv":
        return self

    def __exit__(self, *exc) -> None:
        self.close()


def append_csv(offers, path: str | Path) -> int:
    """Append offers whose `id` is not yet in the CSV. Returns rows added (offers may be a generator)."""
    with RawCsv(path) as raw:
        return sum(raw.add(offer) for offer in offers)
