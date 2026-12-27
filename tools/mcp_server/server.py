#!/usr/bin/env python3
"""
Serveur MCP — Droit Pour Tous Au Togo
=====================================

Expose, via le Model Context Protocol (MCP), le même corpus juridique
togolais que le site statique (https://akani1989.github.io/dptat-site/) :
31 textes de loi, plus de 14 300 articles, chacun relié à sa source
officielle et à son empreinte SHA-256.

RÈGLE NON NÉGOCIABLE DU PROJET, VALABLE ICI AUSSI :
Ce serveur ne reformule, ne résume et n'invente JAMAIS de texte de loi.
Chaque outil renvoie soit le texte officiel exact tel qu'il est stocké
dans le corpus, soit une absence de résultat. Si un assistant IA utilise
ce serveur, il doit citer le texte renvoyé tel quel et mentionner sa
source — jamais le paraphraser comme si c'était la loi elle-même.

Ce serveur est un outil à part, optionnel, pour les professionnels et
développeurs qui veulent interroger le corpus depuis un assistant IA
(Claude Desktop, Claude Code, etc.) plutôt que depuis un navigateur.
Il ne remplace pas le site public, qui reste 100% statique, gratuit et
sans serveur : ce programme lit les mêmes fichiers JSON en local, mais
doit être lancé par celui qui veut s'en servir (voir README.md).

Installation :
    pip install -r requirements.txt

Lancement direct (transport stdio, pour un client MCP local) :
    python3 server.py

Configuration client : voir README.md.
"""

from __future__ import annotations

import json
import os
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any

from mcp.server.mcpserver import MCPServer

# ---------------------------------------------------------------------------
# Localisation du corpus : par défaut, le dossier assets/data du dépôt
# principal (deux niveaux au-dessus de ce fichier : tools/mcp_server/ -> racine).
# Peut être surchargé avec la variable d'environnement DPTAT_DATA_DIR, par
# exemple si le corpus grossit et migre vers un autre emplacement un jour.
# ---------------------------------------------------------------------------
DEFAULT_DATA_DIR = Path(__file__).resolve().parent.parent.parent / "assets" / "data"
DATA_DIR = Path(os.environ.get("DPTAT_DATA_DIR", str(DEFAULT_DATA_DIR))).resolve()

LAWYERS_FILE = "lawyers.json"

INSTRUCTIONS = """\
Ce serveur donne accès au corpus juridique togolais vérifié du projet
« Droit Pour Tous Au Togo » (31 textes de loi, plus de 14 300 articles).

Règle à respecter strictement dans toutes tes réponses : ne jamais
reformuler, résumer ou compléter de mémoire un article de loi. Utilise
toujours le texte exact renvoyé par ces outils (champ "content"), et
cite systématiquement sa source (champ "source" : loi, numéro, Journal
Officiel, empreinte SHA-256). Si un outil ne renvoie aucun résultat,
dis-le clairement plutôt que de deviner ce que la loi pourrait dire.

Commence en général par `lister_textes` ou `chercher_articles` pour
situer le bon texte, puis `obtenir_article` pour le texte exact d'un
article précis si besoin.
"""

mcp = MCPServer(
    name="dptat-corpus",
    title="Droit Pour Tous Au Togo — Corpus juridique",
    description=(
        "Recherche et lecture du corpus juridique togolais vérifié "
        "(31 textes, 14 300+ articles sourcés) et de l'annuaire des avocats."
    ),
    instructions=INSTRUCTIONS,
    version="1.0.0",
    website_url="https://akani1989.github.io/dptat-site/",
)


# ---------------------------------------------------------------------------
# Chargement et index du corpus
# ---------------------------------------------------------------------------

def _strip_accents(s: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn"
    )


def _normalize(s: str) -> str:
    return _strip_accents(str(s or "")).lower()


def _iter_articles(node: dict | list, trail: list[str]) -> list[tuple[list[str], dict]]:
    """Parcourt récursivement sections/subsections/chapitres/titres/livres,
    pour rester robuste même si un futur texte importé a une structure plus
    profonde que le format plat habituel (section -> articles)."""
    out: list[tuple[list[str], dict]] = []
    if isinstance(node, dict):
        label = node.get("label") or node.get("title") or node.get("nom")
        new_trail = trail + [label] if label else trail
        for art in node.get("articles", []) or []:
            out.append((new_trail, art))
        for key in ("sections", "subsections", "chapitres", "titres", "livres"):
            for child in node.get(key, []) or []:
                out.extend(_iter_articles(child, new_trail))
    elif isinstance(node, list):
        for child in node:
            out.extend(_iter_articles(child, trail))
    return out


