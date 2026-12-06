#!/usr/bin/env python3
"""
build_epub.py
---------------------------------------------------------------------
Génère un fichier EPUB par texte de loi, directement depuis les JSON déjà
structurés et vérifiés dans assets/data/*.json — aucune nouvelle
extraction, aucun risque de divergence avec le contenu du site : l'EPUB
est une simple mise en forme différente des mêmes données.

Pourquoi un EPUB par texte (plutôt qu'un seul fichier combiné) : plus
léger, et permet à quelqu'un de ne mettre sur sa liseuse que le texte
qui l'intéresse (ex: juste la Constitution) sans télécharger tout le
corpus. Voir conversation du 01/12/2026.

Usage :
    python3 tools/build_epub.py            # régénère tous les EPUB connus
    python3 tools/build_epub.py code_civil # un seul texte

Produit :
    epub/<sourceId>.epub   (un par texte listé dans SOURCES ci-dessous)

Le fichier EPUB est un simple zip (structure EPUB 3, avec un toc.ncx pour
la compatibilité des liseuses plus anciennes/Kindle) : mimetype,
container.xml, un document XHTML par section du texte (mêmes
regroupements que la visionneuse du site), une page de garde avec la
provenance et l'empreinte SHA-256 du PDF source (pour que le fichier
reste traçable même séparé du site), une table des matières (nav.xhtml +
toc.ncx) et une feuille de style minimale pour un confort de lecture.

Aucun contenu n'est reformulé : chaque article est repris tel quel depuis
le JSON, dans le même esprit "jamais inventer" que le reste du projet.
"""
from __future__ import annotations

import html
import json
import sys
import uuid
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "assets" / "data"
DEST_DIR = ROOT / "epub"

# UUID "namespace" fixe du projet, pour dériver un identifiant EPUB stable
# par texte (un UUID5 déterministe à partir du sourceId) : l'EPUB garde
# ainsi la même identité d'une régénération à l'autre (important pour
# certaines liseuses qui retiennent la position de lecture par identifiant
# de livre), sans avoir à stocker un UUID séparé quelque part.
PROJECT_NAMESPACE = uuid.UUID("c6e35e2e-5c33-4f6b-9f2c-3a6a1a6a6a6a")

# Les sources connues, dans l'ordre où on veut qu'elles soient proposées
# si on génère "tout" (pas d'impact sur le contenu, juste l'ordre d'affichage
# d'un éventuel futur sommaire global).
SOURCES = ["constitution", "code_civil", "code_penal", "auscgie", "cpf", "foncier", "cgi", "cpp", "enfant", "marine_marchande", "auscoop", "travail", "cima_traite", "cima_assurances", "cpc", "aupsrve", "decentralisation", "audcg", "code_electoral", "aupcap", "code_douanes", "aus", "code_presse", "code_sante_publique", "code_route", "code_minier", "code_minier_modif_2003", "auctmr", "aua", "mediation", "audcif", "sycebnl"]


def esc(text: str) -> str:
    """Échappe pour insertion dans du XHTML."""
    return html.escape(text or "", quote=False)


def load_source(source_id: str) -> dict:
    path = DATA_DIR / f"{source_id}.json"
    if not path.exists():
        raise FileNotFoundError(f"{path} introuvable — lancez d'abord le script d'extraction correspondant.")
    return json.loads(path.read_text(encoding="utf-8"))


STYLE_CSS = """
body { font-family: Georgia, "Liberation Serif", serif; line-height: 1.5; margin: 1em; }
h1, h2 { font-family: Helvetica, Arial, sans-serif; }
h1 { font-size: 1.4em; }
h2.section-heading { font-size: 1.05em; text-transform: uppercase; letter-spacing: 0.03em;
  border-bottom: 1px solid #999; padding-bottom: 0.2em; margin-top: 1.6em; }
h3.sub-heading { font-size: 0.95em; font-weight: 600; color: #444; margin: 1em 0 0.3em; }
p.article { margin: 0.9em 0; }
span.num { font-weight: 700; font-style: italic; margin-right: 0.6em; }
span.review { font-size: 0.75em; color: #a33; border: 1px solid #a33; border-radius: 3px;
  padding: 0 0.3em; margin-left: 0.4em; }
.provenance { font-size: 0.85em; color: #555; }
""".strip()


