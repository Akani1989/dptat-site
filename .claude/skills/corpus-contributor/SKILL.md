---
description: Workflow pour ajouter, vérifier ou corriger un texte de loi dans le corpus de Droit Pour Tous Au Togo (DPTAT). À charger quand on ajoute un nouveau texte depuis references/inventaire.md, qu'on corrige une anomalie signalée dans assets/data/*.json, ou qu'on relit une contribution avant publication.
---

# Contributeur corpus — Droit Pour Tous Au Togo

Ce skill opérationnalise, étape par étape, la règle fondatrice du projet : **jamais de texte de loi inventé,
jamais de trou ou d'anomalie masqué(e)**. Il s'adresse aux mainteneurs et contributeurs bénévoles (étudiants
en droit, juristes) qui ajoutent ou corrigent du contenu dans ce dépôt — pas aux visiteurs du site, qui ne
voient jamais ce fichier.

Inspiré de la structure du plugin `legal-clinic` de `anthropics/claude-for-legal` (intake, checklist de
vérification, decision posture sur l'incertitude, review queue), adapté à un projet citoyen open source sans
cabinet, sans facturation, sans rôle à configurer : ici, un seul principe compte, celui déjà écrit dans
`docs/CONTRIBUTING.md` et `docs/ARCHITECTURE.md`. Ce skill ne remplace pas ces documents, il les rend
actionnables pas à pas.

## Avant de commencer : lire ces trois fichiers

1. `references/inventaire.md` — feuille de route des textes (✅ fait / 🟡 partiel / ⬜ à faire / 🚫 hors scope),
   avec pour chaque texte déjà intégré un renvoi `docs/ARCHITECTURE.md §1.N` documentant la méthode suivie.
2. `references/README.md` — tableau des PDF sources, leur SHA-256, leur statut de parsing.
3. `docs/CONTRIBUTING.md` — la règle non négociable (source officielle vérifiable ou rien) et le principe
   `needsReview: true` plutôt que deviner.

Ne jamais commencer une extraction sans avoir regardé si le texte visé a déjà une ligne dans `inventaire.md` —
certains ont déjà été **explicitement écartés** après vérification (ex. Code de la sécurité sociale, Code de
justice militaire : seule source trouvée = scan dégradé, décision actée avec l'utilisateur) : ne pas relancer
une tentative sur un texte déjà "reporté" sans nouvelle source.

## Workflow A — Ajouter un nouveau texte au corpus

1. **Choisir le texte.** Prendre la prochaine entrée `⬜ À faire` de `inventaire.md`, en respectant l'ordre de
   priorité du fichier (Priorité 1 : grands codes togolais · Priorité 2 : droit international/régional ratifié
   · Priorité 3+ : le reste), sauf si l'utilisateur demande un texte précis.
2. **Trouver la source officielle — jamais recopier directement un site tiers.** Ordre de préférence :
   - Journal Officiel togolais (`new.jo.gouv.tg`) ou le portail de l'organisme émetteur (OHADA, CIMA, BCEAO,
     UEMOA, OAPI…) en premier.
   - À défaut, une republication documentée et vérifiable (FAOLEX, NATLEX, droit-afrique.com…), en citant
     explicitement d'où elle vient.
   - `lqdd.org` est un **catalogue de découverte**, jamais une source primaire — il sert à repérer qu'un texte
     existe et son nombre approximatif d'articles, pas à en copier le contenu.
   - Si aucune source fiable n'est trouvée, ou si la seule copie disponible est un scan de mauvaise qualité
     avec un écart massif et inexpliqué par rapport au nombre d'articles attendu : **s'arrêter et demander à
     l'utilisateur**, comme cela a été fait pour le Code de la sécurité sociale et le Code de justice militaire.
     Ne jamais choisir silencieusement "la moins mauvaise source".
3. **Calculer et enregistrer le SHA-256** du PDF avant toute extraction (`sha256sum <fichier>.pdf`), et
   l'ajouter à `references/README.md`. C'est ce qui permettra de détecter toute dérive future entre la version
   numérisée et l'original.
4. **Choisir la méthode d'extraction** selon la mise en page réelle du PDF (toujours vérifier sur le document,
   jamais supposer) :
   - Une seule colonne, texte natif → `pdftotext -layout` suffit généralement.
   - Deux colonnes → découper chaque page en deux moitiés avant extraction (voir la méthode du Code civil,
     `docs/ARCHITECTURE.md` §1.1), sinon le texte des deux colonnes se mélange.
   - Scan sans couche de texte → OCR (`pdftoppm` + `tesseract`, ou retranscription manuelle page par page si le
     volume le permet), **toujours relu intégralement après extraction**, jamais livré brut.
   - Document long ou mal dégradé → batcher la relecture par lots, ne jamais prétendre avoir tout relu si ce
     n'est pas vrai (voir "Large input" dans les garde-fous ci-dessous).