class LegalText:
    """Un texte de loi chargé en mémoire (un fichier JSON du corpus)."""

    def __init__(self, source_id: str, path: Path):
        self.source_id = source_id
        self.path = path
        with open(path, "r", encoding="utf-8") as f:
            self.raw: dict[str, Any] = json.load(f)
        self.meta = self.raw.get("meta", {}) or {}
        self.title = self.raw.get("title", "")
        self.short_title = self.raw.get("shortTitle", "") or self.title
        self.subtitle = self.raw.get("subtitle", "")
        self.provenance = self.raw.get("provenance", "")
        self.sections = self.raw.get("sections", []) or []
        # (trail_de_labels, article_dict) pour chaque article, à plat.
        self.flat_articles = _iter_articles({"sections": self.sections}, [])

    def summary(self) -> dict[str, Any]:
        return {
            "code": self.source_id,
            "titre": self.title,
            "titre_court": self.short_title,
            "sous_titre": self.subtitle,
            "nombre_articles": len(self.flat_articles),
            "loi": self.meta.get("law_title"),
            "numero_loi": self.meta.get("law_number"),
            "journal_officiel": self.meta.get("journal_officiel_ref"),
            "date_adoption": self.meta.get("adoption_date"),
            "sha256_source": self.meta.get("checksum_sha256"),
        }

    def source_block(self) -> dict[str, Any]:
        return {
            "code": self.source_id,
            "loi": self.meta.get("law_title"),
            "numero_loi": self.meta.get("law_number"),
            "journal_officiel": self.meta.get("journal_officiel_ref"),
            "sha256_source": self.meta.get("checksum_sha256"),
            "provenance": self.provenance,
            "url_site": f"https://akani1989.github.io/dptat-site/sources.html#{self.source_id}",
        }


def _load_corpus() -> dict[str, LegalText]:
    texts: dict[str, LegalText] = {}
    if not DATA_DIR.is_dir():
        print(f"[dptat-mcp] ATTENTION : dossier corpus introuvable : {DATA_DIR}", file=sys.stderr)
        return texts
    for path in sorted(DATA_DIR.glob("*.json")):
        if path.name == LAWYERS_FILE:
            continue
        source_id = path.stem
        try:
            texts[source_id] = LegalText(source_id, path)
        except Exception as exc:  # un fichier corrompu ne doit pas bloquer tout le serveur
            print(f"[dptat-mcp] Impossible de charger {path.name} : {exc}", file=sys.stderr)
    return texts


def _load_lawyers() -> tuple[list[dict], Any]:
    path = DATA_DIR / LAWYERS_FILE
    if not path.is_file():
        return [], None
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data.get("lawyers", []) or [], data.get("provenance")


CORPUS: dict[str, LegalText] = _load_corpus()
LAWYERS, LAWYERS_PROVENANCE = _load_lawyers()


# ---------------------------------------------------------------------------
# Correspondance de numéro d'article ("Article premier", "Art. 12", "12"...)
# ---------------------------------------------------------------------------

_WORD_NUMBERS = {
    "premier": "1", "preliminaire": "0",
}


def _normalize_article_num(raw: str) -> str:
    s = _normalize(raw)
    s = re.sub(r"\bart(icle)?s?\.?\b", "", s)
    s = s.strip(" .°-")
    for word, digit in _WORD_NUMBERS.items():
        s = s.replace(word, digit)
    s = re.sub(r"[^a-z0-9]+", "", s)
    return s


# ---------------------------------------------------------------------------
# Outils MCP
# ---------------------------------------------------------------------------

