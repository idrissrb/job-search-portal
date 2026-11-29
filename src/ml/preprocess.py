"""Text preprocessing for the domain classifier. Owner: Person B (Idriss).

Input (data contract): `title` + `description` as written on the site — HTML already removed, line breaks
kept, original case/accents, mostly French, sometimes English, ~2–3 % Arabic (kept, normalized).

Two steps, so that the saved model contains its own cleaning (predict() passes raw text):
    build_text(title, description)  -> raw text, title repeated to weigh more   (called by predict / train)
    clean_text(text)                -> normalized text for TF-IDF              (first step of the sklearn pipeline)

Quick look on real data (once Fares's CSVs exist):
    python -m src.ml.preprocess data/raw/keejob.csv -n 5
"""
from __future__ import annotations

import re
import unicodedata

TITLE_WEIGHT = 3  # the title says the most about the domain: it is repeated this many times


def build_text(title: str | None, description: str | None, title_weight: int = TITLE_WEIGHT) -> str:
    """Combine title and description into one raw text. The title is repeated so TF-IDF weighs it more.
    Missing values may be None or NaN (pandas reads empty CSV cells as NaN)."""
    title = title.strip() if isinstance(title, str) else ""
    description = description.strip() if isinstance(description, str) else ""
    return "\n".join([title] * title_weight + [description]).strip()


def strip_accents(text: str) -> str:
    text = unicodedata.normalize("NFKD", text)
    return "".join(c for c in text if not unicodedata.combining(c))


# ---------------------------------------------------------------------------------------------
# 1. Technical terms that punctuation removal would destroy ("c++" -> "c", ".net" -> "net").
#    Applied on lowercase text, before removing punctuation. Order matters (longest first).
# ---------------------------------------------------------------------------------------------
TECH_TERMS: list[tuple[str, str]] = [
    (r"(?<![a-z0-9])c\+\+", " cplusplus "),
    (r"(?<![a-z0-9])c#", " csharp "),
    (r"(?<![a-z0-9])f#", " fsharp "),
    (r"(?<![a-z0-9])\.net\b", " dotnet "),
    (r"\basp\.net\b", " aspnet "),
    (r"\bnode\.?js\b", " nodejs "),
    (r"\bvue\.?js\b", " vuejs "),
    (r"\breact\.?js\b", " react "),
    (r"\bnext\.?js\b", " nextjs "),
    (r"\bangular\.?js\b", " angular "),
    (r"\bpower\s*bi\b", " powerbi "),
    (r"\bmachine\s+learning\b", " machinelearning "),
    (r"\bdeep\s+learning\b", " deeplearning "),
    (r"\bdata\s+scien(?:ce|tist)\b", " datascience "),
    (r"\bbig\s+data\b", " bigdata "),
    (r"\bfull[\s-]*stack\b", " fullstack "),
    (r"\bfront[\s-]*end\b", " frontend "),
    (r"\bback[\s-]*end\b", " backend "),
    (r"\bdev[\s-]*ops\b", " devops "),
    (r"\bci\s*/\s*cd\b", " cicd "),
    (r"\bui\s*/\s*ux\b", " uiux "),
    (r"\bb2b\b", " btob "),
    (r"\bb2c\b", " btoc "),
    (r"\bsap\s+fi(?:co)?\b", " sapfico "),
    (r"\bcall[\s-]*cent(?:er|re)\b", " callcenter "),
    (r"\bt[ée]l[ée][\s-]*conseill(?:er|[eè]re)s?\b", " teleconseiller "),
    (r"\bt[ée]l[ée][\s-]*vente\b", " televente "),
    (r"\bressources\s+humaines\b", " rh "),
    (r"\bgenie\s+civil\b|\bgénie\s+civil\b", " geniecivil "),
    (r"\bsupply\s+chain\b", " supplychain "),
    (r"\bservice\s+client(?:s|[eè]le)?\b", " serviceclient "),
]
_TECH_TERMS = [(re.compile(p), r) for p, r in TECH_TERMS]

