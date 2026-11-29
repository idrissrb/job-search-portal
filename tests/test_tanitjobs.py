"""Tanitjobs parsing tests on snippets of real pages (2026-11-29). No network."""
from src.scraping import common, tanitjobs

LISTING_HTML = """<html><body>
<div class="sj-card-content">
  <div class="sj-card-title"><a href="https://www.tanitjobs.com/job/2059421/technicien-de-maintenance-industrielle/">Technicien de maintenance industrielle</a></div>
  <div class="sj-card-company"><a href="https://www.tanitjobs.com/job/2059421/technicien-de-maintenance-industrielle/">Biosphere Biological</a>
    <span class="sj-sep">·</span> Sfax, Sfax, Tunisie</div>
  <div class="sj-card-tags"><span class="sj-card-tag sj-loc">Sfax, Sfax, Tunisie</span><span class="sj-card-tag sj-type">CDI</span></div>
</div>
<div class="sj-card-content">
  <div class="sj-card-title"><a href="https://www.tanitjobs.com/job/2059421/technicien-de-maintenance-industrielle/">dup (sponsored)</a></div>
</div>
<div class="sj-card-content">
  <div class="sj-card-title"><a href="https://www.tanitjobs.com/job/2077568/télévendeur-h-f-ariana/">Télévendeur (H/F) | Ariana</a></div>
  <div class="sj-card-tags"><span class="sj-card-tag sj-loc">Ariana, Ariana, Tunisie</span><span class="sj-card-tag sj-type">Temps plein</span></div>
</div>
<a href="?page=2">2</a><a href="?page=16">16</a>
</body></html>"""

OFFER_HTML = """<html><head>
<script type="application/ld+json">{"@context": "http://schema.org", "@type": "JobPosting",
 "datePosted": "2026-11-28T14:10:01+01:00", "validThrough": "2026-12-28T14:10:01+01:00",
 "description": "Nous recherchons\r\nun technicien", "title": "Technicien de maintenance industrielle",
 "jobLocation": {"@type": "Place", "address": {"@type": "PostalAddress", "addressLocality": "Sfax",
   "addressRegion": "Sfax", "addressCountry": {"@type": "Country", "name": "Tunisie"}}},
 "hiringOrganization": {"@type": "Organization", "name": "Biosphere Biological"},
 "occupationalCategory": "Electricité,  Industrie , Mécanique"}</script>
</head><body><h1>Technicien de maintenance industrielle</h1>
<div class="detail-offre notfeatured"><div class="infos_job_details">
  <div class="col-md-4"><dl><dt>Type d'emploi désiré :</dt><dd>CDI, 				Temps plein, Contrat al Karama</dd></dl></div>
  <div class="col-md-4"><dl><dt>Experience :</dt><dd>3 à 5 ans</dd></dl></div>
  <div class="col-md-4"><dl><dt>Niveau d'étude :</dt><dd>Licence, Bac + 3</dd></dl></div>
  <div class="col-md-4"><dl><dt>Rémunération proposée :</dt><dd>Confidentiel</dd></dl></div>
  <div class="col-md-4"><dl><dt>Mode de travail :</dt><dd>Hybride</dd></dl></div>
</div>
<h3 class="details-body__title">Description de l'emploi</h3>
<div class="details-body__content content-text"><p>Nous recherchons un Technicien :</p>
<ul><li>Monter et démonter les moules.</li><li>Régler les paramètres.</li></ul></div>
<h3 class="details-body__title">Exigences de l'emploi</h3>
<div class="details-body__content content-text"><ul><li><p><span>Diplôme en maintenance.</span></p></li>
<li><p>Rigueur</p></li></ul></div>
<h3 class="details-body__title">Date d'expiration</h3>
<div class="details-body__content content-text">28/12/2026</div>
</div></body></html>"""


def test_parse_listing():
    items, last = tanitjobs.parse_listing(LISTING_HTML)
    assert last == 16
    assert [i["source_id"] for i in items] == ["2059421", "2077568"]  # sponsored duplicate dropped
    assert items[0]["company"] == "Biosphere Biological"
    assert items[0]["location"] == "Sfax, Sfax, Tunisie"
    assert items[0]["contracts"] == "CDI"
    assert items[1]["company"] is None


def test_parse_offer_and_build():
    item = tanitjobs.parse_listing(LISTING_HTML)[0][0]
    offer = tanitjobs.build_offer(item, tanitjobs.parse_offer(OFFER_HTML), "2026-11-29T10:00:00")
    assert offer["id"] == "tanitjobs:2059421"
    assert offer["governorate"] == "Sfax"
    assert offer["contract_type"] == "CDI | Autre"  # "Temps plein" ignored, Karama -> Autre
    assert offer["experience"] == "2-5 ans"
    assert offer["education_level"] == "Bac+3"
    assert offer["salary"] is None  # "Confidentiel"
    assert offer["work_mode"] == "Hybride"
    assert offer["site_category"] == "Electricité | Industrie | Mécanique"
    assert offer["date_posted"] == "2026-11-28" and offer["date_expires"] == "2026-12-28"
    assert offer["description"] == (
        "Description de l'emploi\nNous recherchons un Technicien :\n"
        "- Monter et démonter les moules.\n- Régler les paramètres.\n\n"
        "Exigences de l'emploi\n- Diplôme en maintenance.\n- Rigueur"
    )


def test_without_detail_page():
    item = tanitjobs.parse_listing(LISTING_HTML)[0][1]
    offer = tanitjobs.build_offer(item, None, "t")
    assert offer["governorate"] == "Ariana"  # from the listing location
    assert offer["contract_type"] is None  # only "Temps plein"
    assert offer["description"] is None


def test_fixed_values():
    assert tanitjobs.map_experience("1 à 3 ans") == "1-2 ans"  # contract v3.1: bucket of the lower bound
    assert tanitjobs.map_experience("0 à 1 an") == "< 1 an"
    assert tanitjobs.map_experience("Débutant") == "Aucune"
    assert tanitjobs.map_education("DUT, BTS, Bac + 2") == "Bac+2"
    assert tanitjobs.map_education("DESS, DEA, Master, Bac + 5, Grandes Ecoles") == "Bac+5"
    assert tanitjobs.map_education("Ingénieur") == "Bac+5"
    assert tanitjobs.map_education("Doctorat, PHD") == "Doctorat"
    assert tanitjobs.map_contracts("Freelance / Indépendant") == "Freelance"
    assert tanitjobs.map_salary("Entre 1500 DT et 2000 DT") == "Entre 1500 DT et 2000 DT"
    assert common.names_foreign_country("Paris, France")
