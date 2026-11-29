"""Tests for src/ml/preprocess.py — run with: python -m pytest -q"""
from src.ml.preprocess import build_text, clean_text, clean_texts, preprocess

KEEJOB_LIKE = """Développeur Full Stack JavaScript (H/F)
Nous recrutons un(e) développeur full-stack pour rejoindre notre équipe à Tunis (Lac 2).
Missions principales :
- Développer des applications web avec React.js, Node.js et C#/.NET
- Concevoir des tableaux de bord Power BI
Profil recherché : Bac+5 en informatique, 3 ans d'expérience minimum.
Envoyez votre CV à rh@societe.tn ou appelez le +216 71 123 456. Plus d'infos : https://www.societe.tn/jobs
"""


def test_build_text_repeats_title_and_handles_none():
    assert build_text("Comptable", "Tenue de la comptabilité", title_weight=2) == \
        "Comptable\nComptable\nTenue de la comptabilité"
    assert build_text(None, None) == ""
    assert build_text("Titre", None, title_weight=1) == "Titre"


def test_lowercase_and_accents():
    assert clean_text("Électricité ÉNERGIE Réseaux") == "electricite energie reseaux"


def test_noise_removed():
    out = clean_text(KEEJOB_LIKE).split()
    for noise in ["https", "www", "societe", "tn", "216", "71", "rh@societe", "h", "f", "appelez", "infos"]:
        assert noise not in out, noise
    assert not any(t.isdigit() for t in out)


def test_tech_terms_protected():
    out = clean_text(KEEJOB_LIKE).split()
    for term in ["fullstack", "react", "nodejs", "csharp", "dotnet", "powerbi", "javascript", "developpeur"]:
        assert term in out, term
    assert clean_text("Développeur C++ / C#").split() == ["developpeur", "cplusplus", "csharp"]


def test_stopwords_boilerplate_and_places_removed():
    out = clean_text(KEEJOB_LIKE).split()
    for word in ["nous", "recrutons", "pour", "notre", "equipe", "tunis", "lac", "profil", "cv", "experience", "ans"]:
        assert word not in out, word


def test_domain_words_kept():
    assert clean_text("Comptable confirmé — tenue de la comptabilité et déclarations fiscales") == \
        "comptable confirme tenue comptabilite declarations fiscales"
    assert "teleconseiller" in clean_text("Recrutement de télé-conseillers francophones pour call center")
    assert "callcenter" in clean_text("Recrutement de télé-conseillers francophones pour call center")


def test_english_offer():
    # "hiring", "skills" are job-ad boilerplate -> removed
    assert clean_text("We are hiring a Data Scientist with Machine Learning skills") == \
        "datascience machinelearning"


def test_arabic_kept_normalized_and_empty_inputs():
    # diacritics removed, أ -> ا, ة -> ه, stopwords/boilerplate (في, انتداب) dropped
    assert clean_text("مهندس Ingénieur mécanique") == "مهندس ingenieur mecanique"
    assert clean_text("إعلان انتداب عمّال في الإنتاج") == "عمال الانتاج"
    assert clean_text("أستاذة التربية البدنية") == "استاذه التربيه البدنيه"
    assert clean_text("الحصول على شهادة") == "الحصول شهاده"  # على normalized to علي, still a stopword
    assert clean_text("") == "" and clean_text(None) == ""


def test_ligatures_and_soft_skills():
    assert clean_text("Mise en œuvre") == "mise oeuvre"
    assert clean_text("Esprit d'équipe, rigueur, sens de l'organisation et bonne maîtrise des outils") == ""


def test_vectorized_and_preprocess():
    assert clean_texts(["Comptable", "Chef de chantier BTP"]) == ["comptable", "chef chantier btp"]
    assert preprocess("Comptable", "Cabinet comptable") == "comptable comptable comptable cabinet comptable"
