"""Tanitjobs scraper (https://www.tanitjobs.com). Owner: Person A (Fares).

Sources (allowed by robots.txt, see docs/research/sites_robots.md; never keyword search, `searchID=`,
`backPage=` or `user_group_id=` URLs):
1. Listing pages `/jobs/?page=N`, newest first: offer id, title, company, location, contract type.
2. Each offer page `/job/<id>/<slug>/`: the schema.org JobPosting block (dates, place, company, categories)
   and the "infos_job_details" block (contract, experience, education level, salary, work mode),
   plus the description sections.

~2 800 available offers (2026-11-29) -> a full run is ~3 000 requests, ~75 min.

Usage: python -m src.scraping.tanitjobs [--limit N]   -> appends new offers to data/raw/tanitjobs.csv
"""
from __future__ import annotations

import argparse
import json
import re

import requests
from bs4 import BeautifulSoup

from src.db import now_tunis
from src.scraping.common import (
    ABROAD, RAW_DIR, PoliteSession, append_csv, clean, find_governorate, html_to_text, join_unique,
    log, names_foreign_country, norm_key, to_governorate,
)

SOURCE = "tanitjobs"
BASE = "https://www.tanitjobs.com"
LIST_URL = f"{BASE}/jobs/"

_JOB_URL = re.compile(r"^https://www\.tanitjobs\.com/job/(\d+)/[^?#]*$")
_FORBIDDEN = re.compile(r"keyword|searchid=|backpage=|user_group_id=", re.I)

# ---------------------------------------------------------------- fixed values (contract)

_CONTRACTS = {
    "cdi": "CDI", "cdd": "CDD", "sivp": "SIVP", "civp": "SIVP", "stage": "Stage", "stage pfe": "Stage",
    "freelance independant": "Freelance", "freelance": "Freelance", "independant": "Freelance",
    "interim": "Intérim", "saisonnier": "Saisonnier", "temps partiel": "Temps partiel",
    "fonction publique": "Fonction publique", "contrat al karama": "Autre",
}
_NOT_A_CONTRACT = {"temps plein"}  # working time, not a contract type
_WORK_MODES = {"sur site": "Sur site", "presentiel": "Sur site", "teletravail": "Télétravail",
               "a distance": "Télétravail", "hybride": "Hybride"}
# Tanitjobs buckets -> contract buckets. A range overlapping two buckets goes to the bucket of its lower
# bound (contract v3.1): "1 à 3 ans" -> "1-2 ans".
_EXPERIENCE = {
    "debutant": "Aucune", "aucune experience": "Aucune", "sans experience": "Aucune",
    "0 a 1 an": "< 1 an", "moins d un an": "< 1 an", "1 a 3 ans": "1-2 ans", "1 a 2 ans": "1-2 ans",
    "3 a 5 ans": "2-5 ans", "2 a 5 ans": "2-5 ans",
    "5 a 10 ans": "5-10 ans", "plus de 10 ans": "> 10 ans", "plus 10 ans": "> 10 ans",
}


def map_contracts(text: str | None) -> str | None:
    """"CDI, Temps plein, SIVP, Contrat al Karama" -> "CDI | SIVP | Autre"."""
    if not text:
        return None
    parts = [norm_key(p) for p in text.split(",") if clean(p)]
    return join_unique(_CONTRACTS.get(p, "Autre") for p in parts if p not in _NOT_A_CONTRACT)


def map_work_mode(text: str | None) -> str | None:
    return _WORK_MODES.get(norm_key(text)) if text else None


def map_experience(text: str | None) -> str | None:
    return _EXPERIENCE.get(norm_key(text)) if text else None


def map_education(text: str | None) -> str | None:
    """"Licence, Bac + 3" -> "Bac+3"; "Ingénieur" -> "Bac+5"; "Doctorat, PHD" -> "Doctorat"."""
    if not text:
        return None
    key = norm_key(text)
    if "doctorat" in key or "phd" in key:
        return "Doctorat"
    m = re.search(r"bac ?\+ ?(\d)", key)
    if m:
        n = int(m.group(1))
        return f"Bac+{n}" if 1 <= n <= 5 else None
    words = set(key.split())
    if words & {"ingenieur", "master", "mastere"}:
        return "Bac+5"
    if words & {"licence", "bachelor"}:
        return "Bac+3"
    if words & {"bts", "dut"}:
        return "Bac+2"
    if "formation professionnelle" in key or words & {"cap", "btp"}:
        return "Formation professionnelle"
    if "bac" in words or "baccalaureat" in words:
        return "Bac"
    if "secondaire" in words:
        return "Secondaire"
    if "primaire" in words:
        return "Primaire"
    return None


