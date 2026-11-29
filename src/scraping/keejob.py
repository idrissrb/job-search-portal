"""Keejob scraper (https://www.keejob.com). Owner: Person A (Fares).

Sources (all allowed by robots.txt, see docs/research/sites_robots.md):
1. `llms-full.txt`: one line per active offer (title, company, place, contract, work mode, date).
2. Category pages `/offres-emploi/metiers/<slug>/?page=N`: which Keejob categories each offer is in.
   Needed because an offer's own "Métiers" field often lists only precise jobs ("Technicien Production"),
   not the category ("Technicien / Industrie / Production") that B's weak labels are mapped from.
3. The Markdown version of each offer (`/offres-emploi/<id>/<slug>.md`): every field + description.

Usage: python -m src.scraping.keejob [--limit N]   -> appends new offers to data/raw/keejob.csv
"""
from __future__ import annotations

import argparse
import re
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from src.db import now_tunis
from src.scraping.common import (
    ABROAD, RAW_DIR, PoliteSession, append_csv, clean, join_unique, log, norm_key, to_governorate,
)

SOURCE = "keejob"
BASE = "https://www.keejob.com"
LIST_URL = f"{BASE}/llms-full.txt"
CATEGORIES_URL = f"{BASE}/offres-emploi/metiers/"

_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

# ---------------------------------------------------------------- fixed values (contract)

_CONTRACTS = {
    "cdi": "CDI", "cdd": "CDD", "sivp": "SIVP", "civp": "SIVP",
    "stage": "Stage", "stage pfe": "Stage", "pfe": "Stage", "stage d ete": "Stage",
    "independant freelance": "Freelance", "freelance": "Freelance", "independant": "Freelance",
    "interim": "Intérim", "saisonnier": "Saisonnier", "temps partiel": "Temps partiel",
    "fonction publique": "Fonction publique",
}
_WORK_MODES = {"sur site": "Sur site", "teletravail": "Télétravail", "hybride": "Hybride"}
_EXPERIENCE = {
    "aucune experience": "Aucune", "aucune": "Aucune", "debutant": "Aucune",
    "moins d un an": "< 1 an", "moins d 1 an": "< 1 an",
    "entre 1 et 2 ans": "1-2 ans", "entre 2 et 5 ans": "2-5 ans", "entre 5 et 10 ans": "5-10 ans",
    "plus que 10 ans": "> 10 ans", "plus de 10 ans": "> 10 ans",
}
_EDUCATION = {
    "primaire": "Primaire", "secondaire": "Secondaire", "bac": "Bac", "doctorat": "Doctorat",
    "formation professionnelle": "Formation professionnelle",
    "formations professionnelles": "Formation professionnelle",
}
_ANONYMOUS_COMPANY = {"entreprise anonyme", "confidentiel", "societe confidentielle"}


def map_contracts(text: str | None) -> str | None:
    """"CDI, SIVP, Indépendant/Freelance" -> "CDI | SIVP | Freelance". Unknown wording -> "Autre"."""
    if not text:
        return None
    parts = [p for p in (clean(x) for x in text.split(",")) if p]
    return join_unique(_CONTRACTS.get(norm_key(p), "Autre") for p in parts)


def map_work_mode(text: str | None) -> str | None:
    return _WORK_MODES.get(norm_key(text)) if text else None


def map_experience(text: str | None) -> str | None:
    return _EXPERIENCE.get(norm_key(text)) if text else None


def map_education(text: str | None) -> str | None:
    if not text:
        return None
    key = norm_key(text)
    m = re.fullmatch(r"bac ?\+ ?([1-5])", key)
    if m:
        return f"Bac+{m.group(1)}"
    return _EDUCATION.get(key)


def map_company(text: str | None) -> str | None:
    text = clean(text)
    return None if text and norm_key(text) in _ANONYMOUS_COMPANY else text


def governorate_of(location: str | None) -> str | None:
    """Keejob places are "City, Governorate, Country" or "Governorate, Country"."""
    if not location:
        return None
    parts = [p.strip() for p in location.split(",") if p.strip()]
    if not parts:
        return None
    if norm_key(parts[-1]) != "tunisie":
        return ABROAD
    parts = parts[:-1]
    return to_governorate(parts[-1]) if parts else None


# ---------------------------------------------------------------- parsing

_LIST_LINE = re.compile(r"^- \[(?P<title>.+)\]\((?P<md_url>https?://\S+?\.md)\):\s*(?P<rest>.*)$")
_OFFER_ID = re.compile(r"/offres-emploi/(\d+)/")


