"""The whole presentation (21 slides, ~10 min). Speaker notes = what to say.

  1-8   Fares  : intro (title, context, motivation, objective) + data (sources, fields, quality, pipeline)
  9-14  Idriss : CRISP-DM 3-4, preparation + modelling (target, gold set, text, protocol, comparison, iterations)
  15-21 Dhiya  : CRISP-DM 5-6, evaluation (results, errors, confidence rules) + deployment (production, live
                 demo with QR code, success criteria, thanks)

Design: elite-powerpoint-designer "Startup Pitch" style (high contrast, one accent, big numbers), with the
portal's own colours. Charts are native PowerPoint charts (editable). Numbers come from docs/report/ and reports/.

Usage: python build_deck.py out.pptx   (needs python-pptx, kept out of the project's requirements)
"""
import sys
from pathlib import Path

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

OUT = sys.argv[1]
IMG = Path(__file__).parent / "img"

# Portal design tokens (frontend/src/index.css, frontend/src/domains.ts)
INK = RGBColor(0x11, 0x11, 0x11)
INK_SOFT = RGBColor(0x2A, 0x2A, 0x2A)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
SURFACE = RGBColor(0xF6, 0xF6, 0xF4)
LINE = RGBColor(0xE6, 0xE6, 0xE3)
GREY_BAR = RGBColor(0xC9, 0xC9, 0xC4)
MUTED = RGBColor(0x6B, 0x6B, 0x68)
MUTED_DARK = RGBColor(0xB5, 0xB5, 0xB0)
ACCENT = RGBColor(0x8E, 0xC5, 0xFF)
PASTEL = {"Keejob": RGBColor(0xDC, 0xEB, 0xFA), "Farojob": RGBColor(0xFF, 0xE1, 0xCF),
          "Tanitjobs": RGBColor(0xD7, 0xF2, 0xE3)}
FONT = "Segoe UI"
FONT_BOLD = "Segoe UI Semibold"
NB = " "  # no-break space

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
W, H = prs.slide_width, prs.slide_height
G = Inches(0.85)            # side gutter
CW = W - 2 * G              # content width
BLANK = prs.slide_layouts[6]


# ------------------------------------------------------------------------------------------------ helpers
def background(slide, color):
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = color


def box(slide, x, y, w, h, color, shape=MSO_SHAPE.RECTANGLE, line=None):
    s = slide.shapes.add_shape(shape, x, y, w, h)
    s.fill.solid()
    s.fill.fore_color.rgb = color
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
        s.line.width = Pt(1.25)
    s.shadow.inherit = False
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = 0.12
    return s


def card(slide, x, y, w, h, color=SURFACE, line=None):
    return box(slide, x, y, w, h, color, MSO_SHAPE.ROUNDED_RECTANGLE, line)


def text(slide, x, y, w, h, runs, size, color, bold=False, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, spacing=1.1):
    """runs: str, or list of (text, color|None, bold|None, size|None); '\n' inside a run starts a paragraph."""
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    if isinstance(runs, str):
        runs = [(runs, None, None, None)]
    p = tf.paragraphs[0]
    p.alignment, p.line_spacing = align, spacing
    for t, c, b, s in runs:
        for i, part in enumerate(t.split("\n")):
            if i:
                p = tf.add_paragraph()
                p.alignment, p.line_spacing = align, spacing
            if not part:
                continue
            r = p.add_run()
            r.text = part
            bb = bold if b is None else b
            r.font.name = FONT_BOLD if bb else FONT
            r.font.bold = False
            r.font.size = Pt(s or size)
            r.font.color.rgb = c or color
    return tb


def notes(slide, txt):
    """Speaker notes: what to say (Presenter view only)."""
    slide.notes_slide.notes_text_frame.text = txt


def footer(slide, n, dark=False):
    c = MUTED_DARK if dark else MUTED
    text(slide, G, H - Inches(0.55), Inches(4), Inches(0.3), "jobsearch", 12, c)
    text(slide, W - G - Inches(1), H - Inches(0.55), Inches(1), Inches(0.3), str(n), 12, c, align=PP_ALIGN.RIGHT)


def header(slide, kicker, title, dark=False, size=38):
    text(slide, G, Inches(0.75), Inches(10), Inches(0.35), kicker.upper(), 14, ACCENT if dark else MUTED, bold=True)
    text(slide, G, Inches(1.15), CW, Inches(0.9), title, size, WHITE if dark else INK, bold=True)


def label(slide, x, y, w, txt, dark=False):
    text(slide, x, y, w, Inches(0.35), txt.upper(), 13, MUTED_DARK if dark else MUTED, bold=True)


def new_slide(color):
    s = prs.slides.add_slide(BLANK)
    background(s, color)
    return s


def bar_chart(slide, x, y, w, h, cats, values, highlight=None, fmt='0.000', horizontal=True, size=14,
              dark=False, vmax=None, grey=None):
    """Native bar chart, no axis/gridlines, value labels; `highlight` = index painted in the accent colour."""
    cd = CategoryChartData()
    cd.categories = cats
    cd.add_series("s", values)
    kind = XL_CHART_TYPE.BAR_CLUSTERED if horizontal else XL_CHART_TYPE.COLUMN_CLUSTERED
    ch = slide.shapes.add_chart(kind, x, y, w, h, cd).chart
    ch.has_legend = False
    ch.has_title = False
    fg = WHITE if dark else INK
    ch.font.name, ch.font.size, ch.font.color.rgb = FONT, Pt(size), fg
    plot = ch.plots[0]
    plot.gap_width = 50
    plot.has_data_labels = True
    dl = plot.data_labels
    dl.number_format, dl.number_format_is_linked = fmt, False
    dl.font.size, dl.font.color.rgb, dl.position = Pt(size), fg, XL_LABEL_POSITION.OUTSIDE_END
    ser = plot.series[0]
    ser.format.fill.solid()
    ser.format.fill.fore_color.rgb = INK_SOFT if dark else LINE
    for idx in (grey or []):
        p = ser.points[idx]
        p.format.fill.solid()
        p.format.fill.fore_color.rgb = GREY_BAR
    if highlight is not None:
        p = ser.points[highlight]
        p.format.fill.solid()
        p.format.fill.fore_color.rgb = ACCENT
    va = ch.value_axis
    va.visible = False
    va.has_major_gridlines = False
    va.minimum_scale = 0
    if vmax:
        va.maximum_scale = vmax
    ca = ch.category_axis
    ca.format.line.color.rgb = INK_SOFT if dark else LINE
    ca.tick_labels.font.size, ca.tick_labels.font.color.rgb = Pt(size), fg
    return ch


def arrow_right(slide, x, y, w=Inches(0.26), h=Inches(0.28), color=MUTED):
    box(slide, x, y, w, h, color, MSO_SHAPE.RIGHT_ARROW)


def arrow_down(slide, x, y, w=Inches(0.28), h=Inches(0.26), color=MUTED):
    box(slide, x, y, w, h, color, MSO_SHAPE.DOWN_ARROW)


def picture(slide, path, x, y, w=None, h=None, border=LINE):
    pic = slide.shapes.add_picture(str(path), x, y, w, h)
    pic.line.color.rgb = border
    pic.line.width = Pt(1)
    return pic


# =============================================================================== FARES — intro + data (1-8)
# ---------------------------------------------------------------- 1. Title
s = new_slide(INK)
pill = card(s, G, Inches(1.05), Inches(5.6), Inches(0.46), INK_SOFT)
pill.adjustments[0] = 0.5
text(s, G + Inches(0.25), Inches(1.05), Inches(5.3), Inches(0.46),
     "Mini-projet Machine Learning · RT4 · 2026/2027", 15, MUTED_DARK, anchor=MSO_ANCHOR.MIDDLE)
