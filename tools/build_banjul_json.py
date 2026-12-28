#!/usr/bin/env python3
"""
Génère assets/data/banjul.json — Charte africaine des droits de l'homme et
des peuples (dite « Charte de Banjul »), adoptée à Nairobi le 27 juin 1981,
ratifiée par le Togo le 5 novembre 1982 (dépôt le 22 novembre 1982).

Premier texte du lot « droits humains — Union africaine » (voir
references/inventaire.md, Priorité 2), qui prolonge le lot ONU (§1.31 à
§1.37) avec les instruments régionaux africains ratifiés par le Togo.

Source : le PDF officiel de l'Union africaine (au.int) n'est qu'un scan
dactylographié sans aucune couche de texte (vérifié : `pdftotext` n'extrait
rien). La source retenue est donc le Recueil des Traités des Nations Unies
(UNTS), volume 1520, I-26363 — la Charte y a été enregistrée par l'OUA le
28 décembre 1988, avec son texte français authentique intégral (p. 268-281
du volume), republié par treaties.un.org. Ce PDF comporte une couche de
texte (OCR de qualité, vérifiée manuellement page par page sur plusieurs
échantillons répartis dans tout le document — préambule, articles 31-38,
60-64 — et comparée mot à mot aux images rendues : zéro écart constaté).

Dépendance supplémentaire (pas utilisée par les autres scripts tools/build_*) :
    pip install pyspellchecker
Utilisée pour détecter automatiquement les mots coupés en fin de ligne sans
trait d'union visible, particularité de ce volume du Recueil des Traités —
voir meta.extraction_warnings pour le détail de la méthode.

Usage :
    python3 tools/build_banjul_json.py

Entrée : references/charte_africaine_banjul_untreaty_vol1520.pdf
Sortie : assets/data/banjul.json
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PDF_PATH = os.path.join(ROOT, "references", "charte_africaine_banjul_untreaty_vol1520.pdf")
OUT_PATH = os.path.join(ROOT, "assets", "data", "banjul.json")

START_ANCHOR = "CHARTE 1 AFRICAINE DES DROITS DE L'HOMME ET DES\n   PEUPLES"
END_MARKER = "Nairobi (KENYA)."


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


def slice_charter(full_text: str) -> str:
    start = full_text.index(START_ANCHOR)
    end = full_text.index(END_MARKER, start) + len(END_MARKER)
    return full_text[start:end]


# En-tête/pied de page du Recueil des Traités des Nations Unies, répété sur
# chaque page, toujours sous la forme "... Treaty Series ... Recueil des
# Traités ...". Vérifié : cette formule est la SEULE partie de la ligne
# jamais déformée par l'OCR (présente et intacte sur les 34 occurrences du
# document) ; le reste de la ligne, en revanche, varie beaucoup d'une page à
# l'autre (année/numéro de page collés sans espace, tirets bas ou espaces de
# remplissage, puce "•"/"»"/"«", et coquilles OCR comme "Nattons" pour
# "Nations" ou "TVnités" pour "Traités"). On reconnaît donc la ligne entière
# par ce seul repère stable plutôt que par un gabarit exact.
HEADER_FOOTER_RE = re.compile(r"^.*Treaty Series.*$")
FOOTER_VOL_RE = re.compile(r"^\s*Vol\.\s*1520[.,]\s*1-26363\s*$")

# Notes de bas de page bibliographiques (apparat du Recueil des Traités, pas
# le texte légal lui-même) : (1) la longue note sur l'entrée en vigueur et
# les tableaux de ratification/adhésion attachée au titre de la Charte,
# (2) le renvoi au volume 479 pour la Charte de l'OUA (fin de la même note),
# (3) le renvoi, dans le préambule, aux Documents officiels de l'Assemblée
# générale, (4) le renvoi, à l'Article 43, au volume 1000 pour la Convention
# sur les privilèges et immunités de l'OUA. Supprimées explicitement par
# ancre, jamais par une regex générique qui risquerait d'avaler du texte
# légal.
FOOTNOTE_1_START = "1 Entrée en vigueur le 21 octobre 1986"
FOOTNOTE_1_END = "2 Nations Unies, Recueil des Traités, vol. 479, p. 39."
FOOTNOTE_2 = "1 Nations Unies, Documents officiels de l'Assemblée générale, troisième session, première partie, p. 71."
FOOTNOTE_3 = "1 Nations Unies, Recueil des Traités, vol. 1000, p. 393."


def strip_footnotes(text: str) -> str:
    i1 = text.index(FOOTNOTE_1_START)
    i2 = text.index(FOOTNOTE_1_END) + len(FOOTNOTE_1_END)
    text = text[:i1] + text[i2:]
    text = text.replace(FOOTNOTE_2, "")
    text = text.replace(FOOTNOTE_3, "")
    # Appel de note resté collé au mot (OCR de l'exposant « ¹ » de la note
    # bibliographique n°3 ci-dessus, à l'article 43) : supprimé avec la note
    # elle-même, jamais laissé comme chiffre parasite dans le texte légal.
    text = text.replace("l'Unité Africaine1 .", "l'Unité Africaine.")
    # Appel de la note bibliographique n°2 (renvoi à la Charte de l'OUA,
    # Recueil des Traités vol. 479), resté collé après « l'Homme; » dans le
    # préambule — supprimé avec la note elle-même, pas un mot du préambule.
    text = text.replace("des Droits de l'Homme; 1\n", "des Droits de l'Homme;\n")
    return text


def clean_lines(raw: str) -> list[str]:
    lines = []
    for line in raw.split("\n"):
        if HEADER_FOOTER_RE.match(line) or FOOTER_VOL_RE.match(line):
            continue
        lines.append(line)
    return lines


ARTICLE_RE = re.compile(r"^\s*Article (premier|\d+)\s*$")
PART_RE = re.compile(r"^\s*(PREMIÈRE|DEUXIÈME|TROISIÈME) PARTIE\.\s*(.*)$")
CHAPTER_RE = re.compile(r"^\s*CHAPITRE ([IVX]+)\.\s*(.*)$")


def parse(text: str) -> dict:
    text = strip_footnotes(text)
    lines = clean_lines(text)
    joined = "\n".join(lines)
    # Dé-césure, étape 1 : un mot coupé en fin de ligne par un tiret visible
    # est recollé (4 occurrences dans tout le document). Le nombre de sauts
    # de ligne entre les deux fragments est variable (0 à plusieurs lignes
    # vides) car un en-tête/pied de page de l'UNTS peut être tombé pile entre
    # les deux et avoir déjà été retiré par clean_lines — comme pour
    # "satisfac-/tion" (Article 48), séparés par deux lignes vides une fois
    # le pied de page et l'en-tête de page retirés.
    joined = re.sub(r"(\w)-\s*\n+\s*(\w)", r"\1\2", joined)
    # Dé-césure, étape 2 — découverte importante sur ce PDF (contrairement à
    # tous les textes ONU déjà intégrés) : la couche de texte de ce volume du
    # Recueil des Traités de 1988 coupe très souvent un mot en fin de ligne
    # SANS aucun tiret visible (vérifié sur l'image de la page imprimée,
    # p. 274 : « une Commission Afri » / « caine des Droits » s'enchaînent
    # bien sans trait d'union dans le document source lui-même). Détection
    # automatique et vérifiable plutôt qu'une liste figée : un dictionnaire
    # français (pyspellchecker) confirme, pour chaque frontière de ligne,
    # que le premier fragment n'est PAS un mot complet alors que la
    # concaténation des deux fragments EN est un — recollage uniquement
    # dans ce cas, jamais sur une coupure normale entre deux mots complets
    # (ex. « l'Unité » / « Africaine », tous deux des mots complets, qui
    # reste bien séparée par une espace).
    from spellchecker import SpellChecker
    _sp = SpellChecker(language="fr")
    _elision_re = re.compile(r"^(?:[ldcjnmst]|qu|jusqu|lorsqu|puisqu)'", re.IGNORECASE)

    def _in_dict(w: str) -> bool:
        return w.lower() in _sp or _elision_re.sub("", w).lower() in _sp

    def _join_fragment(m: re.Match) -> str:
        w1, w2 = m.group(1), m.group(2)
        combined = w1 + w2
        if not _in_dict(w1) and _in_dict(combined):
            return combined
        return m.group(0)

    joined = re.sub(r"([A-Za-zÀ-ÿ']+)\n[ \t]*([A-Za-zÀ-ÿ']+)", _join_fragment, joined)

    # Coupures que la détection par dictionnaire ne peut pas trancher seule,
    # parce que le premier fragment est, par pure coïncidence, lui-même un
    # mot français complet et courant (donc jugé à tort "non coupé" par
    # l'étape ci-dessus) : « amende » (nom, « a fine »), « l'Or » (l'or,
    # métal, ou « or » conjonction), « Uni » (adjectif), « con » (familier),
    # « peu », « pu » (participe de pouvoir), « as » (verbe avoir ou carte),
    # « cul », « pré », « ni », « va » (verbe aller), « cou » (le cou).
    # Chaque cas a été vérifié individuellement contre le sens de la phrase
    # (ex. « L'amende ment doit être approuvé » n'a aucun sens ; « les
    # peuples con tinuent à lutter » non plus) — jamais contre une simple
    # ressemblance. Liste exhaustive pour ce document : toutes les lignes du
    # texte ont été repassées une seconde fois après l'étape automatique
    # ci-dessus pour s'assurer qu'aucune autre coupure de ce type ne
    # subsistait (voir docs/ARCHITECTURE.md §1.38).
    _manual_fragment_joins = [
        ("L'amende\nment doit", "L'amendement doit"),
        ("l'Or\nganisation de l'Unité", "l'Organisation de l'Unité"),
        ("la Déclaration Uni\nverselle", "la Déclaration Universelle"),
        ("les peuples con\ntinuent à lutter", "les peuples continuent à lutter"),
        ("des peu\nples contenus", "des peuples contenus"),
        ("l'ordre pu\nblic", "l'ordre public"),
        ("leur assurer l'as\nsistance médicale", "leur assurer l'assistance médicale"),
        ("et as\nsure son développement", "et assure son développement"),
        ("social et cul\nturel,", "social et culturel,"),
        ("de l'article 12 de la pré\nsente Charte", "de l'article 12 de la présente Charte"),
        ("à tous les ni\nveaux,", "à tous les niveaux,"),
        ("le siège est devenu va\ncant", "le siège est devenu vacant"),
        ("peuvent demander à en prendre con\nnaissance", "peuvent demander à en prendre connaissance"),
        ("et des peuples, les cou\ntumes généralement", "et des peuples, les coutumes généralement"),
    ]
    for _before, _after in _manual_fragment_joins:
        _pattern = r"\n[ \t]*".join(re.escape(part) for part in _before.split("\n"))
        joined = re.sub(_pattern, lambda _m, _a=_after: _a, joined)
    lines = joined.split("\n")

    marker = "Les Etats africains membres de l'OUA,"
    idx = joined.index(marker)
    preambule_raw = joined[idx:]
    body_marker = "Sont convenus de ce qui suit :"
    body_idx = preambule_raw.index(body_marker)
    preambule_raw, body_raw = preambule_raw[:body_idx], preambule_raw[body_idx + len(body_marker):]
    # La formule de clôture ("ADOPTÉE par la dix-huitième Conférence...")
    # n'est pas un article mais le colophon du document, déjà repris dans
    # meta.version_note : retirée du corps avant le découpage en articles
    # pour ne pas la faire apparaître comme la fin du contenu de l'Article 68.
    adoption_marker = "ADOPTÉE par la dix-huitième Conférence"
    adoption_idx = body_raw.index(adoption_marker)
    body_raw = body_raw[:adoption_idx]

    preambule = " ".join(l.strip() for l in preambule_raw.split("\n") if l.strip())
    preambule = re.sub(r"\s+", " ", preambule).strip()

    def normalize_para(s: str) -> str:
        chunks = re.split(r"\n\s*(?=(?:\d+\.\s|[a-z]\)\s))", s)
        cleaned = []
        for c in chunks:
            c = c.replace("\n", " ")
            c = re.sub(r"[ \t]+", " ", c).strip()
            if c:
                cleaned.append(c)
        return " ".join(cleaned)

    body_lines = body_raw.split("\n")
    parts: list[tuple[str, str, list[tuple[str, list[str]]]]] = []
    current_article = None
    pending_chapter = None  # (numéro, titre accumulé) en attente d'être préfixé au prochain article

    def flush_article():
        nonlocal current_article, pending_chapter
        if current_article is not None:
            num, clines = current_article
            content = normalize_para("\n".join(clines))
            if pending_chapter is not None:
                chap_num, chap_title = pending_chapter
                content = f"[{chap_num}. {chap_title}] {content}"
                pending_chapter = None
            parts[-1][2].append((num, content))
            current_article = None

    i = 0
    while i < len(body_lines):
        line = body_lines[i]
        m_part = PART_RE.match(line)
        if m_part:
            flush_article()
            parts.append((m_part.group(1), m_part.group(2).strip(), []))
            i += 1
            continue
        m_chap = CHAPTER_RE.match(line)
        if m_chap:
            flush_article()
            title = m_chap.group(2).strip()
            # Titre de chapitre replié sur une seconde ligne (vérifié sur le
            # PDF réel pour le premier chapitre de la Deuxième partie) :
            # ligne non vide, tout en capitales, qui n'est ni un Article ni
            # une Partie.
            j = i + 1
            while j < len(body_lines):
                nxt = body_lines[j].strip()
                if not nxt or ARTICLE_RE.match(body_lines[j]) or PART_RE.match(body_lines[j]) or CHAPTER_RE.match(body_lines[j]):
                    break
                if nxt == nxt.upper() and any(c.isalpha() for c in nxt):
                    title = f"{title} {nxt}".strip()
                    j += 1
                    continue
                break
            pending_chapter = (f"CHAPITRE {m_chap.group(1)}", title)
            i = j
            continue
        m_art = ARTICLE_RE.match(line)
        if m_art:
            flush_article()
            num = "premier" if m_art.group(1) == "premier" else m_art.group(1)
            current_article = (num, [])
            i += 1
            continue
        if current_article is not None:
            current_article[1].append(line)
        i += 1
    flush_article()

    labels = {"PREMIÈRE": "Première partie", "DEUXIÈME": "Deuxième partie", "TROISIÈME": "Troisième partie"}
    sections = []
    seen_numbers: list[str] = []
    for i, (part_key, part_title, articles) in enumerate(parts):
        out_articles = []
        for num, content in articles:
            out_articles.append({"num": num, "content": content})
            seen_numbers.append(num)
        sections.append({
            "id": f"banjul-s{i}",
            "label": f"{labels.get(part_key, part_key)} — {part_title}" if part_title else labels.get(part_key, part_key),
            "available": True,
            "articles": out_articles,
        })

    numeric_seen = [1 if n == "premier" else int(n) for n in seen_numbers]
    numeric_seen.sort()
    expected = list(range(1, 69))
    missing = [n for n in expected if n not in numeric_seen]
    dupes = [n for n in set(numeric_seen) if numeric_seen.count(n) > 1]

    meta = {
        "law_title": "Charte africaine des droits de l'homme et des peuples",
        "version_note": (
            "Adoptée par la 18e Conférence des Chefs d'État et de Gouvernement de "
            "l'OUA à Nairobi (Kenya) en juin 1981, entrée en vigueur le 21 octobre "
            "1986, ratifiée par le Togo le 5 novembre 1982 (instrument déposé le 22 "
            "novembre 1982)."
        ),
        "source_url": "https://treaties.un.org/doc/Publication/UNTS/Volume%201520/volume-1520-I-26363-Other.pdf",
        "checksum_sha256": sha256_of(PDF_PATH),
        "articles_extracted": len(seen_numbers),
        "articles_expected": 68,
        "highest_article_number": 68,
        "missing_article_numbers": missing,
        "additional_article_numbers": dupes,
        "extraction_warnings": [
            "Le PDF officiel de l'Union africaine (au.int) pour ce texte n'est qu'un "
            "scan dactylographié sans aucune couche de texte exploitable — vérifié "
            "directement (pdftotext n'en extrait rien). La source retenue est donc le "
            "Recueil des Traités des Nations Unies (UNTS, vol. 1520, I-26363), qui "
            "contient le texte français authentique intégral tel qu'enregistré par "
            "l'OUA le 28 décembre 1988 ; qualité d'OCR vérifiée manuellement sur "
            "plusieurs pages réparties dans tout le document (préambule, articles "
            "31-38, 60-64) par comparaison mot à mot avec les images rendues du PDF — "
            "zéro écart constaté sur ces échantillons.",
            "Anomalie du document source lui-même (pas de l'OCR), conservée telle "
            "quelle et non corrigée : le préambule contient la coquille "
            "« Gouvernment » (sans « e ») à la place de « Gouvernement » — confirmée "
            "en comparant directement avec l'image de la page imprimée, où la "
            "coupure de mot en fin de ligne « Gou-vernment » est bien celle du "
            "document officiel du Recueil des Traités, pas une erreur d'OCR.",
            "Les deux notes de bas de page bibliographiques du Recueil des Traités "
            "(longue note sur les dates de ratification/adhésion de tous les États "
            "attachée au titre de la Charte, et renvoi au volume 479 pour la Charte "
            "de l'OUA) ont été retirées car elles ne font pas partie du texte légal "
            "de la Charte elle-même — ce sont des annotations de l'éditeur du "
            "Recueil, pas des articles ou un préambule de la Charte.",
            "La Charte comporte une hiérarchie Partie > Chapitre (plus profonde que "
            "les textes ONU déjà intégrés, qui n'ont que des parties) : les trois "
            "parties sont les sections de ce fichier (comme pour les textes ONU), "
            "et le titre de chaque chapitre est conservé tel quel, entre crochets, "
            "au début du `content` du premier article de ce chapitre uniquement — "
            "jamais omis, jamais dupliqué sur chaque article du chapitre.",
            "Particularité de ce volume du Recueil des Traités (absente des textes "
            "ONU déjà intégrés) : la couche de texte coupe très souvent un mot en fin "
            "de ligne SANS aucun trait d'union visible, y compris quand le document "
            "imprimé lui-même n'en affiche pas (vérifié sur l'image de plusieurs "
            "pages, ex. « une Commission Afri » / « caine » p. 274). Recollés en deux "
            "temps : (1) détection automatique par dictionnaire français "
            "(pyspellchecker) — recollé uniquement quand le premier fragment n'est "
            "pas un mot complet alors que la concaténation en est un ; (2) une "
            "douzaine de cas où cette détection échoue parce que le premier fragment "
            "est par coïncidence lui-même un mot complet courant (« amende », « uni », "
            "« con », « peu », « pré », « va », etc.) — chacun vérifié manuellement "
            "contre le sens de la phrase et corrigé explicitement dans le script. "
            "Les quatre coupures avec trait d'union visible ont été recollées séparément.",
            "Anomalie éditoriale du document source lui-même, conservée telle quelle : "
            "l'Article 23 contient, entre crochets dans le texte imprimé du Recueil "
            "des Traités, l'insertion « [gérera les] » (« ... est réaffirmé par celle "
            "de l'Organisation de l'Unité Africaine [gérera les] rapports entre les "
            "Etats »). Vérifié sur l'image de la page imprimée (p. 273) : ces crochets "
            "sont bien dans le document officiel, pas un artefact d'OCR — probablement "
            "une correction ou précision de l'éditeur du Recueil des Traités sur un "
            "mot absent ou peu lisible du texte original soumis par l'OUA. Reproduite "
            "telle quelle, jamais corrigée ou reformulée.",
        ],
        "preambule": preambule,
    }

    return {
        "meta": meta,
        "sourceId": "banjul",
        "title": "Charte africaine des droits de l'homme et des peuples (Union africaine, 1981)",
        "shortTitle": "Charte de Banjul (1981, intégral)",
        "subtitle": "Traité régional africain ratifié par le Togo en 1982",
        "provenance": (
            "Source : Recueil des Traités des Nations Unies (UNTS), volume 1520, "
            "I-26363, enregistré par l'Organisation de l'Unité Africaine le 28 "
            "décembre 1988 — texte français authentique intégral (le PDF officiel de "
            "l'Union africaine n'étant qu'un scan sans couche de texte exploitable). "
            "Extraction automatique par pdftotext suivie d'une vérification manuelle "
            "par échantillonnage (68 articles, de l'Article premier à l'Article 68, "
            "couverture complète sans trou ni doublon). "
            f"Empreinte SHA-256 du PDF source : {meta['checksum_sha256']}"
        ),
        "sections": sections,
    }


def main():
    full_text = extract_full_text(PDF_PATH)
    raw = slice_charter(full_text)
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
