"""Farojob scraper (https://www.farojob.net, WordPress + JobMonster theme). Owner: Person A (Fares).

Sources (allowed by robots.txt, see docs/research/sites_robots.md; never `*/feed`):
1. Listing pages `/jobs/page/N/`, newest first, 15 offers each: WordPress post id, title, company,
   type, location, publication date.
2. Each offer page `/jobs/<slug>/`: categories, closing date, description, salary.

Farojob publishes few offers now (~15 in two months) but keeps an archive of ~11 700 offers, useful for
training. By default only offers of the last 90 days are scraped; `--all` walks the whole archive (~5 h).

Usage: python -m src.scraping.farojob [--days N | --all] [--limit N]   -> appends to data/raw/farojob.csv
"""
from __future__ import annotations

import argparse
import re
from datetime import date, timedelta

import requests
from bs4 import BeautifulSoup

from src.db import now_tunis
from src.scraping.common import (
    ABROAD, RAW_DIR, PoliteSession, append_csv, clean, find_governorate, html_to_text, join_unique,
    log, names_foreign_country, norm_key, parse_french_date,
)

SOURCE = "farojob"
BASE = "https://www.farojob.net"
LIST_URL = f"{BASE}/jobs/"
DEFAULT_DAYS = 90

_POST_ID = re.compile(r"^post-(\d+)$")
_JOB_URL = re.compile(r"^https://www\.farojob\.net/jobs/(?!page/|feed/)[^/?#]+/$")

# Farojob "job type" -> contract_type. "Secteur privé" says nothing about the contract -> NULL.
_TYPES = {
    "secteur prive": None, "secteur public": "Fonction publique", "stage": "Stage", "freelance": "Freelance",
    "travail a l etranger": None, "cdi": "CDI", "cdd": "CDD", "sivp": "SIVP", "interim": "Intérim",
    "temps partiel": "Temps partiel", "saisonnier": "Saisonnier",
}
_ABROAD_TYPES = {"travail a l etranger"}


def map_type(job_types: list[str]) -> str | None:
    return join_unique(_TYPES.get(norm_key(t)) for t in job_types)


def is_abroad(job_types: list[str], location: str | None) -> bool:
    """Type "Travail à l'étranger", or a foreign country named in the location."""
    if any(norm_key(t) in _ABROAD_TYPES for t in job_types):
        return True
    return names_foreign_country(location)


def _texts(root, selector: str) -> list[str]:
    return [t for t in (clean(el.get_text(" ", strip=True)) for el in root.select(selector)) if t]


def _iso_date(time_el) -> str | None:
    """<time datetime="2026-11-13T14:41:33+01:00"> -> "2026-11-13"."""
    value = time_el.get("datetime", "") if time_el else ""
    return value[:10] if re.match(r"\d{4}-\d{2}-\d{2}", value) else None


# ---------------------------------------------------------------- parsing

def parse_listing(html: str) -> tuple[list[dict], int]:
    """Listing page -> (items, number of the last page)."""
    soup = BeautifulSoup(html, "lxml")
    items = []
    for art in soup.select("article.noo_job"):
        post_id = next((m.group(1) for c in art.get("class", []) if (m := _POST_ID.match(c))), None)
        link = next((a["href"] for a in art.select("a[href]") if _JOB_URL.match(a["href"])), None)
        if not post_id or not link:
            continue
        title_el = art.select_one(".loop-item-title a, h2 a, h3 a")
        items.append({
            "source_id": post_id,
            "url": link,
            "title": clean(title_el.get_text(" ", strip=True)) if title_el else None,
            "company": (_texts(art, ".job-company") or [None])[0],
            "job_types": _texts(art, ".job-type"),
            "location": join_unique(_texts(art, ".job-location")),
            "date_posted": _iso_date(art.select_one(".job-date time")),
        })
    pages = [int(p) for p in re.findall(r"/jobs/page/(\d+)/", html)]
    return items, max(pages, default=1)


def parse_offer(html: str) -> dict:
    """Offer page -> fields of the main offer (the "related jobs" block is ignored)."""
    soup = BeautifulSoup(html, "lxml")
    for related in soup.select(".related-jobs"):
        related.decompose()
    body = soup.select_one("body")
    post_id = next((m.group(1) for c in (body.get("class", []) if body else [])
                    if (m := re.match(r"^postid-(\d+)$", c))), None)
    h1 = soup.select_one("h1")
    date_el = soup.select_one(".job-date")
    custom = {}
    for li in soup.select(".job-custom-fields li.job-cf"):
        parts = [clean(x.get_text(" ", strip=True)) for x in li.find_all(recursive=False)]
        parts = [p for p in parts if p]
        if len(parts) >= 2:
            custom[parts[0]] = parts[1]
    return {
        "source_id": post_id,
        "title": clean(h1.get_text(" ", strip=True)) if h1 else None,
        "company": (_texts(soup, ".job-company") or [None])[0],
        "job_types": list(dict.fromkeys(_texts(soup, ".job-type"))),
        "location": join_unique(_texts(soup, ".job-location")),
        "categories": [t for t in (clean(a.get_text(" ", strip=True)) for a in soup.select(".job-category a")) if t],
        "date_posted": _iso_date(date_el.select_one("time") if date_el else None),
        "date_expires": parse_french_date(_texts(date_el, ".job-date__closing")[0]
                                          if date_el and date_el.select_one(".job-date__closing") else None),
        "salary": custom.get("Salaire proposé"),
        "address": custom.get("Adresse"),
        "description": html_to_text(soup.select_one(".job-desc")),
    }


