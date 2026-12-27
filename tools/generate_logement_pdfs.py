#!/usr/bin/env python3
"""
Génère les PDF à remplir directement (champs de formulaire réels, AcroForm)
pour la section Pratique > Logement du site.

Pourquoi un script plutôt que des PDF statiques : si le texte des modèles
change (ex: correction d'une clause, ajout d'un article), on relance ce
script plutôt que de retoucher un PDF à la main. Le contenu légal (citations
d'articles du Code civil) doit rester identique à pratique/logement.html —
si vous modifiez l'un, modifiez l'autre.

Usage :
    python3 tools/generate_logement_pdfs.py

Sortie : assets/documents/pratique/logement/*.pdf (committé dans le dépôt,
donc pas besoin de relancer ce script pour servir le site — seulement si
le contenu change).
"""

from __future__ import annotations

import os
import textwrap

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

OUT_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "assets", "documents", "pratique", "logement",
)

PAGE_W, PAGE_H = A4
MARGIN = 50
FIELD_H = 16
LABEL_SIZE = 8.5
BODY_SIZE = 9.5
LINE_GAP = 13.5

FOOTER_NOTE = (
    "Modele fourni par Droit Pour Tous Au Togo (akani1989.github.io/dptat-site) -- "
    "pas un conseil juridique personnalise. Clauses fondees sur les articles reels "
    "du Code civil togolais, cites ci-dessus. En cas de litige, consultez un avocat "
    "(annuaire sur le site)."
)