# ---------------------------------------------------------------------------------------------
# 2. Noise patterns removed before tokenizing.
# ---------------------------------------------------------------------------------------------
_URL = re.compile(r"https?://\S+|www\.\S+")
_EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")
_PHONE = re.compile(r"(?:\+|00)?216[\s.-]?\d{2}[\s.-]?\d{3}[\s.-]?\d{3}|\b\d{2}[\s.]\d{3}[\s.]\d{3}\b")
_GENDER = re.compile(r"\(?\b[hf]\s*/\s*[fh]\b\)?")  # "(H/F)", "F/H"
# Arabic (≈ 2–3 % of offers, some fully in Arabic): KEPT, lightly normalized — dropping it left those offers empty.
_AR_DIACRITICS = re.compile(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED\u0640]")  # harakat + tatweel
_AR_NORMALIZE = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي", "ة": "ه", "ؤ": "و", "ئ": "ي"})
_NON_ALNUM = re.compile(r"[^a-z0-9\u0621-\u064A]+")  # after accent stripping: latin letters, digits, Arabic letters
_LIGATURES = str.maketrans({"œ": "oe", "æ": "ae"})  # NFKD does not split them ("œuvre" -> "uvre")

# ---------------------------------------------------------------------------------------------
# 3. Stopwords (accent-free, lowercase) — French + English + job-ad boilerplate + places.
#    Words that appear in offers of EVERY domain carry no information about the domain.
# ---------------------------------------------------------------------------------------------
FRENCH_STOPWORDS = set("""
a ai aie aient aies ait as au aucun aucune aupres aussi autre autres aux avaient avais avait avant avec avez
aviez avions avoir avons ayant ayez ayons bien c ca car ce ceci cela celle celles celui cependant ces cet cette
ceux chacun chaque chez ci comme comment d dans de des deja depuis dela doit donc dont du durant elle elles en
encore entre es est et etaient etais etait etant etc ete etes etiez etions etre eu eue eues eurent eus eusse
eut eux fait faire fois font furent fut il ils j je jusqu jusque l la laquelle le lequel les lesquelles lesquels
leur leurs lors lorsque lui m ma mais me meme memes mes moi moins mon n ne ni non nos notre nous on ont ou par
parce parmi pas pendant peu peut peuvent plus plusieurs pour pourquoi pouvez puis qu quand que quel quelle
quelles quels qui quoi s sa sans se selon ses si sien soi soit sommes son sont sous soyez soyons suis sur t ta
tandis te tel telle telles tels tes toi ton tous tout toute toutes tres tu un une unes uns vers via voici voila
vos votre vous y
""".split())

ENGLISH_STOPWORDS = set("""
a about above after all also am an and any are as at be been being below between both but by can could did do
does doing during each few for from further had has have having he her here hers him his how i if in into is it
its itself just me more most my no nor not of off on once only or other our ours out over own same she should so
some such than that the their theirs them then there these they this those through to too under until up very
was we were what when where which while who whom why will with would you your yours
""".split())

# Job-ad words that appear in every domain ("nous recrutons un(e) ... H/F, CV à envoyer ...").
# NOT here on purpose: "formation" (core word of enseignement_formation), "gestion", "conseil", "commercial".
BOILERPLATE = set("""
offre offres emploi emplois poste postes recrute recrutons recrutement recherche recherchons recherchez
cherche cherchons candidat candidats candidate candidates candidature candidatures postuler postulez cv
lettre motivation envoyer envoyez adresse mail email contact contacter appelez appeler infos informations merci
profil profils requis requise
exige exigee souhaite souhaitee souhaitees demande description mission missions principales principale
taches responsabilites competences qualifications qualites avantages offrons propose proposons rejoindre
rejoignez equipe equipes dynamique motive motivee serieux serieuse entreprise societe groupe client clients
filiale internationale leader secteur domaine experience experiences ans annee annees minimum moins mois
niveau diplome diplomee bac salaire remuneration attractive selon date limite urgent immediat
immediatement plein temps cdi cdd sivp stage stagiaire stages pfe contrat contrats interim freelance
job jobs hiring position role team company work working looking join apply applicants candidate required
skills requirements years year
sens assurer maitrise maitriser bonne bon bonnes capacite capacites aptitude aptitudes complementaires rigueur
rigoureux rigoureuse esprit organisation organise organisee travail connaissance connaissances outils autonomie
autonome excellente excellent
""".split())