def build_nav_html(title: str, sections: list[dict]) -> str:
    items = "\n".join(
        f'      <li><a href="section-{i:03d}.xhtml">{esc(s["label"] or "(sans titre)")}</a></li>'
        for i, s in enumerate(sections)
    )
    return f"""<?xml version="1.0" encoding="utf-8"?>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="fr" xml:lang="fr">
<head><title>{esc(title)} — Sommaire</title><link rel="stylesheet" type="text/css" href="style.css"/></head>
<body>
  <nav epub:type="toc" id="toc">
    <h1>{esc(title)}</h1>
    <ol>
      <li><a href="titlepage.xhtml">Page de garde &amp; provenance</a></li>
{items}
    </ol>
  </nav>
</body>
</html>"""


def build_ncx(book_id: str, title: str, sections: list[dict]) -> str:
    points = []
    order = 1
    points.append(f'''    <navPoint id="navpoint-0" playOrder="{order}">
      <navLabel><text>Page de garde &amp; provenance</text></navLabel>
      <content src="titlepage.xhtml"/>
    </navPoint>''')
    for i, s in enumerate(sections):
        order += 1
        points.append(f'''    <navPoint id="navpoint-{i + 1}" playOrder="{order}">
      <navLabel><text>{esc(s["label"] or "(sans titre)")}</text></navLabel>
      <content src="section-{i:03d}.xhtml"/>
    </navPoint>''')
    joined = "\n".join(points)
    return f"""<?xml version="1.0" encoding="utf-8"?>
<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1">
  <head>
    <meta name="dtb:uid" content="urn:uuid:{book_id}"/>
    <meta name="dtb:depth" content="1"/>
    <meta name="dtb:totalPageCount" content="0"/>
    <meta name="dtb:maxPageNumber" content="0"/>
  </head>
  <docTitle><text>{esc(title)}</text></docTitle>
  <navMap>
{joined}
  </navMap>
</ncx>"""


def build_titlepage(data: dict) -> str:
    meta = data.get("meta", {})
    meta_rows = "\n".join(
        f"<li><strong>{esc(k)}</strong> : {esc(str(v))}</li>"
        for k, v in meta.items()
        if k not in ("extraction_warnings", "missing_article_numbers", "missing_base_article_numbers")
    )
    warnings = meta.get("extraction_warnings") or []
    warnings_html = ""
    if warnings:
        items = "\n".join(f"<li>{esc(w)}</li>" for w in warnings)
        warnings_html = f"<h2>Anomalies documentées</h2><ul>{items}</ul>"
    return f"""<?xml version="1.0" encoding="utf-8"?>
<html xmlns="http://www.w3.org/1999/xhtml" lang="fr" xml:lang="fr">
<head><title>{esc(data.get("title", ""))}</title><link rel="stylesheet" type="text/css" href="style.css"/></head>
<body>
  <h1>{esc(data.get("title", ""))}</h1>
  <p>{esc(data.get("subtitle", ""))}</p>
  <div class="provenance">
    <p>{esc(data.get("provenance", ""))}</p>
    <ul>{meta_rows}</ul>
    {warnings_html}
    <p>Document produit par le projet <strong>Droit Pour Tous Au Togo</strong> — voir
    <code>docs/ARCHITECTURE.md</code> pour le détail du pipeline d'extraction. Aucun contenu n'est
    reformulé : chaque article est repris tel quel depuis le document officiel source.</p>
    <p>Généré le {datetime.now(timezone.utc).strftime('%Y-%m-%d')}.</p>
  </div>
</body>
</html>"""