@mcp.tool(
    description=(
        "Liste les 31 textes de loi togolais disponibles dans le corpus, avec "
        "leur identifiant (code), leur titre officiel, leur nombre d'articles "
        "vérifiés et leur empreinte SHA-256. À utiliser en premier pour savoir "
        "quel `code` passer aux autres outils."
    )
)
def lister_textes() -> dict[str, Any]:
    textes = [t.summary() for t in CORPUS.values()]
    textes.sort(key=lambda t: t["titre_court"] or "")
    return {
        "nombre_textes": len(textes),
        "nombre_articles_total": sum(t["nombre_articles"] for t in textes),
        "textes": textes,
        "avertissement": (
            "Chaque article renvoyé par ce serveur est le texte officiel exact, "
            "jamais une reformulation. Toujours citer la source."
        ),
    }


@mcp.tool(
    description=(
        "Recherche plein texte (insensible aux accents et à la casse) dans le "
        "corpus juridique togolais vérifié. Renvoie les articles réels qui "
        "contiennent le plus de mots de la requête, avec leur texte intégral "
        "et leur source — jamais un résumé généré. Utile pour répondre à une "
        "question comme « que dit la loi togolaise sur le licenciement ? »."
    )
)
def chercher_articles(
    requete: str,
    code: str | None = None,
    limite: int = 10,
) -> dict[str, Any]:
    requete = (requete or "").strip()
    if not requete:
        return {"erreur": "Le paramètre 'requete' est vide."}
    limite = max(1, min(int(limite or 10), 50))

    mots = [m for m in re.split(r"\s+", _normalize(requete)) if len(m) >= 2]
    if not mots:
        return {"erreur": "La requête ne contient aucun mot exploitable (2 caractères minimum)."}

    textes = CORPUS.values()
    if code:
        if code not in CORPUS:
            return {
                "erreur": f"Code inconnu : {code!r}. Utilise l'outil lister_textes pour voir les codes valides.",
            }
        textes = [CORPUS[code]]

    resultats = []
    for texte in textes:
        for trail, art in texte.flat_articles:
            hay = _normalize(f"{art.get('num', '')} {art.get('content', '')}")
            score = sum(1 for m in mots if m in hay)
            if score > 0:
                resultats.append((score, texte, trail, art))

    resultats.sort(key=lambda r: r[0], reverse=True)
    resultats = resultats[:limite]

    return {
        "requete": requete,
        "nombre_resultats": len(resultats),
        "resultats": [
            {
                "score": score,
                "code": texte.source_id,
                "texte": texte.short_title,
                "section": " / ".join(filter(None, trail)) or None,
                "article": art.get("num"),
                "content": art.get("content"),
                "a_verifier": bool(art.get("needsReview")),
                "source": texte.source_block(),
            }
            for score, texte, trail, art in resultats
        ],
        "avertissement": (
            "Ces extraits sont les articles réels du corpus, non reformulés. "
            "Cite-les tels quels avec leur source."
        ),
    }


@mcp.tool(
    description=(
        "Renvoie le texte exact d'un article précis d'un texte de loi donné, "
        "identifié par son 'code' (voir lister_textes) et son numéro d'article "
        "(ex: '12', 'Art. 12', 'Article premier'). Jamais de reformulation."
    )
)
def obtenir_article(code: str, numero: str) -> dict[str, Any]:
    if code not in CORPUS:
        return {"erreur": f"Code inconnu : {code!r}. Utilise l'outil lister_textes pour voir les codes valides."}
    texte = CORPUS[code]
    cible = _normalize_article_num(numero)
    if not cible:
        return {"erreur": f"Numéro d'article non reconnu : {numero!r}."}

    for trail, art in texte.flat_articles:
        if _normalize_article_num(art.get("num", "")) == cible:
            return {
                "code": texte.source_id,
                "texte": texte.short_title,
                "section": " / ".join(filter(None, trail)) or None,
                "article": art.get("num"),
                "content": art.get("content"),
                "a_verifier": bool(art.get("needsReview")),
                "source": texte.source_block(),
            }

    return {
        "erreur": (
            f"Aucun article {numero!r} trouvé dans {texte.short_title!r}. "
            "Vérifie le numéro, ou utilise chercher_articles pour une recherche plus large."
        )
    }