class DocBuilder:
    """Petit assistant de mise en page pour un PDF formulaire simple, une
    colonne, avec retour à la ligne automatique et saut de page automatique."""

    def __init__(self, path: str, title: str):
        self.path = path
        self.c = canvas.Canvas(path, pagesize=A4)
        self.c.setTitle(title)
        self.c.setAuthor("Droit Pour Tous Au Togo")
        self.form = self.c.acroForm
        self.y = PAGE_H - MARGIN
        self._field_seq = 0
        self._draw_title(title)

    # -- primitives -----------------------------------------------------

    def _new_page_if_needed(self, needed: float):
        if self.y - needed < MARGIN + 30:
            self._draw_footer()
            self.c.showPage()
            self.y = PAGE_H - MARGIN

    def _draw_footer(self):
        self.c.setFont("Helvetica-Oblique", 6.5)
        wrapped = textwrap.wrap(FOOTER_NOTE, width=130)
        y = MARGIN - 14
        for line in wrapped:
            self.c.drawString(MARGIN, y, line)
            y -= 8

    def _draw_title(self, title: str):
        self.c.setFont("Helvetica-Bold", 14)
        self.c.drawString(MARGIN, self.y, title)
        self.y -= 22
        self.c.setLineWidth(0.7)
        self.c.line(MARGIN, self.y, PAGE_W - MARGIN, self.y)
        self.y -= 16

    def section(self, label: str):
        self._new_page_if_needed(24)
        self.c.setFont("Helvetica-Bold", 11)
        self.c.drawString(MARGIN, self.y, label)
        self.y -= 16

    def paragraph(self, text: str, size: float = BODY_SIZE, width_chars: int = 108, gap_after: float = 6):
        self.c.setFont("Helvetica", size)
        for line in textwrap.wrap(text, width=width_chars):
            self._new_page_if_needed(LINE_GAP)
            self.c.drawString(MARGIN, self.y, line)
            self.y -= LINE_GAP
        self.y -= gap_after

    def field_row(self, label: str, field_width: float | None = None, value: str = "", multiline: bool = False, height: float = FIELD_H):
        """Une étiquette, puis un champ de texte réel juste en dessous (rempli
        directement dans un lecteur PDF compatible formulaires)."""
        self._new_page_if_needed(height + LABEL_SIZE + 10)
        self.c.setFont("Helvetica", LABEL_SIZE)
        self.c.setFillGray(0.35)
        self.c.drawString(MARGIN, self.y, label)
        self.c.setFillGray(0)
        self.y -= LABEL_SIZE + 3
        w = field_width or (PAGE_W - 2 * MARGIN)
        self._field_seq += 1
        self.form.textfield(
            name=f"champ_{self._field_seq}",
            tooltip=label,
            x=MARGIN, y=self.y - height + (3 if not multiline else 0),
            width=w, height=height,
            borderStyle="underlined",
            borderWidth=1,
            forceBorder=True,
            fontSize=10,
            value=value,
            fieldFlags="multiline" if multiline else "doNotScroll",
        )
        self.y -= height + 8

    def field_pair(self, label_a: str, label_b: str):
        """Deux champs côte à côte (ex: ville / date)."""
        self._new_page_if_needed(FIELD_H + LABEL_SIZE + 10)
        half = (PAGE_W - 2 * MARGIN - 20) / 2
        self.c.setFont("Helvetica", LABEL_SIZE)
        self.c.setFillGray(0.35)
        self.c.drawString(MARGIN, self.y, label_a)
        self.c.drawString(MARGIN + half + 20, self.y, label_b)
        self.c.setFillGray(0)
        self.y -= LABEL_SIZE + 3
        for i, label in enumerate((label_a, label_b)):
            self._field_seq += 1
            self.form.textfield(
                name=f"champ_{self._field_seq}",
                tooltip=label,
                x=MARGIN + i * (half + 20), y=self.y - FIELD_H + 3,
                width=half, height=FIELD_H,
                borderStyle="underlined", borderWidth=1, forceBorder=True,
                fontSize=10, fieldFlags="doNotScroll",
            )
        self.y -= FIELD_H + 8

    def checkbox_row(self, question: str, options: list[str]):
        self._new_page_if_needed(20)
        self.c.setFont("Helvetica", BODY_SIZE)
        self.c.drawString(MARGIN, self.y, question)
        x = MARGIN + self.c.stringWidth(question + "  ", "Helvetica", BODY_SIZE)
        for opt in options:
            self._field_seq += 1
            self.form.checkbox(
                name=f"case_{self._field_seq}", tooltip=opt,
                x=x, y=self.y - 2, size=10,
                checked=False, buttonStyle="check",
                borderStyle="solid", borderWidth=1,
            )
            x += 14
            self.c.drawString(x, self.y, opt)
            x += self.c.stringWidth(opt + "    ", "Helvetica", BODY_SIZE)
        self.y -= LINE_GAP + 6

    def spacer(self, h: float = 8):
        self.y -= h

    def signature_blocks(self, left: str, right: str):
        self._new_page_if_needed(60)
        self.c.setFont("Helvetica", BODY_SIZE)
        self.c.drawString(MARGIN, self.y, left)
        self.c.drawString(PAGE_W / 2 + 10, self.y, right)
        self.y -= 14
        self.c.setFont("Helvetica-Oblique", 7.5)
        note = "(signature precedee de la mention manuscrite \"Lu et approuve\")"
        self.c.drawString(MARGIN, self.y, note)
        self.c.drawString(PAGE_W / 2 + 10, self.y, note)
        self.y -= 40
        self.c.line(MARGIN, self.y, MARGIN + 180, self.y)
        self.c.line(PAGE_W / 2 + 10, self.y, PAGE_W / 2 + 10 + 180, self.y)

    def save(self):
        self._draw_footer()
        self.c.save()


# ---------------------------------------------------------------------------
# 1. CONTRAT DE BAIL À USAGE D'HABITATION
# ---------------------------------------------------------------------------