_NO_SALARY = {"confidentiel", "a negocier", "selon profil", "selon experience", "non communique"}


def map_salary(text: str | None) -> str | None:
    text = clean(text)
    return None if text and norm_key(text) in _NO_SALARY else text


# ---------------------------------------------------------------- parsing

def parse_listing(html: str) -> tuple[list[dict], int]:
    """Listing page -> (items in page order, highest page number linked)."""
    soup = BeautifulSoup(html, "lxml")
    items, seen = [], set()
    for card in soup.select(".sj-card-content"):
        link = card.select_one(".sj-card-title a[href]")
        m = _JOB_URL.match(link["href"]) if link else None
        if not m or m.group(1) in seen or _FORBIDDEN.search(link["href"]):
            continue
        seen.add(m.group(1))
        company_el = card.select_one(".sj-card-company a")
        items.append({
            "source_id": m.group(1),
            "url": link["href"],
            "title": clean(link.get_text(" ", strip=True)),
            "company": clean(company_el.get_text(" ", strip=True)) if company_el else None,
            "location": clean(card.select_one(".sj-loc").get_text(" ", strip=True)) if card.select_one(".sj-loc") else None,
            "contracts": join_unique(t.get_text(" ", strip=True) for t in card.select(".sj-type")),
        })
    pages = [int(p) for p in re.findall(r'href="\?page=(\d+)"', html)]
    return items, max(pages, default=1)


def _job_posting(soup) -> dict:
    for script in soup.select('script[type="application/ld+json"]'):
        try:
            data = json.loads(script.string or "", strict=False)  # descriptions contain raw \r\n
        except ValueError:
            continue
        for node in (data.get("@graph", [data]) if isinstance(data, dict) else data):
            if isinstance(node, dict) and node.get("@type") == "JobPosting":
                return node
    return {}


def _date(value) -> str | None:
    value = str(value or "")
    return value[:10] if re.match(r"\d{4}-\d{2}-\d{2}", value) else None


def parse_offer(html: str) -> dict:
    """Offer page -> raw fields."""
    soup = BeautifulSoup(html, "lxml")
    jp = _job_posting(soup)
    address = (jp.get("jobLocation") or {}).get("address") or {}
    if isinstance(address, list):
        address = address[0] if address else {}
    country = address.get("addressCountry")
    country = country.get("name") if isinstance(country, dict) else country

    infos = {}
    for dl in soup.select(".infos_job_details dl"):
        dt, dd = dl.select_one("dt"), dl.select_one("dd")
        if dt and dd:
            label = norm_key(dt.get_text(" ", strip=True))
            infos[label] = clean(re.sub(r"\s+", " ", dd.get_text(" ", strip=True)).replace(" ,", ","))

    sections, expires_text = [], None
    for title in soup.select("h3.details-body__title"):
        heading = clean(title.get_text(" ", strip=True))
        content = title.find_next_sibling(class_="details-body__content")
        if not heading or content is None:
            continue
        if norm_key(heading) == "date d expiration":
            expires_text = clean(content.get_text(" ", strip=True))
            continue
        text = html_to_text(content)
        if text:
            sections.append(f"{heading}\n{text}")
    expires = _date(jp.get("validThrough"))
    if not expires and expires_text:
        m = re.fullmatch(r"(\d{2})/(\d{2})/(\d{4})", expires_text)
        expires = f"{m.group(3)}-{m.group(2)}-{m.group(1)}" if m else None

    categories = [c.strip() for c in str(jp.get("occupationalCategory") or "").split(",")]
    h1 = soup.select_one("h1")
    return {
        "title": clean(jp.get("title")) or (clean(h1.get_text(" ", strip=True)) if h1 else None),
        "company": clean((jp.get("hiringOrganization") or {}).get("name")),
        "locality": clean(address.get("addressLocality")),
        "region": clean(address.get("addressRegion")),
        "country": clean(str(country)) if country else None,
        "categories": [c for c in categories if c],
        "date_posted": _date(jp.get("datePosted")),
        "date_expires": expires,
        "contracts": infos.get("type d emploi desire"),
        "experience": infos.get("experience"),
        "education": infos.get("niveau d etude"),
        "salary": infos.get("remuneration proposee"),
        "work_mode": infos.get("mode de travail"),
        "description": "\n\n".join(sections) or None,
    }


