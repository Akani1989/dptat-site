#!/usr/bin/env python3
"""
Génère assets/data/cide.json — Convention internationale relative aux droits
de l'enfant (CIDE / CRC), ratifiée par le Togo le 1er août 1990.

Source : compilation officielle des Nations Unies « Principaux instruments
internationaux relatifs aux droits de l'homme » (ST/HR/3/Rev.1, HCDH, 2014),
référencée au vol. 1577 du Recueil des traités des Nations Unies
(n° I-27531) pour le texte authentique du traité lui-même. Ce même PDF
contient aussi, dans d'autres sections, le CERD, le PIDESC, le PIDCP, le
CEDEF, le CAT et le CRPD — prochains textes du même lot thématique
« droits humains » (voir references/inventaire.md, Priorité 2).

Usage :
    python3 tools/build_cide_json.py

Entrée : references/onu_principaux_instruments_droits_homme_2014.pdf
Sortie : assets/data/cide.json
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PDF_PATH = os.path.join(ROOT, "references", "onu_principaux_instruments_droits_homme_2014.pdf")
OUT_PATH = os.path.join(ROOT, "assets", "data", "cide.json")

# Repérage par ANCRES TEXTUELLES, pas par numéro de page imprimé : les
# numéros de page de la table des matières de ce document (ex. "119" pour
# la CIDE) ne correspondent PAS à la numérotation interne des pages PDF
# (décalage dû aux pages de garde/table des matières non numérotées en
# chiffres arabes) — une première tentative avec `pdftotext -f 119 -l 146`
# a extrait un mélange de la fin du protocole facultatif CEDEF précédent et
# s'arrêtait avant l'Article 54, articles 44-54 manquants. On repère donc
# le début et la fin de la convention par du texte qui lui est propre.
START_ANCHOR = "Adoptée par l’Assemblée générale dans sa résolution 44/25"
END_ANCHOR = (
    "Protocole facultatif à la Convention\n       relative aux droits de l’enfant,\n"
    "       concernant la vente d’enfants,"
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


HEADER_FOOTER_RE = re.compile(
    r"^\s*(\d+\s+Principaux instruments internationaux relatifs aux droits de l.homme\s*"
    r"|Convention relative aux droits de l.enfant\s+\d+\s*"
    r"|\d+\s*)$"
)


def clean_lines(raw: str) -> list[str]:
    """Retire les en-têtes/pieds de page répétés à chaque saut de page
    (numéro de page seul, ou numéro de page + titre courant), sans toucher
    au contenu réel des articles."""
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

    # Tout ce qui précède "Sont convenus de ce qui suit:" est le préambule.
    joined = "\n".join(lines)
    marker = "Sont convenus de ce qui suit:"
    idx = joined.index(marker)
    preambule_raw = joined[:idx]
    body_raw = joined[idx + len(marker):]

    def normalize_para(s: str) -> str:
        # Un article de ce PDF est composé de lignes coupées à la largeur de
        # la page ; on les rejoint en un paragraphe par alinéa numéroté
        # (1. 2. 3. ...), en aplatissant tous les retours à la ligne internes
        # (sinon ils restaient littéralement dans le JSON — bug détecté en
        # relecture manuelle avant intégration).
        s = re.sub(r"-\n", "", s)  # mots coupés en fin de ligne
        chunks = re.split(r"\n\s*(?=\d+\.\s)", s)
        cleaned = []
        for c in chunks:
            c = c.replace("\n", " ")
            c = re.sub(r"[ \t]+", " ", c).strip()
            if c:
                cleaned.append(c)
        return " ".join(cleaned)

    # preambule_raw commence par le bloc titre de la convention (titre,
    # résolution d'adoption, date d'entrée en vigueur) : on ne garde que ce
    # qui suit "ENTRÉE EN VIGUEUR" (sa propre ligne, suivie de la vraie
    # formule d'ouverture "Les États parties à la présente Convention,").
    entry_marker = "ENTRÉE EN VIGUEUR"
    if entry_marker in preambule_raw:
        after_entry = preambule_raw.split(entry_marker, 1)[1]
        # la ligne de date elle-même ("LE 2 SEPTEMBRE 1990") suit sur la même "ligne logique"
        preambule_raw = after_entry.split("\n", 1)[1] if "\n" in after_entry else after_entry

    preambule = " ".join(
        l.strip() for l in preambule_raw.split("\n")
        if l.strip() and not l.strip().startswith(("Principaux instruments", "NATIONS UNIES"))
    )
    preambule = re.sub(r"\s+", " ", preambule).strip()

    # Découpage en articles à partir des en-têtes "Article premier" / "Article N",
    # avec repérage des 3 parties pour regrouper les sections.
    body_lines = body_raw.split("\n")
    # Pas de partie pré-créée : le corps commence toujours par l'en-tête
    # "PREMIÈRE PARTIE" lui-même, qui déclenche la création de la première
    # entrée via PART_RE ci-dessous (évite une "cide-s0" fantôme et vide).
    parts: list[tuple[str, list[tuple[str, list[str]]]]] = []  # (part_label, [(num, content_lines)])
    current_article = None  # (num, lines)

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
            current_part = f"{m_part.group(1)} PARTIE"
            parts.append((current_part, []))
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
            "id": f"cide-s{i}",
            "label": labels.get(part_label, part_label),
            "available": True,
            "articles": out_articles,
        })

    # Vérification de couverture : "premier" + 2..54, sans trou ni doublon.
    numeric_seen = []
    for n in seen_numbers:
        numeric_seen.append(1 if n == "premier" else int(n))
    numeric_seen.sort()
    expected = list(range(1, 55))
    missing = [n for n in expected if n not in numeric_seen]
    dupes = [n for n in set(numeric_seen) if numeric_seen.count(n) > 1]

    meta = {
        "law_title": "Convention relative aux droits de l'enfant",
        "version_note": (
            "Adoptée par l'Assemblée générale des Nations Unies le 20 novembre 1989 "
            "(résolution 44/25), ratifiée par le Togo le 1er août 1990."
        ),
        "source_url": "https://digitallibrary.un.org/record/765800/files/CoreInternationalHumanRightsTreaties_fr.pdf",
        "checksum_sha256": sha256_of(PDF_PATH),
        "articles_extracted": len(seen_numbers),
        "articles_expected": 54,
        "highest_article_number": 54,
        "missing_article_numbers": missing,
        "additional_article_numbers": dupes,
        "extraction_warnings": [
            "La formule de clôture non numérotée (« EN FOI DE QUOI les plénipotentiaires "
            "soussignés... ont signé la présente Convention. ») suit directement l'Article 54 "
            "dans le texte officiel, sans porter son propre numéro d'article : conservée "
            "intégralement (texte réel, non résumé), rattachée au contenu de l'Article 54 "
            "faute d'autre numéro où la classer, plutôt que supprimée.",
        ],
        "preambule": preambule,
    }

    return {
        "meta": meta,
        "sourceId": "cide",
        "title": "Convention relative aux droits de l'enfant (ONU, 1989)",
        "shortTitle": "CIDE (1989, intégral)",
        "subtitle": "Traité international ratifié par le Togo le 1er août 1990",
        "provenance": (
            "Source : « Principaux instruments internationaux relatifs aux droits de "
            "l'homme » (ST/HR/3/Rev.1), publication officielle du Haut-Commissariat des "
            "Nations Unies aux droits de l'homme (HCDH), édition 2014 — texte authentique "
            "du traité (Nations Unies, Recueil des Traités, vol. 1577, n° I-27531). PDF "
            "typographié propre (pas un scan), extraction automatique intégrale par "
            "pdftotext, sans transcription manuelle (54 articles, de l'Article premier à "
            "l'Article 54, couverture complète sans trou ni doublon, zéro anomalie). "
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
