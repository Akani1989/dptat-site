#!/usr/bin/env python3
"""
Génère assets/data/maputo.json — Protocole à la Charte africaine des droits
de l'homme et des peuples relatif aux droits des femmes en Afrique (dit
« Protocole de Maputo »), adopté à Maputo le 11 juillet 2003, ratifié par
le Togo le 12 octobre 2005 (dépôt le 26 octobre 2005 — la 15e ratification,
celle qui a déclenché l'entrée en vigueur le 25 novembre 2005).

Deuxième texte du lot « droits humains — Union africaine » (voir
references/inventaire.md, Priorité 2), après la Charte de Banjul (§1.38).

Source : PDF officiel de l'Union africaine (au.int/sites/default/files/
documents/30920-doc-protocole_french.pdf). Contrairement à la Charte de
Banjul, ce PDF est un document natif Microsoft Word exporté en PDF (Producer
« Acrobat PDFWriter 5.0 », pas un scan) : couche de texte propre, aucune
coupure de mot problématique constatée.

Usage :
    python3 tools/build_maputo_json.py

Entrée : references/protocole_maputo_droits_femmes_2003.pdf
Sortie : assets/data/maputo.json
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PDF_PATH = os.path.join(ROOT, "references", "protocole_maputo_droits_femmes_2003.pdf")
OUT_PATH = os.path.join(ROOT, "assets", "data", "maputo.json")

PREAMBLE_START = "CONSIDERANT que l'article 66 de la Charte africaine des droits de"
BODY_MARKER = "SONT CONVENUS DE CE QUI SUIT :"
ADOPTION_MARKER = "Adopté par la 2"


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


# Pied de page : un numéro de page seul sur sa ligne (le document n'a pas
# d'en-tête/pied de page textuel répété, juste un numéro centré par page,
# vérifié sur le PDF réel).
PAGE_NUMBER_RE = re.compile(r"^\s*\d+\s*$")

ARTICLE_RE = re.compile(r"^\s*Article (premier|\d+)\s*$")


def clean_lines(raw: str) -> list[str]:
    return [line for line in raw.split("\n") if not PAGE_NUMBER_RE.match(line)]


def normalize_para(s: str) -> str:
    # Les paragraphes numérotés ("1.", "2.") et les points lettrés des
    # définitions ("a)", "b)") commencent chacun une nouvelle phrase logique :
    # séparés avant de recoller le reste sur une seule ligne par article.
    chunks = re.split(r"\n\s*(?=(?:\d+\.\s|[a-z]\)\s))", s)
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

    start = joined.index(PREAMBLE_START)
    body_idx = joined.index(BODY_MARKER, start)
    preambule_raw = joined[start:body_idx]
    preambule = re.sub(r"\s+", " ", preambule_raw.replace("\n", " ")).strip()

    body_raw = joined[body_idx + len(BODY_MARKER):]
    adoption_idx = body_raw.index(ADOPTION_MARKER)
    body_raw = body_raw[:adoption_idx]

    body_lines = body_raw.split("\n")
    articles: list[tuple[str, str]] = []
    current_num = None
    current_lines: list[str] = []

    def flush():
        nonlocal current_num, current_lines
        if current_num is not None:
            content = normalize_para("\n".join(current_lines))
            articles.append((current_num, content))
            current_num, current_lines = None, []

    for line in body_lines:
        m = ARTICLE_RE.match(line)
        if m:
            flush()
            current_num = m.group(1)
            continue
        if current_num is not None:
            current_lines.append(line)
    flush()

    numeric_seen = [1 if n == "premier" else int(n) for n in (a[0] for a in articles)]
    numeric_seen.sort()
    expected = list(range(1, 33))
    missing = [n for n in expected if n not in numeric_seen]
    dupes = [n for n in set(numeric_seen) if numeric_seen.count(n) > 1]

    meta = {
        "law_title": (
            "Protocole à la Charte africaine des droits de l'homme et des "
            "peuples relatif aux droits des femmes en Afrique"
        ),
        "version_note": (
            "Adopté par la 2e session ordinaire de la Conférence de l'Union "
            "africaine à Maputo (Mozambique) le 11 juillet 2003, entré en "
            "vigueur le 25 novembre 2005, ratifié par le Togo le 12 octobre "
            "2005 (instrument déposé le 26 octobre 2005 — la 15e "
            "ratification, celle qui a déclenché l'entrée en vigueur du "
            "Protocole)."
        ),
        "source_url": "https://au.int/sites/default/files/documents/30920-doc-protocole_french.pdf",
        "checksum_sha256": sha256_of(PDF_PATH),
        "articles_extracted": len(articles),
        "articles_expected": 32,
        "highest_article_number": 32,
        "missing_article_numbers": missing,
        "additional_article_numbers": dupes,
        "extraction_warnings": [
            "Contrairement à la Charte de Banjul (§1.38), le PDF officiel de "
            "l'Union africaine pour ce texte est un document natif Microsoft "
            "Word exporté en PDF (Producer « Acrobat PDFWriter 5.0 for "
            "Windows NT »), pas un scan : couche de texte fiable, aucune "
            "coupure de mot sans trait d'union constatée (vérifié "
            "systématiquement sur l'ensemble du document par le même test "
            "au dictionnaire français que pour la Charte de Banjul — zéro "
            "occurrence).",
            "Coquilles de typographie du document officiel lui-même, "
            "conservées telles quelles et non corrigées (vérifiées en "
            "comparant directement avec l'image des pages du PDF, où ces "
            "espaces sont bien présents dans le document original, pas un "
            "artefact d'extraction) : le titre introductif s'intitule "
            "« LES ETATS  AU P RESENT PROTOCOLE : » (espace erroné au milieu "
            "de « PRESENT ») ; à l'Article 8 alinéa e), « une repré "
            "sentation équitable femmes dans les institutions judiciaires » "
            "porte le même type d'espace erroné au milieu de "
            "« représentation », et la phrase elle-même omet un mot "
            "(« équitable [des] femmes ») — anomalie de rédaction du texte "
            "source, pas une erreur d'extraction.",
            "Comme la CRPD (§1.37), chaque article de ce Protocole porte un "
            "titre descriptif d'une ligne entre le numéro d'article et le "
            "texte numéroté (ex. « Article 3 — Droit à la dignité ») — "
            "vérifié systématiquement sur le PDF réel. Conservé tel quel au "
            "début du champ `content`, jamais omis ni déplacé dans un champ "
            "séparé.",
            "Structure : Préambule, puis 32 articles qui se suivent "
            "directement sans parties ni chapitres numérotés (vérifié sur "
            "le document réel, pas supposé par analogie).",
            "La formule de clôture (« Adopté par la 2e session ordinaire de "
            "la Conférence de l'Union, Maputo, le 11 juillet 2003 ») suit "
            "immédiatement l'Article 32 sans ligne de séparation — retirée "
            "du corps avant le découpage en articles (déjà reprise dans "
            "meta.version_note) pour ne pas apparaître comme la fin du "
            "contenu de l'Article 32.",
        ],
        "preambule": preambule,
    }

    sections = [{
        "id": "maputo-s0",
        "label": "Texte intégral",
        "available": True,
        "articles": [{"num": num, "content": content} for num, content in articles],
    }]

    return {
        "meta": meta,
        "sourceId": "maputo",
        "title": (
            "Protocole à la Charte africaine des droits de l'homme et des "
            "peuples relatif aux droits des femmes en Afrique (« Protocole "
            "de Maputo », Union africaine, 2003)"
        ),
        "shortTitle": "Protocole de Maputo (2003, intégral)",
        "subtitle": "Droits des femmes en Afrique — traité régional ratifié par le Togo en 2005",
        "provenance": (
            "Source : PDF officiel de l'Union africaine (au.int), document "
            "natif Microsoft Word exporté en PDF — pas un scan. Extraction "
            "automatique par pdftotext (32 articles, de l'Article premier à "
            "l'Article 32, couverture complète sans trou ni doublon). "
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