5. **Écrire un script `tools/build_<id>_json.py` dédié** (un par texte, pas de script générique à ce jour —
   voir la note d'état réel dans `docs/ARCHITECTURE.md`). Respecter le schéma JSON déjà en usage dans
   `assets/data/` : `sourceId`, `title`/`shortTitle`, `sections[]` (avec `label`, `articles[]`), chaque article
   avec `num` (tel qu'écrit dans le texte officiel, y compris "Article premier", "586 bis", "120-1") et
   `content` (texte intégral, jamais résumé). Inclure un bloc `meta` documentant : nombre d'articles
   trouvé vs annoncé, numéros absents, anomalies de numérotation, méthode d'extraction, source exacte.
6. **Ne jamais deviner un numéro, un mot ou un article manquant.** Un passage ambigu, un numéro dupliqué, un
   article visiblement absent du document source : marquer `needsReview: true` sur l'entrée concernée et
   documenter l'anomalie dans `meta.extraction_warnings` — jamais corriger silencieusement par inférence, même
   quand la correction semble évidente (voir le cas de l'article 62/162 du Code civil, §1.1 : les deux
   occurrences sont conservées telles quelles, marquées, jamais renommées).
7. **Ajouter la source à `assets/js/sources-data.js`** (liste canonique partagée par `/sources.html`,
   `/atelier.html` et `/espaces/etudiants.html`) une fois le JSON produit et vérifié.
8. **Documenter le pipeline dans `docs/ARCHITECTURE.md`** : une nouvelle section `§1.N` suivant le format des
   sections existantes (mise en page du PDF, hiérarchie, anomalies rencontrées et comment elles ont été
   traitées, résultat final vérifié).
9. **Mettre à jour `references/inventaire.md`** : passer la ligne de `⬜ À faire` à `✅ Fait`, avec le même
   niveau de détail que les entrées existantes (couverture, écart avec l'estimation LQDD expliqué ou non,
   renvoi vers la section ARCHITECTURE.md).
10. **Tester avant de committer** : charger la page `/sources.html` et `/recherche.html` en local
    (`python3 -m http.server`) et vérifier que le nouveau texte apparaît, que quelques articles choisis au
    hasard affichent le bon contenu, et qu'aucune erreur console n'apparaît.

## Workflow B — Corriger une anomalie signalée (`needsReview: true`)

1. Relire le passage du PDF source original (jamais se fier à l'extraction automatique seule).
2. Si la correction peut être confirmée par le texte source lui-même ou par une seconde source indépendante
   (comme pour l'Art. 214 de l'AUPCAP, récupéré par position structurelle et confirmé par une source
   indépendante) : corriger, retirer `needsReview`, documenter la correction et sa justification dans
   `meta.extraction_warnings` (garder une trace, ne pas juste faire disparaître l'anomalie).
3. Si la correction reste incertaine : laisser `needsReview: true`, ne pas trancher à la place d'un relecteur
   humain compétent.

## Workflow C — Relecture avant publication (revue à deux, `docs/CONTRIBUTING.md`)

Avant de committer un ajout ou une correction touchant au contenu juridique affiché, vérifier :

- [ ] Chaque article a une source officielle citée (texte, référence, Journal Officiel ou organisme émetteur).
- [ ] Aucun contenu n'a été reformulé, résumé ou complété par du texte qui n'est pas dans le document source.
- [ ] Les anomalies réelles (numéros manquants, doublons, coquilles du texte officiel lui-même) sont
      documentées, pas corrigées à la devinette.
- [ ] Le SHA-256 du PDF source est enregistré.
- [ ] `inventaire.md`, `references/README.md` et `docs/ARCHITECTURE.md` sont à jour et cohérents entre eux.
- [ ] Le site a été testé en local (pas d'erreur console, le nouveau texte est cherchable et lisible).

## Garde-fous (hérités de claude-for-legal, adaptés à ce projet)

**Pas de supplément silencieux.** Si une information manque (date exacte d'une loi, numéro de Journal
Officiel, statut en vigueur/abrogé), trois réponses valables, jamais une quatrième inventée : (1) la
chercher et citer la source, (2) s'arrêter et demander à l'utilisateur de fournir le document, (3) si une
information connue mais non vérifiable changerait l'analyse (ex. un texte peut-être déjà modifié par une loi
plus récente non encore intégrée), le signaler quand même sans l'utiliser pour trancher.

**Entrée volumineuse.** Devant un PDF de plusieurs centaines de pages ou un scan dégradé, ne jamais produire un
résultat confiant à partir d'une lecture partielle. Dire explicitement ce qui a été lu et ce qui ne l'a pas
été, comme documenté pour le Code des douanes (deux pages de scan jamais comblées par du contenu inventé) et
le Code civil (2 numéros d'article authentiquement absents du document, jamais remplacés).

**Proportionnalité.** Toutes les contributions ne sont pas une extraction complète. Une correction d'une
coquille, un ajout d'une seule fiche à l'annuaire, une clarification de `docs/ARCHITECTURE.md` ne nécessitent
pas de suivre tout le Workflow A — appliquer le niveau de rigueur proportionné à la tâche, mais ne jamais
sauter l'étape "source officielle vérifiable".
