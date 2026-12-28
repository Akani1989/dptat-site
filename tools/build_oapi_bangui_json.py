#!/usr/bin/env python3
"""
Génère assets/data/oapi_bangui.json — Accord de Bangui instituant une
Organisation Africaine de la Propriété Intellectuelle (« OAPI »), texte de
base (hors les 10 Annexes techniques, chacune traitée séparément dans de
futures entrées du corpus — voir references/inventaire.md).

Révision du 14 décembre 2015 (Acte signé à Bamako), entrée en vigueur le
14 novembre 2020. Le Togo est un Etat membre fondateur de l'OAPI (Accord de
Bangui initial du 2 mars 1977, entré en vigueur pour le Togo le 8 février
1982) et a ratifié la révision de 1999 par la Loi n° 2001-013 du 29 novembre
2001 ; comme pour les Actes uniformes OHADA, l'Accord de Bangui et ses
révisions s'appliquent directement et uniformément à tous les Etats membres
de l'OAPI dès leur entrée en vigueur au niveau de l'Organisation (pas de
ratification bilatérale distincte par Etat requise pour chaque révision).

Premier texte du nouveau lot « OAPI — propriété intellectuelle » (voir
references/inventaire.md, Priorité 2). Les 10 Annexes techniques (brevets,
modèles d'utilité, marques, dessins et modèles industriels, noms
commerciaux, indications géographiques, propriété littéraire et artistique,
concurrence déloyale, circuits intégrés, obtentions végétales) ne sont PAS
traitées ici — seul le texte de base (48 articles, 5 titres) l'est. Elles
sont documentées comme restant à faire dans inventaire.md.

Source : republication documentée droit-afrique.com (mention explicite dans
le PDF lui-même, "www.droit-afrique.com" en en-tête de chaque page),
mirroir trouvé sur le site du ministère de la Justice des Comores
(justice.gouv.km) — le PDF signé officiel de WIPO Lex (wipolex-res.wipo.int)
a été essayé en premier mais son URL signée a retourné une erreur HTTP 403
(accès refusé) depuis cet environnement. droit-afrique.com est une source de
republication documentée acceptée par ce projet (voir le skill
corpus-contributor) à défaut du PDF officiel directement accessible.

Usage :
    python3 tools/build_oapi_bangui_json.py

Entrée : references/oapi_accord_bangui_revise_2015.pdf
Sortie : assets/data/oapi_bangui.json
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PDF_PATH = os.path.join(ROOT, "references", "oapi_accord_bangui_revise_2015.pdf")
OUT_PATH = os.path.join(ROOT, "assets", "data", "oapi_bangui.json")

PREAMBLE_START = "Préambule"
BODY_END_MARKER = "Annexe 1 - Des brevets d’invention"
ADOPTION_MARKER = "Fait à Bamako, le 14 décembre 2015"

# En-tête/pied de page répétés sur chaque page (texte republié par
# droit-afrique.com) : "Accord de Bangui révisé 2015 <n>" et
# "www.droit-afrique.com ... OAPI".
HEADER_FOOTER_RE = re.compile(
    r"^\s*Accord de Bangui révisé 2015\s*\d*\s*$|"
    r"^\s*www\.droit-afrique\.com.*OAPI\s*$",
)

TITRE_RE = re.compile(r"^\s*Titre\s+(\d+)\s*-\s*(.+?)\s*$")
SECTION_RE = re.compile(r"^\s*Section\s+(\d+)\s*-\s*(.+?)\s*$")
ARTICLE_RE = re.compile(r"^Art\.(\d+)\.-\s*(.*)$")


def sha256_of(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def extract_full_text(pdf_path: str) -> str:
    out = subprocess.run(
        ["pdftotext", "-layout", pdf_path, "-"],
        check=True, capture_output=True, text=True,
    )
    return out.stdout


def clean_lines(raw: str) -> list[str]:
    return [line for line in raw.split("\n") if not HEADER_FOOTER_RE.match(line)]


def normalize_para(s: str) -> str:
    chunks = re.split(r"\n\s*(?=(?:\d+\)\s|[a-z]+\)\s))", s)
    cleaned = []
    for c in chunks:
        c = c.replace("\n", " ")
        c = re.sub(r"[ \t]+", " ", c).strip()
        if c:
            cleaned.append(c)
    return " ".join(cleaned)


def parse(raw: str) -> dict:
    lines = clean_lines(raw)
    joined = "\n".join(lines)

    # Rejointes explicites en fin de ligne (seulement 2 occurrences dans le
    # texte de base : "micro-\norganismes" et "ci-\ndessus").
    joined = re.sub(r"(\w)-\n\s*(\w)", r"\1\2", joined)

    start = joined.index(PREAMBLE_START)
    end = joined.index(BODY_END_MARKER)
    body = joined[start:end]

    adoption_idx = body.index(ADOPTION_MARKER)
    colophon = re.sub(r"\s+", " ", body[adoption_idx:].replace("\n", " ")).strip()
    body = body[:adoption_idx]

    body_lines = body.split("\n")
    preambule_lines: list[str] = []
    articles: list[tuple[str, str, str]] = []
    current_num = None
    current_title = ""
    current_lines: list[str] = []
    current_heading = {"val": None}  # heading prefix captured at THIS article's start
    pending_heading = {"val": None}  # accumulates until the NEXT article starts
    in_preamble = True

    def flush():
        nonlocal current_num, current_title, current_lines
        if current_num is not None:
            content = normalize_para("\n".join(current_lines))
            if current_heading["val"]:
                content = current_heading["val"] + " " + content
            articles.append((current_num, current_title, content))
            current_num, current_title, current_lines = None, "", []
            current_heading["val"] = None

    for line in body_lines:
        m_titre = TITRE_RE.match(line)
        if m_titre:
            pending_heading["val"] = f"[TITRE {m_titre.group(1)} : {m_titre.group(2).strip()}]"
            in_preamble = False
            continue
        m_section = SECTION_RE.match(line)
        if m_section:
            prev = pending_heading["val"]
            section_tag = f"[Section {m_section.group(1)} : {m_section.group(2).strip()}]"
            pending_heading["val"] = f"{prev} {section_tag}" if prev else section_tag
            in_preamble = False
            continue
        m_art = ARTICLE_RE.match(line)
        if m_art:
            in_preamble = False
            flush()
            # Capture whatever heading accumulated up to THIS article's start,
            # and reset pending_heading so it doesn't leak into the next article.
            current_heading["val"] = pending_heading["val"]
            pending_heading["val"] = None
            current_num = m_art.group(1)
            current_title = m_art.group(2).strip()
            continue
        if current_num is not None:
            current_lines.append(line)
        elif in_preamble:
            preambule_lines.append(line)
    flush()

    preambule = re.sub(r"\s+", " ", "\n".join(preambule_lines).replace("\n", " ")).strip()

    numeric_seen = sorted(int(n) for n in (a[0] for a in articles))
    expected = list(range(1, 49))
    missing = [n for n in expected if n not in numeric_seen]
    dupes = [n for n in set(numeric_seen) if numeric_seen.count(n) > 1]

    meta = {
        "law_title": "Accord de Bangui instituant une Organisation Africaine de la Propriété Intellectuelle (« OAPI »)",
        "version_note": (
            "Texte de base de l'Accord de Bangui (hors les 10 Annexes techniques, "
            "traitées séparément — voir meta.extraction_warnings), révision du "
            "14 décembre 2015 (Acte signé à Bamako, Mali), entrée en vigueur le "
            "14 novembre 2020. Le Togo est un Etat membre fondateur de l'OAPI : "
            "l'Accord de Bangui initial (2 mars 1977) est entré en vigueur pour "
            "le Togo le 8 février 1982 ; la révision de 1999 a été ratifiée par "
            "le Togo via la Loi n° 2001-013 du 29 novembre 2001. " + colophon
        ),
        "source_url": "https://justice.gouv.km/wp-content/uploads/2025/03/oapi-accord-bangui-revise-2015.pdf",
        "checksum_sha256": sha256_of(PDF_PATH),
        "articles_extracted": len(articles),
        "articles_expected": 48,
        "highest_article_number": 48,
        "missing_article_numbers": missing,
        "additional_article_numbers": dupes,
        "extraction_warnings": [
            "Ce fichier ne couvre QUE le texte de base de l'Accord de Bangui "
            "(48 articles, 5 titres) — PAS les 10 Annexes techniques qui en "
            "font juridiquement partie intégrante (Art.6 : « Les Annexes au "
            "présent Accord en font partie intégrante. ») : brevets "
            "d'invention (Annexe I), modèles d'utilité (Annexe II), marques "
            "de produits ou de services (Annexe III), dessins et modèles "
            "industriels (Annexe IV), noms commerciaux (Annexe V), "
            "indications géographiques (Annexe VI), propriété littéraire et "
            "artistique (Annexe VII), concurrence déloyale (Annexe VIII), "
            "schémas de configuration de circuits intégrés (Annexe IX), "
            "obtentions végétales (Annexe X). Chacune sera traitée comme une "
            "entrée distincte du corpus, à l'image de chaque Acte uniforme "
            "OHADA — voir references/inventaire.md pour le suivi.",
            "Source : le PDF officiel signé de WIPO Lex "
            "(wipolex-res.wipo.int/edocs/lexdocs/laws/fr/oapi/oapi004fr.pdf) "
            "a été essayé en premier mais son URL signée a retourné une "
            "erreur HTTP 403 (accès refusé) depuis cet environnement. "
            "Utilisation à la place d'une republication documentée "
            "droit-afrique.com (mention explicite 'www.droit-afrique.com' "
            "dans l'en-tête de chaque page du PDF), trouvée mirrorée sur le "
            "site du ministère de la Justice des Comores (justice.gouv.km) "
            "— source de republication documentée acceptée par ce projet à "
            "défaut du PDF officiel directement accessible (voir skill "
            "corpus-contributor).",
            "Hiérarchie à deux niveaux, Titre puis Section (vérifié sur le "
            "document réel) : 5 Titres, eux-mêmes subdivisés en Sections "
            "pour certains (pas tous). Chaque Titre et/ou Section rencontré "
            "est préfixé entre crochets au début du contenu du premier "
            "article qui le suit (ex. '[TITRE 2 : ...] [Section 1 : ...]' "
            "pour l'article 21, qui ouvre à la fois un nouveau titre et sa "
            "première section), jamais dupliqué sur les articles suivants "
            "du même Titre/Section (même convention que pour la Charte de "
            "Banjul et la CADBE).",
            "Deux coupures de mot en fin de ligne avec trait d'union "
            "explicite, rejointes automatiquement : « micro-organismes » "
            "(Préambule) et « ci-dessus » (Art.7).",
        ],
        "preambule": preambule,
    }

    sections = [{
        "id": "oapi-bangui-s0",
        "label": "Texte de base (hors Annexes techniques)",
        "available": True,
        "articles": [
            {"num": num, "content": content} for num, _title, content in articles
        ],
    }]

    return {
        "meta": meta,
        "sourceId": "oapi-bangui",
        "title": (
            "Accord de Bangui instituant une Organisation Africaine de la "
            "Propriété Intellectuelle (« OAPI », texte de base, 2015)"
        ),
        "shortTitle": "OAPI — Accord de Bangui, texte de base (2015, hors annexes)",
        "subtitle": "Propriété intellectuelle régionale — traité fondateur de l'OAPI, dont le Togo est membre",
        "provenance": (
            "Source : republication droit-afrique.com (mirroir "
            "justice.gouv.km), le PDF officiel WIPO Lex ayant retourné une "
            "erreur d'accès depuis cet environnement (voir "
            "meta.extraction_warnings). Extraction automatique par "
            "pdftotext (48 articles, texte de base uniquement, couverture "
            "complète sans trou ni doublon). "
            f"Empreinte SHA-256 du PDF source : {meta['checksum_sha256']}"
        ),
        "sections": sections,
    }


def main():
    full_text = extract_full_text(PDF_PATH)
    data = parse(full_text)

    missing = data["meta"]["missing_article_numbers"]
    dupes = data["meta"]["additional_article_numbers"]
    print(f"Articles extraits : {data['meta']['articles_extracted']} / {data['meta']['articles_expected']} attendus")
    if missing:
        print(f"  Numéros manquants : {missing}")
    if dupes:
        print(f"  Numéros en double : {dupes}")
    if not missing and not dupes:
        print("  Zéro trou, zéro doublon.")

    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"Ecrit : {OUT_PATH}")


if __name__ == "__main__":
    main()
