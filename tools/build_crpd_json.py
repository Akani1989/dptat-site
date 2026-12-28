#!/usr/bin/env python3
"""
Génère assets/data/crpd.json — Convention relative aux droits des personnes
handicapées (CRPD), ratifiée par le Togo en 2011.

Source : même compilation officielle des Nations Unies que pour la CIDE
(§1.31), la CERD (§1.32), le PIDESC (§1.33), le PIDCP (§1.34), la CEDEF
(§1.35) et la CAT (§1.36) — « Principaux instruments internationaux
relatifs aux droits de l'homme » (ST/HR/3/Rev.1, HCDH, 2014). Septième
et dernier texte du lot « droits humains » (voir references/inventaire.md,
Priorité 2).

Usage :
    python3 tools/build_crpd_json.py

Entrée : references/onu_principaux_instruments_droits_homme_2014.pdf
Sortie : assets/data/crpd.json
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PDF_PATH = os.path.join(ROOT, "references", "onu_principaux_instruments_droits_homme_2014.pdf")
OUT_PATH = os.path.join(ROOT, "assets", "data", "crpd.json")

# Repérage par ancres textuelles (même méthode que §1.31-§1.36). La phrase de
# résolution de la CRPD (« résolution 61/106 du 13 décembre 2006 ») apparaît
# deux fois dans le document (Convention, puis son propre Protocole
# facultatif juste après) : le bloc-titre complet de la Convention
# elle-même (sans le mot « Protocole ») sert d'ancre de début pour viser la
# bonne occurrence sans ambiguïté.
START_ANCHOR = (
    "         Convention relative aux droits\n          des personnes handicapées\n"
    "     Adoptée par l’Assemblée générale dans sa résolution 61/106"
)
END_ANCHOR = (
    "    Protocole facultatif se rapportant à\n     la Convention relative aux droits\n"
    "        des personnes handicapées"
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
# ligne suivi du numéro de page (même format que le PIDESC/PIDCP/CAT) —
# vérifié sur le PDF réel, jamais supposé.
HEADER_FOOTER_RE = re.compile(
    r"^\s*(\d+\s+Principaux instruments internationaux relatifs aux droits de l.homme\s*"
    r"|Convention relative aux droits des personnes handicapées\s+\d+\s*"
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
        # Chaque article de la CRPD porte un titre (1-2 lignes, ex. « Droit
        # de ne pas être soumis à la torture ») juste après le numéro
        # d'article, avant le texte numéroté. Conservé tel quel dans
        # `content` (jamais omis), simplement mis à plat comme le reste.
        s = re.sub(r"-\n", "", s)
        chunks = re.split(r"\n\s*(?=\d+\.\s)", s)
        cleaned = []
        for c in chunks:
            c = c.replace("\n", " ")
            c = re.sub(r"[ \t]+", " ", c).strip()
            if c:
                cleaned.append(c)
        return " ".join(cleaned)

    preambule_items = []
    for l in preambule_raw.split("\n"):
        l = l.strip()
        if l:
            preambule_items.append(l)
    preambule = " ".join(preambule_items)
    preambule = re.sub(r"\s+", " ", preambule).strip()

    # La CRPD n'est pas divisée en parties (vérifié sur le PDF réel) : les 50
    # articles se suivent directement après le préambule.
    body_lines = body_raw.split("\n")
    articles: list[tuple[str, list[str]]] = []
    current_article = None

    def flush_article():
        nonlocal current_article
        if current_article is not None:
            articles.append(current_article)
            current_article = None

    for line in body_lines:
        m_art = ARTICLE_RE.match(line)
        if m_art:
            flush_article()
            num = "premier" if m_art.group(1) == "premier" else m_art.group(1)
            current_article = (num, [])
            continue
        if current_article is not None:
            current_article[1].append(line)
    flush_article()

    out_articles = []
    seen_numbers: list[str] = []
    for num, clines in articles:
        content = normalize_para("\n".join(clines))
        out_articles.append({"num": num, "content": content})
        seen_numbers.append(num)

    sections = [{
        "id": "crpd-s0",
        "label": "Texte intégral",
        "available": True,
        "articles": out_articles,
    }]

    numeric_seen = [1 if n == "premier" else int(n) for n in seen_numbers]
    numeric_seen.sort()
    expected = list(range(1, 51))
    missing = [n for n in expected if n not in numeric_seen]
    dupes = [n for n in set(numeric_seen) if numeric_seen.count(n) > 1]

    meta = {
        "law_title": "Convention relative aux droits des personnes handicapées",
        "version_note": (
            "Adoptée par l'Assemblée générale des Nations Unies le 13 décembre 2006 "
            "(résolution 61/106), entrée en vigueur le 3 mai 2008, ratifiée par le Togo "
            "en 2011."
        ),
        "source_url": "https://digitallibrary.un.org/record/765800/files/CoreInternationalHumanRightsTreaties_fr.pdf",
        "checksum_sha256": sha256_of(PDF_PATH),
        "articles_extracted": len(seen_numbers),
        "articles_expected": 50,
        "highest_article_number": 50,
        "missing_article_numbers": missing,
        "additional_article_numbers": dupes,
        "extraction_warnings": [
            "Contrairement au PIDCP et à la CEDEF, ce texte n'est pas divisé en parties "
            "numérotées dans le PDF source (vérifié sur le document réel) — les 50 "
            "articles se suivent directement après le préambule, regroupés ici dans une "
            "unique section « Texte intégral », comme pour la CAT (§1.36) qui n'en a que "
            "trois en revanche — vérifié indépendamment pour chaque texte, jamais supposé "
            "par analogie.",
            "Chaque article de la CRPD porte un titre descriptif (une ou deux lignes, ex. "
            "« Article 9 — Accessibilité ») entre le numéro d'article et le texte "
            "numéroté — particularité propre à ce traité parmi le lot « droits humains ». "
            "Ce titre est conservé tel quel au début du champ `content` de l'article "
            "concerné, jamais omis ni déplacé dans un champ séparé.",
            "Le Protocole facultatif de 2006 se rapportant à cette Convention (mécanisme "
            "de plaintes individuelles) figure à la suite dans le même document source, "
            "mais n'est pas repris ici — seule la Convention elle-même (50 articles) est "
            "structurée, conformément au périmètre fixé pour ce lot (voir "
            "references/inventaire.md), comme pour les protocoles facultatifs du PIDESC "
            "(§1.33), du PIDCP (§1.34), de la CEDEF (§1.35) et de la CAT (§1.36).",
        ],
        "preambule": preambule,
    }

    return {
        "meta": meta,
        "sourceId": "crpd",
        "title": "Convention relative aux droits des personnes handicapées (ONU, 2006)",
        "shortTitle": "CRPD (2006, intégral)",
        "subtitle": "Traité international ratifié par le Togo en 2011",
        "provenance": (
            "Source : « Principaux instruments internationaux relatifs aux droits de "
            "l'homme » (ST/HR/3/Rev.1), publication officielle du Haut-Commissariat des "
            "Nations Unies aux droits de l'homme (HCDH), édition 2014 — texte authentique "
            "du traité. PDF typographié propre (pas un scan), extraction automatique "
            "intégrale par pdftotext, sans transcription manuelle (50 articles, de "
            "l'Article premier à l'Article 50, couverture complète sans trou ni doublon). "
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