def offer_page_url(md_url: str) -> str:
    """`.../250476/slug.md` -> `.../250476/slug/` (the normal offer page)."""
    return re.sub(r"\.md$", "/", md_url)


def parse_list(text: str) -> list[dict]:
    """Parse `llms-full.txt` into list items: id, md_url, url + the fields shown on the line."""
    items = []
    for line in text.splitlines():
        m = _LIST_LINE.match(line.strip())
        if not m:
            continue
        id_match = _OFFER_ID.search(m["md_url"])
        if not id_match:
            continue
        fields = [f.strip() for f in m["rest"].split(" · ")]
        item = {
            "source_id": id_match.group(1),
            "md_url": m["md_url"],
            "url": offer_page_url(m["md_url"]),
            "title": unescape_md(m["title"]),
            "company": None, "location": None, "contracts": None, "work_mode": None, "date_posted": None,
        }
        if fields:
            item["company"] = fields.pop(0) or None
        for f in fields:
            date = re.fullmatch(r"publiée le (\d{4}-\d{2}-\d{2})", f)
            if date:
                item["date_posted"] = date.group(1)
            elif norm_key(f) in _WORK_MODES:
                item["work_mode"] = f
            elif all(norm_key(p) in _CONTRACTS for p in f.split(",")):
                item["contracts"] = f
            elif item["location"] is None:
                item["location"] = f
        items.append(item)
    return items


def parse_category_index(html: str) -> list[tuple[str, str]]:
    """Category index page -> [(category name, absolute url)] in site order."""
    soup = BeautifulSoup(html, "lxml")
    cats, seen = [], set()
    for a in soup.select('a[href^="/offres-emploi/metiers/recrutement-"]'):
        url = urljoin(BASE, a["href"])
        if url in seen:
            continue
        name = a.get_text(" ", strip=True)
        name = re.sub(r"^Offres d'emploi\s+", "", name)
        name = re.sub(r"\s*\(\d+\)\s*$", "", name).strip()
        if name:
            seen.add(url)
            cats.append((name, url))
    return cats


def parse_category_page(html: str) -> tuple[list[str], int]:
    """Category page -> (offer ids on this page in order, number of the last page)."""
    soup = BeautifulSoup(html, "lxml")
    ids: list[str] = []
    for a in soup.select('a[href*="/offres-emploi/"]'):
        m = _OFFER_ID.search(a["href"])
        if m and m.group(1) not in ids:
            ids.append(m.group(1))
    pages = [int(p) for p in re.findall(r'href="\?page=(\d+)"', html)]
    return ids, max(pages, default=1)


_FIELD = re.compile(r"^- \*\*(?P<label>[^*]+)\*\* : (?P<value>.*)$")


def unescape_md(text: str) -> str:
    """Remove Markdown backslash escapes ("\\-" -> "-") and links ("[x](url)" -> "x")."""
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    return re.sub(r"\\([\\`*_{}\[\]()#+\-.!|>~])", r"\1", text)


def md_to_text(md: str) -> str | None:
    """Description Markdown -> plain text, line breaks kept (contract "Description text")."""
    lines = []
    for line in md.splitlines():
        line = re.sub(r"^\s*#{1,6}\s*", "", line)             # headings
        line = re.sub(r"^\s*[*+]\s+", "- ", line)              # bullets
        line = line.replace("**", "").replace("__", "")        # bold
        line = unescape_md(line)
        lines.append(line.rstrip())
    text = "\n".join(lines)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    return text or None


def parse_offer_md(md: str) -> dict:
    """Markdown offer page -> raw fields: title, labelled fields (by label), description."""
    title, fields, desc_lines = None, {}, []
    section = "head"
    for line in md.splitlines():
        if section == "head" and title is None and line.startswith("# "):
            title = unescape_md(line[2:].strip())
            continue
        if line.startswith("## "):
            heading = line[3:].strip().lower()
            if section != "description" and heading == "description":
                section = "description"
                continue
            if heading == "postuler" or section != "description":
                section = "other"
                continue
            # a "## …" heading written inside the description itself: keep it as text
        if section == "head":
            m = _FIELD.match(line.strip())
            if m:
                fields[m["label"].strip()] = unescape_md(m["value"]).strip()
        elif section == "description":
            desc_lines.append(line)
    return {"title": title, "fields": fields, "description": md_to_text("\n".join(desc_lines))}


# ---------------------------------------------------------------- building contract rows

