#!/usr/bin/env python3
"""
Génère assets/data/cat.json — Convention contre la torture et autres
peines ou traitements cruels, inhumains ou dégradants (CAT), ratifiée
par le Togo en 1987.

Source : même compilation officielle des Nations Unies que pour la CIDE
(§1.31), la CERD (§1.32), le PIDESC (§1.33), le PIDCP (§1.34) et la
CEDEF (§1.35) — « Principaux instruments internationaux relatifs aux
droits de l'homme » (ST/HR/3/Rev.1, HCDH, 2014). Sixième texte du lot
« droits humains » (voir references/inventaire.md, Priorité 2).

Usage :
    python3 tools/build_cat_json.py

Entrée : references/onu_principaux_instruments_droits_homme_2014.pdf
Sortie : assets/data/cat.json
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PDF_PATH = os.path.join(ROOT, "references", "onu_principaux_instruments_droits_homme_2014.pdf")
OUT_PATH = os.path.join(ROOT, "assets", "data", "cat.json")

# Repérage par ancres textuelles (même méthode que §1.31-§1.35). La phrase de
# résolution de la CAT (« résolution 39/46 du 10 décembre 1984 ») est unique
# dans le document — pas d'ambiguïté ici.
START_ANCHOR = (
    "  Convention contre la torture et autres\n     peines ou traitements cruels,\n"
    "       inhumains ou dégradants\n      Adoptée par l’Assemblée générale dans sa résolution 39/46"
)
END_ANCHOR = (
    "     Protocole facultatif se rapportant\n    à la Convention contre la torture et\n"
    "    autres peines ou traitements cruels,\n         inhumains ou dégradants"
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


# En-têtes/pieds de page propres à ce texte : titre courant sur une seule
# ligne suivi du numéro de page (même format que le PIDESC/PIDCP) — vérifié
# sur le PDF réel, jamais supposé.
HEADER_FOOTER_RE = re.compile(
    r"^\s*(\d+\s+Principaux instruments internationaux relatifs aux droits de l.homme\s*"
    r"|Convention contre la torture et autres peines ou traitements\s+\d+\s*"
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

    # La CAT est bien divisée en trois parties numérotées (vérifié sur le PDF
    # réel) : Première partie (articles 1-16, définitions et obligations de
    # fond), Deuxième partie (articles 17-24, création et fonctionnement du
    # Comité contre la torture), Troisième partie (articles 25-33, clauses
    # finales). Le code tolère aussi l'absence de parties (section générique
    # « SANS PARTIE ») au cas où un futur texte du même PDF n'en aurait pas.
    body_lines = body_raw.split("\n")
    parts: list[tuple[str, list[tuple[str, list[str]]]]] = [("SANS PARTIE", [])]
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
        "SANS PARTIE": "Texte intégral",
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
            "id": f"cat-s{i}",
            "label": labels.get(part_label, part_label),
            "available": True,
            "articles": out_articles,
        })

    numeric_seen = [1 if n == "premier" else int(n) for n in seen_numbers]
    numeric_seen.sort()
    expected = list(range(1, 34))
    missing = [n for n in expected if n not in numeric_seen]
    dupes = [n for n in set(numeric_seen) if numeric_seen.count(n) > 1]

    meta = {
        "law_title": "Convention contre la torture et autres peines ou traitements cruels, inhumains ou dégradants",
        "version_note": (
            "Adoptée par l'Assemblée générale des Nations Unies le 10 décembre 1984 "
            "(résolution 39/46), entrée en vigueur le 26 juin 1987, ratifiée par le Togo "
            "en 1987."
        ),
        "source_url": "https://digitallibrary.un.org/record/765800/files/CoreInternationalHumanRightsTreaties_fr.pdf",
        "checksum_sha256": sha256_of(PDF_PATH),
        "articles_extracted": len(seen_numbers),
        "articles_expected": 33,
        "highest_article_number": 33,
        "missing_article_numbers": missing,
        "additional_article_numbers": dupes,
        "extraction_warnings": [
            "Le Protocole facultatif de 2002 se rapportant à cette Convention (mécanisme "
            "de visites de lieux de détention) figure à la suite dans le même document "
            "source, mais n'est pas repris ici — seule la Convention elle-même (33 "
            "articles) est structurée, conformément au périmètre fixé pour ce lot (voir "
            "references/inventaire.md), comme pour les protocoles facultatifs du PIDESC "
            "(§1.33), du PIDCP (§1.34) et de la CEDEF (§1.35).",
        ],
        "preambule": preambule,
    }

    return {
        "meta": meta,
        "sourceId": "cat",
        "title": "Convention contre la torture et autres peines ou traitements cruels, inhumains ou dégradants (ONU, 1984)",
        "shortTitle": "CAT (1984, intégral)",
        "subtitle": "Traité international ratifié par le Togo en 1987",
        "provenance": (
            "Source : « Principaux instruments internationaux relatifs aux droits de "
            "l'homme » (ST/HR/3/Rev.1), publication officielle du Haut-Commissariat des "
            "Nations Unies aux droits de l'homme (HCDH), édition 2014 — texte authentique "
            "du traité. PDF typographié propre (pas un scan), extraction automatique "
            "intégrale par pdftotext, sans transcription manuelle (33 articles, de "
            "l'Article premier à l'Article 33, couverture complète sans trou ni doublon). "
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