def governorate_of(item: dict, detail: dict) -> str | None:
    region, locality, location = detail.get("region"), detail.get("locality"), item.get("location")
    if names_foreign_country(detail.get("country")) or names_foreign_country(location):
        return ABROAD
    return to_governorate(region) or find_governorate(locality) or find_governorate(location)


def build_offer(item: dict, detail: dict | None, scraped_at: str) -> dict:
    """Combine a listing item and its offer page (may be None) into a contract row."""
    d = detail or {}
    return {
        "id": f"{SOURCE}:{item['source_id']}",
        "source": SOURCE,
        "url": item["url"],
        "title": d.get("title") or item["title"],
        "company": d.get("company") or item["company"],
        "location": item["location"],
        "governorate": governorate_of(item, d),
        "contract_type": map_contracts(d.get("contracts") or item["contracts"]),
        "work_mode": map_work_mode(d.get("work_mode")),
        "experience": map_experience(d.get("experience")),
        "education_level": map_education(d.get("education")),
        "salary": map_salary(d.get("salary")),
        "site_category": join_unique(d.get("categories") or []),
        "description": d.get("description"),
        "date_posted": d.get("date_posted"),
        "date_expires": d.get("date_expires"),
        "scraped_at": scraped_at,
    }


# ---------------------------------------------------------------- scraping

def list_offers(session: PoliteSession, limit: int | None = None) -> list[dict]:
    """Walk `/jobs/?page=N` until a page brings no new offer."""
    items, seen, page = [], set(), 1
    while True:
        url = LIST_URL if page == 1 else f"{LIST_URL}?page={page}"
        try:
            page_items, _ = parse_listing(session.get_text(url))
        except requests.RequestException as exc:
            log(f"tanitjobs: listing page {page} failed: {exc}")
            break
        new = [i for i in page_items if i["source_id"] not in seen]
        if not new:
            break
        for item in new:
            seen.add(item["source_id"])
            items.append(item)
        if limit and len(items) >= limit:
            break
        if page % 20 == 0:
            log(f"tanitjobs: listing page {page}, {len(items)} offers")
        page += 1
    return items[:limit] if limit else items


def iter_offers(limit: int | None = None, session: PoliteSession | None = None, known: set[str] | None = None):
    """Yield the available Tanitjobs offers one by one as contract rows.

    `known` (quick run): ids already in the DB, yielded with the listing fields only and `partial=True`.
    """
    session = session or PoliteSession()
    known = known or set()
    scraped_at = now_tunis()
    items = list_offers(session, limit)
    log(f"tanitjobs: {len(items)} offers to fetch")
    failed = 0
    for i, item in enumerate(items, 1):
        if f"{SOURCE}:{item['source_id']}" in known:
            yield {**build_offer(item, None, scraped_at), "partial": True}
            continue
        try:
            detail = parse_offer(session.get_text(item["url"]))
        except requests.RequestException as exc:
            log(f"tanitjobs: detail failed for {item['url']}: {exc}")
            detail, failed = None, failed + 1
        yield build_offer(item, detail, scraped_at)
        if i % 100 == 0:
            log(f"tanitjobs: {i}/{len(items)} offers")
    log(f"tanitjobs: done, {len(items)} offers ({failed} without detail page)")


def scrape(limit: int | None = None, session: PoliteSession | None = None) -> list[dict]:
    """All the offers of `iter_offers()` as a list."""
    return list(iter_offers(limit, session))


def main() -> None:
    parser = argparse.ArgumentParser(description="Scrape Tanitjobs into data/raw/tanitjobs.csv")
    parser.add_argument("--limit", type=int, help="only the N most recent offers (for testing)")
    args = parser.parse_args()
    added = append_csv(iter_offers(limit=args.limit), RAW_DIR / f"{SOURCE}.csv")  # written offer by offer
    log(f"tanitjobs: {added} new offers appended to {RAW_DIR / (SOURCE + '.csv')}")


if __name__ == "__main__":
    main()