# Places say nothing about the domain but can create false correlations (e.g. "sfax" <-> industry).
PLACES = set("""
tunisie tunisia tunis ariana beja ben arous bizerte gabes gafsa jendouba kairouan kasserine kebili kef mahdia
manouba medenine monastir nabeul sfax sidi bouzid siliana sousse tataouine tozeur zaghouan lac charguia
marsa menzah ennasr berges grand gouvernorat ville region
""".split())

# Arabic: function words + job-ad boilerplate (after normalization: ة->ه, أ/إ/آ->ا, ى->ي).
ARABIC_STOPWORDS = set("""
في من على الى عن مع او و ثم ان هذا هذه ذلك التي الذي الذين كل بعض عند لدى بين حسب ما لا قد كما
اعلان انتداب مناظره المترشح المترشحين الترشحات الشروط المطلوبه شروط تاريخ عدد سنه لسنه
""".split())
ARABIC_STOPWORDS = {w.translate(_AR_NORMALIZE) for w in ARABIC_STOPWORDS}  # same normalization as the text (على -> علي)

STOPWORDS = FRENCH_STOPWORDS | ENGLISH_STOPWORDS | BOILERPLATE | PLACES | ARABIC_STOPWORDS


def clean_text(text: str | None) -> str:
    """Normalize one raw offer text for TF-IDF.

    lowercase → protect tech terms (c++, .net, power bi…) → remove URLs, emails, phones, "(H/F)"
    → normalize Arabic, split œ/æ → strip accents → keep letters/digits only
    → drop stopwords (FR, EN, AR, job-ad boilerplate, places), pure numbers and 1-letter tokens.
    """
    if not isinstance(text, str) or not text:
        return ""
    text = unicodedata.normalize("NFKC", text).lower().replace("’", "'")
    text = _URL.sub(" ", text)
    text = _EMAIL.sub(" ", text)
    text = _PHONE.sub(" ", text)
    text = _GENDER.sub(" ", text)
    for pattern, repl in _TECH_TERMS:
        text = pattern.sub(repl, text)
    text = _AR_DIACRITICS.sub("", text).translate(_AR_NORMALIZE).translate(_LIGATURES)
    text = strip_accents(text)
    tokens = _NON_ALNUM.sub(" ", text).split()
    tokens = [t for t in tokens if len(t) > 1 and not t.isdigit() and t not in STOPWORDS]
    return " ".join(tokens)


def clean_texts(texts) -> list[str]:
    """Vectorized version, used as the first step of the sklearn pipeline (FunctionTransformer)."""
    return [clean_text(t) for t in texts]


def preprocess(title: str | None, description: str | None) -> str:
    """build_text + clean_text in one call (for EDA / notebooks)."""
    return clean_text(build_text(title, description))


if __name__ == "__main__":  # quick before/after check on a scraped CSV
    import argparse

    import pandas as pd

    ap = argparse.ArgumentParser(description="Show offers before/after preprocessing")
    ap.add_argument("csv")
    ap.add_argument("-n", type=int, default=3)
    args = ap.parse_args()
    df = pd.read_csv(args.csv)
    for _, row in df.sample(min(args.n, len(df)), random_state=0).iterrows():
        raw = build_text(row.get("title"), row.get("description"), title_weight=1)
        print("=" * 100, "\nRAW:\n", raw[:800], "\n\nCLEAN:\n", clean_text(raw)[:800], "\n")
    lengths = df.apply(lambda r: len(preprocess(r.get("title"), r.get("description")).split()), axis=1)
    print(f"{len(df)} offers — tokens after cleaning: median {lengths.median():.0f}, "
          f"min {lengths.min()}, empty {(lengths == 0).sum()}")
