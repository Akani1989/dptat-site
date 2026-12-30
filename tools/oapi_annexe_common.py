#!/usr/bin/env python3
"""
Parseur commun pour les Annexes techniques de l'Accord de Bangui (OAPI).

Factorisé après l'Annexe II pour éviter de recopier le même code à chaque
nouvelle Annexe (voir docs/ARCHITECTURE.md §1.42-§1.43) : chaque Annexe est
une subdivision du même PDF source (texte de base + 10 Annexes), bornée
entre deux marqueurs "Annexe N - <titre>", avec sa propre numérotation
d'articles (Art.1.- à Art.K.-) et une hiérarchie Titre > Section.

Chaque script tools/build_oapi_annexeN_json.py importe ce module et ne
fournit que ce qui est spécifique à son Annexe (marqueurs, nombre
d'articles attendu, métadonnées) — voir build_oapi_annexe2_json.py (le
dernier à utiliser l'ancienne version non factorisée) pour la forme
"dépliée" équivalente.
"""

from __future__ import annotations

import hashlib
import re
import subprocess

HEADER_FOOTER_RE = re.compile(
    r"^\s*Accord de Bangui révisé 2015\s*\d*\s*$|"
    r"^\s*www\.droit-afrique\.com.*OAPI\s*$",
)

TITRE_RE = re.compile(r"^\s*Titre\s+(\d+)\s*-\s*(.+?)\s*$")
SECTION_RE = re.compile(r"^\s*Section\s+(\d+)\s*-\s*(.+?)\s*$")
ARTICLE_RE = re.compile(r"^Art\.(\d+)\.-\s*(.*)$")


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


def _clean_lines(raw: str) -> list[str]:
    return [line for line in raw.split("\n") if not HEADER_FOOTER_RE.match(line)]


def _normalize_para(s: str) -> str:
    chunks = re.split(r"\n\s*(?=(?:\d+\)\s|[a-z]+\)\s))", s)
    cleaned = []
    for c in chunks:
        c = c.replace("\n", " ")
        c = re.sub(r"[ \t]+", " ", c).strip()
        if c:
            cleaned.append(c)
    return " ".join(cleaned)


def extract_articles(raw: str, start_marker: str, end_marker: str) -> list[tuple[str, str, str]]:
    """Retourne une liste de (numéro, titre, contenu) pour les articles
    trouvés entre start_marker et end_marker dans le texte brut `raw`
    (déjà extrait du PDF par extract_full_text)."""
    lines = _clean_lines(raw)
    joined = "\n".join(lines)
    joined = re.sub(r"(\w)-\n\s*(\w)", r"\1\2", joined)

    start = joined.index(start_marker)
    end = joined.index(end_marker)
    body = joined[start + len(start_marker):end]

    # Les titres de Titre/Section s'étalent parfois sur deux lignes
    # physiques dans la mise en page du PDF (voir Annexe I,
    # docs/ARCHITECTURE.md §1.42) : refusionnés avant le parsing
    # ligne-à-ligne pour ne jamais tronquer un libellé.
    raw_lines = body.split("\n")
    merged_lines: list[str] = []
    i = 0
    while i < len(raw_lines):
        line = raw_lines[i]
        if TITRE_RE.match(line) or SECTION_RE.match(line):
            j = i + 1
            while j < len(raw_lines) and raw_lines[j].strip() and not (
                TITRE_RE.match(raw_lines[j]) or SECTION_RE.match(raw_lines[j]) or ARTICLE_RE.match(raw_lines[j])
            ):
                line = line.rstrip() + " " + raw_lines[j].strip()
                j += 1
            merged_lines.append(line)
            i = j
        else:
            merged_lines.append(line)
            i += 1
    body_lines = merged_lines

    articles: list[tuple[str, str, str]] = []
    current_num = None
    current_title = ""
    current_lines: list[str] = []
    current_heading = {"val": None}
    pending_heading = {"val": None}

    def flush():
        nonlocal current_num, current_title, current_lines
        if current_num is not None:
            content = _normalize_para("\n".join(current_lines))
            if current_heading["val"]:
                content = current_heading["val"] + " " + content
            articles.append((current_num, current_title, content))
            current_num, current_title, current_lines = None, "", []
            current_heading["val"] = None

    for line in body_lines:
        m_titre = TITRE_RE.match(line)
        if m_titre:
            pending_heading["val"] = f"[TITRE {m_titre.group(1)} : {m_titre.group(2).strip()}]"
            continue
        m_section = SECTION_RE.match(line)
        if m_section:
            prev = pending_heading["val"]
            section_tag = f"[Section {m_section.group(1)} : {m_section.group(2).strip()}]"
            pending_heading["val"] = f"{prev} {section_tag}" if prev else section_tag
            continue
        m_art = ARTICLE_RE.match(line)
        if m_art:
            flush()
            current_heading["val"] = pending_heading["val"]
            pending_heading["val"] = None
            current_num = m_art.group(1)
            current_title = m_art.group(2).strip()
            continue
        if current_num is not None:
            current_lines.append(line)
    flush()

    return articles


def check_coverage(articles: list[tuple[str, str, str]], expected_max: int) -> tuple[list[int], list[int]]:
    """Retourne (numéros manquants, numéros en double) pour un article
    attendu de 1 à expected_max inclus."""
    numeric_seen = sorted(int(n) for n in (a[0] for a in articles))
    expected = list(range(1, expected_max + 1))
    missing = [n for n in expected if n not in numeric_seen]
    dupes = [n for n in set(numeric_seen) if numeric_seen.count(n) > 1]
    return missing, dupes


def collect_headings(articles: list[tuple[str, str, str]]) -> list[tuple[str, str]]:
    """Pour vérification/documentation : liste (numéro du 1er article, tag)
    de chaque Titre/Section rencontré, dans l'ordre, sans doublon."""
    seen = set()
    out = []
    for num, _title, content in articles:
        for m in re.finditer(r"\[(TITRE|Section)[^\]]*\]", content):
            tag = m.group(0)
            if tag not in seen:
                seen.add(tag)
                out.append((num, tag))
    return out
