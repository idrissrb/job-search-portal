"""Farojob parsing tests on snippets of real pages (2026-11-29). No network."""
from src.scraping import common, farojob

LISTING_HTML = """<html><body>
<article class="loadmore-item noo_job post-193308 type-noo_job job_type-travail-a-letranger">
  <h2 class="loop-item-title"><a href="https://www.farojob.net/jobs/recrutement-dun-interior-designer-au-emirats-arabes-unis/">Recrutement d’un Interior Designer au Émirats arabes unis</a></h2>
  <span class="job-type"><a href="https://www.farojob.net/job-type/travail-a-letranger/">Travail à l'étranger</a></span>
  <span class="job-date"><time class="entry-date" datetime="2026-11-17T10:52:57+01:00">17 novembre 2026</time></span>
</article>
<article class="loadmore-item noo_job post-193212 type-noo_job job_category-hydraulique">
  <h2 class="loop-item-title"><a href="https://www.farojob.net/jobs/stgi-marine-recrute-mecanicien-plombier-naval/">Stgi-marine recrute Mécanicien-plombier Naval</a></h2>
  <span class="job-company"><a href="https://www.farojob.net/entreprises/stgi-marine-3/">Stgi-marine</a></span>
  <span class="job-type"><a href="https://www.farojob.net/job-type/secteur-prive/">Secteur privé</a></span>
  <span class="job-location"><a href="#">Menzel Bourguiba, Gouvernorat de Bizerte, Tunisie</a></span>
  <span class="job-date"><time class="entry-date" datetime="2026-11-13T14:41:33+01:00">13 novembre 2026</time></span>
</article>
<a href="https://www.farojob.net/jobs/feed/">RSS</a>
<a href="https://www.farojob.net/jobs/page/2/">2</a><a href="https://www.farojob.net/jobs/page/784/">784</a>
</body></html>"""

OFFER_HTML = """<html><body class="single single-noo_job postid-193212">
<header class="noo-page-heading">
  <h1>Stgi-marine recrute Mécanicien-plombier Naval</h1>
  <p class="content-meta">
    <span class="job-company"><a href="#">Stgi-marine</a></span>
    <span class="job-type"><a href="#">Secteur privé</a></span>
    <span class="job-location"><a href="#">Menzel Bourguiba, Gouvernorat de Bizerte, Tunisie</a></span>
    <span class="job-date"><time class="entry-date" datetime="2026-11-13T14:41:33+01:00">
      <span class="job-date__posted">13 novembre 2026</span>
      <span class="job-date__closing">- 31 décembre 2026</span></time></span>
  </p>
</header>
<div class="noo-main">
  <span class="job-category"><a href="#">Hydraulique</a> - <a href="#">Industrie électro-mécaniques</a></span>
  <div class="job-desc" itemprop="description">
<p>I<strong><u>– mécanicien
 naval</u></strong></p>
<p>• Assurer le montage des moteurs<br>conformément aux plans</p>
<ul><li>Diagnostiquer les pannes</li><li>Tenir à jour les listes</li></ul>
<script>var x = 1;</script>
  </div>
  <div class="job-custom-fields"><ul>
    <li class="job-cf"><strong>Adresse</strong><span>Parc D'activités Economiques Menzel Bourguiba</span></li>
    <li class="job-cf"><strong>Salaire proposé</strong><span>entre 900dt et 1200dt</span></li>
  </ul></div>
  <div class="jobs posts-loop related-jobs">
    <article class="noo_job post-101129">
      <span class="job-company"><a href="#">Stgi</a></span>
      <span class="job-category"><a href="#">Autres</a></span>
    </article>
  </div>
</div>
</body></html>"""


def test_parse_listing():
    items, last = farojob.parse_listing(LISTING_HTML)
    assert last == 784
    assert [i["source_id"] for i in items] == ["193308", "193212"]
    assert items[0]["url"] == "https://www.farojob.net/jobs/recrutement-dun-interior-designer-au-emirats-arabes-unis/"
    assert items[0]["company"] is None and items[0]["date_posted"] == "2026-11-17"
    assert items[1]["company"] == "Stgi-marine"
    assert items[1]["location"] == "Menzel Bourguiba, Gouvernorat de Bizerte, Tunisie"


def test_parse_offer_and_build():
    detail = farojob.parse_offer(OFFER_HTML)
    assert detail["source_id"] == "193212"
    assert detail["categories"] == ["Hydraulique", "Industrie électro-mécaniques"]  # related jobs ignored
    assert detail["company"] == "Stgi-marine"
    assert detail["date_expires"] == "2026-12-31"
    item = farojob.parse_listing(LISTING_HTML)[0][1]
    offer = farojob.build_offer(item, detail, "2026-11-29T10:00:00")
    assert offer["id"] == "farojob:193212"
    assert offer["site_category"] == "Hydraulique | Industrie électro-mécaniques"
    assert offer["governorate"] == "Bizerte"
    assert offer["contract_type"] is None  # "Secteur privé" says nothing about the contract
    assert offer["salary"] == "entre 900dt et 1200dt"
    assert offer["date_posted"] == "2026-11-13"
    assert offer["experience"] is None and offer["work_mode"] is None


def test_description_text():
    desc = farojob.parse_offer(OFFER_HTML)["description"]
    assert desc == (
        "I– mécanicien naval\n"
        "• Assurer le montage des moteurs\nconformément aux plans\n"
        "- Diagnostiquer les pannes\n- Tenir à jour les listes"
    )


def test_abroad_and_types():
    item = farojob.parse_listing(LISTING_HTML)[0][0]
    offer = farojob.build_offer(item, None, "t")
    assert offer["governorate"] == "Étranger" and offer["contract_type"] is None
    assert offer["description"] is None
    assert farojob.map_type(["Secteur public"]) == "Fonction publique"
    assert farojob.map_type(["Stage", "Freelance"]) == "Stage | Freelance"
    assert farojob.is_abroad([], "Paris, France")
    assert not farojob.is_abroad([], "Tunis, Tunisie")


def test_find_governorate():
    fg = common.find_governorate
    assert fg("Tunis") == "Tunis"
    assert fg("Ariana, Gouvernorat de l'Ariana, Tunisie") == "Ariana"
    assert fg("El Menzah 6, Ariana, Tunisie") == "Ariana"
    assert fg("khzema ouest") == "Sousse"
    assert fg("Jardin de Carthage") == "Tunis"
    assert fg("سوسة, سوسة, تونس") == "Sousse"
    assert fg("Avenue des orangers, Sousse, Tunisie , Avenue Mohamed 5, Tunis, Tunisie") is None  # several
    assert fg("Toute la Tunisie") is None
    assert fg("Tunisie") is None and fg(None) is None


def test_parse_french_date():
    assert common.parse_french_date("- 31 décembre 2026") == "2026-12-31"
    assert common.parse_french_date("1er août 2025") == "2025-08-01"
    assert common.parse_french_date("bientôt") is None


def test_session_sends_no_cookies(monkeypatch):
    """Farojob sets one cookie per offer viewed; kept, they make the server answer 400 after ~300 pages."""
    sent = []

    class Resp:
        status_code, encoding, text = 200, "utf-8", "ok"

        def raise_for_status(self):
            pass

    session = common.PoliteSession(delay=0)

    def fake_get(url, timeout):
        sent.append(len(session._session.cookies))
        session._session.cookies.set(f"noo_jobs_{len(sent)}", "1")  # what the site does
        return Resp()

    monkeypatch.setattr(session._session, "get", fake_get)
    for _ in range(3):
        session.get_text("https://www.farojob.net/jobs/x/")
    assert sent == [0, 0, 0]
