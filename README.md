# Droit Pour Tous Au Togo

Centraliser le droit togolais, bien catégorisé, avec une recherche rapide — et le rendre accessible à tous les
citoyens, étudiants et professionnels du droit, de manière moderne et **vérifiable**.

> **Règle d'or du projet : jamais de texte de loi inventé.** Chaque article affiché sur le site provient d'un
> document officiel téléchargé, dont l'empreinte (SHA-256) est conservée, et qui est découpé automatiquement
> sans reformulation. Voir [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) pour le détail du pipeline.

Ce document s'adresse à **toute personne qui reprend ce projet** — y compris une IA différente de celle qui l'a
écrit au départ. Il ne suppose aucune connaissance préalable du projet.

---

## 1. Qu'est-ce que c'est, concrètement ?

Un site 100% statique (HTML/CSS/JS, sans backend, sans base de données) qui affiche :

- un **export EPUB par texte** (`epub/*.epub`), pour lire le corpus hors-ligne sur une liseuse ;
- la **Constitution togolaise** (texte intégral, 125 articles) ;
- le **Code civil togolais** (1956, toujours en vigueur — extraction intégrale, 2212 des 2281 articles, voir docs/ARCHITECTURE.md pour les quelques numéros manquants documentés) ;
- le **Nouveau Code pénal togolais** (2015, toujours en vigueur — extraction intégrale, 1206 articles, couverture complète sans trou ni doublon) ;
- l'**AUSCGIE** (droit OHADA des sociétés commerciales et du GIE, 2014, directement applicable au Togo — extraction intégrale, 1103 articles) ;
- le **Code des personnes et de la famille** (2012, toujours en vigueur — extraction intégrale, 734 articles, couverture complète sans trou ni doublon) ;
- le **Code foncier et domanial** (2018, toujours en vigueur — extraction intégrale, 724 articles, couverture complète sans trou ni doublon) ;
- le **Code général des impôts + Livre des procédures fiscales** (consolidé OTR 2025 — extraction intégrale, 1197 articles au total, couverture complète sans trou ni doublon) ;
- le **Code de procédure pénale** (1983, toujours en vigueur — extraction intégrale, 562 articles) ;
- le **Code de l'enfant** (2007, toujours en vigueur — intégral, 457 articles ; seule source accessible étant un scan du Journal Officiel, le texte a été retranscrit manuellement page par page plutôt qu'extrait automatiquement, voir docs/ARCHITECTURE.md §1.9) ;
- le **Code de la marine marchande** (2016, toujours en vigueur — intégral, 539 articles, couverture complète sans trou ni doublon ; source étant également un scan du Journal Officiel, texte retranscrit manuellement page par page, voir docs/ARCHITECTURE.md §1.10) ;
- l'**AUSCOOP** (Acte uniforme OHADA relatif au droit des sociétés coopératives, 2010 — intégral, 397 articles, couverture complète sans trou ni doublon ; PDF typographié propre hébergé par FAOLEX, extraction automatique sans transcription manuelle, voir docs/ARCHITECTURE.md §1.11) ;
- le **Code du travail togolais** (Loi n°2021-012 du 18/06/2021 — intégral, 378 articles, couverture complète sans trou ni doublon ; PDF typographié propre sur deux colonnes hébergé par FAOLEX, extraction automatique par coordonnées (`pdfplumber`), voir docs/ARCHITECTURE.md §1.12) ;
- le **Traité CIMA** (signé à Yaoundé le 10/07/1992 — intégral, 69 articles, couverture complète sans trou ni doublon ; PDF typographié propre hébergé par le site officiel de la CIMA, extraction automatique sans transcription manuelle, voir docs/ARCHITECTURE.md §1.13) ;
- le **Code des assurances CIMA** (Nouvelle Edition 2019 — intégral, 644 articles sur 8 Livres, couverture complète sans trou ni doublon dans chaque Livre ; même PDF source que le Traité CIMA, texte distinct, voir docs/ARCHITECTURE.md §1.13) ;
- le **Code de procédure civile** (Loi n°2021-007 du 21/04/2021 — intégral, 345 articles, couverture complète sans trou ni doublon ; PDF droit-afrique.com récupéré via un miroir le temps que les sources habituelles soient indisponibles, voir docs/ARCHITECTURE.md §1.14) ;
- l'**AUPSRVE** (Acte uniforme OHADA portant organisation des procédures simplifiées de recouvrement et des voies d'exécution, adopté le 17/10/2023 — intégral, 448 articles (338 numéros de base + 110 insertions), couverture complète sans trou ni doublon ; scan de l'acte signé hébergé par le site officiel de l'OHADA, texte reconstruit par OCR (`pdftoppm` + `tesseract`), voir docs/ARCHITECTURE.md §1.15) ;
- la loi sur la **Décentralisation et les libertés locales** (Loi n°2007-011 du 13/03/2007, modifiée par les lois n°2018-003 et n°2019-006 — version consolidée, intégrale, 389 articles dont 70 explicitement abrogés par le texte lui-même ; PDF droit-afrique.com typographié propre récupéré via lqdd.org, voir docs/ARCHITECTURE.md §1.16) ;
- l'**AUDCG** (Acte uniforme OHADA portant sur le droit commercial général, adopté le 15/12/2010 — intégral, 307 articles, couverture complète sans trou ni doublon, zéro anomalie ; PDF droit-afrique.com typographié propre hébergé par FAOLEX, texte composé avec césure de mots en fin de ligne, corrigée par une passe dédiée, voir docs/ARCHITECTURE.md §1.17) ;
- le **Code électoral du Togo** (Ordonnance n°2024-003/PR du 05/11/2024 — intégral, 261 articles, couverture complète sans trou ni doublon ; Journal Officiel togolais en deux colonnes par page (premier cas du corpus), extraction par blocs positionnés (PyMuPDF), voir docs/ARCHITECTURE.md §1.18) ;
- l'**AUPCAP** (Acte uniforme OHADA portant organisation des procédures collectives d'apurement du passif, révisé le 10/09/2015 — intégral, 377 articles (258 numéros de base + insertions de 2015), couverture complète sans trou ni doublon non expliqué ; 1 anomalie majeure récupérée (Art. 214 absent du PDF source, contenu retrouvé et position confirmée par vérification croisée avec une source indépendante), voir docs/ARCHITECTURE.md §1.19) ;
- le **Code des douanes du Togo** (Loi n°2018-007 du 25/06/2018 — 396 articles + 78 entrées de lexique (401 attendus) ; premier PDF du corpus sans aucune couche de texte (scan pur), texte intégralement reconstruit par OCR et relu/corrigé page par page ; 2 pages physiques du scan intégralement absentes, jamais comblées (5 numéros d'article documentés comme manquants), voir docs/ARCHITECTURE.md §1.20) ;
- l'**AUS** (Acte uniforme OHADA portant organisation des sûretés, adopté le 15/12/2010 à Lomé — intégral, 228 articles, couverture complète sans trou ni doublon, zéro anomalie ; source Journal Officiel de l'OHADA lui-même, même défaut de césure typographique que l'AUDCG, hiérarchie à 4 niveaux Titre/Chapitre/Section/Sous-section, voir docs/ARCHITECTURE.md §1.21) ;
- le **Code de la presse et de la communication** (Loi n°2020-001 du 07/01/2020 — intégral, 180 articles, couverture complète de l'Article 1 à l'Article 181 avec le seul trou attendu à l'Article 17, confirmé présent dans le texte officiel lui-même ; source la plus difficile à localiser du corpus à ce jour, récupérée via lqdd.org ; hiérarchie à 4 niveaux Titre/Chapitre/Section/Sous-section, voir docs/ARCHITECTURE.md §1.22) ;
- le **Code de la santé publique** (Loi n°2009-007 du 15/05/2009 — intégral, 622 articles, couverture complète de l'Article 1er à l'Article 622, zéro trou ni doublon ; écart massif résolu avec une source transmise par l'utilisateur (onmt.tg) après qu'une première source autonome (scan OCR) ait révélé 622 articles réels contre 109 annoncés par LQDD ; document numérique natif extrait via PyMuPDF, hiérarchie à 5 niveaux Livre/Titre/Chapitre/Section/Sous-section, la plus profonde du corpus, voir docs/ARCHITECTURE.md §1.23) ;
- le **Code de la route** (Loi n°2013-011 du 07/06/2013 — intégral, 30 articles, couverture complète de l'Article premier à l'Article 30, zéro trou ni doublon ; troisième source tentée après qu'un premier lien ait été bloqué par un certificat TLS expiré côté serveur ; document numérique natif (Microsoft Word), hiérarchie à 2 niveaux Chapitre/Section, la plus simple du corpus, voir docs/ARCHITECTURE.md §1.24) ;
- le **Code minier** (Loi n°96-004/PR du 26/02/1996, 65 articles, zéro trou ni doublon, 3 annexes tabulaires conservées) **et sa loi modificative** (Loi n°2003-012 du 04/10/2003, 3 articles propres) — un seul PDF source transmis par l'utilisateur regroupant en réalité deux textes distincts, conservés séparés et verbatim sur demande explicite de l'utilisateur, même principe que le Traité CIMA + Code des assurances CIMA, voir docs/ARCHITECTURE.md §1.25 ;
- **l'AUCTMR** (Acte uniforme OHADA relatif aux contrats de transport de marchandises par route, adopté le 22/03/2003 — intégral, 31 articles, zéro trou ni doublon ; premier texte de la Priorité 2 de l'inventaire (droit régional/international), rubriques thématiques détectées par position plutôt que par motif typographique, voir docs/ARCHITECTURE.md §1.26) ;
- **l'AUA** (Acte uniforme OHADA relatif au droit de l'arbitrage, révision adoptée à Conakry le 23/11/2017 — intégral, 36 articles numérotés + 2 sous-numérotés "3-1"/"8-1", zéro trou ni doublon ; deuxième texte de la Priorité 2, texte recréé par OCR depuis le Journal Officiel de l'OHADA lui-même après épuisement de toutes les republications trouvées, voir docs/ARCHITECTURE.md §1.27) ;
- **l'Acte uniforme relatif à la médiation** (OHADA, adopté à Conakry le 23/11/2017 — intégral, 18 articles, zéro trou ni doublon ; troisième texte de la Priorité 2, même PDF source que l'AUA (même Journal Officiel de l'OHADA, pages 5-14), même méthode OCR + relecture visuelle page par page, voir docs/ARCHITECTURE.md §1.28) ;
- **l'AUDCIF** (Acte uniforme OHADA relatif au droit comptable et à l'information financière, révision adoptée à Brazzaville le 26/01/2017 — intégral, 123 identifiants d'article dont 3 abrogés + 10 sous-numérotés, zéro trou ni doublon ; quatrième texte de la Priorité 2, hiérarchie à 2 niveaux Titre>Chapitre, voir docs/ARCHITECTURE.md §1.29) ;
- **le SYCEBNL** (Acte uniforme OHADA relatif au système comptable des entités à but non lucratif, adopté à Niamey le 22/12/2022 — intégral, 28 articles, zéro trou ni doublon ; cinquième et dernier texte identifié de la Priorité 2 parmi les Actes uniformes OHADA, PDF source réunissant en réalité deux documents distincts (l'Acte uniforme et une annexe technique de plan comptable non structurée ici), voir docs/ARCHITECTURE.md §1.30) ;
- un **annuaire d'avocats** (échantillon de 5, sourcé) ;
- une **recherche plein texte** qui tourne entièrement dans le navigateur ;
- des **espaces pédagogiques** par profil (étudiants, citoyens, cabinets, contributeurs) ;
- une **page de contribution** pour signaler des erreurs ou proposer de nouvelles sources.

Et un outil séparé, **`tools/corpus_parser`**, écrit en Rust, qui transforme un PDF officiel en JSON structuré
(article par article). C'est le pipeline qui *alimente* le site statique — il tourne à la demande (pas en continu).

Et un second outil séparé, **`tools/mcp_server`**, un serveur [MCP](https://modelcontextprotocol.io) qui expose
le même corpus (recherche, lecture d'un article précis, vérification de source, annuaire des avocats) à un
assistant IA compatible (Claude Desktop, Claude Code...). Comme `corpus_parser`, il tourne à la demande, en local,
sur la machine de qui veut s'en servir — il ne fait pas partie du site statique et ne casse pas sa promesse
« zéro serveur ». Voir `tools/mcp_server/README.md`.

## 2. Structure du projet

```
dptat-site/
├── index.html              ← page d'accueil
├── recherche.html           ← recherche plein texte
├── sources.html              ← visionneuse de corpus (Constitution, Code civil)
├── annuaire.html             ← annuaire des avocats
├── contribuer.html           ← formulaire de contribution
├── espaces/                  ← pages pédagogiques par profil
│   ├── etudiants.html
│   ├── citoyens.html
│   ├── cabinets.html
│   └── contributeurs.html
├── assets/
│   ├── css/
│   │   ├── tokens.css        ← TOUTES les variables de design (couleurs, espacements...)
│   │   └── main.css          ← styles des composants (nav, cartes, mega menu...)
│   ├── js/
│   │   ├── app.js            ← header/footer partagés + mega menu (toutes les pages)
│   │   ├── search.js         ← moteur de recherche (page recherche.html)
│   │   ├── corpus.js         ← visionneuse de corpus (page sources.html)
│   │   ├── directory.js      ← annuaire + filtres (page annuaire.html)
│   │   └── contribute.js     ← formulaire de contribution
│   ├── data/                 ← données RÉELLES consommées par le site (voir §3)
│   │   ├── constitution.json
│   │   ├── code_civil.json
│   │   ├── code_penal.json
│   │   ├── auscgie.json
│   │   ├── cpf.json
│   │   ├── foncier.json
│   │   ├── cgi.json
│   │   ├── cpp.json
│   │   ├── enfant.json
│   │   ├── marine_marchande.json
│   │   ├── auscoop.json
│   │   ├── travail.json
│   │   ├── cima_traite.json
│   │   ├── cima_assurances.json
│   │   ├── cpc.json
│   │   ├── aupsrve.json
│   │   ├── decentralisation.json
│   │   ├── audcg.json
│   │   ├── code_electoral.json
│   │   ├── aupcap.json
│   │   ├── code_douanes.json
│   │   ├── aus.json
│   │   ├── code_presse.json
│   │   ├── code_sante_publique.json
│   │   ├── code_route.json
│   │   ├── code_minier.json
│   │   ├── code_minier_modif_2003.json
│   │   ├── auctmr.json
│   │   ├── aua.json
│   │   ├── mediation.json
│   │   ├── audcif.json
│   │   ├── sycebnl.json
│   │   └── lawyers.json
│   └── partials/
│       ├── header.html       ← navigation (injectée par app.js)
│       └── footer.html
├── references/                ← PDF sources BRUTS des textes de loi (voir references/README.md)
│   ├── constitution.pdf
│   ├── code_civil.pdf
│   ├── code_penal.pdf
│   ├── auscgie.pdf
│   ├── code_personnes_famille.pdf
│   ├── code_foncier_domanial.pdf
│   ├── code_general_impots.pdf
│   ├── loi_finances_2026.pdf        ← référence seule (PDF scanné, non parsé — voir references/README.md)
│   ├── code_procedure_penale.pdf
│   ├── code_enfant.pdf              ← scan du JO, voir code_enfant_transcription.txt ci-dessous
│   ├── code_enfant_transcription.txt ← transcription manuelle vérifiée (source du build, pas le PDF — §1.9)
│   ├── code_marine_marchande.pdf     ← scan du JO, voir code_marine_marchande_transcription.txt ci-dessous
│   ├── code_marine_marchande_transcription.txt ← transcription manuelle vérifiée (source du build — §1.10)
│   ├── auscoop.pdf                   ← PDF typographié propre (FAOLEX, pas un scan — §1.11)
│   ├── code_travail.pdf              ← PDF typographié propre, deux colonnes (FAOLEX, pas un scan — §1.12)
│   ├── cima_2019.pdf                 ← PDF typographié propre (CIMA, pas un scan — §1.13) ; source
│   │                                    PARTAGÉE du Traité CIMA ET du Code des assurances CIMA (2 textes
│   │                                    distincts du corpus depuis le même PDF)
│   ├── code_procedure_civile.pdf     ← PDF typographié propre (droit-afrique.com, pas un scan — §1.14) ;
│   │                                    récupéré via un miroir lqdd.org le temps que les sources
│   │                                    habituelles soient indisponibles
│   ├── aupsrve_2023.pdf              ← scan de l'acte signé (OHADA, §1.15), texte reconstruit par
│   │                                    OCR (`pdftoppm` + `tesseract`), pas une transcription manuelle
│   ├── decentralisation_2019.pdf     ← PDF typographié propre (droit-afrique.com, pas un scan — §1.16) ;
│   │                                    version consolidée de la loi n°2007-011, récupérée via lqdd.org
│   ├── audcg_2010.pdf                ← PDF typographié propre (droit-afrique.com/FAOLEX, pas un scan —
│   │                                    §1.17) ; composé avec césure de mots en fin de ligne
│   ├── code_electoral_2024.pdf       ← PDF typographié propre (Journal Officiel togolais, pas un scan —
│   │                                    §1.18) ; composé en DEUX COLONNES par page (premier cas du corpus)
│   ├── aupcap_2015.pdf               ← PDF typographié propre (droit-afrique.com/justice.gouv.km, pas un
│   │                                    scan — §1.19) ; révision 2015, 1 article (214) récupéré par position
│   │                                    structurelle (marqueur absent du PDF, contenu présent)
│   ├── code_douanes_2018.pdf         ← SCAN PUR, aucune couche de texte (lqdd.org, §1.20) ; texte
│   │                                    reconstruit par OCR puis relu/corrigé page par page ; 2 pages
│   │                                    physiques du scan absentes, jamais comblées
│   ├── aus_2010.pdf                  ← PDF typographié propre (Journal Officiel de l'OHADA lui-même,
│   │                                    pas un scan — §1.21) ; composé avec césure de mots en fin de
│   │                                    ligne, même défaut que l'AUDCG
│   ├── code_presse_2020.pdf          ← PDF typographié propre (droit-afrique.com via lqdd.org, pas un
│   │                                    scan — §1.22) ; trou de numérotation attendu à l'Article 17,
│   │                                    confirmé dans le texte officiel lui-même
│   ├── code_sante_publique_2009.pdf  ← document numérique natif (onmt.tg, pas un scan — §1.23) ;
│   │                                    extrait via PyMuPDF (ligature "fi"), 622 articles, hiérarchie
│   │                                    à 5 niveaux, la plus profonde du corpus
│   ├── code_route_2013.pdf           ← document numérique natif (Microsoft Word, pas un scan — §1.24) ;
│   │                                    30 articles, hiérarchie à 2 niveaux, la plus simple du corpus
│   ├── code_minier_1996.pdf          ← document numérique natif (Adobe PDF Library, pas un scan — §1.25) ;
│   │                                    regroupe en fait 2 textes distincts (loi de base 1996 + loi
│   │                                    modificative 2003), conservés séparés et verbatim
│   ├── auctmr_2003.pdf               ← document numérique natif (Acrobat Distiller, pas un scan — §1.26) ;
│   │                                    31 articles, premier texte de la Priorité 2 (OHADA)
│   ├── aua_2017.pdf                  ← Journal Officiel de l'OHADA (scan/image — §1.27/§1.28) ; texte recréé
│   │                                    par OCR et relu page par page ; sert DEUX textes : l'AUA (36+2
│   │                                    articles, §1.27) ET l'Acte uniforme relatif à la médiation
│   │                                    (18 articles, §1.28), même fichier, même checksum, pas de 2e téléchargement
│   ├── audcif_2017.pdf               ← document numérique avec couche OCR Adobe Paper Capture pré-existante
│   │                                    (naturaljustice.org, pas un scan pur — §1.29) ; relecture visuelle
│   │                                    exhaustive des 38 pages, un seul en-tête réellement supprimé sans
│   │                                    trace (Article 106), hiérarchie à 2 niveaux Titre/Chapitre
│   └── sycebnl_2022.pdf              ← site officiel ohada.com (§1.30) ; PDF de 438 pages réunissant l'Acte
│                                        uniforme (pages 15-25, 28 articles, seul extrait ici) et une annexe
│                                        technique de plan comptable (hors périmètre) ; police non embarquée,
│                                        texte recréé par OCR, aucune correction de fond nécessaire
├── tools/
│   ├── corpus_parser/        ← parseur Rust (PDF officiel -> articles.json), ne contient QUE du code
│   ├── build_constitution_json.py  ← transforme articles.json -> assets/data/constitution.json
│   ├── build_code_civil_json.py    ← extrait ET structure le Code civil directement depuis son PDF
│   │                                   (pipeline différent, voir docs/ARCHITECTURE.md §1.1 — nécessite
│   │                                   `pip install --break-system-packages pdfplumber`)
│   ├── build_code_penal_json.py    ← extrait ET structure le Code pénal directement depuis son PDF
│   │                                   (pipeline dédié, voir docs/ARCHITECTURE.md §1.2 — pdftotext seul)
│   ├── build_auscgie_json.py       ← extrait ET structure l'AUSCGIE (OHADA) directement depuis son PDF
│   │                                   (pipeline dédié, voir docs/ARCHITECTURE.md §1.3 — pdftotext seul)
│   ├── build_cpf_json.py           ← extrait ET structure le Code des personnes et de la famille
│   │                                   (pipeline dédié, voir docs/ARCHITECTURE.md §1.4 — pdftotext seul)
│   ├── build_foncier_json.py       ← extrait ET structure le Code foncier et domanial
│   │                                   (pipeline dédié, voir docs/ARCHITECTURE.md §1.6 — pdftotext seul)
│   ├── build_cgi_json.py           ← extrait ET structure le Code général des impôts + LPF
│   │                                   (pipeline le plus complexe du corpus, voir docs/ARCHITECTURE.md §1.7
│   │                                   — hiérarchie à 6 niveaux, 2 numérotations indépendantes, renvois de
│   │                                   bas de page collés aux numéros d'article — pdftotext seul)
│   ├── build_cpp_json.py           ← extrait ET structure le Code de procédure pénale
│   │                                   (pipeline dédié, voir docs/ARCHITECTURE.md §1.8 — pdftotext seul)
│   ├── build_enfant_json.py        ← structure le Code de l'enfant depuis la transcription manuelle
│   │                                   (PAS depuis le PDF — voir docs/ARCHITECTURE.md §1.9)
│   ├── build_marine_marchande_json.py ← structure le Code de la marine marchande depuis la
│   │                                   transcription manuelle (PAS depuis le PDF — même méthode que
│   │                                   le Code de l'enfant, voir docs/ARCHITECTURE.md §1.10)
│   ├── build_auscoop_json.py       ← structure l'AUSCOOP directement depuis le PDF (typographié
│   │                                   propre, pas un scan — extraction automatique classique,
│   │                                   voir docs/ARCHITECTURE.md §1.11)
│   ├── build_travail_json.py       ← extrait ET structure le Code du travail directement depuis
│   │                                   son PDF (deux colonnes — extraction par coordonnées avec
│   │                                   pdfplumber, l'ordre du flux PDF s'étant avéré localement
│   │                                   inversé sur certaines pages, voir docs/ARCHITECTURE.md §1.12
│   │                                   — nécessite `pip install --break-system-packages pdfplumber`)
│   ├── build_cima_traite_json.py   ← extrait ET structure le Traité CIMA (1992) depuis cima_2019.pdf
│   │                                   (pdftotext seul, une colonne — voir docs/ARCHITECTURE.md §1.13)
│   ├── build_cima_assurances_json.py ← extrait ET structure le Code des assurances CIMA (8 Livres,
│   │                                   2019) depuis le MÊME cima_2019.pdf que le script ci-dessus
│   │                                   (pdftotext seul — voir docs/ARCHITECTURE.md §1.13)
│   ├── build_cpc_json.py           ← extrait ET structure le Code de procédure civile
│   │                                   (pipeline dédié, même maison d'édition que le Code foncier
│   │                                   (§1.6) — pdftotext seul, voir docs/ARCHITECTURE.md §1.14)
│   ├── build_aupsrve_json.py       ← extrait ET structure l'AUPSRVE (OHADA) depuis un scan de l'acte
│   │                                   signé (122 pages, hiérarchie à 5 niveaux) par OCR (`pdftoppm`
│   │                                   + `tesseract`) avec correction positionnelle des numéraux de
│   │                                   titres/chapitres, voir docs/ARCHITECTURE.md §1.15 — nécessite
│   │                                   `poppler-utils` (pdftoppm), `tesseract-ocr` (+ pack fra) et
│   │                                   `pip install --break-system-packages pillow`
│   ├── build_decentralisation_json.py ← extrait ET structure la loi sur la décentralisation et les
│   │                                   libertés locales (version consolidée, hiérarchie à 4 niveaux,
│   │                                   2 plages d'articles explicitement abrogées par le texte
│   │                                   lui-même) directement depuis son PDF — pdftotext seul, voir
│   │                                   docs/ARCHITECTURE.md §1.16
│   ├── build_audcg_json.py         ← extrait ET structure l'AUDCG (OHADA) directement depuis son
│   │                                   PDF — pdftotext seul, avec une passe de dé-césure dédiée pour
│   │                                   les mots coupés en fin de ligne (premier cas du corpus), voir
│   │                                   docs/ARCHITECTURE.md §1.17
│   ├── build_code_electoral_json.py ← extrait ET structure le Code électoral du Togo (2024)
│   │                                   directement depuis le Journal Officiel — PyMuPDF par blocs
│   │                                   positionnés (le PDF est composé en deux colonnes, premier cas
│   │                                   du corpus où pdftotext seul échoue), voir docs/ARCHITECTURE.md
│   │                                   §1.18 — nécessite `pip install --break-system-packages pymupdf`
│   ├── build_aupcap_json.py        ← extrait ET structure l'AUPCAP (OHADA) directement depuis son
│   │                                   PDF — pdftotext seul ; récupère la frontière de l'Art. 214
│   │                                   (absent du PDF source) par position structurelle, confirmée
│   │                                   par vérification croisée avec une source indépendante, voir
│   │                                   docs/ARCHITECTURE.md §1.19
│   ├── build_code_douanes_json.py  ← extrait ET structure le Code des douanes du Togo (2018) depuis
│   │                                   le texte OCR relu/corrigé page par page (`tools/_code_douanes_
│   │                                   ocr_corrected/`, PDF source sans aucune couche de texte) ;
│   │                                   documente 2 pages physiques du scan absentes sans jamais
│   │                                   inventer de contenu, voir docs/ARCHITECTURE.md §1.20
│   ├── build_aus_json.py           ← extrait ET structure l'AUS (OHADA, sûretés) directement depuis
│   │                                   le Journal Officiel de l'OHADA lui-même — pdftotext seul,
│   │                                   dé-césure dédiée (même défaut que l'AUDCG), hiérarchie à 4
│   │                                   niveaux Titre/Chapitre/Section/Sous-section, voir
│   │                                   docs/ARCHITECTURE.md §1.21
│   ├── build_code_presse_json.py   ← extrait ET structure le Code de la presse et de la communication
│   │                                   (2020) depuis le PDF droit-afrique.com (miroité par lqdd.org) ;
│   │                                   trou de numérotation attendu à l'Article 17 (confirmé dans le
│   │                                   texte officiel lui-même), hiérarchie à 4 niveaux, voir
│   │                                   docs/ARCHITECTURE.md §1.22
│   ├── build_sante_publique_json.py ← extrait ET structure le Code de la santé publique (2009, 622
│   │                                   articles) depuis le PDF numérique natif onmt.tg via PyMuPDF
│   │                                   (pas pdftotext, qui perd la ligature "fi") ; hiérarchie à 5
│   │                                   niveaux Livre/Titre/Chapitre/Section/Sous-section, voir
│   │                                   docs/ARCHITECTURE.md §1.23
│   ├── build_code_route_json.py     ← extrait ET structure le Code de la route (2013, 30 articles)
│   │                                   depuis le PDF numérique natif (Microsoft Word) ; hiérarchie à
│   │                                   2 niveaux seulement (la plus simple du corpus), titre de
│   │                                   chapitre replié sur 3 lignes physiques, voir
│   │                                   docs/ARCHITECTURE.md §1.24
│   ├── build_code_minier_json.py    ← extrait ET structure la loi de BASE du Code minier (1996,
│   │                                   65 articles) depuis le PDF unique (qui regroupe en fait 2
│   │                                   textes) ; 3 annexes tabulaires conservées dans meta.annexes,
│   │                                   voir docs/ARCHITECTURE.md §1.25
│   ├── build_code_minier_modif2003_json.py ← extrait ET structure la loi MODIFICATIVE du Code
│   │                                   minier (2003-012, 3 articles propres) depuis le même PDF ;
│   │                                   texte des articles modifiés/créés conservé verbatim au sein
│   │                                   de l'Article 2, sans numérotation parallèle inventée, voir
│   │                                   docs/ARCHITECTURE.md §1.25
│   ├── build_auctmr_json.py        ← extrait l'Acte uniforme OHADA relatif aux contrats de transport
│   │                                   de marchandises par route (2003, 31 articles) ; détection des
│   │                                   rubriques par lookahead sur la ligne suivante, préambule conservé
│   │                                   verbatim dans meta.preambule, voir docs/ARCHITECTURE.md §1.26
│   ├── build_aua_json.py           ← structure le texte de l'AUA (droit de l'arbitrage, 2017, révisé)
│   │                                   depuis un texte source pré-nettoyé et relu (voir
│   │                                   tools/aua_source_text_verified.txt, OCR + relecture page par page) ;
│   │                                   valide contre une liste explicite d'identifiants d'article (gère
│   │                                   les sous-numéros "3-1"/"8-1" introduits par la révision 2017),
│   │                                   voir docs/ARCHITECTURE.md §1.27
│   ├── build_mediation_json.py     ← structure le texte de l'Acte uniforme relatif à la médiation (2017)
│   │                                   depuis le même PDF source que l'AUA (même Journal Officiel OHADA),
│   │                                   texte source pré-nettoyé et relu (tools/mediation_source_text_verified.txt,
│   │                                   OCR + relecture page par page) ; numérotation simple 1-18 sans
│   │                                   sous-numéro, voir docs/ARCHITECTURE.md §1.28
│   ├── build_audcif_json.py        ← structure le texte de l'AUDCIF (droit comptable, 2017) depuis un
│   │                                   texte source pré-nettoyé et relu (tools/audcif_source_text_verified.txt,
│   │                                   couche OCR Adobe Paper Capture pré-existante + relecture visuelle
│   │                                   exhaustive des 38 pages) ; valide contre une liste explicite de 123
│   │                                   identifiants d'article (10 sous-numérotés, 3 abrogés) ; hiérarchie à
│   │                                   2 niveaux Titre>Chapitre repliée en libellés de section plats,
│   │                                   voir docs/ARCHITECTURE.md §1.29
│   ├── build_sycebnl_json.py       ← structure le texte de l'Acte uniforme SYCEBNL (2022) depuis un texte
│   │                                   source pré-nettoyé et relu (tools/sycebnl_source_text_verified.txt,
│   │                                   OCR + relecture page par page, aucune correction de fond nécessaire) ;
│   │                                   exclut l'annexe technique de plan comptable du même PDF (hors
│   │                                   périmètre) ; numérotation continue 28 articles sans sous-numéro ni
│   │                                   abrogé, voir docs/ARCHITECTURE.md §1.30
│   └── build_epub.py               ← génère un .epub par texte depuis assets/data/*.json (aucune
│                                       nouvelle extraction, juste une mise en forme pour liseuse)
├── epub/                      ← un fichier .epub par texte, généré par tools/build_epub.py
│   ├── constitution.epub
│   ├── code_civil.epub
│   ├── code_penal.epub
│   ├── auscgie.epub
│   ├── cpf.epub
│   ├── foncier.epub
│   ├── cgi.epub
│   ├── cpp.epub
│   ├── enfant.epub
│   ├── marine_marchande.epub
│   ├── auscoop.epub
│   ├── travail.epub
│   ├── cima_traite.epub
│   ├── cima_assurances.epub
│   ├── cpc.epub
│   ├── aupsrve.epub
│   ├── decentralisation.epub
│   ├── audcg.epub
│   ├── code_electoral.epub
│   ├── aupcap.epub
│   ├── code_douanes.epub
│   ├── aus.epub
│   ├── code_presse.epub
│   ├── code_sante_publique.epub
│   ├── code_route.epub
│   ├── code_minier.epub
│   ├── code_minier_modif_2003.epub
│   ├── auctmr.epub
│   ├── aua.epub
│   ├── mediation.epub
│   ├── audcif.epub
│   └── sycebnl.epub
└── docs/
    ├── ARCHITECTURE.md        ← comment tout s'articule, pipeline de données
    └── CONTRIBUTING.md        ← règles de contribution au contenu ET au code
```

**`references/` est la source de vérité brute du projet** : chaque texte affiché sur le site doit pouvoir se
retracer jusqu'à un PDF de ce dossier (avec son empreinte SHA-256 vérifiable). Voir `references/README.md`
pour l'état de chaque texte (intégral / partiel) et la marche à suivre pour en ajouter un nouveau.

**Aucun framework, aucun build step.** C'est un choix délibéré : n'importe qui (ou n'importe quelle IA) peut
ouvrir un fichier `.html`, le comprendre de haut en bas, et le modifier sans avoir à apprendre React/Vue/un
bundler. Le prix à payer est une certaine duplication (le `<head>` est répété dans chaque page) — jugée
acceptable pour la taille actuelle du site.

## 3. Lancer le site en local

Le site utilise `fetch()` pour charger le header/footer partagés (`assets/partials/*.html`) et les données
(`assets/data/*.json`). **Cela ne fonctionne pas** en ouvrant directement un fichier avec un double-clic
(protocole `file://`), à cause des règles de sécurité des navigateurs (CORS). Il faut un petit serveur local :

```bash
cd dptat-site
python3 -m http.server 8000
# puis ouvrir http://localhost:8000/index.html
```

(N'importe quel serveur statique fonctionne : `npx serve`, l'extension VS Code "Live Server", etc.)

## 4. Déployer le site

Comme c'est du HTML/CSS/JS pur, **n'importe quel hébergeur statique convient** : GitHub Pages, Netlify, Vercel,
Cloudflare Pages, ou même un simple serveur Apache/Nginx. Il suffit de copier le contenu de `dptat-site/`
(hors `tools/`, qui n'est pas servi au public) sur l'hébergeur.

## 5. Mettre à jour les données (ajouter un nouveau texte de loi)

1. Récupérer le PDF officiel du texte (toujours vérifier la source : Journal Officiel, FAOLEX, site
   institutionnel — jamais un blog ou un résumé tiers) et le déposer dans `references/` (voir
   `references/README.md`).
2. L'extraire avec le parseur Rust (`tools/corpus_parser`) :
   ```bash
   cd tools/corpus_parser
   cargo run --release -- ../../references/mon_nouveau_texte.pdf
   ```
   Si le texte a une structure différente de la Constitution (ce sera probablement le cas), il faudra adapter
   les expressions régulières dans `tools/corpus_parser/src/main.rs` — voir les commentaires du fichier et
   `docs/ARCHITECTURE.md` section "Limites connues du parseur".
3. Transformer la sortie (`articles.json`) en JSON consommé par le site (`assets/data/<id>.json` :
   regroupement par section, libellés lisibles, texte de provenance). **Note (27/12/2026)** : les scripts
   `tools/build_<texte>_json.py` cités dans `docs/ARCHITECTURE.md` documentent la méthode suivie pour chaque
   texte déjà intégré, mais la plupart n'ont pas été conservés dans ce dépôt (seul `tools/build_sycebnl_json.py`
   existe réellement) — à écrire au cas par cas en s'inspirant de la forme des fichiers déjà présents dans
   `assets/data/` plutôt qu'en s'attendant à trouver un script existant à copier.
4. Ajouter l'entrée du nouveau texte dans `assets/js/sources-data.js` (liste canonique partagée par la
   visionneuse, l'atelier et le générateur de fiches) **et** dans `assets/js/legal-search-core.js` (tableau
   `SOURCES`, partagé par la recherche plein texte et l'assistant conversationnel).
5. Mettre à jour le panneau "Corpus juridique" dans `assets/partials/header.html` pour sortir le texte de l'état
   "verrouillé" (`is-locked`).

C'est le seul endroit un peu fastidieux du projet (plusieurs fichiers à toucher) — une piste d'amélioration
documentée dans `docs/ARCHITECTURE.md` est de centraliser cette liste de sources dans un unique fichier
`assets/data/index.json`.

**Pour les mainteneurs utilisant Claude Code :** un skill local, `.claude/skills/corpus-contributor/`,
opérationnalise pas à pas ce processus (choix du texte depuis `references/inventaire.md`, vérification de la
source, extraction, garde-fous anti-invention, mise à jour de toute la documentation liée) — chargé
automatiquement dans ce dépôt, invisible pour les visiteurs du site. Inspiré de la structure du plugin
`legal-clinic` de `anthropics/claude-for-legal`, adapté à un projet citoyen sans cabinet ni facturation.

## 6. Export EPUB (lecture hors-ligne sur liseuse)

Chaque texte est aussi disponible en `.epub` (`epub/<id>.epub`), généré automatiquement depuis les mêmes
JSON que le site — aucune retouche de contenu, juste une mise en forme adaptée à une liseuse (Kindle, Kobo,
Pocketbook, appli de lecture...). Pour régénérer après une mise à jour d'un texte :

```bash
python3 tools/build_epub.py            # régénère les 5 EPUB
python3 tools/build_epub.py code_civil # un seul texte
```

Chaque EPUB inclut une page de garde avec la provenance et l'empreinte SHA-256 du PDF source, pour rester
traçable même séparé du site. Validé avec `epubcheck` (zéro erreur). Voir `tools/build_epub.py`.

## 7. Historique : pourquoi ce site n'est-il plus un artifact Claude ?

Les premières versions de ce projet ont été prototypées comme un **Artifact "Design"** de Claude.ai (fichiers
`.dc.html`, format propre à Anthropic). C'était pratique pour itérer vite visuellement, mais **ce format n'est
pas portable** : il ne fonctionne que dans l'éditeur d'artifacts de Claude. Pour que le projet reste utilisable
même sans Claude (avec un autre modèle, ou un développeur humain qui ne connaît pas cet outil), il a été porté
ici en HTML/CSS/JS standard. Les artifacts `.dc.html` originaux ne sont plus la source de vérité du projet.

## 7. Licence et gouvernance

À préciser par le porteur du projet (licence du code vs. statut des textes de loi, qui sont dans le domaine
public). Voir `docs/CONTRIBUTING.md`.