def build_offer(item: dict, detail: dict | None, categories: list[str], scraped_at: str) -> dict:
    """Combine the list line, the detail page (may be None) and the categories into a contract row."""
    f = detail["fields"] if detail else {}

    def date(value):
        return value if value and _DATE.match(value) else None

    location = clean(f.get("Lieu") or item["location"])
    metiers = [m.strip() for m in f.get("Métiers", "").split(",")]
    return {
        "id": f"{SOURCE}:{item['source_id']}",
        "source": SOURCE,
        "url": item["url"],
        "title": clean((detail and detail["title"]) or item["title"]),
        "company": map_company(f.get("Entreprise") or item["company"]),
        "location": location,
        "governorate": governorate_of(location),
        "contract_type": map_contracts(f.get("Type de contrat") or item["contracts"]),
        "work_mode": map_work_mode(f.get("Mode de travail") or item["work_mode"]),
        "experience": map_experience(f.get("Expérience")),
        "education_level": map_education(f.get("Niveau d'études")),
        "salary": clean(f.get("Salaire")),
        # Keejob categories (from the category pages); the offer's own "Métiers" when none is found.
        "site_category": join_unique(categories) or join_unique(metiers),
        "description": detail["description"] if detail else None,
        "date_posted": date(f.get("Date de publication")) or date(item["date_posted"]),
        "date_expires": date(f.get("Date d'expiration")),
        "scraped_at": scraped_at,
    }


# ---------------------------------------------------------------- scraping

def scrape_categories(session: PoliteSession) -> dict[str, list[str]]:
    """offer id -> Keejob category names (site order of the category index)."""
    by_offer: dict[str, list[str]] = {}
    categories = parse_category_index(session.get_text(CATEGORIES_URL))
    log(f"keejob: {len(categories)} categories")
    for name, url in categories:
        page, last = 1, 1
        while page <= last:
            try:
                ids, last = parse_category_page(session.get_text(url if page == 1 else f"{url}?page={page}"))
            except requests.RequestException as exc:
                log(f"keejob: category page failed ({name}, page {page}): {exc}")
                break
            for offer_id in ids:
                by_offer.setdefault(offer_id, []).append(name)
            page += 1
    return by_offer


def iter_offers(limit: int | None = None, session: PoliteSession | None = None, known: set[str] | None = None):
    """Yield the active Keejob offers one by one as contract rows (see docs/DATA_CONTRACT.md).

    `known` (quick run): ids already in the DB. Their detail page is not fetched: they are yielded
    with the list fields only and `partial=True` (see db.mark_seen).
    """
    session = session or PoliteSession()
    known = known or set()
    scraped_at = now_tunis()
    items = parse_list(session.get_text(LIST_URL))
    log(f"keejob: {len(items)} offers in the list")
    if limit:
        items = items[:limit]
    new = [i for i in items if f"{SOURCE}:{i['source_id']}" not in known]
    if known:
        log(f"keejob: quick run, {len(new)} new offers ({len(items) - len(new)} already known)")
    categories = scrape_categories(session) if new else {}  # only new offers need their categories

    failed = 0
    for i, item in enumerate(items, 1):
        if f"{SOURCE}:{item['source_id']}" in known:
            yield {**build_offer(item, None, [], scraped_at), "partial": True}
            continue
        try:
            detail = parse_offer_md(session.get_text(item["md_url"]))
        except requests.RequestException as exc:
            log(f"keejob: detail failed for {item['url']}: {exc}")
            detail, failed = None, failed + 1
        yield build_offer(item, detail, categories.get(item["source_id"], []), scraped_at)
        if i % 50 == 0:
            log(f"keejob: {i}/{len(items)} offers")
    log(f"keejob: done, {len(items)} offers ({failed} without detail page)")


def scrape(limit: int | None = None, session: PoliteSession | None = None) -> list[dict]:
    """All the offers of `iter_offers()` as a list."""
    return list(iter_offers(limit, session))


def main() -> None:
    parser = argparse.ArgumentParser(description="Scrape Keejob into data/raw/keejob.csv")
    parser.add_argument("--limit", type=int, help="only the N most recent offers (for testing)")
    args = parser.parse_args()
    added = append_csv(iter_offers(limit=args.limit), RAW_DIR / f"{SOURCE}.csv")  # written offer by offer
    log(f"keejob: {added} new offers appended to {RAW_DIR / (SOURCE + '.csv')}")


if __name__ == "__main__":
    main()
