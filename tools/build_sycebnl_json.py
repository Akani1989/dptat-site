#!/usr/bin/env python3
"""
build_sycebnl_json.py
---------------------------------------------------------------------
Extrait et structure l'Acte uniforme OHADA relatif au système
comptable des entités à but non lucratif (SYCEBNL), adopté à Niamey
le 22/12/2022, publié au Journal Officiel de l'OHADA (numéro spécial
du 22/02/2023), vers assets/data/sycebnl.json.

Cinquième et dernier Acte uniforme OHADA de la Priorité 2, après
l'AUCTMR (§1.26), l'AUA (§1.27), l'Acte uniforme relatif à la
médiation (§1.28) et l'AUDCIF (§1.29).

SOURCE DU PDF : le site officiel de l'OHADA lui-même
(ohada.com/uploads/actualite/6692/SYSCEBNL.pdf) — source la plus
autoritaire possible, citée dans le communiqué « Disponibilité de
l'Acte uniforme OHADA relatif au Système comptable des entités à but
non lucratif » (ohada.com/actualite/6692/). Ce PDF (438 pages, 33 Mo)
réunit en réalité DEUX documents bien distincts, de nature différente :
  1) l'Acte uniforme lui-même (pages 15 à 25, 28 articles répartis en
     5 chapitres) — un texte de LOI, au format article/chapitre du
     reste du corpus ;
  2) une ANNEXE technique (pages 31 à 438+) intitulée « Système
     comptable des entités à but non lucratif » — un RÉFÉRENTIEL
     COMPTABLE (définitions, cadre conceptuel, plan de comptes détaillé,
     modèles d'états financiers), organisé en Parties/Chapitres mais
     PAS en articles numérotés : c'est un manuel technique annexé par
     renvoi (voir l'Article premier : « [...] dénommé Système comptable
     des entités à but non lucratif, en abrégé SYCEBNL, ANNEXÉ au
     présent Acte uniforme »), de même nature qu'un plan comptable ou
     des normes IFRS — pas un texte de loi articulé.
Conformément à la convention déjà appliquée à l'AUDCIF (dont l'annexe
« plan de comptes » détaillé n'a pas non plus été structurée en JSON
« articles »), SEUL L'ACTE UNIFORME LUI-MÊME (pages 15-25, 28 articles)
est extrait ici. L'annexe technique (plan comptable complet) reste hors
du périmètre de ce corpus juridique — documenté dans
docs/ARCHITECTURE.md §1.30 et dans references/README.md.

Pages 15 à 25 : document scanné (Producer "Acrobat Pro DC 22.2.20191",
mais corps de texte en police non standard/non-embarquée : pdftotext
n'extrait que les en-têtes/numéros de page, jamais le corps des
articles — "Syntax Error: Embedded font file may be invalid"). Texte
recréé par OCR (tesseract, français, 200 dpi) à partir des 11 pages
concernées, PUIS CHAQUE PAGE A ÉTÉ RELUE VISUELLEMENT contre l'image
source avant toute structuration — contrairement à l'AUDCIF, l'OCR de
ce document s'est révélé d'excellente qualité (police italique serif
propre, pas de garbling significatif détecté sur les 11 pages, aucune
correction de fond nécessaire au-delà de la suppression du bruit de
bas de page). Bruit de bas de page : comme pour l'AUDCIF, CHAQUE page
porte les paraphes manuscrits pleine largeur des ministres des États
Parties ; supprimés car ne recouvrant aucun contenu réel (vérifié
image par image).

STRUCTURE : numérotation continue de « premier » à 28, sans
sous-numéro ni article abrogé — la plus simple des 5 Actes uniformes
de la Priorité 2. Hiérarchie à 1 niveau (Chapitre > Article), comme
l'AUCTMR/AUA/Médiation.

Préambule conservé verbatim dans meta.preambule. Bloc de signatures
(« Fait à Niamey [...] ») tronqué avant structuration.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLEAN_TEXT_PATH = ROOT / "tools" / "sycebnl_source_text_verified.txt"
SOURCE_PDF = ROOT / "references" / "sycebnl_2022.pdf"
OUTPUT_JSON = ROOT / "assets" / "data" / "sycebnl.json"

SOURCE_URL = "https://www.ohada.com/uploads/actualite/6692/SYSCEBNL.pdf"

RE_CHAPITRE = re.compile(r"^Chapitre\s+(\d+)\s*-\s*(.*)$")
RE_ARTICLE = re.compile(r"^Article\s+(premier|\d+)\s*$")

PREAMBLE_START = "Le Conseil des Ministres"
PREAMBLE_END_MARKER = "teneur suit :"
SIGNATURE_MARKER = "Fait à Niamey"

# Liste exhaustive et explicite des identifiants d'article attendus, dans
# l'ordre. Numérotation simple, sans sous-numéro ni trou : "premier" puis
# 2 à 28. "Jamais inventer" : tout écart lève une RuntimeError.
EXPECTED_ARTICLE_IDS = ["premier"] + [str(n) for n in range(2, 29)]


def strip_signature_block(text: str) -> str:
    idx = text.find(SIGNATURE_MARKER)
    if idx == -1:
        raise RuntimeError(
            f"Marqueur de signature {SIGNATURE_MARKER!r} introuvable : "
            "le texte source a peut-être changé."
        )
    return text[:idx].rstrip()


def extract_preamble(text: str) -> tuple[str, str]:
    """Retourne (préambule, reste_du_texte_sans_préambule)."""
    start = text.find(PREAMBLE_START)
    if start == -1:
        raise RuntimeError(f"Début de préambule {PREAMBLE_START!r} introuvable.")
    end_marker_idx = text.find(PREAMBLE_END_MARKER, start)
    if end_marker_idx == -1:
        raise RuntimeError(f"Fin de préambule {PREAMBLE_END_MARKER!r} introuvable.")
    end = end_marker_idx + len(PREAMBLE_END_MARKER)
    preambule = " ".join(text[start:end].split())
    reste = text[end:].lstrip("\n")
    return preambule, reste


def parse_structure(body: str) -> list[dict]:
    lines = [ln.rstrip() for ln in body.split("\n")]
    sections: list[dict] = []
    current_section: dict | None = None
    current_article: dict | None = None
    current_chapitre_label: str | None = None

    def flush_article():
        nonlocal current_article
        if current_article is not None:
            content = "\n".join(current_article["_lines"]).strip()
            if len(content) < 5:
                raise RuntimeError(
                    f"Contenu quasi-vide pour l'article {current_article['num']!r}."
                )
            current_article["content"] = content
            del current_article["_lines"]
            current_section["articles"].append(current_article)
            current_article = None

    for raw_line in lines:
        line = raw_line.strip()
        if not line:
            continue

        m_chap = RE_CHAPITRE.match(line)
        if m_chap:
            flush_article()
            num, titre = m_chap.groups()
            current_chapitre_label = f"Chapitre {num} - {titre.strip()}"
            current_section = {
                "id": f"sycebnl-s{len(sections)}",
                "label": current_chapitre_label,
                "available": True,
                "articles": [],
            }
            sections.append(current_section)
            continue

        m_art = RE_ARTICLE.match(line)
        if m_art:
            flush_article()
            if current_section is None:
                raise RuntimeError(f"Article {line!r} rencontré avant tout chapitre.")
            num = m_art.group(1)
            current_article = {
                "num": num,
                "_lines": [],
                "needsReview": False,
                "chapitre": current_chapitre_label,
                "section": None,
            }
            continue

        if current_article is None:
            raise RuntimeError(f"Ligne de corps sans article ouvert : {line!r}")
        current_article["_lines"].append(line)

    flush_article()
    return sections


def validate(sections: list[dict]) -> None:
    found_ids = [a["num"] for s in sections for a in s["articles"]]
    if found_ids != EXPECTED_ARTICLE_IDS:
        missing = [i for i in EXPECTED_ARTICLE_IDS if i not in found_ids]
        extra = [i for i in found_ids if i not in EXPECTED_ARTICLE_IDS]
        raise RuntimeError(
            "Divergence entre les articles extraits et EXPECTED_ARTICLE_IDS.\n"
            f"  attendu : {EXPECTED_ARTICLE_IDS}\n"
            f"  obtenu  : {found_ids}\n"
            f"  manquants : {missing}\n"
            f"  en trop   : {extra}"
        )
    for s in sections:
        for a in s["articles"]:
            if len(a["content"]) < 5:
                raise RuntimeError(f"Article {a['num']!r} quasi-vide.")


def main() -> None:
    if not CLEAN_TEXT_PATH.exists():
        print(f"ERREUR : {CLEAN_TEXT_PATH} introuvable.", file=sys.stderr)
        sys.exit(1)
    raw_text = CLEAN_TEXT_PATH.read_text(encoding="utf-8")

    preambule, reste = extract_preamble(raw_text)
    reste = strip_signature_block(reste)
    sections = parse_structure(reste)
    validate(sections)

    nb_articles = sum(len(s["articles"]) for s in sections)
    print(f"OK : {nb_articles} articles extraits dans {len(sections)} chapitres.")
    print(f"Préambule : {len(preambule)} caractères.")

    if not SOURCE_PDF.exists():
        print(f"ATTENTION : {SOURCE_PDF} introuvable, checksum non calculé.", file=sys.stderr)
        checksum = None
    else:
        checksum = hashlib.sha256(SOURCE_PDF.read_bytes()).hexdigest()
        print(f"SHA-256 de {SOURCE_PDF.name} : {checksum}")

    data = {
        "sourceId": "sycebnl",
        "title": "Acte uniforme relatif au système comptable des entités à but non lucratif",
        "shortTitle": "SYCEBNL (OHADA, 2022, Acte uniforme)",
        "subtitle": "Acte uniforme OHADA, adopté à Niamey le 22/12/2022, applicable au 01/01/2024",
        "provenance": (
            "Source : Journal Officiel de l'OHADA, numéro spécial du 22/02/2023, "
            "hébergé directement par le site officiel de l'OHADA (ohada.com). Document "
            "scanné dont le corps de texte n'était pas extractible par pdftotext (police "
            "non embarquée) : texte recréé par OCR (tesseract, français, 200 dpi) à "
            "partir des 11 pages de l'Acte uniforme (pages 15-25 du PDF), PUIS chaque "
            "page relue visuellement contre l'image source avant structuration — OCR "
            "d'excellente qualité, aucune correction de fond nécessaire. Seul l'Acte "
            "uniforme lui-même est structuré ici (28 articles, 5 chapitres) ; l'annexe "
            "technique « Système comptable des entités à but non lucratif » qu'il "
            "annexe par renvoi (plan de comptes détaillé, cadre conceptuel, modèles "
            "d'états financiers, pages 31-438+ du même PDF) est un référentiel "
            "comptable, pas un texte articulé, et reste hors du périmètre de ce corpus "
            "juridique — voir docs/ARCHITECTURE.md §1.30. "
            f"Zéro trou, zéro doublon, zéro anomalie. "
            f"Checksum SHA-256 du PDF source : {checksum}."
        ),
        "meta": {
            "law_title": "Acte uniforme relatif au système comptable des entités à but non lucratif",
            "version_note": (
                "Adopté à Niamey le 22/12/2022, publié au Journal Officiel de l'OHADA "
                "(numéro spécial du 22/02/2023), applicable à compter du 1er janvier 2024"
            ),
            "source_url": SOURCE_URL,
            "checksum_sha256": checksum,
            "articles_extracted": nb_articles,
            "highest_article_number": 28,
            "missing_article_numbers": [],
            "extraction_warnings": [],
            "preambule": preambule,
        },
        "sections": sections,
    }

    OUTPUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_JSON.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Écrit : {OUTPUT_JSON}")


if __name__ == "__main__":
    main()