@mcp.tool(
    description=(
        "Renvoie le texte intégral (ou une tranche paginée) d'un texte de loi "
        "complet, section par section, avec chaque article verbatim. À utiliser "
        "avec parcimonie sur les textes longs (ex: Code civil, 2200+ articles) : "
        "préférer chercher_articles pour une question ciblée, et paginer ici "
        "avec 'decalage'/'limite' si le texte complet est vraiment nécessaire."
    )
)
def obtenir_texte_integral(
    code: str,
    section_id: str | None = None,
    decalage: int = 0,
    limite: int = 100,
) -> dict[str, Any]:
    if code not in CORPUS:
        return {"erreur": f"Code inconnu : {code!r}. Utilise l'outil lister_textes pour voir les codes valides."}
    texte = CORPUS[code]
    limite = max(1, min(int(limite or 100), 300))
    decalage = max(0, int(decalage or 0))

    flat = texte.flat_articles
    if section_id:
        flat = [
            (trail, art) for trail, art in flat
            if any(section_id.lower() in (t or "").lower() for t in trail)
        ]
        if not flat:
            return {"erreur": f"Aucune section correspondant à {section_id!r} dans {texte.short_title!r}."}

    tranche = flat[decalage:decalage + limite]
    return {
        "code": texte.source_id,
        "texte": texte.short_title,
        "nombre_articles_total": len(flat),
        "decalage": decalage,
        "nombre_articles_renvoyes": len(tranche),
        "articles": [
            {
                "section": " / ".join(filter(None, trail)) or None,
                "article": art.get("num"),
                "content": art.get("content"),
                "a_verifier": bool(art.get("needsReview")),
            }
            for trail, art in tranche
        ],
        "source": texte.source_block(),
        "suite": (
            f"Il reste {len(flat) - decalage - len(tranche)} article(s). "
            f"Rappelle cet outil avec decalage={decalage + len(tranche)} pour continuer."
            if decalage + len(tranche) < len(flat) else None
        ),
    }


@mcp.tool(
    description=(
        "Renvoie les informations de provenance et de vérification d'un texte "
        "de loi : référence du Journal Officiel, numéro de loi, empreinte "
        "SHA-256 du PDF source, et méthode d'extraction. Utile pour vérifier "
        "la fiabilité d'un texte avant de le citer."
    )
)
def verifier_source(code: str) -> dict[str, Any]:
    if code not in CORPUS:
        return {"erreur": f"Code inconnu : {code!r}. Utilise l'outil lister_textes pour voir les codes valides."}
    texte = CORPUS[code]
    return {
        **texte.source_block(),
        "provenance_detaillee": texte.provenance,
        "methode": (
            "PDF officiel téléchargé depuis sa source (Journal Officiel, FAOLEX...), "
            "empreinte SHA-256 calculée avant tout traitement, texte découpé article "
            "par article par un parseur Rust ou relu manuellement, sans reformulation "
            "ni résumé automatique. Tout passage ambigu est marqué « à vérifier »."
        ),
    }


@mcp.tool(
    description=(
        "Recherche dans l'annuaire des avocats référencés (ville et/ou spécialité "
        "et/ou nom). Source secondaire documentée, en attente d'un accès à la "
        "liste officielle du Barreau du Togo — à mentionner si on cite ces résultats."
    )
)
def chercher_avocat(
    ville: str | None = None,
    specialite: str | None = None,
    nom: str | None = None,
) -> dict[str, Any]:
    def match(lw: dict) -> bool:
        if ville and ville.strip():
            if _normalize(ville) not in _normalize(lw.get("city", "")):
                return False
        if specialite and specialite.strip():
            if _normalize(specialite) not in _normalize(lw.get("specialty", "")):
                return False
        if nom and nom.strip():
            if _normalize(nom) not in _normalize(lw.get("name", "")):
                return False
        return True

    resultats = [lw for lw in LAWYERS if match(lw)]
    return {
        "nombre_resultats": len(resultats),
        "avocats": resultats,
        "provenance": LAWYERS_PROVENANCE,
        "avertissement": (
            "Source secondaire, liste non exhaustive — ne pas présenter comme "
            "la liste officielle du Barreau du Togo."
        ),
    }


def main() -> None:
    if not CORPUS:
        print(
            f"[dptat-mcp] Aucun texte chargé depuis {DATA_DIR} — vérifie DPTAT_DATA_DIR.",
            file=sys.stderr,
        )
    else:
        print(
            f"[dptat-mcp] {len(CORPUS)} textes chargés depuis {DATA_DIR} "
            f"({sum(len(t.flat_articles) for t in CORPUS.values())} articles), "
            f"{len(LAWYERS)} avocats.",
            file=sys.stderr,
        )
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
