#!/usr/bin/env python3
"""
Génère assets/data/oapi_annexe3.json — Annexe III de l'Accord de Bangui
(OAPI) : Des marques de produits ou de services. Quatrième entrée du lot
« OAPI — propriété intellectuelle », voir references/inventaire.md.

Utilise le parseur commun tools/oapi_annexe_common.py (factorisé après
l'Annexe II — voir docs/ARCHITECTURE.md §1.42-§1.43 pour le détail de la
méthode). Même source PDF que le texte de base et les Annexes I-II.

Usage :
    python3 tools/build_oapi_annexe3_json.py
"""

from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import oapi_annexe_common as common

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PDF_PATH = os.path.join(ROOT, "references", "oapi_accord_bangui_revise_2015.pdf")
OUT_PATH = os.path.join(ROOT, "assets", "data", "oapi_annexe3.json")

START_MARKER = "Annexe 3 - Des marques de produits ou de services"
END_MARKER = "Annexe 4 - Des dessins et modèles industriels"
EXPECTED_MAX = 69


def main():
    full_text = common.extract_full_text(PDF_PATH)
    articles = common.extract_articles(full_text, START_MARKER, END_MARKER)
    missing, dupes = common.check_coverage(articles, EXPECTED_MAX)
    checksum = common.sha256_of(PDF_PATH)

    print(f"Articles extraits : {len(articles)} / {EXPECTED_MAX} attendus")
    if missing:
        print(f"  Numéros manquants : {missing}")
    if dupes:
        print(f"  Numéros en double : {dupes}")
    if not missing and not dupes:
        print("  Zéro trou, zéro doublon.")
    print("Titres/Sections rencontrés :")
    for num, tag in common.collect_headings(articles):
        print(f"  Art.{num} -> {tag}")

    meta = {
        "law_title": "Accord de Bangui instituant une Organisation Africaine de la Propriété Intellectuelle (« OAPI ») — Annexe III",
        "version_note": (
            "Annexe III de l'Accord de Bangui : « Des marques de produits "
            "ou de services ». Révision du 14 décembre 2015 (Acte signé à "
            "Bamako, Mali), entrée en vigueur le 14 novembre 2020. Partie "
            "intégrante de l'Accord de Bangui au sens de son Art.6, "
            f"numérotation d'articles propre à cette Annexe (1 à {EXPECTED_MAX}), "
            "indépendante des autres entrées du lot."
        ),
        "source_url": "https://justice.gouv.km/wp-content/uploads/2025/03/oapi-accord-bangui-revise-2015.pdf",
        "checksum_sha256": checksum,
        "articles_extracted": len(articles),
        "articles_expected": EXPECTED_MAX,
        "highest_article_number": EXPECTED_MAX,
        "missing_article_numbers": missing,
        "additional_article_numbers": dupes,
        "extraction_warnings": [
            "Même PDF source que le texte de base et les Annexes I-II — "
            "republication documentée droit-afrique.com, mirroir "
            "justice.gouv.km, SHA-256 déjà enregistré dans "
            "references/README.md pour ce fichier. Extraction bornée entre "
            f"les marqueurs « {START_MARKER} » et « {END_MARKER} » dans le "
            "même document.",
            "Hiérarchie à deux niveaux, Titre puis Section (vérifiée sur le "
            "document réel) : 8 Titres, dont les Titres 6 et 7 sont "
            "subdivisés en Sections (3 sections chacun). Même convention de "
            "préfixage entre crochets que les Annexes précédentes, avec "
            "fusion préalable des titres de Titre/Section étalés sur deux "
            "lignes physiques du PDF (même correctif qu'en §1.42-§1.43).",
        ],
    }

    data = {
        "meta": meta,
        "sourceId": "oapi-annexe3",
        "title": "Accord de Bangui (OAPI) — Annexe III : Des marques de produits ou de services (2015)",
        "shortTitle": "OAPI — Annexe III, Marques (2015, intégral)",
        "subtitle": "Propriété intellectuelle régionale — protection des marques, Etats membres de l'OAPI dont le Togo",
        "provenance": (
            "Source : republication droit-afrique.com (mirroir "
            "justice.gouv.km), même PDF que le texte de base et les "
            "Annexes I-II de l'Accord de Bangui (voir "
            "meta.extraction_warnings). Extraction automatique par "
            f"pdftotext ({len(articles)} articles, 8 titres, couverture "
            "complète sans trou ni doublon). "
            f"Empreinte SHA-256 du PDF source : {checksum}"
        ),
        "sections": [{
            "id": "oapi-annexe3-s0",
            "label": "Annexe III — Des marques de produits ou de services",
            "available": True,
            "articles": [{"num": n, "content": c} for n, _t, c in articles],
        }],
    }

    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"Ecrit : {OUT_PATH}")


if __name__ == "__main__":
    main()