text(s, G, Inches(2.15), Inches(11), Inches(1.6), "jobsearch", 96, WHITE, bold=True, spacing=1.0)
box(s, G + Emu(30000), Inches(3.85), Inches(1.3), Inches(0.09), ACCENT)
text(s, G, Inches(4.25), Inches(10.5), Inches(1.2),
     "Les offres d’emploi en Tunisie,\nréunies et classées par domaine", 32, WHITE, spacing=1.15)
text(s, G, H - Inches(1.15), Inches(6), Inches(0.4), "Fares  ·  Idriss  ·  Dhiya", 20, WHITE)
text(s, W - G - Inches(5), H - Inches(1.15), Inches(5), Inches(0.4),
     "Sujet 3 — Job Search Portal", 16, MUTED_DARK, align=PP_ALIGN.RIGHT)
notes(s, "Bonjour. Notre projet s’appelle jobsearch : un portail qui réunit les offres d’emploi tunisiennes "
      "et les classe automatiquement par domaine, grâce au machine learning.\n"
      "Nous sommes trois : Fares, Idriss et Dhiya.\n[≈ 10 s]")

# ---------------------------------------------------------------- 2. Context
s = new_slide(WHITE)
header(s, "Le contexte", "Chaque site range les offres à sa façon")
text(s, G, Inches(2.3), Inches(5.6), Inches(2.4), "169", 150, INK, bold=True, spacing=1.0)
box(s, G + Emu(40000), Inches(4.55), Inches(1.0), Inches(0.09), ACCENT)
text(s, G, Inches(4.85), Inches(5.4), Inches(1.0),
     "catégories différentes pour décrire\nles mêmes métiers", 24, INK, spacing=1.2)
cx, cw, ch_ = Inches(7.35), Inches(5.13), Inches(0.98)
for i, (site, n) in enumerate([("Keejob", 35), ("Farojob", 65), ("Tanitjobs", 69)]):
    y = Inches(2.45) + i * (ch_ + Inches(0.22))
    card(s, cx, y, cw, ch_)
    box(s, cx, y, Inches(0.16), ch_, PASTEL[site])
    text(s, cx + Inches(0.45), y, Inches(2.8), ch_, site, 24, INK, anchor=MSO_ANCHOR.MIDDLE)
    text(s, cx + cw - Inches(2.6), y, Inches(2.3), ch_,
         [(str(n), INK, True, 34), ("  catégories", MUTED, False, 16)], 16, INK,
         align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE)
box(s, G, Inches(6.05), CW, Emu(9525), LINE)
text(s, G, Inches(6.2), CW, Inches(0.5),
     [("Et la même offre publiée sur plusieurs sites", INK, True, None),
      ("  →  3 recherches et des doublons", MUTED, False, None)], 20, INK)
footer(s, 2)
notes(s, 'Aujourd’hui, pour trouver un emploi en Tunisie, il faut consulter plusieurs sites : Keejob, Farojob, Tanitjobs. Et chaque site range les offres à sa façon : on a compté 169 catégories différentes pour les mêmes métiers, « Informatique » ici, « Technologie de l’information » là. Souvent, la même offre est publiée sur deux sites. Résultat : trois recherches, et des doublons.\n[≈ 25 s]')

# ---------------------------------------------------------------- 3. Motivation (simpler, shorter)
s = new_slide(INK)
header(s, "La motivation", "Traduire les catégories ne suffit pas", dark=True)
text(s, G, Inches(2.3), Inches(6.2), Inches(1.9), "62,6 %", 120, ACCENT, bold=True, spacing=1.0)
text(s, G, Inches(4.2), Inches(6.0), Inches(0.5), "des offres bien rangées par la traduction", 22, WHITE)
text(s, G, Inches(4.7), Inches(6.0), Inches(0.4), "200 offres vérifiées à la main", 16, MUTED_DARK)
text(s, G, Inches(5.45), Inches(6.0), Inches(0.5), "1 offre sur 3 mal rangée", 26, WHITE, bold=True)
fx, fw = Inches(7.6), W - G - Inches(7.6)
label(s, fx, Inches(2.35), fw, "Notre idée", dark=True)
steps = [("Titre + description", "le texte de l’offre, quel que soit le site"),
         ("Modèle de machine learning", "il décide lui-même du domaine"),
         ("15 domaines communs", "le même classement pour toutes les offres")]
sh, gap = Inches(0.92), Inches(0.34)
for i, (head, sub) in enumerate(steps):
    y = Inches(2.85) + i * (sh + gap)
    last = i == len(steps) - 1
    card(s, fx, y, fw, sh, ACCENT if last else INK_SOFT)
    text(s, fx + Inches(0.35), y + Inches(0.12), fw - Inches(0.6), Inches(0.4), head, 21,
         INK if last else WHITE, bold=True)
    text(s, fx + Inches(0.35), y + Inches(0.53), fw - Inches(0.6), Inches(0.3), sub, 14,
         INK_SOFT if last else MUTED_DARK)
    if not last:
        arrow_down(s, fx + fw / 2 - Inches(0.14), y + sh + Inches(0.04), h=gap - Inches(0.08), color=MUTED_DARK)
footer(s, 3, dark=True)
notes(s, 'Pour chercher par domaine, il faut un seul classement. En regroupant les catégories qui parlent du même métier, on est tombés sur 15 domaines communs. Première idée : traduire chaque catégorie vers l’un de ces domaines. Testée sur 200 offres vérifiées à la main, elle n’est juste que dans 62,6 % des cas : une offre sur trois serait mal rangée. D’où notre idée : un modèle de machine learning qui lit le titre et la description, et décide lui-même du domaine.\n[≈ 30 s]')

# ---------------------------------------------------------------- 4. Objective
s = new_slide(WHITE)
header(s, "L’objectif", "Un portail unique, à jour et sans doublons")
text(s, G, Inches(1.95), CW, Inches(0.5), "où chaque offre est classée dans l’un des 15 domaines", 22, MUTED)
label(s, G, Inches(2.75), Inches(8), "Critères de succès")
crit = [("3", "sites collectés"), (f"≥{NB}2{NB}000", "offres"), (f"6{NB}h", "entre deux mises à jour"),
        (f"≥{NB}0,70", "macro F1 du modèle"), ("Live", "démo du portail")]
cg = Inches(0.22)
cwid = (CW - cg * 4) / 5
for i, (val, lab) in enumerate(crit):
    x = G + i * (cwid + cg)
    card(s, x, Inches(3.15), cwid, Inches(1.55))
    text(s, x + Inches(0.25), Inches(3.3), cwid - Inches(0.4), Inches(0.7), val, 34, INK, bold=True)
    text(s, x + Inches(0.25), Inches(4.0), cwid - Inches(0.4), Inches(0.6), lab, 16, MUTED, spacing=1.15)
