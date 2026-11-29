# Scraping rules of the three sites (checked 2026-11-29)

What each site's `robots.txt` allows for a generic crawler (`User-agent: *`), and the easiest data source.
Our scrapers follow these rules, use a normal User-Agent and wait 1–2 s between requests.

## Keejob — `https://www.keejob.com/robots.txt`
- **Allowed:** offer list `/offres-emploi/`, offer pages `/offres-emploi/<id>/…`, category pages
  `/offres-emploi/metiers/<slug>/`, region pages `/offres-emploi/region/<slug>/`, RSS `/rss/jobs/`.
- **Disallowed (we must not use):** `/api/`, any URL with `professions=` (category filter parameter) or
  `paginate_by=`, `/offres-emploi/*/print/`, `/offres-emploi/*/postuler/`, favorites, account pages.
- **Easiest source:** Keejob publishes an `llms.txt` with
  - `https://www.keejob.com/llms-full.txt` — **one line per active offer** (title, company, place, contract,
    work mode, date) with a link to the offer;
  - every offer also in **Markdown**: same URL with `.md` instead of the final `/`.
- Size: **884 active offers** on 2026-11-29 (from `llms.txt`), Tunis 338, Ariana 126, Ben Arous 126, Sousse 77…

## Farojob — `https://www.farojob.net/robots.txt`
- WordPress site. **Allowed:** `/jobs/`, offer pages `/jobs/<slug>/`, `/job-category/<slug>/`,
  `/job-type/<slug>/`, `/job-location/<slug>/`.
- **Disallowed:** `/wp-admin`, `/wp-login.php`, `/wp-includes`, plugin/theme/cache folders, `/category/*/*`
  (blog), `*/feed`, `*/trackback`, `*/comments`.
- **Sitemap:** `https://www.farojob.net/sitemap_index.xml` (list of offer URLs).
- Re-checked 2026-11-29 (scraper): `Disallow: /*?` is commented out in robots.txt. The scraper uses the
  listing pages `/jobs/page/N/` (15 offers each, newest first) and the offer pages; it never requests `*/feed`.
- **Activity:** few new offers now (~15 between 2026-09-25 and 2026-11-17), but ~11 700 offers in the archive.
- Category counts are an **all-time archive** (e.g. Informatique 3 302): filter on `date_posted` to keep recent offers.

## Tanitjobs — `https://www.tanitjobs.com/robots.txt`
- **Allowed:** `/` by default — `/jobs/`, offer pages `/job/<id>/…`, category pages `/categories/<id>/<slug>/`.
- **Disallowed:** any URL containing `keyword` (keyword search), `searchID=` / `searchId=` / `backPage=`
  (except on `/job/…` pages), `user_group_id=`, CV pages (`/resume/`, `/resumes/`), account and admin pages.
  → browse by **category pages and pagination**, never by keyword search.
- **Sitemap:** `https://www.tanitjobs.com/sitemap_index.xml`.
- Homepage loads with plain `requests` (no JavaScript challenge seen on 2026-11-29). Re-checked with the scraper:
  listing `/jobs/?page=N` and offer pages work with plain `requests`, **Selenium not needed**.
- Re-checked robots.txt 2026-11-29: same rules, plus `/*keyword` (all keyword-search forms), `/*user_group_id=`,
  preview/edit pages; `searchID=` / `backPage=` allowed on `/job/…` pages only. `PetalBot` fully disallowed.
- **Size:** `/jobs/` shows **2 834 available offers** (2026-11-29); even page 120 of ~135 holds November 2026 offers.

## Feasibility of B's targets (business understanding §1.5, §2.2)
- **≥ 2 000 offers in the DB:** realistic. Keejob alone has ~880 active offers; Tanitjobs shows several
  thousand category hits; Farojob adds recent offers. The DB also grows with every refresh over 3 weeks.
- **Refresh every ≤ 6 h:** realistic (a full run is a few hundred polite requests).
- **Cross-site duplicates shown once:** covered by the data contract rule.
- **Respect robots.txt:** yes, with the rules above.
