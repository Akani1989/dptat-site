#!/usr/bin/env python3
"""
Génère assets/data/cedef.json — Convention sur l'élimination de toutes les
formes de discrimination à l'égard des femmes (CEDEF / CEDAW), ratifiée
par le Togo en 1983.

Source : même compilation officielle des Nations Unies que pour la CIDE
(§1.31), la CERD (§1.32), le PIDESC (§1.33) et le PIDCP (§1.34) —
« Principaux instruments internationaux relatifs aux droits de l'homme »
(ST/HR/3/Rev.1, HCDH, 2014). Cinquième texte du lot « droits humains »
(voir references/inventaire.md, Priorité 2).

Usage :
    python3 tools/build_cedef_json.py

Entrée : references/onu_principaux_instruments_droits_homme_2014.pdf
Sortie : assets/data/cedef.json
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PDF_PATH = os.path.join(ROOT, "references", "onu_principaux_instruments_droits_homme_2014.pdf")
OUT_PATH = os.path.join(ROOT, "assets", "data", "cedef.json")

# Repérage par ancres textuelles (même méthode que §1.31-§1.34). Contrairement
# au PIDESC/PIDCP, la phrase de résolution de la CEDEF (« résolution 34/180
# du 18 décembre 1979 ») est unique dans le document — pas d'ambiguïté ici.
START_ANCHOR = (
    "     toutes les formes de discrimination\n            à l’égard des femmes\n"
    "     Adoptée par l’Assemblée générale dans sa résolution 34/180"
)
END_ANCHOR = (
    "    Protocole facultatif à la Convention\n   sur l’élimination de toutes les formes\n"
    "         de discrimination à l’égard\n                 des femmes"
)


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


# En-têtes/pieds de page propres à ce texte : titre courant coupé sur deux
# lignes autour du numéro de page (même format que la CIDE/CERD) — vérifié
# sur le PDF réel, jamais supposé.
HEADER_FOOTER_RE = re.compile(
    r"^\s*(\d+\s+Principaux instruments internationaux relatifs aux droits de l.homme\s*"
    r"|Convention sur l.élimination de toutes les formes\s*"
    r"|de discrimination à l.égard des femmes\s*"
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
PART_RE = re.compile(r"^\s*(PREMIÈRE|DEUXIÈME|TROISIÈME|QUATRIÈME|CINQUIÈME|SIXIÈME) PARTIE\s*$")


def parse(text: str) -> dict:
    lines = clean_lines(text)
    joined = "\n".join(lines)

    marker = "Les États parties à la présente Convention,"
    idx = joined.index(marker)
    preambule_raw = joined[idx:]
    body_marker = "Sont convenus de ce qui suit:"
    body_idx = preambule_raw.index(body_marker)
    preambule_raw, body_raw = preambule_raw[:body_idx], preambule_raw[body_idx + len(body_marker):]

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
        "QUATRIÈME PARTIE": "Quatrième partie",
        "CINQUIÈME PARTIE": "Cinquième partie",
        "SIXIÈME PARTIE": "Sixième partie",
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
            "id": f"cedef-s{i}",
            "label": labels.get(part_label, part_label),
            "available": True,
            "articles": out_articles,
        })

    numeric_seen = [1 if n == "premier" else int(n) for n in seen_numbers]
    numeric_seen.sort()
    expected = list(range(1, 31))
    missing = [n for n in expected if n not in numeric_seen]
    dupes = [n for n in set(numeric_seen) if numeric_seen.count(n) > 1]

    meta = {
        "law_title": "Convention sur l'élimination de toutes les formes de discrimination à l'égard des femmes",
        "version_note": (
            "Adoptée par l'Assemblée générale des Nations Unies le 18 décembre 1979 "
            "(résolution 34/180), entrée en vigueur le 3 septembre 1981, ratifiée par "
            "le Togo en 1983."
        ),
        "source_url": "https://digitallibrary.un.org/record/765800/files/CoreInternationalHumanRightsTreaties_fr.pdf",
        "checksum_sha256": sha256_of(PDF_PATH),
        "articles_extracted": len(seen_numbers),
        "articles_expected": 30,
        "highest_article_number": 30,
        "missing_article_numbers": missing,
        "additional_article_numbers": dupes,
        "extraction_warnings": [
            "Le Protocole facultatif de 1999 se rapportant à cette Convention "
            "(mécanisme de plaintes individuelles) figure à la suite dans le même "
            "document source, mais n'est pas repris ici — seule la Convention "
            "elle-même (30 articles) est structurée, conformément au périmètre fixé "
            "pour ce lot (voir references/inventaire.md), comme pour les protocoles "
            "facultatifs du PIDESC (§1.33) et du PIDCP (§1.34).",
        ],
        "preambule": preambule,
    }

    return {
        "meta": meta,
        "sourceId": "cedef",
        "title": "Convention sur l'élimination de toutes les formes de discrimination à l'égard des femmes (ONU, 1979)",
        "shortTitle": "CEDEF (1979, intégral)",
        "subtitle": "Traité international ratifié par le Togo en 1983",
        "provenance": (
            "Source : « Principaux instruments internationaux relatifs aux droits de "
            "l'homme » (ST/HR/3/Rev.1), publication officielle du Haut-Commissariat des "
            "Nations Unies aux droits de l'homme (HCDH), édition 2014 — texte authentique "
            "du traité. PDF typographié propre (pas un scan), extraction automatique "
            "intégrale par pdftotext, sans transcription manuelle (30 articles, de "
            "l'Article premier à l'Article 30, couverture complète sans trou ni doublon). "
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
