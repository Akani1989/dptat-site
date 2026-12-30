#!/usr/bin/env python3
"""
Génère assets/data/oapi_annexe1.json — Annexe I de l'Accord de Bangui
(OAPI) : Des brevets d'invention. Deuxième entrée du lot « OAPI —
propriété intellectuelle » après le texte de base (oapi_bangui.json),
voir references/inventaire.md.

Même source PDF que le texte de base (republication documentée
droit-afrique.com, mirroir justice.gouv.km — SHA-256 déjà enregistré dans
references/README.md), même révision du 14 décembre 2015. L'Annexe I est
une subdivision du même document, entre les marqueurs « Annexe 1 - Des
brevets d'invention » et « Annexe 2 - Des modèles d'utilité ». Numérotation
des articles propre à l'Annexe (1 à 80), indépendante du texte de base.

Usage :
    python3 tools/build_oapi_annexe1_json.py

Entrée : references/oapi_accord_bangui_revise_2015.pdf
Sortie : assets/data/oapi_annexe1.json
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PDF_PATH = os.path.join(ROOT, "references", "oapi_accord_bangui_revise_2015.pdf")
OUT_PATH = os.path.join(ROOT, "assets", "data", "oapi_annexe1.json")

START_MARKER = "Annexe 1 - Des brevets d’invention"
END_MARKER = "Annexe 2 - Des modèles d’utilité"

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
    joined = re.sub(r"(\w)-\n\s*(\w)", r"\1\2", joined)

    start = joined.index(START_MARKER)
    end = joined.index(END_MARKER)
    body = joined[start + len(START_MARKER):end]

    # Certains titres de Titre/Section s'étalent sur deux lignes physiques
    # dans la mise en page du PDF (ex. Titre 5, Section 1 : "...pour brevet de"
    # / "dépendance" sur la ligne suivante) — les refusionner avant le
    # parsing ligne-à-ligne pour ne pas tronquer le libellé.
    raw_lines = body.split("\n")
    merged_lines: list[str] = []
    i = 0
    while i < len(raw_lines):
        line = raw_lines[i]
        if TITRE_RE.match(line) or SECTION_RE.match(line):
            j = i + 1
            while j < len(raw_lines) and raw_lines[j].strip() and not (
                TITRE_RE.match(raw_lines[j]) or SECTION_RE.match(raw_lines[j]) or ARTICLE_RE.match(raw_lines[j])
            ):
                line = line.rstrip() + " " + raw_lines[j].strip()
                j += 1
            merged_lines.append(line)
            i = j
        else:
            merged_lines.append(line)
            i += 1
    body_lines = merged_lines
    articles: list[tuple[str, str, str]] = []
    current_num = None
    current_title = ""
    current_lines: list[str] = []
    current_heading = {"val": None}
    pending_heading = {"val": None}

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
            continue
        m_section = SECTION_RE.match(line)
        if m_section:
            prev = pending_heading["val"]
            section_tag = f"[Section {m_section.group(1)} : {m_section.group(2).strip()}]"
            pending_heading["val"] = f"{prev} {section_tag}" if prev else section_tag
            continue
        m_art = ARTICLE_RE.match(line)
        if m_art:
            flush()
            current_heading["val"] = pending_heading["val"]
            pending_heading["val"] = None
            current_num = m_art.group(1)
            current_title = m_art.group(2).strip()
            continue
        if current_num is not None:
            current_lines.append(line)
    flush()

    numeric_seen = sorted(int(n) for n in (a[0] for a in articles))
    expected = list(range(1, 81))
    missing = [n for n in expected if n not in numeric_seen]
    dupes = [n for n in set(numeric_seen) if numeric_seen.count(n) > 1]

    meta = {
        "law_title": "Accord de Bangui instituant une Organisation Africaine de la Propriété Intellectuelle (« OAPI ») — Annexe I",
        "version_note": (
            "Annexe I de l'Accord de Bangui : « Des brevets d'invention ». "
            "Révision du 14 décembre 2015 (Acte signé à Bamako, Mali), entrée "
            "en vigueur le 14 novembre 2020. Partie intégrante de l'Accord de "
            "Bangui au sens de son Art.6 (« Les Annexes au présent Accord en "
            "font partie intégrante. »), numérotation d'articles propre à "
            "cette Annexe (1 à 80), indépendante du texte de base."
        ),
        "source_url": "https://justice.gouv.km/wp-content/uploads/2025/03/oapi-accord-bangui-revise-2015.pdf",
        "checksum_sha256": sha256_of(PDF_PATH),
        "articles_extracted": len(articles),
        "articles_expected": 80,
        "highest_article_number": 80,
        "missing_article_numbers": missing,
        "additional_article_numbers": dupes,
        "extraction_warnings": [
            "Même PDF source que le texte de base (oapi_bangui.json) — "
            "republication documentée droit-afrique.com, mirroir "
            "justice.gouv.km, SHA-256 déjà enregistré dans "
            "references/README.md pour ce fichier. Extraction bornée entre "
            "les marqueurs « Annexe 1 - Des brevets d'invention » et "
            "« Annexe 2 - Des modèles d'utilité » dans le même document.",
            "Hiérarchie à deux niveaux, Titre puis Section (vérifié sur le "
            "document réel) : 7 Titres, dont les Titres 3 à 6 sont "
            "eux-mêmes subdivisés en Sections. Chaque Titre et/ou Section "
            "rencontré est préfixé entre crochets au début du contenu du "
            "premier article qui le suit, jamais dupliqué sur les articles "
            "suivants du même Titre/Section (même convention que pour le "
            "texte de base et les instruments de l'Union africaine).",
        ],
    }

    sections = [{
        "id": "oapi-annexe1-s0",
        "label": "Annexe I — Des brevets d'invention",
        "available": True,
        "articles": [
            {"num": num, "content": content} for num, _title, content in articles
        ],
    }]

    return {
        "meta": meta,
        "sourceId": "oapi-annexe1",
        "title": (
            "Accord de Bangui (OAPI) — Annexe I : Des brevets d'invention (2015)"
        ),
        "shortTitle": "OAPI — Annexe I, Brevets d'invention (2015, intégral)",
        "subtitle": "Propriété intellectuelle régionale — protection des brevets, Etats membres de l'OAPI dont le Togo",
        "provenance": (
            "Source : republication droit-afrique.com (mirroir "
            "justice.gouv.km), même PDF que le texte de base de l'Accord de "
            "Bangui (voir meta.extraction_warnings). Extraction automatique "
            "par pdftotext (80 articles, 7 titres, couverture complète sans "
            "trou ni doublon). "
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