def build_bail():
    path = os.path.join(OUT_DIR, "contrat-bail-habitation.pdf")
    d = DocBuilder(path, "Contrat de bail à usage d'habitation")
    d.paragraph(
        "Modèle fondé sur le contrat de louage du Code civil togolais (articles 1708 à "
        "1778) et sur le cautionnement (articles 2011 et suivants). Complétez les "
        "champs ci-dessous, imprimez, signez en deux exemplaires originaux (un pour "
        "chaque partie)."
    )

    d.section("Les parties")
    d.field_row("Nom et prénom(s) du bailleur")
    d.field_row("Adresse du bailleur", height=28, multiline=True)
    d.field_row("Nom et prénom(s) du locataire")
    d.field_row("Adresse du locataire", height=28, multiline=True)

    d.section("Article 1 — Objet")
    d.paragraph("Le bailleur donne en location au locataire, qui accepte, le logement suivant :")
    d.field_row("Adresse complète du logement, description sommaire (pièces, dépendances)", height=32, multiline=True)

    d.section("Article 2 — Durée")
    d.field_pair("Durée du bail", "Date de prise d'effet")
    d.paragraph(
        "Un bail écrit à durée fixe cesse de plein droit à l'expiration du terme, sans "
        "qu'un congé soit nécessaire (art. 1737, Code civil)."
    )
    d.checkbox_row("Renouvellement tacite prévu :", ["Oui", "Non"])

    d.section("Article 3 — Loyer")
    d.field_pair("Loyer mensuel (francs CFA)", "Modalité de paiement (d'avance / à terme échu, date)")

    d.section("Article 4 — Dépôt de garantie")
    d.paragraph(
        "Le Code civil togolais ne fixe aucun plafond ni aucune durée pour un dépôt de "
        "garantie en espèces : son montant et ses conditions de restitution sont donc "
        "fixés ici, d'un commun accord."
    )
    d.field_pair("Montant du dépôt (ou nb. de mois de loyer)", "Délai de restitution après la sortie des lieux")

    d.section("Article 5 — État des lieux")
    d.paragraph(
        "Un état des lieux contradictoire est établi à l'entrée et à la sortie. À "
        "défaut d'état des lieux, le locataire est présumé avoir reçu le logement en "
        "bon état de réparations locatives (art. 1731, Code civil)."
    )

    d.section("Article 6 — Obligations du bailleur")
    d.paragraph(
        "Le bailleur est tenu de délivrer le logement en bon état, d'y faire les "
        "réparations nécessaires autres que locatives, et d'en assurer la jouissance "
        "paisible pendant toute la durée du bail (art. 1719 et 1720, Code civil)."
    )

    d.section("Article 7 — Obligations du locataire")
    d.paragraph(
        "Le locataire doit user du logement \"en bon père de famille\" et payer le "
        "loyer aux termes convenus (art. 1728, Code civil). Il répond des dégradations "
        "survenues pendant qu'il occupe les lieux, sauf à prouver qu'elles ne lui sont "
        "pas imputables (art. 1732), et répond de l'incendie sauf cas fortuit, force "
        "majeure ou vice de construction (art. 1733)."
    )

    d.section("Article 8 — Résiliation / congé")
    d.paragraph(
        "La loi n'impose pas de préavis chiffré pour un bail écrit à durée fixe (art. "
        "1736 et 1759, Code civil) : c'est donc le préavis convenu ci-dessous qui fait foi."
    )
    d.field_row("Préavis convenu entre les parties")

    d.section("Article 9 — Garant (le cas échéant)")
    d.paragraph(
        "Le garant désigné ci-dessous se porte caution solidaire du paiement du loyer "
        "et des charges, dans les conditions des articles 2011 et suivants du Code civil."
    )
    d.field_row("Nom, prénom et adresse du garant (laisser vide si aucun)", height=24, multiline=True)

    d.section("Fait et signé")
    d.field_pair("Fait à (ville)", "Le (date)")
    d.spacer(10)
    d.signature_blocks("Le bailleur", "Le locataire")

    d.save()
    print("écrit :", path)


# ---------------------------------------------------------------------------
# 2 & 3. LETTRES DE RÉSILIATION (CONGÉ)
# ---------------------------------------------------------------------------