def build_offer(item: dict, detail: dict | None, scraped_at: str) -> dict:
    """Combine a listing item and its offer page (may be None) into a contract row."""
    d = detail or {}
    job_types = d.get("job_types") or item["job_types"]
    location = d.get("location") or item["location"]
    governorate = ABROAD if is_abroad(job_types, location) else (
        find_governorate(location) or (find_governorate(d.get("address")) if not location else None))
    return {
        "id": f"{SOURCE}:{item['source_id']}",
        "source": SOURCE,
        "url": item["url"],
        "title": d.get("title") or item["title"],
        "company": d.get("company") or item["company"],
        "location": location,
        "governorate": governorate,
        "contract_type": map_type(job_types),
        "work_mode": None,          # not shown by Farojob
        "experience": None,         # not shown by Farojob
        "education_level": None,    # not shown by Farojob
        "salary": d.get("salary"),
        "site_category": join_unique(d.get("categories") or []),
        "description": d.get("description"),
        "date_posted": d.get("date_posted") or item["date_posted"],
        "date_expires": d.get("date_expires"),
        "scraped_at": scraped_at,
    }


# ---------------------------------------------------------------- scraping

def list_offers(session: PoliteSession, since: date | None, limit: int | None = None) -> list[dict]:
    """Walk the listing pages newest first; stop at the first page whose offers are all older than `since`."""
    items, seen, page, last = [], set(), 1, 1
    while page <= last:
        url = LIST_URL if page == 1 else f"{LIST_URL}page/{page}/"
        try:
            page_items, last = parse_listing(session.get_text(url))
        except requests.RequestException as exc:
            log(f"farojob: listing page {page} failed: {exc}")
            break
        recent = [i for i in page_items if since is None or (i["date_posted"] or "9999") >= since.isoformat()]
        for item in recent:
            if item["source_id"] not in seen:
                seen.add(item["source_id"])
                items.append(item)
        if not recent or (limit and len(items) >= limit):
            break
        if page % 50 == 0:
            log(f"farojob: listing page {page}/{last}, {len(items)} offers")
        page += 1
    return items[:limit] if limit else items


def iter_offers(days: int | None = DEFAULT_DAYS, limit: int | None = None,
                session: PoliteSession | None = None, known: set[str] | None = None):
    """Yield Farojob offers posted in the last `days` days (`days=None`: the whole archive), one by one.

    `known` (quick run): ids already in the DB, yielded with the listing fields only and `partial=True`.
    """
    session = session or PoliteSession()
    known = known or set()
    scraped_at = now_tunis()
    since = date.fromisoformat(scraped_at[:10]) - timedelta(days=days) if days is not None else None
    items = list_offers(session, since, limit)
    log(f"farojob: {len(items)} offers to fetch" + (f" (since {since})" if since else " (whole archive)"))

    failed = 0
    for i, item in enumerate(items, 1):
        if f"{SOURCE}:{item['source_id']}" in known:
            yield {**build_offer(item, None, scraped_at), "partial": True}
            continue
        try:
            detail = parse_offer(session.get_text(item["url"]))
        except requests.RequestException as exc:
            log(f"farojob: detail failed for {item['url']}: {exc}")
            detail, failed = None, failed + 1
        yield build_offer(item, detail, scraped_at)
        if i % 50 == 0:
            log(f"farojob: {i}/{len(items)} offers")
    log(f"farojob: done, {len(items)} offers ({failed} without detail page)")


def scrape(days: int | None = DEFAULT_DAYS, limit: int | None = None,
           session: PoliteSession | None = None) -> list[dict]:
    """All the offers of `iter_offers()` as a list."""
    return list(iter_offers(days, limit, session))


def main() -> None:
    parser = argparse.ArgumentParser(description="Scrape Farojob into data/raw/farojob.csv")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--days", type=int, default=DEFAULT_DAYS, help=f"offers of the last N days ({DEFAULT_DAYS})")
    group.add_argument("--all", action="store_true", help="the whole archive (~11 700 offers, ~5 h)")
    parser.add_argument("--limit", type=int, help="at most N offers (for testing)")
    args = parser.parse_args()
    offers = iter_offers(days=None if args.all else args.days, limit=args.limit)
    added = append_csv(offers, RAW_DIR / f"{SOURCE}.csv")  # written offer by offer
    log(f"farojob: {added} new offers appended to {RAW_DIR / (SOURCE + '.csv')}")


if __name__ == "__main__":
    main()
