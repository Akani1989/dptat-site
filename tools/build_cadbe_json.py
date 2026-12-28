#!/usr/bin/env python3
"""
Génère assets/data/cadbe.json — Charte africaine des droits et du bien-être
de l'enfant (« CADBE »), adoptée par la 26e Conférence des chefs d'Etat et de
gouvernement de l'OUA à Addis-Abeba le 11 juillet 1990, entrée en vigueur le
29 novembre 1999. Ratifiée par le Togo le 5 mai 1998 (signature 27/02/1992,
dépôt 18/05/1998).

Troisième et dernier texte du lot « droits humains — Union africaine » (voir
references/inventaire.md), après la Charte de Banjul (§1.38) et le Protocole
de Maputo (§1.39).

Historique de la source — IMPORTANT, lire avant de modifier ce script :
Le PDF initialement repéré pour ce texte
(au.int/sites/default/files/documents/30918-doc-acrwc-fr_0.pdf, 6 pages
visibles mais 36 pages réelles, document natif Word de 2003) contient une
anomalie grave du document officiel lui-même : à partir de l'Article 26, la
totalité du texte (Articles 26 à 48) est reproduite UNE SECONDE FOIS à la
suite du premier exemplaire (qui se termine normalement par l'Article 48 et
la formule d'adoption), mais avec une numérotation des alinéas différente et
CONTINUE (ex. l'Article 26 a 6 alinéas numérotés 1-2-3 dans le premier
exemplaire et à nouveau 4-5-6 dans le second, comme si les deux exemplaires
avaient été fusionnés par erreur lors de l'assemblage du PDF). Une comparaison
ligne à ligne des deux exemplaires a révélé que ce ne sont PAS de simples
doublons : plusieurs phrases diffèrent réellement entre les deux versions
(ex. l'Article 44 mentionne dans un exemplaire seulement une faculté de
saisine par les Nations unies ; l'Article 45 cite ou non l'article 46 selon
l'exemplaire). Un rendu visuel des pages 16, 26 et 27 du PDF a confirmé que
cette duplication est bien présente dans le fichier PDF officiel lui-même
(pas un artefact de pdftotext). Face à cette anomalie majeure et à
l'ambiguïté sur quel exemplaire fait foi, ce PDF a été écarté (voir la règle
du skill corpus-contributor : « écart massif et inexpliqué → s'arrêter,
ne jamais choisir silencieusement la moins mauvaise source »).

Une recherche a permis de trouver une SECONDE édition officielle, elle aussi
publiée par l'Union africaine sur son propre site (au.int), plus récente
(2016, production Adobe InDesign) et strictement propre : chaque article de
1 à 48 n'apparaît qu'une seule fois, dans l'ordre, sans aucune duplication ni
divergence de contenu détectée. C'est cette édition qui est utilisée comme
source pour ce fichier :
https://au.int/sites/default/files/pages/32903-file-african_charter_on_the_rights_welfare_of_the_child_french.pdf

Cette édition de 2016 inclut en outre un texte que l'ancien PDF n'avait pas :
l'amendement officiel de l'Article 37(1) (durée du mandat des membres du
Comité), adopté par décision Assembly/AU/Dec.548(XXIV) de la Conférence des
chefs d'Etat et de gouvernement de l'Union africaine — conservé et rattaché
au contenu de l'Article 37 (voir meta.extraction_warnings).

Usage :
    python3 tools/build_cadbe_json.py

Entrée : references/charte_africaine_enfant_cadbe_2016.pdf
Sortie : assets/data/cadbe.json
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PDF_PATH = os.path.join(ROOT, "references", "charte_africaine_enfant_cadbe_2016.pdf")
OUT_PATH = os.path.join(ROOT, "assets", "data", "cadbe.json")

PREAMBLE_START = "Les Etats africains membres de l’Organisation de l’Unité Africaine parties"
BODY_MARKER = "CONVIENNENT DE CE QUI SUIT:"

# Pas d'en-tête/pied de page textuel répété dans ce PDF (export InDesign
# propre) : seulement, en toute fin de document, une adresse/coordonnées de
# l'ACERWC après le texte de l'amendement, retirée explicitement ci-dessous.
PAGE_NUMBER_RE = re.compile(r"^\s*\d+\s*$")

PART_RE = re.compile(
    r"^\s*(PREMIERE|DEUXIÈME|TROISIÈME|QUATRIÈME) PARTIE\s*:?\s*(.*)$"
)
CHAPTER_RE = re.compile(r"^\s*CHAPITRE\s*(PREMIER|[0-9]+)\s*:?\s*(.*)$", re.IGNORECASE)
ARTICLE_RE = re.compile(r"^\s*Article\s+(premier|\d+)\s*:?\s*(.*)$")

AMENDMENT_MARKER = "Amendement 1:"
# Coordonnées de l'ACERWC en toute fin de document, après le texte de
# l'amendement — à retirer (pas du contenu juridique de la Charte).
FOOTER_ADDRESS_MARKER = "Comité Africain d’Experts sur les Droits et le Bien-être de l’Enfant"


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
    return [line for line in raw.split("\n") if not PAGE_NUMBER_RE.match(line)]


# Appel de note de bas de page (chiffre "1" isolé) renvoyant vers le texte de
# l'amendement de l'Article 37(1) repris en fin de document (cf. docstring) —
# retiré du corps de l'article comme pour les autres textes du lot Union
# africaine (même traitement que l'appel de note isolé de la Charte de
# Banjul, §1.38), puisqu'il ne s'agit pas d'un contenu juridique propre mais
# d'un simple renvoi, déjà repris explicitement et intégralement ailleurs
# dans le champ `content` de ce même article.
FOOTNOTE_CALL_RE = re.compile(
    r"(quatre ans\.) 1(\s*\n)", re.UNICODE
)


def normalize_para(s: str) -> str:
    # Sépare les paragraphes numérotés ("1.", "2."), les alinéas lettrés
    # ("a)", "b)") et les alinéas en chiffres romains minuscules imbriqués
    # ("i)", "ii)", "iii)") avant de recoller chacun sur une seule ligne.
    chunks = re.split(r"\n\s*(?=(?:\d+\.\s|[a-z]+\)\s))", s)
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
    joined = FOOTNOTE_CALL_RE.sub(r"\1\2", joined)

    start = joined.index(PREAMBLE_START)
    body_idx = joined.index(BODY_MARKER, start)
    preambule_raw = joined[start:body_idx]
    preambule = re.sub(r"\s+", " ", preambule_raw.replace("\n", " ")).strip()

    body_raw = joined[body_idx + len(BODY_MARKER):]

    # L'amendement officiel de l'Article 37(1) suit l'Article 48 — on le
    # sépare du corps principal pour le rattacher explicitement à l'Article 37
    # (voir docstring et extraction_warnings), puis on retire l'adresse de
    # l'ACERWC qui clôt le document.
    amend_idx = body_raw.index(AMENDMENT_MARKER)
    amendment_raw = body_raw[amend_idx:]
    body_raw = body_raw[:amend_idx]

    footer_idx = amendment_raw.index(FOOTER_ADDRESS_MARKER)
    amendment_text = amendment_raw[:footer_idx]
    amendment_text = re.sub(r"\s+", " ", amendment_text.replace("\n", " ")).strip()

    body_lines = body_raw.split("\n")
    articles: list[tuple[str, str, str]] = []  # (num, title, content)
    current_num = None
    current_title = ""
    current_lines: list[str] = []
    part_label = None
    chapter_label = None
    pending_heading = None  # préfixe "[PARTIE / CHAPITRE]" pour le 1er article qui suit

    def flush():
        nonlocal current_num, current_title, current_lines
        if current_num is not None:
            content = normalize_para("\n".join(current_lines))
            if pending_heading_holder["val"]:
                content = pending_heading_holder["val"] + " " + content
                pending_heading_holder["val"] = None
            articles.append((current_num, current_title, content))
            current_num, current_title, current_lines = None, "", []

    pending_heading_holder = {"val": None}

    for line in body_lines:
        m_part = PART_RE.match(line)
        if m_part:
            part_label = f"{m_part.group(1)} PARTIE" + (
                f" : {m_part.group(2).strip()}" if m_part.group(2).strip() else ""
            )
            pending_heading_holder["val"] = f"[{part_label}]"
            continue
        m_chap = CHAPTER_RE.match(line)
        if m_chap:
            chapter_label = f"CHAPITRE {m_chap.group(1)}" + (
                f" : {m_chap.group(2).strip()}" if m_chap.group(2).strip() else ""
            )
            prev = pending_heading_holder["val"]
            pending_heading_holder["val"] = (
                f"{prev} [{chapter_label}]" if prev else f"[{chapter_label}]"
            )
            continue
        m_art = ARTICLE_RE.match(line)
        if m_art:
            flush()
            current_num = m_art.group(1)
            current_title = m_art.group(2).strip()
            continue
        if current_num is not None:
            current_lines.append(line)
    flush()

    # Rattache le texte de l'amendement officiel de l'Article 37(1) au
    # contenu de l'Article 37 (voir docstring) plutôt que de le perdre.
    for i, (num, title, content) in enumerate(articles):
        if num == "37":
            articles[i] = (
                num,
                title,
                content + " [Amendement officiel ultérieur — voir meta.extraction_warnings] " + amendment_text,
            )
            break

    numeric_seen = [1 if n == "premier" else int(n) for n in (a[0] for a in articles)]
    numeric_seen.sort()
    expected = list(range(1, 49))
    missing = [n for n in expected if n not in numeric_seen]
    dupes = [n for n in set(numeric_seen) if numeric_seen.count(n) > 1]

    meta = {
        "law_title": "Charte africaine des droits et du bien-être de l'enfant (« CADBE »)",
        "version_note": (
            "Adoptée par la 26e Conférence des chefs d'Etat et de gouvernement "
            "de l'OUA à Addis-Abeba (Ethiopie) le 11 juillet 1990 (référence "
            "OUA CAB/LEG/153/Rev.2), entrée en vigueur le 29 novembre 1999. "
            "Ratifiée par le Togo le 5 mai 1998 (signature le 27/02/1992, "
            "instrument déposé le 18/05/1998). Edition de 2016 de l'Union "
            "africaine incluant l'amendement officiel de l'Article 37(1) "
            "(décision Assembly/AU/Dec.548(XXIV))."
        ),
        "source_url": "https://au.int/sites/default/files/pages/32903-file-african_charter_on_the_rights_welfare_of_the_child_french.pdf",
        "checksum_sha256": sha256_of(PDF_PATH),
        "articles_extracted": len(articles),
        "articles_expected": 48,
        "highest_article_number": 48,
        "missing_article_numbers": missing,
        "additional_article_numbers": dupes,
        "extraction_warnings": [
            "Source remplacée en cours de travail : le PDF officiel de l'UA "
            "initialement repéré (au.int/.../30918-doc-acrwc-fr_0.pdf, "
            "document natif Word de 2003) contient une duplication massive "
            "et non documentée des Articles 26 à 48 (texte entier reproduit "
            "une seconde fois à la suite, avec une numérotation des alinéas "
            "différente et des phrases réellement divergentes par endroits "
            "— pas un simple doublon identique). Vérifié par rendu visuel "
            "des pages PDF concernées (pages 16, 26, 27). Ecarté au profit "
            "d'une seconde édition officielle de l'UA (2016, production "
            "Adobe InDesign), elle-même propre et vérifiée sans aucune "
            "duplication ni divergence sur l'ensemble des 48 articles.",
            "Cette édition de 2016 inclut, à la suite de l'Article 48, le "
            "texte de l'amendement officiel de l'Article 37(1) (durée du "
            "mandat des membres du Comité africain d'experts, portée de 2 "
            "ans renouvelable une fois à 5 ans renouvelable une fois), "
            "adopté par la Conférence des chefs d'Etat et de gouvernement de "
            "l'Union africaine (décision Assembly/AU/Dec.548(XXIV)) — "
            "rattaché ici au contenu de l'Article 37 plutôt que perdu, "
            "clairement délimité par la mention "
            "« [Amendement officiel ultérieur...] » dans le texte.",
            "Hiérarchie Quatre parties / Chapitres (vérifiée sur le document "
            "réel, jamais supposée par analogie avec les autres textes du "
            "lot Union africaine) : chaque partie et chapitre rencontré est "
            "préfixé entre crochets au début du contenu du premier article "
            "qui le suit (ex. « [PREMIERE PARTIE...] [CHAPITRE PREMIER...] "
            "contenu de l'article »), jamais dupliqué sur les articles "
            "suivants du même chapitre, jamais isolé dans un niveau de "
            "nesting séparé (le schéma JSON de ce projet reste plat : "
            "sections[].articles[]).",
            "L'Article 36 n'a, dans le document officiel lui-même, aucun "
            "titre entre le numéro d'article et le texte (contrairement à "
            "tous les autres articles) — vérifié sur le PDF réel, conservé "
            "tel quel, jamais inventé de titre.",
            "Un appel de note de bas de page isolé (le chiffre « 1 ») suit, "
            "dans le document officiel, la phrase « ...le mandat des six "
            "autres au bout de quatre ans. » de l'Article 37 — retiré du "
            "corps de l'article (même traitement que pour l'appel de note "
            "isolé de la Charte de Banjul, §1.38), le texte de l'amendement "
            "qu'il appelle étant déjà repris intégralement et explicitement "
            "à la fin du contenu de ce même article.",
            "Coquille du document officiel lui-même, conservée telle quelle "
            "et jamais corrigée : « la présence Charte » au lieu de "
            "« la présente Charte », aux Articles 16 et 22 (2 occurrences, "
            "vérifiées sur le PDF réel).",
            "Togo ratificateur, vérifié par deux sources indépendantes "
            "concordantes : le rapport initial du gouvernement togolais au "
            "Comité africain d'experts (CAEDBE/ACERWC, septembre 2010, "
            "« Ratifiée par le Togo le 5 mai 1998 ») et une liste de "
            "ratifications tierce (signature 27/02/1992, ratification "
            "05/05/1998, dépôt 18/05/1998).",
        ],
        "preambule": preambule,
    }

    sections = [{
        "id": "cadbe-s0",
        "label": "Texte intégral",
        "available": True,
        "articles": [
            {"num": num, "content": content} for num, _title, content in articles
        ],
    }]

    return {
        "meta": meta,
        "sourceId": "cadbe",
        "title": (
            "Charte africaine des droits et du bien-être de l'enfant "
            "(« CADBE », Union africaine, 1990)"
        ),
        "shortTitle": "CADBE — droits et bien-être de l'enfant (1990, intégral)",
        "subtitle": "Droits de l'enfant en Afrique — traité régional ratifié par le Togo en 1998",
        "provenance": (
            "Source : PDF officiel de l'Union africaine (au.int), édition "
            "2016, remplaçant un premier PDF officiel repéré mais écarté en "
            "raison d'une duplication massive des Articles 26-48 (voir "
            "meta.extraction_warnings). Extraction automatique par pdftotext "
            "(48 articles, de l'Article premier à l'Article 48, couverture "
            "complète sans trou ni doublon dans l'édition retenue). "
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