def build_resiliation(expediteur: str, destinataire: str, filename: str, is_bailleur: bool):
    title = f"Lettre de résiliation de bail (congé) — par le {expediteur}"
    path = os.path.join(OUT_DIR, filename)
    d = DocBuilder(path, title)

    d.paragraph(
        "Important : le Code civil togolais ne fixe pas de délai de préavis chiffré "
        "pour un bail écrit à durée fixe (il cesse de plein droit à son terme, art. "
        "1737) ; pour le reste, c'est \"l'usage des lieux\" qui prime, ou le préavis "
        "écrit dans votre contrat (art. 1736, 1759, Code civil) — pas un nombre de "
        "mois fixé par la loi."
    )

    d.section("Informations à compléter")
    d.field_row(f"Nom et prénom(s) du {expediteur}")
    d.field_row("Adresse de l'expéditeur", height=24, multiline=True)
    d.field_pair("Ville", "Date d'envoi")
    d.field_row(f"Nom et prénom(s) du {destinataire}")
    d.field_row("Adresse du destinataire", height=24, multiline=True)
    d.field_row("Adresse du logement loué", height=24, multiline=True)
    d.field_pair("Date de signature du contrat de bail", "Date de départ / de libération des lieux souhaitée")
    d.field_row("Préavis respecté (durée convenue dans le contrat, ou usage local)")
    if is_bailleur:
        d.field_row("Motif du congé (facultatif : reprise du logement, vente, autre)")

    d.section("Mode d'envoi recommandé")
    d.checkbox_row(
        "Cochez :",
        ["Lettre recommandée avec accusé de réception", "Remise en main propre contre décharge datée et signée"],
    )

    d.section("Corps de la lettre (à recopier ou imprimer tel quel)")
    if not is_bailleur:
        d.paragraph(
            "Madame, Monsieur, Par la présente, je vous notifie mon congé concernant le "
            "logement que je loue auprès de vous (adresse ci-dessus), en vertu du contrat "
            "de bail signé à la date indiquée ci-dessus. Je quitterai les lieux à la date "
            "indiquée ci-dessus, dans le respect du préavis convenu. Je vous prie de bien "
            "vouloir organiser avec moi un état des lieux de sortie à cette date, ainsi "
            "que la restitution du dépôt de garantie versé à mon entrée dans les lieux, "
            "selon les conditions prévues au contrat. Veuillez agréer, Madame, Monsieur, "
            "l'expression de mes salutations distinguées."
        )
    else:
        d.paragraph(
            "Madame, Monsieur, Par la présente, je vous notifie mon congé concernant le "
            "logement loué (adresse ci-dessus), en vertu du contrat de bail signé à la "
            "date indiquée ci-dessus. Je vous demande de libérer les lieux à la date "
            "indiquée ci-dessus, dans le respect du préavis convenu. Un état des lieux de "
            "sortie sera organisé à cette date, suivi de la restitution du dépôt de "
            "garantie, déduction faite le cas échéant des dégradations constatées, "
            "conformément aux articles 1730 et 1731 du Code civil. Veuillez agréer, "
            "Madame, Monsieur, l'expression de mes salutations distinguées."
        )

    d.spacer(10)
    d.c.setFont("Helvetica", BODY_SIZE)
    d._new_page_if_needed(60)
    d.c.drawString(MARGIN, d.y, "Signature :")
    d.y -= 40
    d.c.line(MARGIN, d.y, MARGIN + 200, d.y)

    d.save()
    print("écrit :", path)


if __name__ == "__main__":
    os.makedirs(OUT_DIR, exist_ok=True)
    build_bail()
    build_resiliation("locataire", "bailleur", "resiliation-conge-locataire.pdf", is_bailleur=False)
    build_resiliation("bailleur", "locataire", "resiliation-conge-bailleur.pdf", is_bailleur=True)