label(s, G, Inches(5.0), Inches(8), "Méthode CRISP-DM  ·  plan de la présentation")
phases = ["Métier", "Données", "Préparation", "Modélisation", "Évaluation", "Déploiement"]
pg = Inches(0.12)
pw = (CW - pg * 5) / 6
for i, ph in enumerate(phases):
    x = G + i * (pw + pg)
    # one colour per presenter: Fares 1-2, Idriss 3-4, Dhiya 5-6
    card(s, x, Inches(5.42), pw, Inches(0.62), INK if i < 2 else (INK_SOFT if i < 4 else ACCENT))
    text(s, x, Inches(5.42), pw, Inches(0.62), [(f"{i + 1}  ", ACCENT if i < 4 else INK, True, 14),
         (ph, WHITE if i < 4 else INK, False, 16)], 16, WHITE, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
for (a, b_, lab) in [(0, 1, "Contexte et données — Fares"), (2, 3, "Le modèle — Idriss"),
                     (4, 5, "Résultats et portail — Dhiya")]:
    x = G + a * (pw + pg)
    w = (b_ - a + 1) * pw + (b_ - a) * pg
    box(s, x, Inches(6.14), w, Emu(19050), LINE)
    text(s, x, Inches(6.22), w, Inches(0.4), lab, 15, INK, align=PP_ALIGN.CENTER)
footer(s, 4)
notes(s, 'Notre objectif : un portail unique, à jour, sans doublons, où chaque offre est classée. Nos critères de succès : les trois sites, au moins 2 000 offres, une mise à jour toutes les 6 heures, un macro F1 d’au moins 0,70, et une démo en direct. On a suivi CRISP-DM : je présente les données, Idriss la préparation et le modèle, et Dhiya les résultats et le portail.\n[≈ 25 s]')

# ---------------------------------------------------------------- 5. Sources
s = new_slide(WHITE)
header(s, "Les données · la collecte", "3 sites, 3 façons de collecter")
cols = [(Inches(0.45), Inches(2.3), "Site"), (Inches(2.75), Inches(4.9), "Comment on collecte"),
        (Inches(7.75), Inches(1.9), "1er passage"), (Inches(9.75), Inches(1.9), "Entraînement")]
for cx_, cw_, lab in cols:
    label(s, G + cx_, Inches(2.2), cw_, lab)
rows = [("Keejob", "llms-full.txt : une ligne par offre active", "884", "✔"),
        ("Tanitjobs", "pages de liste + données JSON-LD", "2 799", "✔"),
        ("Farojob", "pages de liste + page de chaque offre", "28", "4 565")]
rh, rg = Inches(0.95), Inches(0.18)
for i, (site, how, portal, train) in enumerate(rows):
    y = Inches(2.65) + i * (rh + rg)
    card(s, G, y, CW, rh)
    box(s, G, y, Inches(0.16), rh, PASTEL[site])
    text(s, G + cols[0][0], y, cols[0][1], rh, site, 24, INK, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    text(s, G + cols[1][0], y, cols[1][1], rh, how, 18, INK, anchor=MSO_ANCHOR.MIDDLE)
    text(s, G + cols[2][0], y, cols[2][1], rh,
         [(portal, INK, True, 28)] + ([("  actives", MUTED, False, 14)] if site == "Farojob" else []),
         28, INK, anchor=MSO_ANCHOR.MIDDLE)
    if site == "Farojob":
        pill = card(s, G + cols[3][0] - Inches(0.2), y + Inches(0.2), Inches(1.95), rh - Inches(0.4), ACCENT)
        pill.adjustments[0] = 0.5
        text(s, G + cols[3][0], y, Inches(2.1), rh, [("4 565", INK, True, 24), ("  archive", INK_SOFT, False, 13)],
             24, INK, anchor=MSO_ANCHOR.MIDDLE)
    else:
        text(s, G + cols[3][0], y, cols[3][1], rh, train, 26, INK, anchor=MSO_ANCHOR.MIDDLE)
box(s, G, Inches(6.1), CW, Emu(9525), LINE)
text(s, G, Inches(6.22), CW, Inches(0.4),
     "Collecte polie : robots.txt respecté  ·  1,5 s entre deux requêtes  ·  jamais en parallèle", 18, MUTED)
footer(s, 5)
notes(s, "On a collecté trois sites, chacun avec sa méthode.\n"
      "Keejob publie un fichier llms-full.txt, avec une ligne par offre active : c’est notre source la plus propre.\n"
      "Tanitjobs nous donne le plus gros volume : près de 2 800 offres dès le premier passage.\n"
      "Farojob est un cas particulier : seulement 28 offres actives, mais une grosse archive de plus de 4 500 "
      "offres, qui sert à entraîner le modèle.\n"
      "Et partout, une collecte polie : robots.txt respecté, 1,5 seconde entre deux requêtes, jamais en parallèle.\n"
      "[≈ 25 s]")

# ---------------------------------------------------------------- 6. Heterogeneous fields
s = new_slide(WHITE)
header(s, "Les données · ce qu’elles nous ont appris", "Des champs qui ne se ressemblent pas")
c6 = [(Inches(0.45), Inches(1.9), "Champ"), (Inches(2.45), Inches(1.9), "Site"),
      (Inches(4.45), Inches(3.9), "Le site écrit"), (Inches(8.45), Inches(3.0), "On garde")]
for cx_, cw_, lab in c6:
    label(s, G + cx_, Inches(2.2), cw_, lab)
ex = [("Contrat", "Tanitjobs", "« CDI, Temps plein »", "CDI"),
      ("Contrat", "Farojob", "« Secteur privé »", "vide (pas un contrat)"),
      ("Expérience", "Tanitjobs", "« 1 à 3 ans »", "1-2 ans (borne basse)"),
      ("Lieu", "Farojob", "en arabe : سوسة", "Sousse"),
      ("Lieu", "Farojob", "« Toute la Tunisie »", "vide (plusieurs lieux)")]
eh, eg = Inches(0.68), Inches(0.12)
for i, (field, site, said, kept) in enumerate(ex):
    y = Inches(2.6) + i * (eh + eg)
    card(s, G, y, CW, eh)
    box(s, G, y, Inches(0.16), eh, PASTEL[site])
    text(s, G + c6[0][0], y, c6[0][1], eh, field, 18, INK, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    text(s, G + c6[1][0], y, c6[1][1], eh, site, 17, MUTED, anchor=MSO_ANCHOR.MIDDLE)
    text(s, G + c6[2][0], y, c6[2][1], eh, said, 19, INK, anchor=MSO_ANCHOR.MIDDLE)
    text(s, G + c6[3][0] - Inches(0.45), y, Inches(0.4), eh, "→", 19, MUTED, anchor=MSO_ANCHOR.MIDDLE)
    text(s, G + c6[3][0], y, c6[3][1], eh, kept, 18, INK, bold=True, anchor=MSO_ANCHOR.MIDDLE)
footer(s, 6)
notes(s, 'Chaque site remplit aussi ses champs à sa façon. Pour le contrat, Tanitjobs écrit « CDI, Temps plein » : on garde CDI ; Farojob écrit « Secteur privé », qui n’est pas un contrat : on laisse vide. Pour l’expérience, « 1 à 3 ans » ne rentre dans aucune de nos tranches : on garde la borne basse. Et un lieu en arabe ou « Toute la Tunisie » : on en extrait le gouvernorat, ou on laisse vide. Les mêmes règles pour les trois sites.\n[≈ 30 s]')

# ---------------------------------------------------------------- 7. Data quality (shorter)
s = new_slide(INK)
header(s, "Les données · la qualité", "Trois problèmes trouvés, trois corrections", dark=True)
items = [("Les cookies de Farojob", "1 744", "pages en erreur sur 2 050", "On n’envoie plus de cookies"),
         ("Le texte en arabe", "Arabe", "un titre arabe pris pour un vide", "Repéré par Idriss, corrigé"),
         ("Les doublons", "43 + 16", "republications + paires entre sites", "Nouvelle règle de doublons")]
g3 = Inches(0.28)
w3 = (CW - g3 * 2) / 3
for i, (head, big, cap, fix) in enumerate(items):
    x = G + i * (w3 + g3)
    pad = Inches(0.3)
    card(s, x, Inches(2.35), w3, Inches(3.55), INK_SOFT)
    text(s, x + pad, Inches(2.55), w3 - 2 * pad, Inches(0.4), head, 20, WHITE, bold=True)
    text(s, x + pad, Inches(3.05), w3 - 2 * pad, Inches(0.85), big, 44, ACCENT, bold=True)
    text(s, x + pad, Inches(3.95), w3 - 2 * pad, Inches(0.4), cap, 15, MUTED_DARK)
    card(s, x + pad, Inches(4.75), w3 - 2 * pad, Inches(0.75), ACCENT)
    text(s, x + pad + Inches(0.2), Inches(4.75), w3 - 2 * pad - Inches(0.3), Inches(0.75),
         [("✔ ", INK, True, 15), (fix, INK, False, 15)], 15, INK, anchor=MSO_ANCHOR.MIDDLE)
footer(s, 7, dark=True)
notes(s, "En vérifiant les données, on a trouvé trois problèmes.\n"
      "Farojob pose un cookie à chaque offre consultée : après environ 300 pages, le site répondait par une "
      "erreur. On n’envoie plus de cookies.\n"
      "Une offre écrite entièrement en arabe était prise pour une valeur vide : c’est Idriss qui l’a repéré, et "
      "on l’a corrigé.\n"
      "Et les doublons : 43 republications sur un même site, et 16 paires entre deux sites que notre première "
      "règle ratait. Nouvelle règle : titre nettoyé, même entreprise, moins de 30 jours d’écart.\n[≈ 30 s]")

# ---------------------------------------------------------------- 8. Pipeline and scheduler (shorter)
s = new_slide(WHITE)
header(s, "Les données · le pipeline", "Une collecte automatique, 4 fois par jour")
flow = [("Scheduler", "03 h complète\n09 · 15 · 21 h rapides", INK, WHITE, MUTED_DARK),
        ("Pipeline", "le chef d’orchestre", INK, WHITE, MUTED_DARK),
        ("Scrapers", "3 sites", SURFACE, INK, MUTED),
        ("Base SQLite", "offres + doublons", SURFACE, INK, MUTED),
        ("Modèle ML", "le domaine de l’offre", ACCENT, INK, INK_SOFT)]
af = Inches(0.42)
wf = (CW - af * 4) / 5
for i, (head, sub, bg, fg, sg) in enumerate(flow):
    x = G + i * (wf + af)
    card(s, x, Inches(2.25), wf, Inches(1.45), bg)
    text(s, x + Inches(0.22), Inches(2.4), wf - Inches(0.35), Inches(0.4), head, 18, fg, bold=True)
    text(s, x + Inches(0.22), Inches(2.85), wf - Inches(0.35), Inches(0.75), sub, 13, sg, spacing=1.15)
    if i < 4:
        arrow_right(s, x + wf + Inches(0.08), Inches(2.83), w=af - Inches(0.16))
facts = [("1 s", "au lieu de 25 min", "collecte rapide : seulement les nouvelles offres"),
         ("884", "offres reclassées", "dès qu’un nouveau modèle arrive, sans re-scraper"),
         ("0", "exécution en double", "un verrou, et un site en panne n’arrête pas les autres")]
g8 = Inches(0.28)
w8 = (CW - g8 * 2) / 3
for i, (big, cap, sub) in enumerate(facts):
    x = G + i * (w8 + g8)
    card(s, x, Inches(4.0), w8, Inches(1.65))
    text(s, x + Inches(0.3), Inches(4.15), w8 - Inches(0.5), Inches(0.75),
         [(big, INK, True, 36), ("  " + cap, MUTED, False, 15)], 36, INK)
    text(s, x + Inches(0.3), Inches(4.95), w8 - Inches(0.5), Inches(0.6), sub, 14, INK, spacing=1.15)
card(s, G, Inches(5.95), CW, Inches(0.55), INK)
text(s, G + Inches(0.3), Inches(5.95), CW - Inches(0.6), Inches(0.55),
     [("Tout tourne sur notre serveur", WHITE, True, 16), ("  ·  Docker, jour et nuit", MUTED_DARK, False, 16)],
     16, WHITE, anchor=MSO_ANCHOR.MIDDLE)
footer(s, 8)
notes(s, 'Tout ça tourne automatiquement : le scheduler lance le pipeline à 3 h pour une collecte complète, puis à 9 h, 15 h et 21 h pour des collectes rapides. Le pipeline scrape, enregistre dans la base, et fait classer chaque offre par le modèle. La collecte rapide ne télécharge que les nouvelles offres : Keejob passe de 25 minutes à 1 seconde. Et à chaque nouveau modèle, toutes les offres sont reclassées. Idriss va vous présenter le cœur du projet : le modèle.\n[≈ 30 s]')

# =============================================================================== IDRISS — machine learning (9-17)
# ---------------------------------------------------------------- 9. The target: 15 domains, weak labels
s = new_slide(WHITE)
header(s, "Le modèle · préparer la cible", "Construire la cible : 15 domaines")
label(s, G, Inches(2.15), Inches(6.8), "Offres par domaine  ·  étiquettes faibles, 3 sites")
doms = [("Informatique", 1241), ("Commercial", 1105), ("Industrie", 789), ("Finance", 743), ("Élec / Méca", 734),
        ("Administration", 662), ("Marketing", 559), ("Service client", 394), ("Santé", 341), ("Hôtellerie", 337),
        ("BTP", 305), ("Logistique", 276), ("Enseignement", 248), ("Autre", 236), ("RH", 117)]
doms = doms[::-1]  # bar charts draw the first category at the bottom
bar_chart(s, G - Inches(0.1), Inches(2.45), Inches(6.7), Inches(4.35), [d for d, _ in doms], [v for _, v in doms],
          highlight=0, fmt='# ##0', size=12, vmax=1450)
rx = Inches(7.85)
rw = W - G - rx
for i, (big, cap, sub, hi) in enumerate([
        ("169 → 15", "étiquettes faibles", "chaque catégorie traduite vers un domaine", False),
        ("9", "catégories trop vagues écartées", "comme « Autres »  ·  F1 de test : 0,49 → 0,59", False),
        (f"×{NB}10,6", "d’écart entre les classes", "→ F1 macro, poids plus forts aux petites classes", True)]):
    y = Inches(2.2) + i * Inches(1.52)
    card(s, rx, y, rw, Inches(1.37), ACCENT if hi else SURFACE)
    text(s, rx + Inches(0.3), y + Inches(0.13), rw - Inches(0.5), Inches(0.6),
         [(big, INK, True, 30), ("  " + cap, INK, False, 15)], 30, INK)
    text(s, rx + Inches(0.3), y + Inches(0.8), rw - Inches(0.5), Inches(0.5), sub, 14,
         INK_SOFT if hi else MUTED, spacing=1.1)
footer(s, 9)
notes(s, 'Merci Fares.\nPour qu’un modèle apprenne, il lui faut des exemples déjà classés. Personne ne nous les donne. Alors on est partis des catégories des sites, et on les a traduites vers nos 15 domaines. On appelle ça des étiquettes faibles : elles ne sont pas toujours justes.\nOn a aussi enlevé les catégories trop vagues, comme « Autres ». Rien que ça, le score passe de 0,49 à 0,59.\nEt sur le graphique, vous voyez que les domaines sont très déséquilibrés : plus de 1 200 offres en informatique, à peine plus de 100 en RH. Donc on a choisi une mesure où chaque domaine compte autant : le F1 macro. Et à l’entraînement, on donne plus de poids aux petits domaines.\n[≈ 35 s]')

# ---------------------------------------------------------------- 10. Gold set: 200 hand-checked offers
s = new_slide(WHITE)
header(s, "Le modèle · une vérité terrain", "200 offres vérifiées à la main")
text(s, G, Inches(2.2), Inches(5.2), Inches(1.6), "62,6 %", 96, INK, bold=True, spacing=1.0)
box(s, G + Emu(40000), Inches(3.75), Inches(1.0), Inches(0.09), ACCENT)
text(s, G, Inches(4.0), Inches(5.0), Inches(0.5), "des étiquettes faibles sont justes", 21, INK)
text(s, G, Inches(4.5), Inches(5.0), Inches(0.4), "119 confirmées  ·  81 corrigées", 16, MUTED)
rx = Inches(6.35)
rw = W - G - rx
for i, (head, sub) in enumerate([
        ("Une application d’étiquetage", "✔ si l’étiquette est juste, sinon on clique sur le bon domaine (Streamlit)"),
        ("Un échantillon stratifié", f"au moins 10 offres par domaine, tiré une fois (graine{NB}42)")]):
    y = Inches(2.2) + i * Inches(1.4)
    card(s, rx, y, rw, Inches(1.25))
    text(s, rx + Inches(0.3), y + Inches(0.14), rw - Inches(0.5), Inches(0.4), head, 19, INK, bold=True)
    text(s, rx + Inches(0.3), y + Inches(0.55), rw - Inches(0.5), Inches(0.65), sub, 14, MUTED, spacing=1.15)
card(s, G, Inches(5.15), CW, Inches(1.35), INK)
label(s, G + Inches(0.35), Inches(5.3), Inches(4), "Un double usage", dark=True)
half = (CW - Inches(1.0)) / 2
for i, (num, txt) in enumerate([("1", "de meilleures étiquettes pour l’entraînement final"),
                                ("2", "le test de référence : jamais vu par le modèle évalué")]):
    x = G + Inches(0.35) + i * (half + Inches(0.3))
    c = box(s, x, Inches(5.72), Inches(0.5), Inches(0.5), ACCENT, MSO_SHAPE.OVAL)
    text(s, x, Inches(5.72), Inches(0.5), Inches(0.5), num, 17, INK, bold=True, align=PP_ALIGN.CENTER,
         anchor=MSO_ANCHOR.MIDDLE)
    text(s, x + Inches(0.7), Inches(5.72), half - Inches(0.8), Inches(0.5), txt, 17, WHITE, anchor=MSO_ANCHOR.MIDDLE)
footer(s, 10)
notes(s, 'Ces étiquettes faibles, on ne pouvait pas leur faire confiance les yeux fermés.\nAlors j’ai fait une petite application, et on a vérifié 200 offres à la main, une par une. On en a pris au moins 10 par domaine, pour que chaque domaine soit bien représenté.\nRésultat : seulement 62,6 % des étiquettes étaient justes.\nCes 200 offres nous servent à deux choses. Elles améliorent l’entraînement. Et surtout, elles servent de test final : le modèle qu’on évalue ne les a jamais vues.\n[≈ 30 s]')

# ---------------------------------------------------------------- 11. From text to numbers
s = new_slide(WHITE)
header(s, "Le modèle · préparer le texte", "Du texte aux nombres")
half = (CW - Inches(0.7)) / 2
card(s, G, Inches(2.15), half, Inches(1.75))
label(s, G + Inches(0.3), Inches(2.3), half, "Le texte de l’offre")
text(s, G + Inches(0.3), Inches(2.68), half - Inches(0.5), Inches(1.15),
     [("« Développeur C++ / .NET (H/F) »", INK, True, 17),
      ("\nMaîtrise de Node.js et Power BI. Contact : rh@x.tn, +216 22 333 444. سوسة", MUTED, False, 15)],
     17, INK, spacing=1.15)
arrow_right(s, G + half + Inches(0.2), Inches(2.88), w=Inches(0.3), h=Inches(0.3))
x2 = G + half + Inches(0.7)
card(s, x2, Inches(2.15), half, Inches(1.75), INK)
label(s, x2 + Inches(0.3), Inches(2.3), half, "Après nettoyage", dark=True)
text(s, x2 + Inches(0.3), Inches(2.68), half - Inches(0.5), Inches(1.15),
     [("developpeur cplusplus dotnet", ACCENT, True, 19), ("  × 3", MUTED_DARK, False, 15),
      ("\nnodejs powerbi سوسه", WHITE, False, 17)], 17, WHITE, spacing=1.2)
rules = ["minuscules, sans accents", "C++ et .NET protégés", "e-mails et téléphones retirés", "titre compté 3 fois"]
rgap = Inches(0.18)
rwid = (CW - rgap * 3) / 4
for i, r in enumerate(rules):
    x = G + i * (rwid + rgap)
    c = card(s, x, Inches(4.05), rwid, Inches(0.48), WHITE, line=LINE)
    c.adjustments[0] = 0.5
    text(s, x, Inches(4.05), rwid, Inches(0.48), r, 14, INK, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
label(s, G, Inches(4.8), Inches(8), "TF-IDF  ·  chaque offre devient un vecteur")
params = [("(1, 2)", "mots + paires de mots"), ("min_df = 2", "mot vu au moins 2 fois"),
          ("max_df = 0,9", "mots trop fréquents ignorés"), ("1 + log(tf)", "un mot répété compte moins"),
          ("50 000", "termes gardés")]
pgap = Inches(0.18)
pwid = (CW - pgap * 4) / 5
for i, (val, lab) in enumerate(params):
    x = G + i * (pwid + pgap)
    card(s, x, Inches(5.2), pwid, Inches(1.25), ACCENT if i == 0 else SURFACE)
    text(s, x + Inches(0.22), Inches(5.33), pwid - Inches(0.35), Inches(0.5), val, 20, INK, bold=True)
    text(s, x + Inches(0.22), Inches(5.85), pwid - Inches(0.35), Inches(0.55), lab, 13,
         INK_SOFT if i == 0 else MUTED, spacing=1.1)
footer(s, 11)
notes(s, 'Un modèle ne comprend pas le texte. Il ne comprend que des nombres.\nDonc d’abord, on nettoie le texte : tout en minuscules, sans accents, et on enlève les e-mails et les numéros de téléphone. Mais on garde « C++ » ou « .NET », sinon on perdrait de l’information. Et on compte le titre trois fois, parce que c’est lui qui en dit le plus.\nEnsuite, avec TF-IDF, chaque offre devient une liste de nombres. Un mot qu’on voit partout compte peu. Un mot rare, comme « chef chantier », compte beaucoup.\n[≈ 30 s]')

# ---------------------------------------------------------------- 12. Evaluation protocol
s = new_slide(WHITE)
header(s, "Le modèle · le protocole", "Un protocole d’évaluation rigoureux")
card(s, G, Inches(2.15), Inches(8.25), Inches(0.62), INK)
text(s, G, Inches(2.15), Inches(8.25), Inches(0.62),
     [("7 964 offres étiquetées", WHITE, True, 18), ("   découpage stratifié 80 / 20, graine 42", MUTED_DARK, False, 15)],
     18, WHITE, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
tw, tsw = Inches(5.1), Inches(2.95)
arrow_down(s, G + tw / 2 - Inches(0.14), Inches(2.83))
arrow_down(s, G + tw + Inches(0.2) + tsw / 2 - Inches(0.14), Inches(2.83))
# train box with the 5 folds
card(s, G, Inches(3.15), tw, Inches(2.0))
text(s, G + Inches(0.3), Inches(3.28), tw - Inches(0.5), Inches(0.45),
     [("Entraînement", INK, True, 19), ("   6 371 offres", MUTED, False, 15)], 19, INK)
text(s, G + Inches(0.3), Inches(3.75), tw - Inches(0.5), Inches(0.4),
     "validation croisée stratifiée à 5 plis : comparer les modèles", 14, MUTED)
fw5, fg5 = Inches(0.78), Inches(0.12)
for k in range(5):
    x = G + Inches(0.3) + k * (fw5 + fg5)
    c = card(s, x, Inches(4.3), fw5, Inches(0.6), ACCENT if k == 2 else WHITE, line=None if k == 2 else LINE)
    text(s, x, Inches(4.3), fw5, Inches(0.6), f"pli {k + 1}", 13, INK, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
# held-out test
xt = G + tw + Inches(0.2)
card(s, xt, Inches(3.15), tsw, Inches(2.0))
text(s, xt + Inches(0.3), Inches(3.28), tsw - Inches(0.45), Inches(0.45), "Test", 19, INK, bold=True)
text(s, xt + Inches(0.3), Inches(3.75), tsw - Inches(0.45), Inches(1.3),
     "1 593 offres mises de côté, utilisées une seule fois à la fin", 14, MUTED, spacing=1.15)
# gold set
xg = G + Inches(8.55)
wg = W - G - xg
card(s, xg, Inches(2.15), wg, Inches(3.0), ACCENT)
text(s, xg + Inches(0.3), Inches(2.32), wg - Inches(0.45), Inches(0.45), "Référence", 19, INK, bold=True)
text(s, xg + Inches(0.3), Inches(2.8), wg - Inches(0.45), Inches(0.8), "200", 44, INK, bold=True)
text(s, xg + Inches(0.3), Inches(3.62), wg - Inches(0.45), Inches(1.4),
     "offres vérifiées à la main, l’évaluation finale", 14, INK_SOFT, spacing=1.15)
# why
whys = [("Stratifié", "chaque domaine en même proportion, même RH (1,5 %)"),
        ("Graine 42", "les mêmes découpages : résultats reproductibles"),
        ("F1 macro", "la moyenne des 15 domaines, chacun compte autant")]
gw = Inches(0.25)
ww = (CW - gw * 2) / 3
for i, (head, sub) in enumerate(whys):
    x = G + i * (ww + gw)
    box(s, x, Inches(5.5), Inches(0.08), Inches(0.95), ACCENT)
    text(s, x + Inches(0.25), Inches(5.5), ww - Inches(0.3), Inches(0.4), head, 17, INK, bold=True)
    text(s, x + Inches(0.25), Inches(5.9), ww - Inches(0.3), Inches(0.6), sub, 14, MUTED, spacing=1.1)
footer(s, 12)
notes(s, 'Pour que nos chiffres soient fiables, on a suivi un protocole précis.\nOn coupe les offres en deux : 80 % pour entraîner, 20 % pour tester. Et on garde la même proportion de chaque domaine des deux côtés, même pour les RH.\nPour comparer les modèles, on fait une validation croisée en 5 plis : chaque modèle est entraîné cinq fois, sur des morceaux différents, et on fait la moyenne.\nLe test, lui, on ne l’utilise qu’une seule fois, à la fin. Et le vrai juge, ce sont les 200 offres vérifiées à la main.\n[≈ 30 s]')

# ---------------------------------------------------------------- 13. Model comparison (cross-validation)
s = new_slide(WHITE)
header(s, "Le modèle · validation croisée, 5 plis", "Comparaison des modèles")
label(s, G, Inches(2.15), Inches(7), "Macro F1 moyen sur les 5 plis")
cv = [("Classe majoritaire", 0.018), ("Mots-clés", 0.544), ("Naive Bayes", 0.647), ("Random Forest", 0.648),
      ("XGBoost", 0.650), ("Régression logistique", 0.692)]
bar_chart(s, G - Inches(0.1), Inches(2.45), Inches(7.1), Inches(4.0), [m for m, _ in cv], [v for _, v in cv],
          highlight=5, grey=[0, 1], size=15, vmax=0.8)
text(s, G, Inches(6.45), Inches(7), Inches(0.35), "gris : références sans apprentissage", 12, MUTED)
rx = Inches(8.4)
rw = W - G - rx
for i, (big, cap, sub, hi) in enumerate([
        (f"0,692{NB}±{NB}0,006", "", "régression logistique : la meilleure et la plus stable", True),
        (f"32{NB}min", "pour XGBoost", "contre 2 min, pour un score plus bas", False),
        ("0,681", "sur le test", "le modèle choisi, évalué une seule fois", False)]):
    y = Inches(2.15) + i * Inches(1.45)
    card(s, rx, y, rw, Inches(1.3), ACCENT if hi else SURFACE)
    text(s, rx + Inches(0.3), y + Inches(0.13), rw - Inches(0.45), Inches(0.55),
         [(big, INK, True, 26)] + ([("  " + cap, INK, False, 15)] if cap else []), 26, INK)
    text(s, rx + Inches(0.3), y + Inches(0.75), rw - Inches(0.45), Inches(0.5), sub, 14,
         INK_SOFT if hi else MUTED, spacing=1.1)
footer(s, 13)
notes(s, 'On a mis quatre modèles en compétition : la régression logistique, Naive Bayes, Random Forest et XGBoost. Et pour savoir si le machine learning apporte vraiment quelque chose, on les compare aussi à deux méthodes simples, sans apprentissage.\nC’est la régression logistique qui gagne, avec 0,69. C’est aussi la plus régulière d’un pli à l’autre.\nXGBoost, lui, met 32 minutes à s’entraîner, pour un moins bon score.\nEt sur le test final, notre modèle fait 0,68 : c’est cohérent avec la validation croisée.\n[≈ 30 s]')

# ---------------------------------------------------------------- 14. What made the model better + what it learned
s = new_slide(WHITE)
header(s, "Le modèle · les itérations", "Ce qui a fait progresser le modèle")
label(s, G, Inches(2.15), Inches(7), "Macro F1 sur le test, au fil des itérations")
it = [("Premier essai", 0.52), ("984 offres", 0.49), ("Catégories vagues écartées", 0.59), ("+ Tanitjobs", 0.649),
      ("+ archive Farojob", 0.680), ("+ 200 vérifiées", 0.681)]
bar_chart(s, G - Inches(0.1), Inches(2.45), Inches(7.1), Inches(4.0), [a for a, _ in it], [v for _, v in it],
          highlight=4, size=13, horizontal=False, vmax=0.78, fmt='0.00')
rx = Inches(8.4)
rw = W - G - rx
label(s, rx, Inches(2.15), rw, "Ce que le modèle a appris")
learned = [("Finance", "comptable, audit"), ("Logistique", "chauffeur, livraison"),
           ("Hôtellerie", "hotel, cuisine"), ("RH", "responsable rh, sourcing")]
for i, (dom, words) in enumerate(learned):
    y = Inches(2.55) + i * Inches(0.82)
    card(s, rx, y, rw, Inches(0.7))
    text(s, rx + Inches(0.25), y, Inches(1.35), Inches(0.7), dom, 15, INK, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    text(s, rx + Inches(1.6), y, rw - Inches(1.75), Inches(0.7), words, 14, MUTED, anchor=MSO_ANCHOR.MIDDLE)
text(s, rx, Inches(5.95), rw, Inches(0.6), "les mots qu’un humain choisirait : un modèle interprétable",
     15, INK, bold=True, spacing=1.1)
footer(s, 14)
notes(s, 'Ce qui a vraiment fait progresser le modèle, ce n’est pas un algorithme plus compliqué. Ce sont les données.\nEnlever les catégories vagues : on passe de 0,49 à 0,59. Ajouter Tanitjobs, puis l’archive de Farojob : on monte à 0,68.\nEt on peut voir ce que le modèle a appris. Pour la finance : « comptable », « audit ». Pour la logistique : « chauffeur », « livraison ». Ce sont les mots qu’une personne aurait choisis. Donc on comprend ce que fait le modèle.\nDhiya va maintenant vous présenter les résultats.\n[≈ 30 s]')

# ---------------------------------------------------------------- 15. Results on the gold set
s = new_slide(INK)
header(s, "Les résultats · évaluation sur les 200 offres", "Le modèle fait mieux que les sites", dark=True)
label(s, G, Inches(2.3), Inches(5.6), "Macro F1 · 200 offres vérifiées", dark=True)
text(s, G, Inches(2.75), Inches(5.6), Inches(1.6), "0,787", 110, ACCENT, bold=True, spacing=1.0)
text(s, G, Inches(4.45), Inches(5.6), Inches(0.5), "notre modèle", 22, WHITE)
text(s, G, Inches(5.05), Inches(5.6), Inches(0.6),
     [("0,584", MUTED_DARK, True, 30), ("   la catégorie du site", MUTED_DARK, False, 18)], 30, WHITE)
text(s, G, Inches(5.8), Inches(5.6), Inches(0.5),
     [("✔ ", ACCENT, True, 18), ("objectif 0,70 dépassé  ·  exactitude 79 %", WHITE, False, 18)], 18, WHITE)
rx = Inches(7.3)
rw = W - G - rx
card(s, rx, Inches(2.3), rw, Inches(4.0), INK_SOFT)
label(s, rx + Inches(0.35), Inches(2.5), rw - Inches(0.6), "F1 par domaine", dark=True)
per = [("Hôtellerie", "1,00", True), ("Ressources humaines", "0,95", True), ("Service client", "0,92", True),
       ("Commercial", "0,65", False), ("Administration", "0,62", False)]
for i, (dom, f1, good) in enumerate(per):
    y = Inches(2.95) + i * Inches(0.55) + (Inches(0.25) if not good else 0)
    text(s, rx + Inches(0.35), y, Inches(3.3), Inches(0.45), dom, 18, WHITE if good else MUTED_DARK)
    text(s, rx + rw - Inches(1.6), y, Inches(1.25), Inches(0.45), f1, 20, ACCENT if good else MUTED_DARK, bold=True,
         align=PP_ALIGN.RIGHT)
text(s, rx + Inches(0.35), Inches(5.92), rw - Inches(0.6), Inches(0.35),
     "5 à 24 offres par domaine : des chiffres indicatifs", 13, MUTED_DARK)
footer(s, 15, dark=True)
notes(s, "Merci Idriss. Voici les résultats, mesurés sur les 200 offres vérifiées à la main : notre modèle atteint "
      "0,787 de F1 macro et 79 % d’exactitude. La catégorie du site n’atteint que 0,584.\n"
      "Le modèle a appris avec ces étiquettes imparfaites, et pourtant il fait mieux qu’elles : les erreurs des "
      "sites sont dispersées, alors que les bons exemples se ressemblent. C’est l’idée de la supervision faible.\n"
      "Notre objectif de 0,70 est dépassé. Par domaine, l’hôtellerie et les RH sont presque parfaits ; le "
      "commercial et l’administration, plus flous, sont les plus difficiles.\n[≈ 30 s]")

# ---------------------------------------------------------------- 16. Error analysis
s = new_slide(WHITE)
header(s, "Les résultats · analyse des erreurs", "Comprendre ses erreurs")
label(s, G, Inches(2.15), Inches(6.5), "Confusions les plus fréquentes (test)")
conf = [("Élec / Méca", "Industrie", "15 %"), ("Informatique", "Marketing", "7 %"),
        ("Industrie", "Élec / Méca", "11 %"), ("Administration", "Finance", "11 %")]
lw = Inches(6.55)
for i, (true, pred, pct) in enumerate(conf):
    y = Inches(2.55) + i * Inches(0.82)
    card(s, G, y, lw, Inches(0.7))
    text(s, G + Inches(0.3), y, Inches(2.2), Inches(0.7), true, 17, INK, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    text(s, G + Inches(2.55), y, Inches(0.5), Inches(0.7), "→", 17, MUTED, anchor=MSO_ANCHOR.MIDDLE)
    text(s, G + Inches(3.05), y, Inches(2.2), Inches(0.7), pred, 17, INK, anchor=MSO_ANCHOR.MIDDLE)
    text(s, G + lw - Inches(1.3), y, Inches(1.0), Inches(0.7), pct, 17, MUTED, align=PP_ALIGN.RIGHT,
         anchor=MSO_ANCHOR.MIDDLE)
text(s, G, Inches(5.9), lw, Inches(0.6), "% des offres du vrai domaine prises pour l’autre", 13, MUTED)
rx = Inches(7.75)
rw = W - G - rx
card(s, rx, Inches(2.15), rw, Inches(4.3), INK)
label(s, rx + Inches(0.35), Inches(2.35), rw - Inches(0.6), "La cause, en lisant les erreurs", dark=True)
text(s, rx + Inches(0.35), Inches(2.8), rw - Inches(0.6), Inches(1.0),
     "les techniciens de maintenance, rangés en Industrie par le site", 18, WHITE, spacing=1.2)
text(s, rx + Inches(0.35), Inches(3.75), rw - Inches(0.6), Inches(0.5),
     "→ règles sur le titre, puis on réentraîne", 16, MUTED_DARK)
label(s, rx + Inches(0.35), Inches(4.5), rw - Inches(0.6), "F1 Électricité / Mécanique", dark=True)
text(s, rx + Inches(0.35), Inches(4.9), rw - Inches(0.6), Inches(1.0),
     [("0,54", MUTED_DARK, True, 44), ("  →  ", MUTED_DARK, False, 30), ("0,80", ACCENT, True, 44)], 44, WHITE)
footer(s, 16)
notes(s, "Ensuite, l’équipe a lu les erreurs du modèle une par une. La confusion la plus fréquente : Électricité/Mécanique prise pour "
      "Industrie, et l’inverse.\n"
      "La cause : les offres de maintenance, que le site range en Industrie. Même chose pour les graphistes, rangés "
      "en Informatique. On a ajouté des règles sur le titre et réentraîné : le F1 d’Électricité/Mécanique passe de "
      "0,54 à 0,80.\n"
      "Analyser, corriger les données, réévaluer : une vraie boucle CRISP-DM.\n[≈ 30 s]")

# ---------------------------------------------------------------- 17. Confidence rules + limits
s = new_slide(WHITE)
header(s, "Les résultats · deux règles choisies sur les données", "Quand le modèle hésite, on le dit")
half = (CW - Inches(0.3)) / 2
for i, (lab, big, cap, desc) in enumerate([
        ("Seuil de confiance", "0,25", "en dessous → « Autre »",
         "4 % des offres seulement\nmieux vaut « Autre » qu’un mauvais domaine"),
        ("Domaine secondaire", "93,5 %", "juste dans le top 2",
         "un 2ᵉ domaine affiché quand le modèle hésite\n(≈ 11 % des offres)")]):
    x = G + i * (half + Inches(0.3))
    hi = i == 1
    card(s, x, Inches(2.2), half, Inches(2.9), ACCENT if hi else SURFACE)
    label(s, x + Inches(0.4), Inches(2.4), half - Inches(0.7), lab)
    text(s, x + Inches(0.4), Inches(2.85), half - Inches(0.7), Inches(1.0),
         [(big, INK, True, 54), ("  " + cap, INK, False, 17)], 54, INK)
    text(s, x + Inches(0.4), Inches(4.05), half - Inches(0.7), Inches(0.95), desc, 16, INK_SOFT if hi else MUTED,
         spacing=1.2)
box(s, G, Inches(5.5), CW, Emu(9525), LINE)
text(s, G, Inches(5.65), CW, Inches(0.8),
     [("Limites  ", INK, True, 18),
      ("200 offres vérifiées, étiquettes bruitées  →  plus d’étiquettes à la main, CamemBERT", MUTED, False, 18)],
     18, INK)
footer(s, 17)
notes(s, 'Deux règles, choisies sur les 200 offres vérifiées. Sous 25 % de confiance, l’offre va dans « Autre » plutôt que dans un mauvais domaine : 4 % des offres, et un meilleur score global. Et la vraie classe est dans les deux premiers choix du modèle dans 93,5 % des cas : quand il hésite, le portail affiche un deuxième domaine. Nos limites : 200 offres vérifiées, c’est peu. La suite : plus d’étiquettes à la main, et CamemBERT. Voyons maintenant ce modèle en production.\n[≈ 30 s]')

# =============================================================================== DHIYA — production (18-21)
# ---------------------------------------------------------------- 18. The model in production
s = new_slide(WHITE)
header(s, "Le portail", "Le modèle en production")
picture(s, IMG / "portal-offres.png", G, Inches(2.2), w=Inches(6.9))
rx = G + Inches(7.25)
rw = W - G - rx
feats = [("Le domaine prédit", "et la confiance du modèle, offre par offre"),
         ("Recherche et filtres", "sans accents, avec le nombre d’offres par choix"),
         ("Doublons masqués", "« aussi publiée sur Tanitjobs »")]
for i, (head, sub) in enumerate(feats):
    y = Inches(2.2) + i * Inches(0.98)
    card(s, rx, y, rw, Inches(0.85))
    box(s, rx, y, Inches(0.12), Inches(0.85), ACCENT)
    text(s, rx + Inches(0.3), y + Inches(0.08), rw - Inches(0.4), Inches(0.4), head, 18, INK, bold=True)
    text(s, rx + Inches(0.3), y + Inches(0.46), rw - Inches(0.4), Inches(0.35), sub, 13, MUTED)
card(s, rx, Inches(5.2), rw, Inches(1.2), INK)
text(s, rx + Inches(0.3), Inches(5.2), rw - Inches(0.5), Inches(1.2),
     [("Sur notre serveur", WHITE, True, 16),
      ("\nun nouveau modèle est en ligne en moins de 30 min, et toutes les offres sont reclassées", MUTED_DARK,
       False, 13)], 16, WHITE, anchor=MSO_ANCHOR.MIDDLE, spacing=1.15)
footer(s, 18)
notes(s, 'Voici le modèle en production : chaque offre affiche le domaine prédit, avec sa confiance. On cherche sans se soucier des accents, on filtre par domaine, et les doublons n’apparaissent qu’une fois. Quand Idriss livre un nouveau modèle, il est en ligne en moins de 30 minutes.\n[≈ 20 s]')

# ---------------------------------------------------------------- 19. Live demo
s = new_slide(INK)
header(s, "Démo en direct", "jobsearch.tail09ac93.ts.net", dark=True, size=34)
demo = ["Chercher « comptable »", "Ouvrir une offre : domaine et confiance", "Statistiques : depuis le lancement"]
for i, step in enumerate(demo):
    y = Inches(2.3) + i * Inches(0.95)
    box(s, G, y, Inches(0.62), Inches(0.62), ACCENT, MSO_SHAPE.OVAL)
    text(s, G, y, Inches(0.62), Inches(0.62), str(i + 1), 20, INK, bold=True, align=PP_ALIGN.CENTER,
         anchor=MSO_ANCHOR.MIDDLE)
    text(s, G + Inches(0.9), y - Inches(0.05), Inches(5.5), Inches(0.9), step, 21, WHITE, anchor=MSO_ANCHOR.TOP)
pic = picture(s, IMG / "portal-detail.png", Inches(7.35), Inches(2.25), w=W - G - Inches(7.35), border=INK_SOFT)
text(s, Inches(7.35), pic.top + pic.height + Inches(0.12), W - G - Inches(7.35), Inches(0.35),
     "si le réseau tombe : cette capture", 13, MUTED_DARK)
# QR code to the live site (white quiet zone around it so phones read it on the dark slide)
qr = Inches(1.45)
s.shapes.add_picture(str(IMG / "qr-jobsearch.png"), G, Inches(5.1), qr, qr)
text(s, G + qr + Inches(0.3), Inches(5.1), Inches(4.5), qr,
     [("Scannez, ou ouvrez le lien du chat", WHITE, True, 18), ("\npour suivre la démo de votre côté", MUTED_DARK, False, 14)],
     18, WHITE, anchor=MSO_ANCHOR.MIDDLE, spacing=1.2)
footer(s, 19, dark=True)
notes(s, "[DÉMO — coller https://jobsearch.tail09ac93.ts.net dans le chat, puis basculer sur le navigateur, ≈ 50 s]\n"
      "1. Je cherche « comptable » : plus de 300 offres des trois sites, en une seule recherche.\n"
      "2. J’ouvre une offre : le domaine prédit par le modèle, ici Finance, avec sa confiance, et le bouton pour "
      "postuler sur le site d’origine.\n"
      "3. La page Statistiques : depuis le lancement, le 29 novembre, près de 5 000 offres collectées, dont plus de "
      "1 200 nouvelles trouvées toutes seules par le site. Et en dessous, la répartition par domaine, prédite par "
      "le modèle.\n"
      "Si le réseau ne marche pas : montrer la capture de cette slide.")

# ---------------------------------------------------------------- 20. Results vs success criteria
s = new_slide(WHITE)
header(s, "Le bilan", "Tous nos critères de succès sont atteints")
res = [("Sites collectés", "3", "3"), ("Offres collectées", f"≥{NB}2{NB}000", f"4{NB}921"),
       ("Mise à jour", f"≤{NB}6{NB}h", "4 / jour"),
       ("Macro F1", f"≥{NB}0,70", "0,787"), ("Démo", "live", "en ligne")]
g5 = Inches(0.22)
w5 = (CW - g5 * 4) / 5
for i, (lab, target, got) in enumerate(res):
    x = G + i * (w5 + g5)
    card(s, x, Inches(2.25), w5, Inches(2.4), ACCENT if lab == "Macro F1" else SURFACE)
    label(s, x + Inches(0.25), Inches(2.42), w5 - Inches(0.4), lab)
    text(s, x + Inches(0.25), Inches(2.85), w5 - Inches(0.4), Inches(0.7), got, 30, INK, bold=True)
    text(s, x + Inches(0.25), Inches(3.6), w5 - Inches(0.4), Inches(0.35), f"objectif : {target}", 14,
         INK_SOFT if lab == "Macro F1" else MUTED)
    box(s, x + Inches(0.25), Inches(4.05), Inches(0.42), Inches(0.42), INK if lab == "Macro F1" else ACCENT,
        MSO_SHAPE.OVAL)
    text(s, x + Inches(0.25), Inches(4.05), Inches(0.42), Inches(0.42), "✔", 16, WHITE if lab == "Macro F1" else INK,
         bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
# real production numbers (server database, 8 Dec 2026)
text(s, G, Inches(4.85), CW, Inches(0.45),
     [(f"+1{NB}238", INK, True, 20), (" nouvelles offres trouvées automatiquement en 9 jours", INK, False, 18),
      ("   ·   du 29 novembre au 8 décembre", MUTED, False, 15)], 18, INK)
label(s, G, Inches(5.6), Inches(8), "Et ensuite")
text(s, G, Inches(6.0), CW, Inches(0.5),
     "CamemBERT  ·  plus d’étiquettes vérifiées  ·  de nouvelles sources (LinkedIn)", 20, INK)
footer(s, 20)
notes(s, "Pour conclure, nos critères de succès : les trois sites sont collectés, et depuis le lancement le 29 "
      "novembre, le site a collecté près de 5 000 offres, dont plus de 1 200 nouvelles trouvées tout seul en 9 jours. "
      "Il se met à jour quatre fois par jour, le modèle atteint 0,787 de macro F1 pour un objectif de 0,70, "
      "et la démo, vous venez de la voir.\n"
      "Et ensuite : CamemBERT, plus d’étiquettes vérifiées à la main, et de nouvelles sources comme LinkedIn.\n"
      "[≈ 20 s]")

# ---------------------------------------------------------------- 21. Thanks
s = new_slide(INK)
text(s, G, Inches(2.3), Inches(11), Inches(1.6), "Merci", 96, WHITE, bold=True, spacing=1.0)
box(s, G + Emu(30000), Inches(3.95), Inches(1.3), Inches(0.09), ACCENT)
text(s, G, Inches(4.3), Inches(10), Inches(0.8), "Des questions ?", 32, WHITE)
text(s, G, H - Inches(1.15), Inches(6), Inches(0.4), "Fares  ·  Idriss  ·  Dhiya", 20, WHITE)
text(s, W - G - Inches(6), H - Inches(1.15), Inches(6), Inches(0.4), "jobsearch.tail09ac93.ts.net", 16, ACCENT,
     align=PP_ALIGN.RIGHT)
notes(s, "Merci pour votre attention. Nous sommes prêts pour vos questions.")

prs.save(OUT)
print("saved", OUT, "-", len(prs.slides), "slides")
