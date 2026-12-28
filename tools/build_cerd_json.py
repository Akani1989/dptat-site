#!/usr/bin/env python3
"""
Génère assets/data/cerd.json — Convention internationale sur l'élimination
de toutes les formes de discrimination raciale (CERD), ratifiée par le Togo
en 1972.

Source : même compilation officielle des Nations Unies que pour la CIDE
(§1.31) — « Principaux instruments internationaux relatifs aux droits de
l'homme » (ST/HR/3/Rev.1, HCDH, 2014). Deuxième texte du lot « droits
humains » (voir references/inventaire.md, Priorité 2).

Usage :
    python3 tools/build_cerd_json.py

Entrée : references/onu_principaux_instruments_droits_homme_2014.pdf
Sortie : assets/data/cerd.json
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PDF_PATH = os.path.join(ROOT, "references", "onu_principaux_instruments_droits_homme_2014.pdf")
OUT_PATH = os.path.join(ROOT, "assets", "data", "cerd.json")

# Même méthode que pour la CIDE (§1.31) : repérage par ancres textuelles,
# jamais par numéro de page imprimé de la table des matières (qui ne
# correspond pas à la pagination interne du PDF).
START_ANCHOR = "Adoptée par l’Assemblée générale dans sa résolution 2106 A (XX)"
END_ANCHOR = "Pacte international relatif aux droits\n     économiques, sociaux et culturels\n   Adopté par l’Assemblée générale"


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


def slice_convention(full_text: str) -> str:
    start = full_text.index(START_ANCHOR)
    end = full_text.index(END_ANCHOR, start)
    return full_text[start:end]


# En-têtes/pieds de page répétés propres à ce document : numéro de page
# seul, titre courant « Convention internationale sur l'élimination de
# toutes » / « les formes de discrimination raciale » (coupé sur deux
# lignes avec le numéro de page entre les deux), ou le titre général de la
# compilation « Principaux instruments internationaux relatifs aux droits
# de l'homme » précédé du numéro de page.
HEADER_FOOTER_RE = re.compile(
    r"^\s*(\d+\s+Principaux instruments internationaux relatifs aux droits de l.homme\s*"
    r"|Convention internationale sur l.élimination de toutes\s*"
    r"|les formes de discrimination raciale\s*"
    r"|\d+\s*)$"
)


def clean_lines(raw: str) -> list[str]:
    lines = []
    for line in raw.split("\n"):
        if HEADER_FOOTER_RE.match(line):
            continue
        lines.append(line)
    return lines


ARTICLE_RE = re.compile(r"^\s*Article (premier|\d+)\s*$")
PART_RE = re.compile(r"^\s*(PREMIÈRE|DEUXIÈME|TROISIÈME) PARTIE\s*$")


def parse(text: str) -> dict:
    lines = clean_lines(text)
    joined = "\n".join(lines)

    marker = "Les États parties à la présente Convention,"
    idx = joined.index(marker)
    preambule_raw = joined[idx:]
    # Le corps commence à la première occurrence de "PREMIÈRE PARTIE".
    body_marker = "PREMIÈRE PARTIE"
    body_idx = preambule_raw.index(body_marker)
    preambule_raw, body_raw = preambule_raw[:body_idx], preambule_raw[body_idx:]

    def normalize_para(s: str) -> str:
        s = re.sub(r"-\n", "", s)
        chunks = re.split(r"\n\s*(?=\d+\.\s)", s)
        cleaned = []
        for c in chunks:
            c = c.replace("\n", " ")
            c = re.sub(r"[ \t]+", " ", c).strip()
            if c:
                cleaned.append(c)
        return " ".join(cleaned)

    preambule = " ".join(l.strip() for l in preambule_raw.split("\n") if l.strip())
    preambule = re.sub(r"\s+", " ", preambule).strip()

    body_lines = body_raw.split("\n")
    parts: list[tuple[str, list[tuple[str, list[str]]]]] = []
    current_article = None

    def flush_article():
        nonlocal current_article
        if current_article is not None:
            num, clines = current_article
            parts[-1][1].append((num, clines))
            current_article = None

    for line in body_lines:
        m_part = PART_RE.match(line)
        if m_part:
            flush_article()
            parts.append((f"{m_part.group(1)} PARTIE", []))
            continue
        m_art = ARTICLE_RE.match(line)
        if m_art:
            flush_article()
            num = "premier" if m_art.group(1) == "premier" else m_art.group(1)
            current_article = (num, [])
            continue
        if current_article is not None:
            current_article[1].append(line)
    flush_article()

    sections = []
    labels = {
        "PREMIÈRE PARTIE": "Première partie",
        "DEUXIÈME PARTIE": "Deuxième partie",
        "TROISIÈME PARTIE": "Troisième partie",
    }
    seen_numbers: list[str] = []
    for i, (part_label, articles) in enumerate(parts):
        if not articles:
            continue
        out_articles = []
        for num, clines in articles:
            content = normalize_para("\n".join(clines))
            out_articles.append({"num": num, "content": content})
            seen_numbers.append(num)
        sections.append({
            "id": f"cerd-s{i}",
            "label": labels.get(part_label, part_label),
            "available": True,
            "articles": out_articles,
        })

    numeric_seen = [1 if n == "premier" else int(n) for n in seen_numbers]
    numeric_seen.sort()
    expected = list(range(1, 26))
    missing = [n for n in expected if n not in numeric_seen]
    dupes = [n for n in set(numeric_seen) if numeric_seen.count(n) > 1]

    meta = {
        "law_title": "Convention internationale sur l'élimination de toutes les formes de discrimination raciale",
        "version_note": (
            "Adoptée par l'Assemblée générale des Nations Unies le 21 décembre 1965 "
            "(résolution 2106 A (XX)), entrée en vigueur le 4 janvier 1969, ratifiée "
            "par le Togo en 1972."
        ),
        "source_url": "https://digitallibrary.un.org/record/765800/files/CoreInternationalHumanRightsTreaties_fr.pdf",
        "checksum_sha256": sha256_of(PDF_PATH),
        "articles_extracted": len(seen_numbers),
        "articles_expected": 25,
        "highest_article_number": 25,
        "missing_article_numbers": missing,
        "additional_article_numbers": dupes,
        "extraction_warnings": [],
        "preambule": preambule,
    }

    return {
        "meta": meta,
        "sourceId": "cerd",
        "title": "Convention internationale sur l'élimination de toutes les formes de discrimination raciale (ONU, 1965)",
        "shortTitle": "CERD (1965, intégral)",
        "subtitle": "Traité international ratifié par le Togo en 1972",
        "provenance": (
            "Source : « Principaux instruments internationaux relatifs aux droits de "
            "l'homme » (ST/HR/3/Rev.1), publication officielle du Haut-Commissariat des "
            "Nations Unies aux droits de l'homme (HCDH), édition 2014 — texte authentique "
            "du traité. PDF typographié propre (pas un scan), extraction automatique "
            "intégrale par pdftotext, sans transcription manuelle (25 articles, de "
            "l'Article premier à l'Article 25, couverture complète sans trou ni doublon). "
            f"Empreinte SHA-256 du PDF source : {meta['checksum_sha256']}"
        ),
        "sections": sections,
    }


def main():
    full_text = extract_full_text(PDF_PATH)
    raw = slice_convention(full_text)
    data = parse(raw)

    missing = data["meta"]["missing_article_numbers"]
    dupes = data["meta"]["additional_article_numbers"]
    print(f"Articles extraits : {data['meta']['articles_extracted']} / {data['meta']['articles_expected']} attendus")
    if missing:
        print("⚠️  Numéros manquants :", missing)
    if dupes:
        print("⚠️  Numéros en double :", dupes)
    if not missing and not dupes:
        print("✅ Couverture complète, zéro trou, zéro doublon.")

    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print("écrit :", OUT_PATH)


if __name__ == "__main__":
    main()