def build_section_html(title: str, section: dict) -> str:
    parts = [f'<h2 class="section-heading">{esc(section["label"] or "(sans titre)")}</h2>']
    if not section.get("available", True):
        parts.append('<p><em>Section non encore disponible dans le corpus.</em></p>')
    last_chapitre = _UNSET = object()
    last_section = _UNSET
    for art in section.get("articles", []):
        chapitre = art.get("chapitre")
        if chapitre != last_chapitre:
            last_chapitre = chapitre
            last_section = _UNSET
            if chapitre:
                parts.append(f'<h3 class="sub-heading">{esc(chapitre)}</h3>')
        sub = art.get("section")
        if sub != last_section:
            last_section = sub
            if sub:
                parts.append(f'<h3 class="sub-heading" style="font-weight:400;">{esc(sub)}</h3>')
        review = '<span class="review">à vérifier</span>' if art.get("needsReview") else ""
        # Espace littéral (pas seulement le margin-right CSS de span.num) entre
        # le numéro et le contenu : certaines liseuses/visionneuses EPUB
        # n'appliquent pas la feuille de style (extraction de texte, recherche,
        # synthèse vocale, conversion .mobi...), et sans cet espace le texte
        # affiché colle le numéro au premier mot ("Art.64Le tribunal...").
        # Signalé par l'utilisateur sur l'EPUB Constitution — voir
        # docs/ARCHITECTURE.md §1.5.
        parts.append(
            f'<p class="article"><span class="num">{esc(art["num"])}</span>'
            f' {esc(art["content"])}{review}</p>'
        )
    body = "\n".join(parts)
    return f"""<?xml version="1.0" encoding="utf-8"?>
<html xmlns="http://www.w3.org/1999/xhtml" lang="fr" xml:lang="fr">
<head><title>{esc(title)}</title><link rel="stylesheet" type="text/css" href="style.css"/></head>
<body>
{body}
</body>
</html>"""


def build_opf(data: dict, book_id: str, sections: list[dict]) -> str:
    title = data.get("title", data.get("shortTitle", data["sourceId"]))
    manifest_items = [
        '<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>',
        '<item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>',
        '<item id="style" href="style.css" media-type="text/css"/>',
        '<item id="titlepage" href="titlepage.xhtml" media-type="application/xhtml+xml"/>',
    ]
    spine_items = ['<itemref idref="titlepage"/>']
    for i in range(len(sections)):
        manifest_items.append(
            f'<item id="section-{i:03d}" href="section-{i:03d}.xhtml" media-type="application/xhtml+xml"/>'
        )
        spine_items.append(f'<itemref idref="section-{i:03d}"/>')
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return f"""<?xml version="1.0" encoding="utf-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="book-id" xml:lang="fr">
  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
    <dc:identifier id="book-id">urn:uuid:{book_id}</dc:identifier>
    <dc:title>{esc(title)}</dc:title>
    <dc:language>fr</dc:language>
    <dc:publisher>Droit Pour Tous Au Togo</dc:publisher>
    <dc:rights>Textes de loi : domaine public. Voir docs/CONTRIBUTING.md pour la licence du projet.</dc:rights>
    <meta property="dcterms:modified">{now}</meta>
  </metadata>
  <manifest>
    {chr(10).join("    " + m for m in manifest_items)}
  </manifest>
  <spine toc="ncx">
    {chr(10).join("    " + s for s in spine_items)}
  </spine>
</package>"""


def build_epub(source_id: str) -> Path:
    data = load_source(source_id)
    sections = data.get("sections", [])
    title = data.get("title", source_id)
    book_id = str(uuid.uuid5(PROJECT_NAMESPACE, source_id))

    DEST_DIR.mkdir(parents=True, exist_ok=True)
    dest_path = DEST_DIR / f"{source_id}.epub"

    with zipfile.ZipFile(dest_path, "w") as z:
        # Le fichier "mimetype" DOIT être le premier de l'archive et NON compressé
        # (exigence de la spécification EPUB — sinon certaines liseuses refusent le fichier).
        z.writestr(zipfile.ZipInfo("mimetype"), "application/epub+zip", zipfile.ZIP_STORED)

        z.writestr(
            "META-INF/container.xml",
            """<?xml version="1.0" encoding="utf-8"?>
<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container" version="1.0">
  <rootfiles>
    <rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/>
  </rootfiles>
</container>""",
        )

        z.writestr("OEBPS/style.css", STYLE_CSS)
        z.writestr("OEBPS/titlepage.xhtml", build_titlepage(data))
        z.writestr("OEBPS/nav.xhtml", build_nav_html(title, sections))
        z.writestr("OEBPS/toc.ncx", build_ncx(book_id, title, sections))
        for i, section in enumerate(sections):
            z.writestr(f"OEBPS/section-{i:03d}.xhtml", build_section_html(title, section))
        z.writestr("OEBPS/content.opf", build_opf(data, book_id, sections))

    return dest_path


def main() -> None:
    targets = sys.argv[1:] or SOURCES
    for source_id in targets:
        try:
            path = build_epub(source_id)
            size_kb = path.stat().st_size / 1024
            print(f"OK — {source_id} -> {path} ({size_kb:.0f} Ko)")
        except FileNotFoundError as e:
            print(f"IGNORÉ — {source_id} : {e}")


if __name__ == "__main__":
    main()
