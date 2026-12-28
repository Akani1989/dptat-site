#!/usr/bin/env python3
"""
Génère les PDF à remplir directement (champs de formulaire réels, AcroForm)
pour la section Pratique > Travail du site.

Réutilise le même DocBuilder que generate_logement_pdfs.py (mise en page,
habillage visuel) pour une cohérence totale entre les deux sections — voir
ce fichier pour le détail de la classe.

Usage :
    python3 tools/generate_travail_pdfs.py

Sortie : assets/documents/pratique/travail/*.pdf (committé dans le dépôt).
Le contenu légal (citations d'articles du Code du travail) doit rester
identique à pratique/travail.html — si vous modifiez l'un, modifiez l'autre.
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from generate_logement_pdfs import DocBuilder, RULE_SOFT, colors, BODY_SIZE, MARGIN, INK  # noqa: E402

OUT_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "assets", "documents", "pratique", "travail",
)


# ---------------------------------------------------------------------------
# 1. CONTRAT DE TRAVAIL À DURÉE INDÉTERMINÉE (CDI)
# ---------------------------------------------------------------------------

def build_contrat_cdi():
    path = os.path.join(OUT_DIR, "contrat-travail-cdi.pdf")
    d = DocBuilder(path, "Contrat de travail à durée indéterminée (CDI)", law_name="Code du travail togolais")
    d.paragraph(
        "Modèle fondé sur le Code du travail togolais (loi n° 2021-012 du 18 juin "
        "2021). Complétez les champs ci-dessous, imprimez, signez en deux exemplaires "
        "originaux (un pour chaque partie)."
    )

    d.section("Les parties")
    d.field_row("Raison sociale ou nom de l'employeur")
    d.field_row("Adresse et numéro d'immatriculation CNSS de l'employeur", height=24, multiline=True)
    d.field_row("Nom et prénom(s) du travailleur")
    d.field_row("Adresse du travailleur", height=24, multiline=True)

    d.section("Article 1 — Nature du contrat")
    d.paragraph(
        "Le présent contrat est conclu pour une durée indéterminée, forme ordinaire "
        "et générale du contrat de travail (art. 47, Code du travail)."
    )

    d.section("Article 2 — Emploi et classification")
    d.field_row("Intitulé du poste")
    d.field_pair("Catégorie professionnelle", "Lieu de travail")
    d.paragraph(
        "Catégorie : travailleur payé à l'heure / ouvrier, employé et assimilé / "
        "agent de maîtrise, technicien et assimilé / cadre et assimilé (détermine "
        "la durée de la période d'essai et du préavis ci-dessous)."
    )

    d.section("Article 3 — Période d'essai")
    d.paragraph(
        "Sauf disposition plus favorable de la convention collective, la durée "
        "maximale de la période d'essai (renouvellement compris) est, selon la "
        "catégorie : 8 jours (travailleurs payés à l'heure), 1 mois (ouvriers, "
        "employés et assimilés), 3 mois (agents de maîtrise, techniciens et "
        "assimilés) ou 6 mois non renouvelable (cadres et assimilés) — art. 44, "
        "Code du travail. Pendant l'essai, chaque partie peut rompre à tout moment "
        "sans motif ni indemnité, sous réserve d'un délai de prévenance de 48 heures "
        "(art. 73)."
    )
    d.field_row("Durée de la période d'essai retenue")

    d.section("Article 4 — Date d'entrée en fonction")
    d.field_row("Date de prise de fonction")

    d.section("Article 5 — Rémunération")
    d.field_pair("Salaire mensuel brut (francs CFA)", "Périodicité et date de paiement")
    d.paragraph("Le paiement est constaté par bulletin de salaire (art. 163, Code du travail).")

    d.section("Article 6 — Durée du travail")
    d.field_row("Durée hebdomadaire de travail / aménagement éventuel")

    d.section("Article 7 — Protection sociale")
    d.paragraph(
        "L'employeur immatricule le travailleur à la Caisse Nationale de Sécurité "
        "Sociale (CNSS) : c'est une obligation de l'employeur, pas du travailleur "
        "(art. 210, Code du travail)."
    )
    d.field_row("Numéro d'immatriculation CNSS du travailleur (une fois attribué)")

    d.section("Article 8 — Rupture du contrat")
    d.paragraph(
        "Toute rupture à l'initiative de l'une ou l'autre des parties est soumise "
        "au préavis minimum fixé par l'article 74 du Code du travail selon la "
        "catégorie professionnelle (15 jours / 1 mois / 3 mois), sauf faute grave "
        "ou lourde."
    )

    d.section("Article 9 — Convention collective applicable (le cas échéant)")
    d.field_row("Nom de la convention collective (laisser vide si aucune)")

    d.section("Fait et signé")
    d.field_pair("Fait à (ville)", "Le (date)")
    d.spacer(10)
    d.signature_blocks("L'employeur", "Le travailleur")

    d.save()
    print("écrit :", path)


# ---------------------------------------------------------------------------
# 2. LETTRE DE DÉMISSION
# ---------------------------------------------------------------------------

def build_demission():
    path = os.path.join(OUT_DIR, "lettre-demission.pdf")
    d = DocBuilder(path, "Lettre de démission", law_name="Code du travail togolais")

    d.paragraph(
        "Important : toute démission doit être notifiée par écrit à l'employeur "
        "(art. 76, Code du travail). Le préavis minimum dépend de votre catégorie "
        "professionnelle (art. 74) : 15 jours (travailleurs payés à l'heure), "
        "1 mois (ouvriers, employés et assimilés) ou 3 mois (agents de maîtrise, "
        "cadres et assimilés), sauf disposition plus favorable de votre convention "
        "collective."
    )

    d.section("Informations à compléter")
    d.field_row("Nom et prénom(s) du travailleur")
    d.field_row("Adresse du travailleur", height=24, multiline=True)
    d.field_pair("Ville", "Date d'envoi")
    d.field_row("Nom de l'employeur ou du service des ressources humaines")
    d.field_row("Adresse de l'entreprise", height=24, multiline=True)
    d.field_row("Intitulé du poste occupé")
    d.field_pair("Date d'embauche", "Préavis retenu (voir ci-dessus selon catégorie)")
    d.field_row("Dernier jour de travail prévu (date d'embauche + préavis)")

    d.section("Mode d'envoi recommandé")
    d.checkbox_row(
        "Cochez :",
        ["Lettre recommandée avec accusé de réception", "Remise en main propre contre décharge datée et signée"],
    )

    d.section("Corps de la lettre (à recopier ou imprimer tel quel)")
    d.paragraph(
        "Madame, Monsieur, Par la présente, je vous notifie ma décision de "
        "démissionner du poste que j'occupe au sein de votre entreprise depuis la "
        "date indiquée ci-dessus. Je respecterai le préavis indiqué ci-dessus, à "
        "compter de la réception de la présente. Mon dernier jour de travail sera "
        "donc celui indiqué ci-dessus, sauf dispense de préavis que vous voudriez "
        "bien m'accorder. Je vous remercie de me faire parvenir, à l'issue de mon "
        "préavis, mon certificat de travail, mon solde de tout compte et mon reçu "
        "pour solde de tout compte, conformément à l'article 96 du Code du travail. "
        "Veuillez agréer, Madame, Monsieur, l'expression de mes salutations "
        "distinguées."
    )

    d.spacer(10)
    d._new_page_if_needed(70)
    box_w = 220
    box_h = 50
    box_top = d.y
    d.c.setStrokeColor(RULE_SOFT)
    d.c.setLineWidth(0.75)
    d.c.rect(MARGIN, box_top - box_h, box_w, box_h, stroke=1, fill=0)
    d.c.setFillColor(INK)
    d.c.setFont("Helvetica-Bold", BODY_SIZE)
    d.c.drawString(MARGIN + 10, box_top - 16, "Signature")
    d.c.setFillColor(colors.black)
    d.y = box_top - box_h - 10

    d.save()
    print("écrit :", path)


if __name__ == "__main__":
    os.makedirs(OUT_DIR, exist_ok=True)
    build_contrat_cdi()
    build_demission()
