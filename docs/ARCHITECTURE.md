# Architecture technique

Ce document explique **comment** le projet fonctionne techniquement et **pourquoi** certains choix ont été
faits. Il complète le `README.md` (qui explique le *quoi*) — à lire après lui.

## 1. Vue d'ensemble du pipeline de données

```
  PDF officiel                    JSON brut                  JSON "site"              Pages HTML
  (Journal Officiel,     --->   (articles plats,     --->   (regroupé par      --->  (fetch + rendu
   FAOLEX, etc.)                 1 par article)               section, avec           JS dans le
                                                               métadonnées de           navigateur)
                                                               provenance)
   references/                  tools/corpus_parser/         assets/data/
   <texte>.pdf                  articles.json                <texte>.json
         │                            │                            │
         └── cargo run ───────────────┘                            │
                (parseur Rust)                                     │
                                       └── build_constitution_json.py ┘
                                            (ou équivalent par texte)
```

Les PDF sources ne vivent PAS dans `tools/corpus_parser/` : ce dossier ne contient que le code du parseur.
Les textes bruts (Constitution, codes, lois) sont centralisés dans `references/` à la racine du projet, qui
fait office de source de vérité traçable (chaque fichier y est documenté avec sa provenance et son empreinte
SHA-256 — voir `references/README.md`). Le parseur reçoit simplement le chemin du PDF en argument.

Deux étapes distinctes, pour une raison précise :

1. **`tools/corpus_parser` (Rust)** : extraction "brute" et générique. Il sait lire un PDF, vérifier son
   empreinte SHA-256, et découper un texte légal en articles selon des patterns (numéro d'article, titre,
   chapitre...). Il ne sait RIEN de la mise en page du site.
2. **`tools/build_constitution_json.py` (Python)** : mise en forme spécifique au site (regroupement par
   section avec libellés lisibles, ajout d'un texte de provenance pour l'utilisateur final). Un script par
   texte de loi (ou un seul script généralisé — voir §5 "Pistes d'amélioration").

Séparer ces deux étapes permet de garder le parseur Rust réutilisable pour n'importe quel projet juridique,
sans qu'il soit pollué par des détails de présentation web.

> **Note sur l'état réel de ces outils (27/12/2026).** `tools/corpus_parser` existe bel et bien dans ce dépôt
> (voir son propre README dans `tools/corpus_parser/`) et couvre le cas générique décrit ci-dessus — PDF à
> couche de texte, numérotation française standard. En revanche, les scripts `tools/build_<texte>_json.py`
> cités tout au long des sections 1.1 à 1.30 ci-dessous **documentent la méthode suivie pour chaque texte au
> moment de son intégration, mais n'ont pas été conservés dans ce dépôt** : seul `tools/build_sycebnl_json.py`
> existe réellement. Les sections qui suivent restent donc une référence précieuse sur *comment* chaque texte
> a été traité (quelle source, quelle méthode d'extraction, quelles anomalies), mais ne sont pas un script
> prêt à relancer — l'ajout d'un nouveau texte nécessite d'écrire son propre script de mise en forme, au cas
> par cas, en s'inspirant de la forme déjà présente dans `assets/data/`.

### 1.1 Cas particulier : le pipeline du Code civil

Le Code civil (1956, 769 pages dans le PDF source) ne suit PAS le pipeline ci-dessus : `tools/corpus_parser`
(Rust) a été écrit pour la Constitution — texte à une seule colonne, hiérarchie à deux niveaux (`Titre`).
Le Code civil est un document ancien, mis en page sur **deux colonnes**, avec une hiérarchie à quatre niveaux
(`Livre > Titre > Chapitre > Section`). Un script dédié, **`tools/build_code_civil_json.py`**, fait tout le
travail (extraction ET mise en forme) directement depuis le PDF, avec `pdfplumber` :

- **Extraction colonne par colonne.** `pdftotext -layout` (utilisé pour la Constitution) MÉLANGE les deux
  colonnes sur une même ligne dès qu'une colonne contient plus de texte que l'autre — ce qui coupe des phrases
  et colle des bouts d'articles différents ensemble. Le script découpe donc chaque page en deux moitiés
  (gauche puis droite) et extrait le texte de chacune séparément, ce qui restitue l'ordre de lecture correct.
- **Le PDF source contient le document complet répété 4 fois** à la suite (une bizarrerie de l'export FAOLEX :
  couverture + sommaire + corps, quatre fois). Le script ne traite que la toute première occurrence (pages
  d'index 7 à 192) ; sans cette borne, chaque article serait extrait 4 fois.
- **Variantes de graphie des articles.** Le document (impression ancienne, assez mal numérisée) utilise
  plusieurs formes pour introduire un article : `Art. 1 - ...`, `Art.7 - ...` (sans espace), `Article 253
  (ancien) à 274 – abrogés` (en toutes lettres), la coquille `Arti. 233`, ou encore `Art : 763` (deux-points) ou
  `Art. 1103 Il est...` (aucune ponctuation de séparation). La regex du script accepte toutes ces variantes.
- **Anomalies de numérotation détectées, jamais corrigées automatiquement.** Sur 2281 articles annoncés
  (notice ECOLEX/FAOLEX), l'extraction en trouve **2212**. L'écart est documenté dans
  `assets/data/code_civil.json` (`meta.missing_article_numbers`, `meta.extraction_warnings`) plutôt que masqué :
  - 2 numéros n'apparaissent nulle part dans le texte extrait (ex : l'article 1231, qui semble réellement
    absent de ce tirage du document) ;
  - 1 numéro (`62`) apparaît deux fois : un article authentique, et très probablement l'article **162** dont le
    chiffre de tête a été perdu lors de la numérisation/extraction (son contenu — prohibition du mariage entre
    frère et sœur — correspond à l'article 162 du Code civil). Le script **ne renomme jamais** un numéro
    deviné : il marque les deux occurrences `needsReview: true` et consigne l'anomalie, à charge pour une
    relecture humaine de trancher (voir CONTRIBUTING.md, principe "jamais inventer").
- Pour relancer l'extraction après une mise à jour du PDF : `python3 tools/build_code_civil_json.py`.

### 1.2 Cas particulier : le pipeline du Code pénal

Le Nouveau Code pénal (loi n°2015-10 du 24/11/2015, 256 pages) est, contrairement au Code civil, à
**une seule colonne** et n'est **pas dupliqué** dans le PDF — `pdftotext -layout` suffit donc pour
l'extraction du texte brut, sans découpage colonne par colonne. En revanche sa hiérarchie est plus
profonde (`Titre > Chapitre > Section > Sous-section > Paragraphe`, 5 niveaux) et sa table des
matières se trouve à la **fin** du document (pages 245-256) et non au début. Un script dédié,
**`tools/build_code_penal_json.py`**, fait le travail avec `pdftotext` seul (pas besoin de
`pdfplumber` ici).

**Anomalies rencontrées et corrigées (toutes vérifiées par relecture du contenu, jamais devinées) :**

- **"Articles 957 :" (coquille, pluriel pour un seul article).** Le document utilise exceptionnellement
  "Articles" au pluriel pour introduire un seul article. Corrigé en acceptant `Articles?` (s optionnel)
  dans la regex de détection.
- **"Article 586 bis:" — un vrai article inséré après coup.** Convention standard en droit
  français/togolais : un article ajouté entre deux numéros existants (ici entre 586 et 587) porte un
  suffixe `bis`/`ter`/`quater`/`quinquies`, qui fait partie intégrante de son numéro. Non corrigé — le
  suffixe est capturé et conservé tel quel (`"586 bis"`, distinct de `"586"`), ce qui évite de le
  signaler à tort comme un doublon.
- **Faux positifs par renvois internes en minuscules (bug le plus significatif, trouvé et corrigé).**
  Le document contient de nombreux renvois à d'autres articles au fil d'une phrase (ex : « *...et des
  articles 72, 74, 81 de la loi uniforme sur les instruments de paiement ci-dessus* », « *prévues au
  chapitre VIII du présent titre* »). Quand un tel renvoi tombe, par un simple hasard de mise en page,
  en tout début d'une ligne extraite (retour à la ligne du PDF), les regex de détection des titres —
  initialement insensibles à la casse (`re.IGNORECASE`) — le reconnaissaient à tort comme un **nouveau**
  titre/article, coupant le véritable article ou chapitre en cours et créant de faux articles/doublons.
  Un seul cas (« article 72 ») avait été détecté par le mécanisme `detect_numbering_anomalies` (numéro
  dupliqué) ; une relecture systématique de toutes les lignes commençant par une minuscule après
  extraction en a révélé **cinq autres** (« articles 293 et 294 … », « articles 131 et 132 … »,
  « articles 36 à 38 et 97 à 98 … », « articles 44 et 45 … », « chapitre VIII … »), non détectés par
  cette vérification car leur numéro contenait "et"/"à" (traité comme un regroupement légitime, donc
  exclu de la détection de doublons) — ils corrompaient silencieusement le contenu sans déclencher
  d'avertissement. **Correction : toutes les regex de titres (`RE_ARTICLE`, `RE_CHAPITRE`, `RE_SECTION`,
  `RE_SOUS_SECTION`, `RE_PARAGRAPHE`) exigent désormais la casse exacte** (majuscule initiale), puisque
  tout vrai en-tête du document commence par une majuscule, vérifié par relecture exhaustive des lignes
  en minuscules restantes après correction (plus aucune ne matche).
- **Résultat final vérifié : 1206 articles, numérotation complète et sans trou de 2 à 1205 (+ "premier"
  + "586 bis"), zéro anomalie de numérotation.** La notice LQDD annonçait ~1178 articles ; l'écart
  (+28) n'est pas un signe d'erreur de ce côté-ci (couverture exhaustive et consécutive, aucun contenu
  tronqué ou dupliqué détecté après vérification) — LQDD est un **catalogue de découverte**, pas une
  source faisant foi (voir `references/inventaire.md`), et son chiffre est vraisemblablement une
  approximation.
- Pour relancer l'extraction après une mise à jour du PDF : `python3 tools/build_code_penal_json.py`.

### 1.3 Cas particulier : le pipeline de l'AUSCGIE (droit OHADA)

L'AUSCGIE (Acte uniforme révisé relatif au droit des sociétés commerciales et du GIE, OHADA, adopté le
30/01/2014) n'est pas un texte togolais au sens strict, mais un texte de **droit communautaire directement
applicable au Togo** (État partie au Traité OHADA) — voir `references/inventaire.md`. Le PDF source
(209 pages, hébergé par FAOLEX) est à **une seule colonne, non dupliqué, sans table des matières** : le plus
simple des quatre pipelines à ce jour, `pdftotext -layout` suffit intégralement.

Deux particularités propres à ce texte, gérées par **`tools/build_auscgie_json.py`** :

- **Hiérarchie à 5 niveaux spécifique à l'OHADA : `Partie > Livre > Titre > Chapitre > Section`**, plus
  profonde que celle de la Constitution, mais structurée de façon totalement régulière (toujours
  `"<Niveau> <numéro> - <libellé>"`, parfois sur deux lignes quand le libellé est long — déjà géré par la
  même logique d'accumulation que pour le Code pénal).
- **Convention de numérotation des articles insérés : à TIRETS, pas de suffixe "bis/ter".** Un article ajouté
  après coup porte un numéro du type `2-1`, `120-1`, ou même plusieurs niveaux d'insertion (`626-1-1-1`).
  Chaque en-tête d'article est toujours **seul sur sa ligne** (contrairement au Code civil/pénal où le texte
  suit parfois sur la même ligne), ce qui permet une regex ancrée sur la ligne entière
  (`^Article\s+(\d+(?:-\d+)*)\s*$`) — par construction, aucun renvoi interne en cours de phrase (toujours
  suivi de texte sur la même ligne, ex. « *...prévues à l'article 908 ci-dessus* ») ne peut jamais être
  confondu avec un en-tête, contrairement au bug rencontré sur le Code pénal (voir §1.2). Vérifié par
  relecture exhaustive de toutes les occurrences du mot "article"/"Article" en tout début de ligne.
- **Résultat obtenu dès la première exécution, sans anomalie à corriger : 1103 articles (920 numéros de
  base, couverture complète et consécutive de 1 à 920, + 183 insertions à tiret), zéro doublon, zéro trou.**
  Le regroupement en sections pour la visionneuse se fait par (Partie, Livre) — plus fin qu'un seul niveau vu
  la profondeur de la hiérarchie — le Titre et le Chapitre/Section restent affichés comme sous-en-têtes
  (mêmes champs `chapitre`/`section` déjà utilisés par corpus.js pour le Code pénal). Les 4 tout premiers
  articles (1 à 3, dont l'insertion 2-1), qui précèdent la toute première `Partie` du texte sous un
  sous-titre thématique non numéroté ("Champs d'application..."), sont regroupés sous l'étiquette honnête
  `(sans titre)` plutôt que d'inventer une appartenance à une partie qui n'existe pas encore à cet endroit du
  document.
- Pour relancer l'extraction après une mise à jour du PDF : `python3 tools/build_auscgie_json.py`.

### 1.4 Cas particulier : le pipeline du Code des personnes et de la famille

Ce texte est issu de l'Ordonnance n°80-16 du 31 janvier 1980, intégralement réécrite par la **Loi n°2012-014
du 6 juillet 2012** — comme pour le Code pénal, la "loi portant modification" républie le code modifié dans
son intégralité (et pas seulement les articles changés), donc le document de l'Assemblée nationale est en
lui-même la source complète. Le PDF (112 pages, hébergé par lqdd.org) est à **une seule colonne, sans
en-tête/pied de page répété par page** (contrairement au Code pénal) : `pdftotext -layout` sur le fichier
entier suffit, sans même avoir besoin de borner par page — le plus simple à cet égard après l'AUSCGIE.

Hiérarchie à **quatre niveaux : `Titre > Chapitre > Section > Paragraphe`** (pas de "Livre" ni de
"Sous-section" dans ce texte). Trois particularités gérées par **`tools/build_cpf_json.py`** :

- **Quelques "ArticleN :" collés sans espace** avant le numéro (coquilles isolées du document :
  "Article122", "Article360", "Article436", vérifiées individuellement dans le texte brut — ce sont bien des
  espaces manquants, pas des numéros différents). Regex tolérante à l'espace optionnel.
- **Orthographes multiples des numéros d'ordre** de Section/Paragraphe : "1er", "1ère", "1ere", "Ière".
- **Glitch d'extraction PDF (police du document) : le chiffre romain "II" est parfois extrait comme "Il"** (I
  suivi d'un L minuscule) et "III" comme "IlI" (ex. "CHAPITRE Il - DU LIEN MATRIMONIAL"). Ce n'est pas une
  coquille du document mais un artefact de rendu de police, détectable avec certitude : le texte ne comporte
  jamais de chiffre romain réel au-delà de XI, donc un "l" minuscule au sein d'un numéro de Titre/Chapitre ne
  peut être qu'un "I" mal rendu, jamais un "L" (50) voulu. Normalisé en majuscule uniquement dans les
  libellés de Titre/Chapitre affichés dans la visionneuse — n'affecte jamais le contenu ni la numérotation
  des articles eux-mêmes. Un cas notable où cette logique a payé : le "TITRE IV : DU MARIAGE" était précédé
  d'un saut de page (caractère form-feed) collé au début de la ligne, ce qui aurait pu le faire disparaître
  d'une recherche naïve par préfixe de ligne — le `strip()` Python de chaque ligne neutralise ce caractère
  sans intervention particulière, et le titre a bien été retrouvé et vérifié présent dans la sortie finale.
- **Résultat final vérifié : 734 articles, numérotation complète et sans trou de 2 à 734 (+ "premier"),
  zéro anomalie.** Le dernier article (734, "La présente loi sera exécutée comme loi de l'Etat") est une
  clause d'exécution procédurale ; la notice LQDD annonce 733 articles, ce qui correspond trait pour trait à
  un compte qui exclurait cette clause finale — écart expliqué, non significatif.
- Pour relancer l'extraction après une mise à jour du PDF : `python3 tools/build_cpf_json.py`.

### 1.5 Export EPUB (lecture hors-ligne sur liseuse)

**`tools/build_epub.py`** génère un fichier `.epub` par texte (`epub/<id>.epub`) directement depuis les JSON
déjà vérifiés de `assets/data/` — c'est une étape de **mise en forme pure, pas une nouvelle extraction** :
aucun risque de divergence de contenu avec le site, puisque les deux lisent exactement la même source de
vérité (`assets/data/*.json`). Si un texte est corrigé ou mis à jour, il suffit de régénérer son EPUB
(`python3 tools/build_epub.py <id>`) pour que les deux restent synchronisés.

Pourquoi ce format : un `.epub` se lit hors-ligne sur une liseuse (Kindle, Kobo, Pocketbook...) ou une appli de
lecture, contrairement au site qui nécessite une connexion et un navigateur. Choix structurants :

- **Un EPUB par texte** (pas un fichier combiné) — demandé explicitement, plus pratique pour naviguer et pour
  ne récupérer que le texte qui intéresse le lecteur.
- **EPUB3 généré à la main avec `zipfile` de la bibliothèque standard** (pas de dépendance externe type
  `ebooklib`) : `mimetype` en premier dans l'archive et non compressé (`ZIP_STORED`, obligation du format),
  `META-INF/container.xml`, `OEBPS/content.opf` (métadonnées + manifeste + spine), `OEBPS/nav.xhtml`
  (navigation EPUB3, `epub:type="toc"`), et `OEBPS/toc.ncx` (table des matières héritée, pour compatibilité
  Kindle/liseuses anciennes qui ne lisent pas encore la nav EPUB3 seule).
- **UUID déterministe** (`uuid.uuid5` à partir d'un namespace fixe + l'identifiant du texte, ex. `"code_civil"`)
  plutôt qu'un UUID aléatoire à chaque génération : régénérer l'EPUB après une correction garde le même
  identifiant `dc:identifier`, donc les liseuses qui suivent la progression de lecture par identifiant de livre
  (la plupart) ne perdent pas la place du lecteur à chaque mise à jour.
- **Page de garde** (`titlepage.xhtml`) qui affiche la provenance du texte (loi/date, source du PDF) et son
  empreinte SHA-256, pour que la traçabilité du projet survive même si l'EPUB circule détaché du site.
- **Badge "à vérifier"** sur les articles `needsReview: true`, comme dans la visionneuse du site — la
  distinction entre contenu sûr et contenu à vérifier n'est jamais perdue dans l'export.
- **Validation avec `epubcheck`** (EpubCheck 5.4.0, installé via `pip install --break-system-packages
  epubcheck`, invoqué comme CLI) : les 6 EPUB générés passent avec zéro erreur/avertissement. L'outil a
  d'abord été testé contre un faux `.epub` volontairement corrompu pour confirmer qu'il détecte bien les
  problèmes de structure avant d'être utilisé comme preuve de validité.

**Deux anomalies de mise en forme signalées par relecture sur liseuse, corrigées** (`epubcheck` valide la
*structure* du fichier, pas la qualité typographique du texte affiché — ces défauts n'auraient donc jamais été
détectés par la seule validation) :

- **Numéro d'article collé au premier mot du contenu** (ex. "Art. 64Le tribunal des conflits...") : le HTML
  généré ne comptait que sur le `margin-right` CSS de `span.num` pour créer l'espace visuel, invisible pour
  toute liseuse/outil qui n'applique pas la feuille de style (extraction de texte, recherche interne, synthèse
  vocale, conversion vers un autre format). Corrigé en ajoutant un espace littéral entre le `</span>` du
  numéro et le contenu dans `build_section_html()`.
- **Espaces multiples à l'intérieur du texte de la Constitution** (ex. "Le  tribunal  des  conflits  règle"),
  présents uniquement dans `assets/data/constitution.json` (92 articles sur 125) — artefact hérité du parseur
  Rust (`tools/corpus_parser`), invisible sur le site (le HTML collapse les espaces à l'affichage) mais visible
  tel quel dans l'EPUB et toute extraction de texte brut. Les autres textes du corpus n'ont jamais eu ce
  défaut : chaque script d'extraction écrit depuis le Code civil applique systématiquement
  `re.sub(r"\s+", " ", content).strip()` avant d'écrire le JSON final — seul `build_constitution_json.py`
  (le plus ancien script du projet) ne le faisait pas encore. Corrigé à la source dans ce script (simple
  normalisation des espaces, jamais une reformulation du contenu), puis `constitution.json` et son EPUB
  régénérés.

### 1.6 Cas particulier : le pipeline du Code foncier et domanial

Ce texte (Loi n°2018-005 du 14 juin 2018) est republié par **droit-afrique.com** (cabinet d'édition
juridique spécialisé Afrique francophone), récupéré via FAOLEX — contenu vérifié avant téléchargement (titre,
numéro de loi, date, article 1) comme pour les autres textes de ce corpus.

Hiérarchie à **quatre niveaux : `Titre > Sous-titre > Chapitre > Section`** — un niveau "Sous-titre" propre à
ce texte, qu'aucun autre texte du corpus n'utilise. Numérotation arabe à tous les niveaux (pas de chiffres
romains comme dans le Code pénal ou le Code des personnes et de la famille). Les articles sont abrégés
`Art.N.‐` (et non `Article N`), avec un tiret typographique U+2010 utilisé de façon cohérente dans tout le
document — vérifié exhaustivement, jamais mélangé avec un simple trait d'union ASCII.

Contrairement au Code des personnes et de la famille ou à l'AUSCGIE (documents à une seule colonne sans
en-tête/pied de page répété), ce PDF (128 pages) **répète un en-tête et un pied de page sur chaque page**
("www.droit‐afrique.com ... Togo" / "Code foncier et domanial ... <numéro>") — comme le Code pénal, il faut
donc les retirer avant d'analyser la structure. Vérifié : exactement 128 occurrences de chacun, un par page,
aucune ligne mal formée.

**Anomalie de mise en forme gérée** : les titres de Titre/Sous-titre/Chapitre/Section trop longs pour tenir
sur une ligne sont coupés par `pdftotext` sur deux lignes physiques consécutives, **sans ligne vide entre les
deux** — alors qu'un en-tête complet est toujours entouré de lignes vides. C'est ce critère structurel (et non
un motif de mots-clés, plus fragile) qui sert à détecter la continuation : si la ligne qui suit immédiatement
un en-tête n'est pas vide et ne correspond elle-même à aucun motif d'en-tête ni d'article, elle est forcément
la suite du même en-tête. Vérifié exhaustivement sur les 158 en-têtes du document : 28 continuations
détectées par ce critère, zéro cas ambigu.

Comme pour les autres scripts depuis la découverte du bug du Code pénal, **aucune regex n'utilise
`re.IGNORECASE`** — vérifié ici aussi que les renvois internes au texte sont toujours en toutes lettres et en
minuscules ("de l'article 220 du présent Code"), jamais sous la forme abrégée `Art.220.‐` réservée aux
en-têtes d'article, donc aucune confusion possible par construction.

**Résultat final vérifié : 724 articles, numérotation complète et sans trou de 1 à 724, zéro anomalie — correct
dès la première exécution du script.** Ce chiffre correspond exactement aux 724 articles annoncés par la
notice LQDD, sans écart à expliquer (contrairement aux autres textes intégrés jusqu'ici).

### 1.7 Cas particulier : le pipeline du Code général des impôts (le plus complexe du corpus)

Ce texte (Code général des impôts + Livre des procédures fiscales, Loi n°2018-024, consolidé OTR 2025,
361 pages) est de loin le plus délicat à extraire du corpus, pour trois raisons distinctes.

**1. Hiérarchie à six niveaux** : `Livre > Partie > Titre > Chapitre > Section > Paragraphe` — la plus
profonde du corpus (le Code foncier n'en a que quatre). Les conventions de numérotation **changent selon
l'endroit du document** : Livre et Partie sont toujours en ordinal français en toutes lettres ("LIVRE
PREMIER", "DEUXIEME PARTIE") ; Titre est en ordinal dans les Livres du CGI proprement dit mais passe en
chiffres romains dans le Livre des procédures fiscales (LPF) ; Chapitre est normalement en chiffres romains
mais contient une vraie coquille du document source ("CHAPITRE 1 : CONVENTIONS, ACCORDS...", chiffre arabe
au lieu de "I") — conservée telle quelle, car corriger une coquille du texte source serait modifier le texte,
ce que la règle du projet interdit. `tools/build_cgi_json.py` affiche ces libellés tels qu'écrits, sans
jamais les normaliser vers une convention unique.

**2. Deux numérotations d'articles indépendantes dans le même fichier.** Le "Code général des impôts"
proprement dit (articles 1 à 644) et le "Livre des procédures fiscales" (articles 1 à 546) **recommencent
chacun leur propre numérotation à 1**. Le script détecte le début du LPF en cherchant la ligne exacte
`"LIVRE DES PROCEDURES FISCALES"` (elle apparaît aussi une fois dans le sommaire, mais les 15 premières
pages — couverture + sommaire — sont exclues avant ce test) et track deux compteurs de numérotation
séparés (`last_cgi` / `last_lpf`). Sans cette séparation, l'article 1 du LPF serait interprété comme une
anomalie béante dans la séquence du CGI.

**3. Numéros de renvoi de bas de page collés aux en-têtes d'article — le vrai défi technique.** Ce PDF,
généré depuis un document Word, place 82 appels de note en exposant dans le texte (numérotés 1 à 82 sur
l'ensemble du document), chacun renvoyant à une ligne de citation en bas de la page physique (ex :
`"12\n     Loi N°2022-022 du 27 décembre 2022 portant Loi de Finances, Exercice 2023"`). `pdftotext` perd
la mise en exposant et colle le chiffre du renvoi au texte adjacent sans aucun séparateur — mais **sous
trois formes différentes selon l'endroit où tombe l'appel de note dans la phrase source** :

- collé **avant** le mot « Art. » lui-même : `"12Art. 104 : ..."` (renvoi 12, article 104) ;
- collé **après** le numéro d'article, sans séparateur, avant le « : » : `"Art. 10210 : ..."` (article 102,
  renvoi 10) ;
- collé **après** le numéro d'article, avec un espace, avant le « : » : `"Art. 115 17: ..."` (article 115,
  renvoi 17).

Diagnostiqué en rendant les pages PDF en image (`pdf2image`) et en comparant visuellement les chiffres en
exposant à ce que `pdftotext` en avait fait. Les deux premières formes faisaient purement et simplement
**disparaître l'article de l'extraction** (la regex d'en-tête ne matchait plus du tout la ligne) ; la
troisième **corrompait le numéro d'article** en un nombre à rallonge sans rapport avec la séquence réelle.
`RE_ARTICLE` dans `tools/build_cgi_json.py` absorbe les trois formes, et `resolve_num()` désambiguïse la
troisième en cherchant, parmi tous les découpages possibles de la chaîne de chiffres collée, celui qui
redonne l'incrément le plus proche (entre 1 et 20) du dernier numéro d'article vu dans la séquence
courante (CGI ou LPF). Cette méthode n'a pas été devinée : elle a été validée pas à pas, d'abord sur une
poignée de cas tests comparés au rendu visuel des pages, puis sur l'ensemble du document en vérifiant
qu'elle ne laissait plus aucun saut de numérotation anormal ni aucun doublon.

**Autre artefact mineur, même famille que le Code foncier** : 4 occurrences du point de code
Private-Use-Area U+F0B7 (puce composée dans une police Wingdings/Symbol), toutes dans la même liste à
puces de l'article 57 — corrigées par `normalize_pua_bullets()`, même justification que pour
`tools/build_foncier_json.py` (restitution d'un glyphe connu, pas une invention de contenu).

**Résultat final vérifié : 650 entrées pour le CGI (articles 1 à 644, + 6 variantes "bis/ter/quater") et
547 entrées pour le LPF (articles 1 à 546, + 1 "bis"), soit 1197 articles au total — couverture complète,
zéro trou, zéro doublon, zéro anomalie de saut sur l'ensemble des deux séquences.**

**Écart avec LQDD, documenté et non masqué** : la notice LQDD annonce "657 articles" pour ce texte. Le
total réel (CGI + LPF confondus) est de 1197 — très supérieur. L'explication la plus probable est que LQDD
ne compte que les articles du Code général des impôts proprement dit selon une méthode de comptage propre
(peut-être en ignorant les suffixes bis/ter, ou en ne comptant pas le Livre des procédures fiscales comme
partie du même texte) ; aucune vérification externe n'a permis de confirmer la méthode exacte de LQDD, donc
cet écart reste documenté comme tel plutôt que "résolu".

**Source** : hébergée par lqdd.org, car le portail légistatif officiel de l'OTR (otr.tg) a été refondu et
ne publie plus cette bibliothèque de textes (toutes les anciennes URLs `otr.tg/index.php/...` renvoient
une 404, vérifié directement). Source corroborée indépendamment le 01/12/2026 : le cabinet
auditcomtogo.com cite, dans sa propre page de sources officielles, le même fichier — téléchargé et comparé,
empreinte SHA-256 strictement identique à celui déjà en place.

### 1.8 Cas particulier : le pipeline du Code de procédure pénale

Loi n°83-1 du 2 mars 1983 (Général G. EYADEMA), toujours en vigueur — un projet de réforme a été adopté en
Conseil des ministres en 2022, mais rien n'indique qu'il ait depuis été promulgué (LQDD liste toujours ce
texte comme "EN VIGUEUR", statut vérifié le 5 mai 2026).

**Source retenue et double vérification.** Le PDF utilisé (lqdd.org, format Word propre, 142 pages) est
**identique octet pour octet** (même SHA-256) à une copie hébergée indépendamment par vertic.org, et son
contenu a été confronté au **scan du Journal Officiel original** du 2 mars 1983 (hébergé par l'UNODC) :
même loi, même date, même signataire, même texte de promulgation.

**Structure à gérer avant tout parsing structurel** : ce PDF contient, avant le Code lui-même, (1) un long
sommaire qui reprend déjà tous les intitulés de Livre/Titre/Chapitre/Section avec leurs plages d'articles,
puis (2) le texte de PROMULGATION de la loi elle-même, qui a ses propres articles 1 à 6 — distincts des
articles du Code annexé, qui recommence sa propre numérotation à 1 (schéma classique : "la présente loi"
promulgue "le code ci-annexé"). Inclure l'un ou l'autre doublerait certains numéros d'article. Le repère
retenu pour trouver le vrai début du corps est le second (et dernier) passage de l'intitulé exact "TITRE
PRELIMINAIRE" — le sommaire, lui, contient une coquille du document source ("TITRE PRILIMINAIRE", un *I* à
la place du *E*), jamais corrigée mais utile comme repère négatif.

**Hiérarchie à 4 niveaux** : Livre > Titre > Chapitre > Section. Les niveaux Chapitre et Section sont
presque partout en MAJUSCULES ("CHAPITRE II", "SECTION 3 –"), sauf une poignée d'occurrences tout au début
du document en casse normale ("Chapitre I -", "Section 1 –") — les deux formes sont gérées explicitement
par la regex, jamais via `re.IGNORECASE` (qui matcherait aussi, à tort, des occurrences de ces mots en
minuscules au milieu d'une phrase, comme "chapitre de la Chambre d'Accusation" trouvé ailleurs dans le
texte).

**Anomalie documentée, pas masquée** : la loi de promulgation annonce elle-même un "Code de Procédure
Pénale composé de 564 articles", et le texte va bien de l'article premier à l'article 564 sans jamais
recommencer, mais **deux numéros, 386 et 398, sont absents du document source** (vérifié exhaustivement :
aucune autre forme d'écriture de ces numéros n'apparaît ailleurs). Cela donne exactement **562 articles
présents, ce qui correspond très exactement au total annoncé par LQDD** — contrairement à d'autres textes
du corpus, aucun écart à expliquer avec LQDD ici, seulement les deux numéros manquants du document source
lui-même (même situation que le Code civil, §1.1).

### 1.9 Cas particulier : le pipeline du Code de l'enfant (premier texte transcrit manuellement, pas extrait)

Loi n°2007-017 du 6 juillet 2007, en vigueur. Premier texte du corpus dont le PDF source n'est **pas** une
republication typographique propre mais un **véritable scan** du Journal Officiel : aucune source alternative
n'a été trouvée (droit-afrique.com et FAOLEX n'hébergent pas ce texte ; refworld.org, qui semblait en avoir
une copie, bloque l'accès). Le PDF récupéré sur lqdd.org a pour `Creator` "Network ScanGear Ver.2.0", et
`pdftotext -layout` en sort une couche OCR truffée d'erreurs de reconnaissance ("fxées", "L'Ftat",
"pulblic"...) — la preuve qu'il s'agit bien d'un scan et non d'un document texte natif.

**Méthode d'extraction, radicalement différente des 8 autres textes.** Conformément au mandat explicite du
porteur du projet pour les PDF mal formatés ("si le pdf est mal formaté, c'est à dire pdf en image au lieu de
texte tu peux le recréer, mais attention aux erreurs de frappe, prends le temps de la relecture"), ce texte
n'a **jamais** été passé à l'OCR automatique. Les 41 pages ont été rendues en image (`pdftoppm -png -r 200`),
puis chaque page a été **lue et retranscrite à l'œil**, ligne par ligne, directement depuis l'image — la
couche OCR du PDF n'a servi à rien d'autre qu'à un repérage grossier avant lecture. Tout glyphe ambigu a été
revérifié par un second rendu ciblé à 400 dpi et un recadrage précis (PIL) avant transcription définitive.
Le résultat de ce travail est conservé intégralement dans `references/code_enfant_transcription.txt`
(41 pages, ordre du document) : **c'est ce fichier texte, et non le PDF, qui sert de source** à
`tools/build_enfant_json.py` — le seul script du corpus qui ne lance pas `pdftotext`.

**Deux catégories d'anomalies, traitées différemment (distinction qui a demandé plusieurs allers-retours
vers le PDF à 400 dpi pour chaque cas) :**

1. **Coquilles d'origine du Journal Officiel** : des glyphes propres et nets, parfaitement imprimés, mais
   linguistiquement fautifs — "fxées" (art. 20.a, lettre manquante), "ubliques" pour "publiques" (art. 197),
   "etneutralité" (art. 313, espace manquant), "francsCFA" (art. 366, espace manquant, incohérent avec le
   reste du document qui écrit "francs CFA"), "malt raitance" pour "maltraitance" (art. 376, espace en trop),
   "desactivités" et "ansd'emprisonnement" (art. 392), "ansde" (art. 398), "aautorité" (art. 399). Ces neuf
   coquilles ont été transcrites **telles quelles, jamais corrigées** — même règle que pour tout le reste du
   corpus : on ne modifie jamais le texte officiel, même une faute de frappe manifeste du document source.
2. **Défauts physiques du support** (pli, perte d'encre), distincts d'une coquille d'origine : aux pages
   23-24, une marque physique (une sorte de pli ou de rayure verticale) efface une partie d'une lettre sur
   une dizaine de lignes consécutives dans chaque colonne affectée, rendant plusieurs mots illisibles tels
   quels ("L'Etat", "public", "professionnelle", "contrainte", "emprisonnement"...) ; à l'art. 387, le mot
   "exploitation" présente un défaut d'encrage sur les lettres "pl". Dans ces deux cas seulement — jamais
   pour la catégorie 1 — le mot manifestement voulu a été **reconstitué**, conformément au mandat explicite
   pour les supports dégradés : un défaut de numérisation n'est pas le texte de la loi, contrairement à une
   coquille d'impression.

Chaque décision (catégorie 1 ou 2, et pourquoi) est documentée directement dans
`references/code_enfant_transcription.txt` sous forme de blocs `[NOTE DE TRANSCRIPTION : ...]` insérés après
l'article concerné. `tools/build_enfant_json.py` retire ces blocs du flux avant le découpage structurel (ce
ne sont pas des articles de loi) et les rattache, par numéro d'article cité, au champ `note` de l'article
correspondant dans `assets/data/enfant.json` — pour que cette documentation reste visible sur le site et pas
seulement dans ce fichier. La regex d'attribution (`RE_NOTE_ART_REF`) ne retient que les tournures "art. N
porte" / "à l'art. N" / "sous l'art. N" : un numéro d'article cité seulement en passant, à titre de
comparaison (ex. "la même expression apparaît ailleurs, art. 362, 364, 368, 369"), ne récupère pas la note à
tort.

**Hiérarchie à 6 niveaux**, la plus profonde du corpus avec le CGI (§1.7) :
Titre > Sous-titre > Chapitre > Sous-chapitre > Section > Paragraphe (les deux niveaux intermédiaires
n'existent que par endroits). Les conventions de numérotation de chaque niveau sont hétérogènes **au sein
même du document** — "CHAPITRE I", "CHAPITRE Ier", "CHAPITRE 1er", "CHAPITRE 1" et "CHAPITRE PREMIER"
désignent tous un chapitre 1 à des endroits différents — et ne sont jamais normalisées : elles s'affichent
telles qu'écrites dans le texte source. Certains titres de rubrique ("TITRE III" à "TITRE VII") sont imprimés
sur leur propre ligne, avec le libellé complet sur la ligne suivante plutôt qu'après un tiret sur la même
ligne ; les deux formes sont fusionnées par le script (même principe de continuation que les autres scripts
du projet, voir §1.8).

**Anomalie documentée, pas masquée** : LQDD annonce "426 articles" pour ce texte sur sa page catalogue. Le
document source va, sans aucun trou ni doublon (vérifié exhaustivement par le script), de l'Article premier
à l'Art. 457 — soit **457 articles présents**, 31 de plus que l'annonce de LQDD. L'origine exacte de cet
écart n'a pas pu être établie avec certitude (peut-être une version antérieure du texte, ou une méthode de
comptage différente côté LQDD) ; il est documenté ici et dans `references/README.md` / `references/inventaire.md`,
pas résolu par supposition.

### 1.10 Cas particulier : le pipeline du Code de la marine marchande (deuxième texte transcrit manuellement)

Loi n°2016-028 du 11 octobre 2016, en vigueur. Deuxième texte du corpus — après le Code de l'enfant (§1.9) —
dont le PDF source n'est pas une republication typographique propre mais un **véritable scan** du Journal
Officiel. Le PDF, hébergé par maritimafrica.com (reproduction du numéro spécial du JO du 11/10/2016, 61e Année
N°31 — aucune source alternative trouvée sur droit-afrique.com ni FAOLEX), a pour métadonnée `Producer`
"Adobe Acrobat Pro DC 17 Paper Capture Plug-in" (un plug-in d'OCR post-numérisation d'Adobe), et
`pdftotext -layout` en sort un flux largement corrompu — preuve qu'il s'agit bien d'un scan.

**Méthode d'extraction, identique à celle du Code de l'enfant (§1.9).** Conformément au même mandat explicite
du porteur du projet pour les PDF mal formatés, ce texte n'a jamais été passé à l'OCR automatique. Les 67
pages ont été rendues en image (`pdftoppm -png -r 200`), puis chaque page a été lue et retranscrite à l'œil,
directement depuis l'image — la couche OCR du PDF n'a servi à rien d'autre qu'un repérage grossier avant
lecture. Le résultat est conservé intégralement dans `references/code_marine_marchande_transcription.txt`
(67 pages, ordre du document) : **c'est ce fichier texte, et non le PDF, qui sert de source** à
`tools/build_marine_marchande_json.py`.

**Deux anomalies du texte source, documentées et conservées telles quelles (aucune catégorie "défaut
physique du support" cette fois — contrairement au Code de l'enfant, aucune page n'était matériellement
dégradée) :**

1. **Art. 15** : la liste du document porte réellement deux points numérotés « 6) » consécutifs (« la
   déclaration des effets de l'équipage » et « la déclaration maritime de santé »), suivis directement d'un
   point « 7) » — la numérotation ne reprend donc jamais le « 7 » qu'on attendrait pour le second « 6) ».
   Anomalie de numérotation d'origine du Journal Officiel, reproduite telle quelle.
2. **Art. 479** : le texte renvoie littéralement aux « articles 473 et 474 » et à « l'article 473 », alors que
   ces deux articles traitent des prérogatives de l'Etat du port et des enquêtes d'accident — sans rapport
   apparent avec les rejets de ballast ou d'hydrocarbures dont il est question dans l'art. 479. Il s'agit
   vraisemblablement d'un renvoi destiné aux articles 477 et 478 (qui posent précisément les conditions de
   rejet d'hydrocarbures). Incohérence du texte source, reproduite ici sans correction.

Chaque anomalie est documentée directement dans `references/code_marine_marchande_transcription.txt` sous
forme de bloc `[NOTE DE TRANSCRIPTION : ...]` inséré après l'article concerné. `tools/build_marine_marchande_json.py`
retire ces blocs du flux avant le découpage structurel et les rattache, par numéro d'article cité, au champ
`note` de l'article correspondant dans `assets/data/marine_marchande.json` — même mécanisme que pour le Code
de l'enfant (`RE_NOTE_ART_REF`), avec une liste de tournures adaptée à ce texte ("l'art. N porte" / "l'art. N
renvoie").

**Hiérarchie à 5 niveaux** : Livre > Titre > Chapitre > Section > Paragraphe (les deux derniers n'existent que
par endroits). Les conventions de numérotation sont hétérogènes au sein même du document ("LIVRE 1er",
"TITRE 1er", "CHAPITRE 1er" pour les premiers de chaque niveau, puis chiffres romains ensuite ; "Section 1re",
"Paragraphe 1er" puis chiffres arabes) et ne sont jamais normalisées. Contrairement au Code de l'enfant,
**chaque en-tête de ce document porte systématiquement son titre sur la même ligne** : aucune fusion avec la
ligne suivante n'a été nécessaire dans le script. Le séparateur après le numéro est " - " pour
Livre/Titre/Chapitre (à l'unique exception de "LIVRE 1er : DISPOSITIONS GENERALES", qui utilise " : ") et
" : " pour Section/Paragraphe.

**Numérotation des articles** : "Article premier" pour le premier, puis "Art. N : " pour tous les autres — à
l'exception de quatre articles (220, 302, 303, 309) où le document source écrit "Article N : " en toutes
lettres au lieu de la forme abrégée habituelle. Cette variation, bien réelle dans le texte retranscrit, est
absorbée par la regex du script sans être normalisée.

**Bloc de signature non intégré au texte de loi** : la dernière page du document porte, après l'Art. 539, un
bloc de signature ("Fait à Lomé, le 11 octobre 2016", suivi des noms du Président de la République et du
Premier ministre, puis la mention d'impression). Ce bloc n'est pas du texte de loi : le script le détecte via
le marqueur "Fait à Lomé" et le retire du flux avant découpage, pour qu'il ne soit pas happé dans le contenu
de l'Art. 539.

**Aucune anomalie de couverture** : contrairement à plusieurs autres textes du corpus (Code civil, CPP, Code
de l'enfant), le document source va de l'Article premier à l'Art. 539 **sans aucun trou ni doublon** —
couverture complète vérifiée exhaustivement par le script, soit 539 articles présents. LQDD annonce "400
articles" pour ce texte sur sa page catalogue ; l'écart (139 articles de plus) n'a pas pu être expliqué avec
certitude et est documenté ici et dans `references/README.md` / `references/inventaire.md`, pas résolu par
supposition — même pratique que pour les autres écarts du corpus (voir §1.7, §1.9).

### 1.11 Cas particulier : l'AUSCOOP (OHADA) — retour à l'extraction automatique

Acte uniforme OHADA relatif au droit des sociétés coopératives, adopté le 15 décembre 2010 à Lomé, publié au
Journal Officiel de l'OHADA n°23 du 15 février 2011. **Contrairement aux deux textes précédents (Code de
l'enfant §1.9, Code de la marine marchande §1.10), ce PDF n'est PAS un scan** : il est hébergé par FAOLEX
(faolex.fao.org/docs/pdf/oha158178f.pdf), republication directe de l'organisation émettrice elle-même (le
Journal Officiel de l'OHADA) — source de premier rang dans la hiérarchie du projet, et PDF typographié propre
(métadonnées `Creator`/`Producer` : "PDFium", `pdftotext -layout` en sort un texte parfaitement exploitable).
Le texte a donc été extrait automatiquement par `tools/build_auscoop_json.py`, sans aucune transcription
manuelle.

**Hiérarchie à 4 niveaux** : Partie > Titre > Chapitre > Section (pas de "Livre" ni de "Paragraphe" dans ce
texte). Numérotation hétérogène, jamais normalisée : "PARTIE I" (chiffre romain) pour la première partie puis
"PARTIE 2", "PARTIE 3", "PARTIE 4" (chiffres arabes) pour les suivantes ; "TITRE 1" à "TITRE 8" et "CHAPITRE
1" à "CHAPITRE 6" toujours en chiffres arabes et toujours en MAJUSCULES. Une rubrique hors Partie précède
PARTIE I : "CHAPITRE PRELIMINAIRE : CHAMP D'APPLICATION", qui contient les 3 premiers articles.

**Une coquille d'origine conservée telle quelle** : la toute première "Section" du document ("CHAPITRE 2 :
LA QUALITE D'ASSOCIE" / "section 1 : Dispositions Générales") est imprimée tout en minuscules dans le PDF
source lui-même, alors que les 41 autres occurrences de "Section" dans le document sont correctement
capitalisées. Vérifiée unique. Plutôt que de passer la regex de reconnaissance de Section en
`re.IGNORECASE` (ce qui risquerait de capter à tort des renvois internes en minuscule au milieu d'une
phrase — piège déjà rencontré et documenté dans `tools/build_code_penal_json.py`), seule la première lettre
de "section" est rendue optionnellement minuscule (`[Ss]ection`), la regex restant par ailleurs ancrée en
début de ligne avec un numéro suivi de ":" — un motif bien trop spécifique pour apparaître ailleurs que dans
un véritable en-tête. Le libellé est affiché tel quel, minuscule comprise, sans jamais être re-capitalisé.

**En-tête/pied de page répétés** : chaque saut de page (96 pages) laisse dans le flux `pdftotext` trois
lignes consécutives — le titre de l'acte en italique ("Acte Uniforme relatif au Droit des Sociétés
Coopératives, adopté le 15 décembre 2010"), le numéro de page encadré de tirets ("-N-"), puis la mention
"Journal Officiel de l'Organisation pour l'Harmonisation en Afrique du Droit des Affaires". Ces trois motifs
sont détectés et retirés du flux avant tout découpage structurel, pour qu'ils ne soient jamais happés dans le
contenu d'un article voisin (piège similaire à celui du Code de procédure pénale, §1.8).

**Repère de début de corps** : le sommaire (table des matières) qui précède le corps du texte répète "CHAPITRE
PRÉLIMINAIRE" (avec accent) suivi d'un intitulé plus long ("... DE L'ACTE UNIFORME"), alors que la même
rubrique, dans le corps, s'écrit "CHAPITRE PRELIMINAIRE" (sans accent) avec un intitulé plus court. Cette
différence de graphie, vérifiée unique dans le document, sert de repère fiable pour ignorer le sommaire.

**Bloc de signature non intégré au texte de loi** : comme pour le Code de la marine marchande, la dernière
page porte, après l'Article 397, la liste des ministres signataires par Etat Partie ("Fait à Lomé, le 15
décembre 2010" suivi des noms), une page blanche ("PAGE VIERGE") et la mention d'impression. Détecté via le
marqueur "Fait à Lomé" et retiré avant découpage, pour qu'il ne soit pas happé dans le contenu de l'Art. 397.

**Numérotation des articles** : "Article 1er" pour le premier — et non "Article premier" comme dans les
autres textes du corpus, une variation propre à ce document et non normalisée — puis "Article N" pour tous
les suivants, toujours seul sur sa ligne, jamais de titre inline. Aucun article à tiret de type insertion
(contrairement à l'AUSCGIE, §1.3).

**Aucune anomalie de couverture ni écart avec l'inventaire** : le document va de l'Article 1er à l'Article
397 sans aucun trou ni doublon, soit exactement le nombre annoncé dans `references/inventaire.md` — première
fois dans le corpus qu'aucun écart n'est à documenter avec le compte attendu.

### 1.12 Cas particulier : le Code du travail togolais — l'ordre du flux PDF n'est pas fiable sur deux colonnes

Code du travail togolais (Loi n°2021-012 du 18 juin 2021), publié au Journal Officiel togolais, numéro
spécial du 18 juin 2021 (66e Année N°26 TER). PDF typographié propre hébergé par FAOLEX
(faolex.fao.org/docs/pdf/tog213551.pdf), republication directe du JO officiel — **pas un scan** (métadonnée
`Producer` : "iLovePDF"). Ce même numéro du JO regroupe plusieurs textes à la suite : une loi sans rapport
(n°2012-019 du 17/12/2012) avant le Code du travail, et un décret sans rapport (n°2021-044/PR, casier
judiciaire automatisé) après — ignorés via les repères de début/fin de corps.

**Mise en page sur deux colonnes, comme le Code civil (§1.1)**, mais avec un piège supplémentaire inédit dans
ce corpus. `pdftotext -layout` interclasse les deux colonnes ligne par ligne, comme attendu, et a donc été
écarté d'emblée. Un premier test de `pdftotext` **sans** `-layout` (en pariant que l'ordre du flux texte
interne du PDF suit naturellement colonne de gauche puis colonne de droite) a semblé fonctionner sur un
échantillon d'une page (page 3, vérifiée visuellement) — mais la validation finale du nombre d'articles a
révélé un trou (Art. 214 manquant, en réalité présent mais sous la graphie "Article 214" au lieu de
"Art. 214", voir plus bas), et une relecture plus attentive a montré que les libellés de section des Titres
IV, IX et X contenaient des fragments de phrase orphelins greffés sur l'intitulé — signe d'un désordre de
lecture. Rendu visuel de la page 21 (`pdftoppm`) à l'appui : sur cette page précise, **l'ordre du flux PDF
interne sort la colonne de DROITE avant la colonne de GAUCHE**, le sens inverse de ce qu'on observe sur la
page 3 — l'ordre du flux interne n'est donc pas une propriété fiable et constante du document, seulement un
hasard d'encodage qui varie d'une page à l'autre.

**Solution retenue : extraction par coordonnées avec `pdfplumber`**, indépendante de l'ordre du flux interne
(même outil que pour le Code civil, voir §1.1, mais ici le besoin s'est révélé strictement nécessaire plutôt
qu'une simple prudence). Pour chaque page : `page.extract_words()` renvoie chaque mot avec ses coordonnées ;
les mots sont répartis en colonne gauche/droite selon leur abscisse par rapport au milieu de la page
(`page.width / 2`) ; chaque colonne est reconstituée en lignes en regroupant les mots de même ordonnée
(tolérance de 3pt, pour absorber les petites variations de ligne de base) triés de haut en bas ; la colonne de
gauche est émise intégralement avant la colonne de droite. Validé ligne par ligne sur la page 21 : restitue
exactement l'ordre de lecture visuel, aux trois endroits précis où l'extraction par flux se trompait.

**En-tête/pied de page qui enjambe les deux colonnes.** La mention "JOURNAL OFFICIEL DE LA REPUBLIQUE
TOGOLAISE" (plus le numéro de page et la date "18 Juin 2021") est imprimée en haut de page sur toute sa
largeur, mais se retrouve donc coupée à un point variable selon la page une fois répartie entre colonne
gauche et colonne droite par l'extraction (ex : "22 JOURNAL OFFICIEL DE LA REPUBLIQUE" d'un côté,
"TOGOLAISE 18 Juin 2021" de l'autre ; ou "18 Juin 2021 JOURNAL OFFICIEL DE" / "LA REPUBLIQUE TOGOLAISE 5" sur
une autre page). Un filtre par ancrage de ligne complète (comme pour l'AUSCOOP, §1.11) ne suffirait donc pas :
le filtre retient plutôt toute ligne contenant "JOURNAL OFFICIEL" ou "REPUBLIQUE TOGOLAISE" comme
sous-chaîne, plus robuste face à ce découpage variable.

**Hiérarchie à quatre niveaux** : Titre > Chapitre > Section > Sous-section, numérotation toujours en chiffres
romains MAJUSCULES à l'exception du tout premier titre ("TITRE PREMIER" et non "TITRE I"). Chaque en-tête est
seul sur sa ligne (jamais de titre inline après les ":"), l'intitulé suivant sur la ou les lignes suivantes —
même mécanisme de fusion d'en-tête multi-lignes que pour le Code des personnes et de la famille (§1.4).

**Une coquille d'origine conservée telle quelle** : l'Art. 214 est rédigé "Article 214 :" dans le document
source, alors que tous les autres articles du texte (du premier au 378e) utilisent la forme abrégée
"Art. N :". Vérifiée unique. La regex de reconnaissance d'article tolère donc aussi la forme longue
"Article N" (en plus de "Article premier" pour le tout premier article), sans élargir au-delà de ce cas
précisément documenté — même principe de prudence que pour la coquille "section"/"Section" de l'AUSCOOP
(§1.11).

**Bloc de signature non intégré au texte de loi** : comme pour les deux textes précédents (marine marchande
§1.10, AUSCOOP §1.11), la dernière page porte, après l'Art. 378, "Fait à Lomé, le 18 juin 2021" suivi des
signataires — détecté via ce marqueur et retiré avant découpage.

**Aucune anomalie de couverture ni écart avec l'inventaire** : le document va de l'Article premier à l'Art.
378 sans aucun trou ni doublon, soit exactement le nombre annoncé dans `references/inventaire.md`.

### §1.13 — Traité CIMA (1992) et Code des assurances CIMA (2019) : un seul PDF source, deux textes distincts

**Un volume officiel unique de 608 pages** (`references/cima_2019.pdf`, site officiel cima-afrique.org,
"Code des Assurances, Nouvelle Edition 2019", PDF typographié propre — Producer "QuarkXPress(R) 9.3", pas un
scan, une seule colonne — contrairement au Code du travail §1.12, `pdftotext -layout` suffit ici) regroupe, dans
l'ordre : (1) le Traité CIMA lui-même (1992, institue l'organisation et son système institutionnel), (2) le
Code des assurances proprement dit en annexe 1 du Traité (législation unique des assurances, 8 "Livres"), (3)
des règlements et circulaires d'application postérieurs ("Textes complémentaires").

**Écart majeur avec l'inventaire, clarifié explicitement avec l'utilisateur avant extraction** :
`references/inventaire.md` annonçait "Code des assurances CIMA... 372 articles" (chiffre provenant de LQDD).
Une première exploration du PDF officiel a montré que ce chiffre ne correspondait en réalité qu'au Livre I
("Le contrat") — le Code complet compte 644 articles répartis sur 8 Livres, et le volume contient en plus un
texte entièrement différent (le Traité fondateur, non recensé du tout dans l'inventaire). Plutôt que de choisir
silencieusement un périmètre, une question a été posée à l'utilisateur (3 options : Livre I seul, Code intégral
8 Livres, ou Code + Traité comme deux textes distincts) — réponse explicite : **Code + Traité**, construits
comme deux textes séparés du corpus (`cima_traite.json` et `cima_assurances.json`) bien que partageant le même
PDF source.

**Traité CIMA** (`tools/build_cima_traite_json.py`, 69 articles — Article 1er à 68 + l'article additionnel
20-1) : hiérarchie Titre (chiffres romains) > Chapitre > Section, mais ordinaux français en toutes lettres
("CHAPITRE PREMIER", "Section première") plutôt qu'en chiffres — propre à ce texte. Chaque article est repéré
par la puce "■" suivie de "Article N", typographie propre à cette section du volume et absente du Code, ce qui
sert donc aussi de repère fiable de fin de Traité. Le préambule (considérants précédant l'Article 1er) ne porte
pas de numéro d'article : conservé tel quel dans `meta.preambule` plutôt que rattaché arbitrairement à un
article (principe "jamais inventer de structure absente du texte source").

**Code des assurances CIMA** (`tools/build_cima_assurances_json.py`, 644 articles sur 8 Livres à numérotation
propre : Livre I 1-99, II 200-279, III 300-338, IV 401-434, V 500-561, VI 600-621, VII 700-735, VIII 800-843,
plus des articles additionnels insérés par amendement à suffixe, y compris un rare triple-tiret "333-1-1" à
"333-1-4"). Deux pièges inédits dans ce corpus :

1. **Chaque Livre est précédé d'un mini-sommaire qui reproduit son propre en-tête** ("LIVRE N") avant son
   contenu réel, listant ses Titres/Chapitres dans un style de sommaire inline ("TITRE I : Les entreprises de
   réassurance", "CHAPITRE 1ER - Dispositions générales" — notez le ":"/"-" et le "1ER", absents de la vraie
   mise en page). Une détection naïve par simple proximité d'un "Article N" dans les 40 lignes suivantes
   confond les deux pour certains Livres (IV, VI, VIII), où le sommaire est assez court pour qu'un Article
   existe par hasard dans cette fenêtre. Mesure empirique : un en-tête réel a toujours son premier Article à
   moins de 10 lignes ; un faux en-tête (sommaire) seulement à 25-32 lignes. Une fenêtre resserrée à 15 lignes
   départage proprement les deux cas pour les 8 Livres (voir `find_livre_boundaries()`), sans numéro de ligne
   codé en dur — la détection reste donc robuste à une nouvelle édition du PDF tant que la typographie ne
   change pas.
2. **Un barème de responsabilité et des tables de conversion/capitalisation de rentes annexés au Livre II**
   ("Les assurances obligatoires", régime de l'assurance automobile — mentionnés par l'art. 260 : "figurant en
   annexe au présent livre") suivent immédiatement le dernier article du Livre (Art. 279, "Dispositions
   transitoires") sans aucun repère structurel entre les deux, ce qui les aurait sinon fondus dans le contenu
   de l'article. Repérés par la ligne exacte "BARÈME DE RESPONSABILITÉ" : tout ce qui suit est conservé
   intégralement dans `meta.annexes["II"]` (même principe que `meta.preambule` du Traité) plutôt que perdu ou
   fondu dans l'article 279, lui-même marqué `needsReview: true`. Vérifié : aucun autre Livre ne présente ce
   motif (l'autre article exceptionnellement long du corpus, l'Art. 432 du Livre IV, est un plan comptable
   légitimement long, pas une contamination).

Chaque article du Code porte une courte rubrique thématique avant le texte (ex. "Domaine d'application"),
parfois suivie d'une mention d'amendement entre parenthèses — les deux sont conservées en tête du contenu de
l'article plutôt que dans un champ séparé inventé pour l'occasion, par cohérence avec le schéma existant du
corpus.

**Aucune anomalie de couverture** : 644 articles au total, zéro trou et zéro doublon dans la numérotation de
base de chacun des 8 Livres.

### §1.14 — Code de procédure civile (2021) : trois sources indisponibles le même jour, un PDF identique retrouvé ailleurs

**Même maison d'édition que le Code foncier et domanial (§1.6)** : republication par droit-afrique.com
(`Togo-Code-2021-procedure-civile.pdf`, Loi n°2021-007 du 21 avril 2021, JO 2021-19 bis), même tiret
typographique U+2010, même en-tête/pied de page répétés sur chacune des 45 pages, et le même artefact de puces
en zone privée Unicode (U+F0B7 + U+F020, police symbolique intégrée mal restituée — 85 occurrences cette fois,
toujours par paire, corrigées par la même fonction `normalize_pua_bullets()`). Hiérarchie à trois niveaux
(Titre > Chapitre > Section, pas de "Sous-titre" contrairement au Code foncier), numérotée en chiffres arabes.

**Fait notable : les trois sources habituelles du projet étaient simultanément indisponibles.** Au moment de
l'extraction :
1. Le PDF droit-afrique.com original renvoyait une erreur 403 (site, bot ou blocage géographique — vérifié
   identique y compris depuis le navigateur du propre ordinateur de l'utilisateur, donc pas un blocage propre
   à cette session).
2. L'ancien portail `jo.gouv.tg` renvoyait une erreur 526 (certificat SSL invalide côté origine, vu depuis
   Cloudflare) — également vérifié identique depuis le navigateur de l'utilisateur, confirmant une panne du
   site lui-même et non un problème réseau local à cette session.
3. Le nouveau portail `new.jo.gouv.tg` (32 871 textes indexés) répondait normalement pour la navigation mais
   son moteur de recherche renvoyait systématiquement "0 résultat" — y compris pour des mots-clés
   manifestement présents dans son propre catalogue (testé avec "décret", terme qui apparaît dans la plupart
   des résultats affichés sur sa page d'accueil) : signe d'une panne du moteur de recherche lui-même, pas
   d'une absence réelle de contenu.

Plutôt que de deviner le contenu ou d'abandonner, le même fichier a été retrouvé hébergé par lqdd.org
(`lqdd.org/wp-content/uploads/2026/03/loi_2021-007_procedure_civile.pdf`) — confirmé être EXACTEMENT le même
PDF droit-afrique.com (les métadonnées internes du fichier portent encore le titre et le Producer PDF d'origine
de droit-afrique.com), donc un simple miroir et non une republication tierce indépendante. Ce cas est documenté
explicitement ici et dans `references/README.md` car il déroge, à titre exceptionnel, à la hiérarchie de
sources habituelle du projet (LQDD normalement catalogue de découverte seulement, jamais source du PDF
lui-même) — justifié par la vérification d'identité du fichier, pas par la commodité.

**Aucune anomalie de couverture** : 345 articles, de l'Article 1 à l'Article 345, zéro trou et zéro doublon —
écart non résolu avec certitude par rapport aux 347 articles annoncés par LQDD (2 de moins), dans la même veine
que les écarts déjà documentés pour d'autres textes du corpus (§1.2, §1.8...).

### §1.15 — AUPSRVE (OHADA, 2023) : scan de l'acte signé, OCR, et une hiérarchie à 5 niveaux

**Troisième texte du corpus extrait depuis un scan** (après le Code de l'enfant §1.9 et le Code de la marine
marchande §1.10), mais le premier traité par **OCR automatisé** plutôt que par transcription visuelle manuelle
intégrale — rendu nécessaire par la combinaison de trois facteurs : 122 pages (contre 41 et 67 pour les deux
cas précédents), une hiérarchie à 5 niveaux imbriqués (Chapitre préliminaire / Livre / Titre / Chapitre /
Section / Sous-section / Paragraphe, la plus profonde du corpus à ce jour), et 338 numéros d'articles de base
plus 110 insertions à tiret (448 articles au total).

**Source et nature du document.** Seule source trouvée : le site officiel de l'OHADA lui-même (ohada.com),
Journal Officiel spécial du 15/11/2023, PDF `J.O._special_AUVE_15.11.2023.pdf` (122 pages, SHA-256
`851366a003327a59640a11b668d2a7817ff9308f240d12cf82cc96c2a56489ba`). Aucune alternative trouvée sur
droit-afrique.com ni FAOLEX pour cette version révisée de 2023. Les métadonnées internes du PDF ("Producer :
QuarkXPress(R) 18.0") suggèrent à tort un document typographié propre : un premier passage `pdftotext` ne
remontait presque aucun texte de corps, et le rendu d'une page en image (p-014.png) a confirmé qu'il s'agit en
réalité d'un **scan de l'acte signé**, avec les signatures manuscrites ministérielles visibles en bas de chaque
page — les métadonnées QuarkXPress reflètent seulement l'outil ayant servi à la mise en page avant impression et
signature, pas le PDF lui-même.

**Pipeline d'OCR.** Plutôt qu'une transcription visuelle page par page (impraticable à cette échelle avec cette
profondeur de hiérarchie), le texte a été reconstruit par :
1. Rastérisation de chaque page à 300 DPI (`pdftoppm -r 300 -png`).
2. Recadrage de chaque image (PIL) sur la bande verticale 3,5 %–83 % de la hauteur, pour exclure la ligne
   d'en-tête courante (horodatage) au-dessus et le bloc de signature manuscrite en dessous — vérifié sur un
   échantillon recadré (p-011.png) montrant un contenu propre, avec seulement une trace de boucle de signature
   résiduelle tout en bas.
2. OCR par `tesseract <image> -l fra --psm 6` sur chaque page recadrée.

**Correction des numéraux de titres/chapitres par position, pas par valeur.** L'OCR confond systématiquement les
chiffres romains consécutifs dans les en-têtes de structure (confirmé : « II » lu « I » (deux fois), « III » lu
« HI », une apostrophe parasite avant « LIVRE I », « CHAPITRE » scindé en « C HAPITRE » avec un espace inséré).
Le script `build_aupsrve_json.py` ne fait donc jamais confiance au texte OCR'd pour identifier un numéro de
Livre/Titre/Chapitre : deux listes ordonnées sont codées en dur dans le script — `TITRES` (13 tuples
Livre/numéral/intitulé) et `CHAPITRES` (36 tuples index-du-Titre-propriétaire/numéral/intitulé) — chacune
vérifiée manuellement contre les images de page sources, et appariées **positionnellement** : la N-ième ligne du
document correspondant au motif LIVRE/TITRE est associée à la N-ième entrée de `TITRES`, de même pour CHAPITRE.
Deux compteurs monotones (`cur_titre_idx`, `cur_chapitre_idx`), jamais réinitialisés aux frontières de
Livre/Titre (car les listes sont globalement séquentielles sur tout le document), suivent la position ; un
intitulé de chapitre n'est attaché à un article que si son Titre propriétaire enregistré correspond au Titre
courant — ce qui évite qu'un intitulé de chapitre d'un Titre précédent ne « fuite » dans un nouveau Titre sans
subdivision en chapitres (ex. le Titre I du Livre II, « Les dispositions générales », n'a aucun chapitre).

**Suppression du bruit d'OCR.** Trois couches de nettoyage, appliquées dans cet ordre :
- `RE_RUNNING_HEADER` : supprime la ligne d'en-tête courante répétée sur chaque page ("ACTE UNIFORME PORTANT
  ORGANISATION DES PROCÉDURES SIMPLIFIÉES DE RECOUVREMENT ET DES VOIES D'EXÉCUTION"), apparue 55 fois comme
  bruit résiduel malgré le recadrage.
- `is_noise_line()` : toute ligne ≤ 40 caractères ne contenant aucune suite d'au moins 5 lettres consécutives
  est écartée comme bavure de marque d'enregistrement/signature — a réduit les faux « tokens isolés » suspects
  de 128 à quasi zéro (les rares restants étaient de vrais mots français d'une lettre, « y »/« à »).
- `RE_NOISE_TOKEN` et `RE_SPURIOUS_BREAK` : suppriment respectivement les tokens isolés d'un seul caractère
  (°, ®, ©, ™, +, $, Ê parasites, provenant des croix de repérage d'impression en marge de page) et les sauts de
  ligne parasites en plein milieu de phrase (la même bavure, interprétée par `tesseract --psm 6` comme une
  coupure de paragraphe à une position verticale fixe de page) — ce dernier appliqué en boucle jusqu'à
  stabilisation, pour absorber plusieurs coupures consécutives.
- Une poignée de corrections manuelles ponctuelles (`MANUAL_OCR_FIXES`), chacune vérifiée contre l'image de page
  source correspondante avant application, pour les méprises d'OCR restantes non couvertes par les filtres
  génériques (ex. « $4 » → « 54 » à l'art. 62, « 1 14 » → « 114 » à l'art. 67) — chaque entrée garde une garde
  `RuntimeError` si le texte attendu n'est plus présent au moment de l'application, pour détecter toute
  régression d'ordre des opérations.

**Un cas limite tranché par l'image source, pas par supposition : les articles 152-1 à 152-26.** Cette séquence
de 26 insertions à tiret consécutives sous un seul article de base ressemblait de prime abord à un bug de
parsing (26 insertions pour un seul article de base semblait improbable). Vérification faite contre l'image de
la page source (p-058.png) : le texte imprimé montre bien « CHAPITRE VI — LES DISPOSITIONS PARTICULIÈRES À LA
SAISIE DU BÉTAIL » suivi littéralement de « Article 152-1 », « Article 152-2 », etc. — l'acte de 2023 utilise
réellement ce schéma de sous-numérotation pour tout un chapitre nouvellement inséré. Aucune correction n'était
nécessaire ; ce cas illustre la discipline « jamais inventer » appliquée à une ambiguïté qui aurait pu, à tort,
être traitée soit comme un bug à corriger soit comme une anomalie à signaler.

**Couverture finale** : 448 articles extraits (3 sections : `chapitre-preliminaire` 17 articles, `livre-1` 29
articles, `livre-2` 402 articles), 338 numéros de base, couverture complète et continue de 1 à 338 sans trou ni
doublon (validée par `RuntimeError` sur toute discontinuité), plus 110 insertions à tiret — correspondance
exacte avec l'estimation de 338 articles de `references/inventaire.md`. Zéro token de bruit résiduel, zéro saut
de ligne parasite résiduel, zéro artefact chiffre-espace résiduel après application de toutes les corrections.

### §1.16 — Décentralisation et libertés locales (2019) : version consolidée, et une erreur de numérotation du texte officiel lui-même

**Même maison d'édition que le Code foncier et domanial (§1.6) et le Code de procédure civile (§1.14)** :
republication par droit-afrique.com, même tiret typographique U+2010, même en-tête/pied de page répétés sur
chacune des 55 pages ("www.droit-afrique.com ... Togo" / "Décentralisation et libertés locales
<numéro de page>"), même artefact de puces en zone privée Unicode (U+F0B7 + U+F020) que le Code foncier et
domanial et le Code de procédure civile — 373 occurrences cette fois, corrigées par la même fonction
`normalize_pua_bullets()`. Hiérarchie à **quatre niveaux** (Titre > Chapitre > Section > Sous-section), repliée
sur les deux champs `chapitre`/`section` supportés par `corpus.js` — même technique de combinaison par
`" » ".join(...)` que pour l'AUPSRVE (§1.15).

**La loi « n°2019-006 » de l'inventaire est en réalité une consolidation.** La loi n°2019-006 du 26/06/2019
n'est, prise seule, qu'une loi modificative de 14 articles portant modification de la loi n°2007-011 du
13/03/2007 relative à la décentralisation et aux libertés locales (elle-même déjà modifiée par la loi
n°2018-003 du 31/01/2018). droit-afrique.com republie, sous ce nom (celui de la loi modificative la plus
récente), le texte **consolidé** intégral de la loi n°2007-011 telle qu'amendée — même convention de
republication que pour le Code général des impôts (§1.7). La note de tête du document le confirme
explicitement : « [NB - Loi n°2019-006 du 26 juin 2019 portant modification de la loi n°2007-011 du 13 mars
2007 relative à la décentralisation et aux libertés locales modifiée par la loi n°2018-003 du 31 janvier 2018] ».
C'est donc bien le texte consolidé intégral (388 numéros d'article) qui a été extrait, pas la seule loi
modificative de 2019.

**Deux blocs d'articles explicitement abrogés par le texte lui-même.** La loi contient deux plages d'articles
écrites sous la forme compacte « Art.52 à 55.‐ Abrogés » (Titre 3, Section 2 "De la Préfecture") et « Art.168 à
233.‐ Abrogés » (un Titre 4 entier, explicitement intitulé « Titre 4 - De la Préfecture (abrogé) » dans le
sommaire lui-même) — 70 numéros au total. Chacun de ces numéros est matérialisé dans `assets/data/
decentralisation.json` par un article à part entière, de contenu `"(Abrogé)"`, plutôt que simplement omis :
cela garde la numérotation de base continue et vérifiable par le validateur "jamais inventer", et reflète
fidèlement ce que dit le texte source pour ce numéro (rien d'inventé, juste la distribution de la mention
d'abrogation à chaque numéro de la plage qu'elle couvre explicitement).

**Une anomalie de numérotation confirmée comme étant dans le texte officiel lui-même, pas dans
l'extraction.** Le numéro 233 apparaît deux fois dans le document : une première fois dans la plage abrogée
« Art.168 à 233 » (donc traité comme abrogé), puis une seconde fois quelques lignes plus loin comme un article
réel à part entière (« Art.233.- Les compétences ci-après sont des compétences propres de la région... »,
premier article du Titre 5 "De la Région"). La plage abrogée aurait dû, en toute logique, s'arrêter à 232. Avant
de conclure qu'il s'agit d'une erreur du texte officiel plutôt que d'un défaut d'extraction propre au PDF
droit-afrique.com utilisé, le même passage a été vérifié dans une seconde copie indépendante du texte
(mirroir hébergé séparément) : la même incohérence « Art.168 à 233... Art.233 » y est présente à l'identique,
confirmant qu'il s'agit bien d'une erreur dans la loi consolidée elle-même (vraisemblablement une coquille
restée de la loi d'origine), pas d'un artefact de ce PDF précis. Les deux occurrences du numéro 233 sont
conservées telles quelles (aucune renumérotation inventée) et marquées `needsReview: true`, conformément au
principe "jamais inventer" — voir `tools/build_decentralisation_json.py::detect_numbering_anomalies`.

**Couverture finale** : 389 articles extraits (9 sections/Titres), 388 numéros de base, couverture complète et
continue de 1 à 388 sans trou (70 d'entre eux portant la mention "(Abrogé)"), 1 anomalie de doublon documentée
(numéro 233) — soit 319 articles à contenu réel, en correspondance quasi exacte avec les 321 articles annoncés
par `references/inventaire.md` (écart non significatif, même ordre de grandeur que les écarts déjà documentés
pour d'autres textes du corpus, §1.2, §1.8, §1.14).

### §1.17 — AUDCG (OHADA, 2010) : césure de mots en fin de ligne, un premier dans le corpus

**Même maison d'édition que le Code foncier et domanial (§1.6), le Code de procédure civile (§1.14) et la loi
sur la décentralisation (§1.16)** : republication par droit-afrique.com (ici hébergée par FAOLEX), même artefact
de puces en zone privée Unicode (U+F0B7 + U+F020) — 193 occurrences, corrigées par la même fonction
`normalize_pua_bullets()`. PDF typographié propre (Producer : "Acrobat Distiller 10.0.0"), pas un scan, 66 pages,
une seule colonne.

**Particularité inédite : césure de mots en fin de ligne.** Ce document, contrairement à tous les précédents du
corpus, justifie son texte en coupant les mots trop longs pour tenir sur une ligne avec un trait d'union ASCII,
par exemple « sociétés commercia- » suivi de « les dans lesquelles... » pour « commerciales » — 353 occurrences.
Ce n'est pas un artefact d'extraction au sens où les puces en zone privée Unicode le sont (un encodage de police
cassé) : c'est la composition typographique réelle du document, visible aussi dans le PDF d'origine à l'œil nu.
Une passe de **dé-césure** est appliquée en texte brut, avant tout découpage en lignes logiques : la regex
`([a-zà...])-\n+[ \t]*(?=[a-zà...])` fusionne une lettre minuscule suivie d'un trait d'union, d'un ou plusieurs
retours à la ligne (pour couvrir aussi les césures qui chevauchent un saut de page), d'une indentation
éventuelle, et d'une autre lettre minuscule — en ne gardant que la première lettre suivie directement de la
seconde (le trait d'union et le(s) retour(s) à la ligne supprimés). Le test sur la minuscule qui suit garantit de
ne jamais fusionner par erreur un trait d'union de fin de ligne qui termine réellement une phrase (suivie d'une
majuscule, donc d'une nouvelle phrase ou d'un nouvel intitulé) avec le texte qui suit.

**Sommaire et corps partagent la même casse pour Titre/Chapitre/Section, mais pas pour Livre.** Le sommaire
(pages 1 à 3) répète l'intégralité de la structure en intitulés "LIVRE N - ..." tout en majuscules, tandis que le
corps du texte écrit "Livre N - ..." en casse normale — mais Titre/Chapitre/Section gardent la MÊME casse dans
les deux endroits, ce qui rendrait leur détection ambiguë (sommaire confondu avec une deuxième copie de la
structure) si on les détectait indépendamment. La solution retenue évite ce problème par construction : le
script ignore tout ce qu'il rencontre avant le premier article réel (`Art.1.-`), qui apparaît dans le corps AVANT
le premier intitulé « Livre 1 » lui-même — l'Article 1 est un article liminaire de champ d'application,
applicable à tout l'acte, placé avant le début de la structure en Livres (vérifié directement dans le texte, pas
une anomalie). Le sommaire entier, situé avant cet Article 1, est donc ignoré sans qu'aucune règle de détection
de "sommaire" dédiée ne soit nécessaire.

**Couverture finale** : 307 articles, de l'Article 1 à l'Article 307, couverture complète sans trou ni doublon,
zéro anomalie — correspondance exacte avec les 307 articles annoncés par `references/inventaire.md`, le
meilleur alignement du corpus à ce jour entre l'estimation LQDD et le compte réel.

### §1.18 — Code électoral du Togo (2024) : un Journal Officiel en deux colonnes, un premier dans le corpus

**Source.** Ordonnance n° 2024-003/PR du 5 novembre 2024 portant code électoral — abroge et remplace la loi
n°2012-002 du 29 mai 2012 (et ses modifications de 2013, 2019, 2021), à la suite de l'entrée en vigueur de la
Constitution du 6 mai 2024 instaurant la Ve République togolaise (Sénat, Assemblée nationale portée à 113
députés). Le PDF source est le Journal Officiel de la République Togolaise, 69e année, numéro 122 bis (numéro
spécial du 3 décembre 2024), republié par droit-et-politique-en-afrique.info et confirmé par le même texte
hébergé par NATLEX/OIT (natlex.ilo.org/dyn/natlex2/natlex2/files/download/117580/TGO-117580.pdf). Recherche de
la bonne version non triviale : deux candidats trouvés et écartés avant celui-ci — un PDF de recef.org (ancienne
loi n°2012-002, pas la version 2024) et un PDF du site officiel de la CENI togolaise (cenitogo.tg) qui s'est
révélé n'être qu'un projet de loi de 2021 modifiant ponctuellement certains articles, pas un texte consolidé. Le
numéro de loi exact (ordonnance n°2024-003/PR) a été identifié via un article académique citant les réformes
électorales de 2024 (afrilex.u-bordeaux.fr), puis le PDF officiel localisé par recherche ciblée sur ce numéro de
texte. PDF typographié propre (Producer : "doPDF Ver 10.0"), pas un scan, 57 pages — mais ce numéro du JO
contient PLUSIEURS textes à la suite (deux ordonnances sur le nombre de sénateurs et de députés, PUIS le Code
électoral lui-même, puis plusieurs décrets d'application) : seule la section de l'Ordonnance n°003/PR (Art. 1 à
Art. 261) est extraite.

**Particularité inédite : deux colonnes par page.** Contrairement à tous les textes précédents du corpus (sources
droit-afrique.com en une seule colonne), ce Journal Officiel est composé en DEUX COLONNES par page. `pdftotext`
(avec ou sans `-layout`) ne restitue PAS l'ordre de lecture correct : le texte de la colonne de droite se
retrouve entrelacé avec celui de la colonne de gauche dans un ordre quasi aléatoire selon la page — vérifié
empiriquement, les numéros d'article extraits par `pdftotext` ne sont pas croissants (Art. 209 suivi de Art. 213
puis Art. 210). Solution : extraction via **PyMuPDF** (`page.get_text("blocks")`), qui regroupe le texte en blocs
positionnés (coordonnées x0/y0/x1/y1) et les restitue, vérifié empiriquement sur ce document, déjà dans le bon
ordre de lecture colonne par colonne. Un test dédié confirme la fiabilité de cette méthode : sur les 386 numéros
d'article des trois textes du numéro spécial (sénateurs + députés + code électoral), seules 5 transitions sont
décroissantes, et les 5 correspondent exactement aux frontières entre les trois textes — zéro inversion à
l'intérieur d'un même texte.

**Quatre artefacts d'extraction distincts, tous découverts et corrigés sur ce document :**

1. **Intitulés de structure débordant sur plusieurs blocs PyMuPDF.** Un intitulé de Titre/Sous-titre/Chapitre
   déborde parfois sur un second bloc séparé (sans ligne vide visible dans le PDF lui-même, mais détecté comme un
   bloc distinct par l'extracteur) — ex. « TITRE II : DES DISPOSITIONS COMMUNES AUX STRUCTURES DE GESTION DES
   CONSULTATIONS » puis, dans un bloc séparé, « REFERENDAIRES ET ELECTORALES ». Ces fragments de continuation
   sont systématiquement tout en MAJUSCULES et ne comportent jamais de « : » (contrairement à un nouvel intitulé
   ou à un article) : rattachés à l'intitulé en cours tant que ce motif se vérifie.
2. **Un bloc PyMuPDF fusionnant la fin d'un article et le début du suivant.** Constaté une fois (fin de l'Art. 17
   et début de l'Art. 18, collés sans séparation dans le même bloc) : une passe de scission dédiée détecte tout
   marqueur d'article (« Art. N : » ou « Article N : ») qui démarre au milieu d'un bloc et le scinde en autant de
   morceaux logiques.
3. **Glitch de glyphe « Il » pour le chiffre romain « II ».** Le chiffre romain II du chapitre est restitué deux
   fois comme « Il » (I majuscule + l minuscule) au lieu de « II » — probablement une ligature de police non
   reconnue par l'extracteur de texte. Corrigé en « II » avant affichage, jamais inventé (vérifié : apparaît
   systématiquement entre un « CHAPITRE PREMIER » et un « CHAPITRE III », jamais ailleurs).
4. **Puces de liste en zone privée Unicode, deux variantes.** Même artefact que pour le Code foncier et domanial
   (§1.6), le Code de procédure civile (§1.14), la loi sur la décentralisation (§1.16) et l'AUDCG (§1.17) : une
   police symbolique (Wingdings/Symbol) mal interprétée par l'extracteur. U+F0B7 (+ U+F020 pour l'espace) → « • »
   (2 occurrences, Art. 38 et Art. 39) ; mais aussi, inédit, **U+F02A → « * »** (1 occurrence, Art. 12), vérifié
   contre une puce sœur de la MÊME liste imbriquée composée en ASCII littéral « * » juste en dessous dans le
   document — confirmant qu'il s'agit bien du même astérisque, jamais d'un autre symbole.

**Deux coquilles confirmées dans le texte OFFICIEL lui-même** (vérifiées dans le texte brut extrait, donc pas des
artefacts d'extraction), conservées telles quelles et marquées `needsReview`, jamais corrigées (principe jamais
inventer, même traitement que le doublon de l'Art. 233 de la loi sur la décentralisation, §1.16) :
- **Art. 13** : « les secrétaires généraux de du gouvernement » — doublon de préposition.
- **Art. 39** : « un (1)) membre » — parenthèse fermante en double.

**Variation de forme, sans anomalie :** le document alterne, sans que ce soit une erreur, entre la forme abrégée
« Art. N : » et la forme toute lettre « Article N : » pour certains articles (30, 53, 91, 127...) ; la forme
« Article premier : » pour l'Art. 1. Les deux formes sont reconnues par le script.

**Couverture finale** : 261 articles, de l'Article premier à l'Article 261, couverture complète sans trou ni
doublon — correspondance quasi exacte avec l'estimation de 260 de `references/inventaire.md` (l'ordonnance
elle-même conclut sur son propre Art. 261 : « La présente ordonnance sera publiée au Journal Officiel »).
Hiérarchie à 4 niveaux (Titre > Sous-titre > Chapitre > Section, le niveau Sous-titre n'existant que dans le
Titre II) repliée sur les deux champs `chapitre`/`section` supportés par `corpus.js`, même technique que pour
l'AUPSRVE (§1.15), la loi sur la décentralisation (§1.16) et l'AUDCG (§1.17).

### §1.19 — AUPCAP (OHADA, 2015) : un numéro d'article absent du PDF source, récupéré par position structurelle et vérification croisée

**Source.** Acte uniforme portant organisation des procédures collectives d'apurement du passif, adopté à
Libreville le 10 avril 1998 (JO OHADA n°7 du 1er juillet 1998), **révisé le 10 septembre 2015** (JO OHADA
spécial du 25 septembre 2015). Seule la version révisée de 2015 est en vigueur ; c'est elle qui est intégrée ici,
jamais la version originale de 1998. Recherche de la bonne version non triviale : le lien mis en avant par le
site officiel d'OHADA lui-même (ohada.org → biblio.ohada.org, `explnum_id=484`) a été téléchargé et écarté après
vérification directe via `pdfinfo` — c'est un SCAN de la version ORIGINALE de 1998 (Producer « PDFScanLib
v1.2.2 », Creator « EPSON GT-S80 », Subject « 1998 »), pas la révision de 2015 recherchée. Même un lien hébergé
par l'organisation officielle n'a donc pas été retenu sans vérification directe de son contenu. Le PDF finalement
retenu est une republication de droit-afrique.com hébergée par le ministère de la Justice des Comores
(justice.gouv.km), confirmée par inspection directe (`pdfinfo`/`pdftotext` : titre, dates, texte de l'Art. 1)
comme étant bien la version révisée de 2015, 110 pages, une seule colonne, Producer « Acrobat Distiller 10.1.1 ».

**Hiérarchie à 4 niveaux** (Titre > Chapitre > Section > Sous-section) repliée sur les deux champs
`chapitre`/`section` supportés par `corpus.js`, même technique que pour l'AUPSRVE (§1.15), la loi sur la
décentralisation (§1.16), l'AUDCG (§1.17) et le Code électoral (§1.18). Comme pour l'AUPSRVE et l'AUDCG, le
document utilise systématiquement le trait d'union typographique U+2010 (« ‐ ») plutôt que le tiret ASCII dans
les intitulés de structure ET dans les numéros d'article sous-numérotés (ex. « Art.1‐1.‐ », « Art.4‐6.‐ », «
Art.256‐28.‐ » — de nombreux articles ont été insérés lors de la révision de 2015 sans renuméroter l'ensemble du
texte, d'où ces numéros composés).

**Anomalie majeure : l'Art. 214 absent du PDF source, jamais du texte lui-même.** La construction du JSON a
d'abord échoué avec un trou de numérotation détecté à `[214]` (numéros de base 1 à 258, un seul manquant).
Vérification directe via `pdftotext -layout -f 89 -l 91` sur les pages correspondantes : le marqueur « Art.214.‐
» est intégralement absent du texte extrait (confirmé par une recherche de la chaîne « 214 » dans le texte brut,
qui ne retourne aucune occurrence), alors que le paragraphe qui devrait en être le contenu est bien présent et
extractible, orphelin, entre la fin de l'Art. 213 et la rubrique « Section 3 ‐ Effets de la réhabilitation » (qui
précède l'Art. 215) : « Le débiteur peut, s'il y a lieu, notifier la décision de réhabilitation au représentant
légal de son ordre professionnel et la faire publier dans un journal d'annonces légales de l'État Partie. » Pour
distinguer un véritable trou dans la loi d'un simple défaut de rendu de ce PDF précis, une **source indépendante**
a été consultée : `leganet.cd/Legislation/Ohada/Acte.passif.pdf` (une republication de la version 1998). Cette
source comporte bel et bien un article numéroté 214 à la position structurelle exacte (entre l'Art. 213 et «
SECTION III ‐ EFFETS DE LA REHABILITATION »), avec un texte différent (« La procédure de réhabilitation est
dispensée de timbre et d'enregistrement. ») — différence de contenu normale et attendue entre la version 1998 et
la révision 2015 adoptées à 17 ans d'écart, mais confirmant sans ambiguïté que la frontière structurelle d'un
Article 214 est réelle à cet endroit précis dans les deux versions du texte.

Conclusion retenue, conforme au principe « jamais inventer » (même précédent méthodologique que le doublon de
numérotation de la loi sur la décentralisation, §1.16) : il s'agit d'un défaut d'extraction/de rendu propre à ce
PDF précis (le marqueur du numéro a été perdu, probablement lors d'une étape de mise en page ou de conversion par
droit-afrique.com), et non d'une absence réelle de l'Article 214 dans le droit togolais/OHADA en vigueur. La
frontière d'article a donc été **récupérée par sa position structurelle** — jamais par un contenu deviné : le
paragraphe orphelin est conservé verbatim tel qu'extrait du PDF source, seul le numéro « 214 » (déjà anticipé par
sa position entre 213 et 215, et confirmé par la source indépendante) lui a été attribué. Implémentation : une
chaîne de déclenchement (`ART_213_RECOVERY_TRIGGER`, le début exact du paragraphe orphelin) détectée uniquement
lorsque l'article en cours de construction est le 213, pour éviter toute correspondance fortuite ailleurs dans le
texte. L'article ainsi récupéré est marqué `needsReview: true` et une anomalie documentée est ajoutée à
`extraction_warnings` dans le JSON final, expliquant la récupération et la vérification croisée.

**Puces de liste en zone privée Unicode** : même artefact que pour le Code foncier et domanial (§1.6), le Code de
procédure civile (§1.14), la loi sur la décentralisation (§1.16), l'AUDCG (§1.17) et le Code électoral (§1.18) —
U+F0B7 + U+F020 → « • » (294 occurrences). Une seule variante ici (contrairement au Code électoral qui en
comportait deux) : pas de U+F02A dans ce document.

**Couverture finale** : 377 articles extraits (dont de nombreux articles sous-numérotés du type « 4‐16 »,
« 256‐28 », issus des insertions de la révision de 2015), numéros de base couvrant 1 à 258 sans trou ni doublon
non expliqué après récupération de l'Art. 214, correspondance exacte avec l'estimation de ~258 de
`references/inventaire.md`. Hiérarchie à 9 Titres (Titre préliminaire à Titre 8), le Titre 3 (« Redressement
judiciaire et liquidation des biens ») portant à lui seul 204 des 377 articles, ce qui correspond à son rôle de
cœur du texte.

### §1.20 — Code des douanes du Togo (2018) : scan sans couche de texte, OCR intégral relu et corrigé page par
### page, deux pages physiques manquantes jamais comblées

**Source.** Loi n°2018-007 du 25 juin 2018 portant Code des douanes national, promulguée le 25 juin 2018 et
abrogeant la loi n°2014-003 du 28 avril 2014. L'adresse historique de l'Office Togolais des Recettes (otr.tg)
ne publie plus ce texte à son ancienne adresse suite à une refonte du site ; commerce.gouv.tg a été inspecté et
écarté. Le PDF finalement retenu provient de lqdd.org. Empreinte SHA-256 du fichier conservé dans
`references/code_douanes_2018.pdf` : `f06042bd9ee855bfe3b0b0c00610c273c3fed47330f6b1a24169fd99eee771c5`.

**Premier PDF du corpus sans AUCUNE couche de texte.** Contrairement à tous les textes précédents (même les
scans comme le Code de l'enfant §1.9 ou la marine marchande §1.10, qui comportaient encore un OCR partiel ou
une mise en page exploitable par endroits), `pdftotext` ne retourne ici strictement rien : c'est un scanner
Canon qui a produit 134 pages d'images pures (confirmé via `pdfinfo` / inspection directe des pages). Le texte
intégral a donc dû être reconstruit par OCR : `pdftoppm -r 300 -gray -png` (rendu à 300 dpi en niveaux de gris)
puis `tesseract -l fra --psm 6` page par page.

**Relecture et correction intégrales, jamais automatisées seules.** Conformément au mandat du projet (« si le
pdf est mal formaté, tu peux le recréer mais attention aux erreurs de frappe, prends le temps de la relecture »),
les 134 pages de texte OCR brut ont été relues une par une : un correcteur orthographique (`hunspell`, dictionnaire
français) a d'abord signalé les tokens suspects (179 au départ), puis **chaque** signalement a été vérifié par
rognage de l'image source à 300 dpi et lecture directe avant toute correction — jamais de correction devinée à
l'aveugle sur la seule base du correcteur orthographique. Le nombre de signalements est descendu à 84, tous
confirmés comme faux positifs après vérification (mots latins de procédure comme « ratione materiae », « ne
varietur », noms propres du bloc de signature final, abréviations). Une seconde passe de vérification
structurelle a porté sur l'intégralité des 401 numéros d'article et des 15 intitulés de Titre/Chapitre, chacune
des ~20 anomalies détectées étant soit une limite du motif de détection (deux-points manquant après le numéro,
« | » résiduel de l'OCR), soit un véritable défaut de l'OCR confirmé et corrigé par rognage d'image (l'Article
166 lu « Article 1K6 », l'intitulé « CHAPITRE Ier » dont le petit « er » en exposant était systématiquement
restitué en bruit — « *", '", <, °... » selon la page — et surtout l'en-tête « Article 386 : » intégralement
absent du flux OCR alors que bien présent et lisible sur l'image).

**Bruit de bas de page omniprésent, filtré algorithmiquement plutôt que page par page.** La petite boîte à coin
plié qui encadre le numéro de page, au bas de chaque page scannée, est lue de façon très inconsistante par
l'OCR : tantôt un nombre entre crochets ou barres (`| 49 |`, `[ 66 |`), tantôt un fragment de 1 à 2 lettres sans
rapport (`Fr`, `lp`, `ns`, `LS`, `F`), et l'analyse de mise en page de tesseract (`--psm 6`) ne place pas
toujours ce fragment en bordure du flux de texte d'une page : il peut se retrouver au milieu, entre deux blocs de
texte réels, ou le caractère « | » lui-même (barre verticale, confirmé par grep comme n'ayant aucun usage légitime
dans l'ensemble du corpus) peut s'intercaler en fin ou même en plein milieu d'une ligne de phrase bien réelle
(ex. « ... faites ou constatées à un | prix supérieur... »). Plutôt que de corriger ce bruit page par page au fil
de l'eau, `tools/build_code_douanes_json.py` l'élimine algorithmiquement à la construction du JSON :
`is_noise_line()` reconnaît tout fragment court (≤10 caractères, cœur alphanumérique ≤4 caractères) contenant un
caractère de ponctuation/symbole qui n'apparaît jamais seul dans un vrai mot français, plus les lignes réduites à
1-2 lettres majuscules isolées, et le caractère « | » est retiré de CHAQUE ligne du document quelle que soit sa
position. Une poignée de fragments purement alphabétiques (« ns À », « un » en toute fin de page) ont échappé à
ce filtre générique par construction (aucun caractère de ponctuation à détecter) et ont été corrigés directement
dans le texte source après confirmation par rognage d'image qu'il s'agissait bien du même artefact de boîte à
numéro de page et non de contenu réel.

**Deux pages physiques absentes du scan, jamais comblées.** Le compte des numéros de page en pied de page
(visibles sur les images, croisés avec l'index des 134 fichiers `pdftoppm`) révèle que seules 134 pages ont été
scannées pour 136 pages physiques réelles : deux pages manquent intégralement, et une troisième paire (43/44)
est scannée dans le désordre (corrigé par réordonnancement simple, `SCAN_ORDER` dans le script). La page physique
128 manque entre une fin d'Article 371 propre et un début d'Article 374 propre (Section 2 commence juste après)
— rupture nette, rien à recoller : les **Articles 372 et 373 sont intégralement absents** du texte extrait,
sans qu'aucune source alternative (FAOLEX, WIPO Lex, otr.tg) n'ait permis de les récupérer. La page physique 133
manque en pleine phrase, au milieu de l'Article 388 (« ... les dispositions de l'article 323 du présent code
sont applicables jusqu'à la solution [coupure] ») ; le texte reprend à la toute fin de l'Article 392 sur la page
suivante (« Le magistrat, président de la CNCED... »), dont l'en-tête a été perdu avec la page manquante mais dont
le numéro est déduit sans ambiguïté de la numérotation qui reprend normalement à l'Article 393 juste après :
**la fin de l'Article 388, les Articles 389, 390, 391 en entier, et le début de l'Article 392 sont absents**,
sans aucun mot de contenu inventé pour combler ces trous. Les deux lacunes sont matérialisées dans le script par
des marqueurs sentinelles (`GAP_128_MARKER`, `GAP_133_MARKER`) insérés à l'assemblage, et documentées dans
`meta.missing_article_numbers = [372, 373, 389, 390, 391]` et `meta.extraction_warnings` du JSON final ; les
Articles 388 et 392, présents mais tronqués, sont marqués `needsReview: true`. Contrairement au comportement par
défaut de l'AUPSRVE (§1.15) et de l'AUPCAP (§1.19), qui lèvent une erreur sur tout trou de numérotation non
anticipé, le script accepte explicitement ces deux lacunes documentées sans lever d'erreur — une dérogation
volontaire au garde-fou habituel, justifiée par le fait qu'il s'agit ici de pages physiquement absentes du scan
source et non d'un défaut d'extraction récupérable.

**Lexique en tête de texte, traité comme une section à part.** Les dix premières pages scannées portent un
« LEXIQUE » alphabétique (78 termes après nettoyage du bruit de page, de « Acquit-à-caution » à « Zone
frontalière ») précédant le TITRE PREMIER. N'ayant pas d'équivalent dans les autres textes du corpus, chaque
terme est traité comme un pseudo-article (`num` = le terme, `content` = sa définition) regroupé dans une section
dédiée `lexique` distincte des 15 sections par Titre qui suivent.

**Couverture finale** : 396 articles de corps de texte extraits (sur 401 attendus, numéros de base 1 à 401, les
5 manquants documentés ci-dessus) + 78 entrées de lexique, 15 Titres (Titre premier à Titre XV), hiérarchie à 4
niveaux (Titre > Chapitre > Section/Sous-Section > rubrique lettrée A-/B-/C-...) repliée sur les champs
`chapitre`/`section` selon la même convention que l'AUPSRVE. `references/inventaire.md` estimait ~256 articles
pour ce texte (vraisemblablement une estimation reprise de la version 2014 abrogée, antérieure à la
renumérotation de 2018) — écart documenté sans chercher à le faire coïncider artificiellement avec le chiffre
réel de 401, conformément au principe « jamais inventer ».

### §1.21 — AUS (OHADA, sûretés, 2010) : hiérarchie à 4 niveaux et césure typographique, source JO OHADA directe

**Source.** `references/aus_2010.pdf` — Journal Officiel de l'OHADA lui-même (ohada.org), n°22 du 15 février
2011, reproduisant l'Acte uniforme portant organisation des sûretés adopté le 15 décembre 2010 à Lomé. Source
primaire directe (pas une republication tierce comme l'AUDCG §1.17 ou le Code de procédure civile §1.14) : le
PDF est servi depuis le domaine officiel de l'organisation elle-même. Contenu vérifié directement dans le
texte : titre, date d'adoption, Article 1, et page de signatures listant les 17 Etats Parties dont la
République TOGOLAISE (seule mention du Togo dans le document, comme attendu pour un acte uniforme régional).
PDF typographié propre (Producer : « QuarkXPress 6.1 »), 60 pages, une seule colonne — pas un scan, deuxième
texte OHADA du corpus après l'AUSCOOP (§1.11) à ne nécessiter aucune transcription manuelle.

**Césure typographique, même défaut que l'AUDCG.** Comme pour l'AUDCG (§1.17), le texte est composé avec
coupure de mots en fin de ligne par trait d'union ASCII (292 occurrences, ex. « arti-\ncles » pour « articles »,
« engage-\nment » pour « engagement »). Corrigée par la même fonction de dé-césure (fusion `lettre-\n+lettre`,
jamais appliquée si le mot suivant commence par une majuscule). Contrairement à l'AUDCG, aucun artefact de puce
en zone privée Unicode n'a été rencontré ici.

**Hiérarchie à 4 niveaux, un niveau de plus que l'AUDCG.** Titre > Chapitre > Section > Sous-section (l'AUDCG
n'a que Livre > Titre > Chapitre > Section, sans Sous-section). Repliée sur les deux champs `chapitre`/`section`
supportés par `corpus.js` : `chapitre` = Titre + Chapitre combinés, `section` = Section + Sous-section
combinées — même convention que pour l'AUPSRVE (§1.15) et la loi sur la décentralisation (§1.16).

**« Titre préliminaire » sans numéro arabe.** Premier titre du document, portant sur les définitions générales
et l'agent des sûretés, numéroté littéralement « PRELIMINAIRE » plutôt qu'un chiffre — `RE_TITRE` tolère
explicitement ce mot en plus des chiffres, même principe que « TITRE PREMIER » dans le Code des douanes (§1.20).

**Sommaire non distinguable du corps par la casse — solution par marqueur de démarrage littéral.** Contrairement
à l'AUDCG, où le sommaire utilisait « LIVRE » en MAJUSCULES tandis que le corps utilisait « Livre » en casse
normale (permettant de distinguer les deux automatiquement), ce document répète la structure Titre/Chapitre/
Section/Sous-section à l'IDENTIQUE dans le sommaire (pages 1-2) et dans le corps réel : même casse partout. Le
script ignore donc tout le texte précédant le marqueur littéral « teneur suit : » (dernière phrase du préambule
du Conseil des Ministres, juste avant le premier « TITRE PRELIMINAIRE » du corps réel) plutôt que de tenter une
distinction automatique — `BODY_START_MARKER`. Le texte s'arrête au marqueur « Fait à Lomé, le 15 décembre
2010 » (page de signatures) — `BODY_END_MARKER`.

**Couverture finale** : 228 articles extraits (sur 228 attendus, correspondance exacte avec l'estimation de
cet inventaire), couverture complète de l'Article 1 à l'Article 228, zéro trou, zéro doublon, zéro anomalie —
aucun article marqué `needsReview`. 6 sections par Titre (Titre préliminaire + Titres 1 à 5).

### §1.22 — Code de la presse et de la communication (2020) : recherche de source difficile, trou de numérotation d'origine, mots composés coupés en fin de ligne

**Source.** `references/code_presse_2020.pdf` — republication par droit-afrique.com (comme le Code de procédure
civile §1.14 et le Code foncier et domanial §1.6) de la Loi n°2020-001 du 07 janvier 2020 portant Code de la
presse et de la communication (JO 2020-01 bis). Métadonnées internes du PDF (Title, Author: « Droit Afrique »)
confirmant l'origine. PDF typographié propre (Producer : « Acrobat Distiller »), 39 pages — pas un scan.

**Recherche de source, la plus difficile de tout le corpus à ce jour.** Le PDF droit-afrique.com original
(`droit-afrique.com/uploads/Togo-Code-2020-presse.pdf`, identifié via une republication tierce sur lexota.org)
s'est révélé totalement inaccessible dans cette session : son URL exacte n'est jamais apparue littéralement
dans un résultat `WebSearch` (donc hors liste blanche pour `WebFetch`), et un accès direct par `curl` a été
refusé avec une erreur HTTP 403 (le site bloque la requête). Plusieurs pistes alternatives ont ensuite échoué
l'une après l'autre : NATLEX (ilo.org, anciennes et nouvelles interfaces), WIPO Lex (résultats sans rapport,
lois télécoms togolaises de 1998/2004), et plusieurs suppositions d'identifiants de documents FAOLEX (textes
sans rapport ou déjà intégrés par ailleurs, comme le Code du travail). Le portail officiel togolais a été
essayé en détail : `jo.gouv.tg` redirige vers `new.jo.gouv.tg`, dont la recherche avancée (par mot-clé et par
date de publication précise 07/01/2020) ne couvre, pour l'année 2020, que les journaux officiels à partir de
fin mai 2020 (29 résultats recensés sur l'année entière, tous postérieurs au 28 mai 2020) — le numéro du
07/01/2020 n'y est simplement pas encore indexé, ce n'est pas une panne du site. Le texte a finalement été
localisé via sa republication par lqdd.org (`lqdd.org/wp-content/uploads/2026/03/code_presse_2020.pdf`), qui
sert ici de MIROIR documenté du PDF droit-afrique.com — même pratique déjà suivie pour le Code de procédure
civile (§1.14) et le Code des douanes (§1.20).

**Trou de numérotation attendu, confirmé dans le texte source lui-même.** L'Article 17 est absent : la
séquence saute directement de l'Article 16 à l'Article 18. Ce n'est pas un défaut d'extraction : l'Article 179
(dispositions transitoires) renvoie explicitement « aux articles 17, 18 et 19 du présent Code » comme un
ensemble consécutif, preuve que ce saut de numérotation existe dans le texte officiel adopté. 180 articles
numérotés de 1 à 181 avec ce seul trou — exactement les « 180 articles » annoncés par la notice LQDD et par
`references/inventaire.md`. `build_code_presse_json.py` déclare ce trou dans `EXPECTED_GAPS` et fait échouer
la validation si un AUTRE trou ou un numéro dupliqué est détecté.

**Mots composés coupés en fin de ligne — trait d'union à CONSERVER, pas à supprimer.** Les 4 seules occurrences
de tiret en fin de ligne du document (« ci‐ » / « après » ×2, « celle‐ » / « ci », « quatre‐vingt‐ » / « dix »)
sont toutes de véritables mots composés à trait d'union naturel (« ci-après », « celle-ci », « quatre-vingt-dix »)
qui se trouvent couper exactement à l'endroit de leur trait d'union — contrairement à l'AUDCG (§1.17) ou l'AUS
(§1.21), ce document ne contient aucun cas de mot normal scindé artificiellement par la mise en page. La
fonction de fusion dédiée conserve donc le trait d'union (elle ne retire que le saut de ligne lui-même), à la
différence de la dé-césure appliquée aux autres textes de cette collection.

**Hiérarchie à 4 niveaux, comme l'AUS (§1.21).** Titre > Chapitre > Section > Sous-section, repliée sur les
deux champs `chapitre`/`section` supportés par `corpus.js` selon la même convention que l'AUS : `chapitre` =
Titre + Chapitre combinés, `section` = Section + Sous-section combinées. Même mécanisme de continuation de
titre de section sur deux lignes physiques consécutives sans ligne vide entre les deux que les autres textes de
cette source (ex. « Chapitre 5 - Des dispositions relatives à l'autorégulation et à la régulation des » /
« sociétés de presse »).

**Couverture finale** : 180 articles extraits (sur 180 attendus, correspondance exacte), de l'Article 1 à
l'Article 181 avec le seul trou attendu à l'Article 17, zéro doublon, zéro anomalie non résolue — aucun article
marqué `needsReview`. 4 sections par Titre.

### §1.23 — Code de la santé publique (2009) : écart massif avec l'estimation initiale résolu grâce à une
### meilleure source transmise par l'utilisateur, extraction via PyMuPDF plutôt que `pdftotext`

**Historique.** `references/inventaire.md` annonçait 109 articles (notice LQDD). Une première tentative
autonome avait identifié la seule copie intégrale alors trouvée — un scan OCR sur sherloc.unodc.org (114 pages,
`Producer: GPL Ghostscript 8.63`, artefacts OCR visibles) — révélant en réalité 622 articles, soit un écart
massif (622 vs 109, ~5,7×) non résolu. Consulté explicitement avec l'utilisateur via `AskUserQuestion`
(présentant trois options : intégrer les 622 articles maintenant / chercher une source plus propre d'abord /
passer à un autre texte d'abord), qui a choisi de mettre ce texte de côté le temps qu'une meilleure source soit
trouvée. L'utilisateur a ensuite transmis lui-même, en cours de session, le lien direct vers une bien meilleure
copie : le site de l'Ordre National des Médecins du Togo (onmt.tg), page « Textes réglementaires »
(`onmt.tg/wp-content/uploads/2026/05/code-de-sante-publique.pdf`).

**Source retenue.** Même loi (Loi n°2009-007 du 15 mai 2009), mêmes 622 articles, mais ce PDF-ci N'EST PAS un
scan : `pdfinfo` indique `Creator: Pages`, `Producer: macOS ... Quartz PDFContext` — un document numérique natif
(re-saisi dans Apple Pages par l'ONMT), 94 pages, une seule colonne, `references/code_sante_publique_2009.pdf`.

**Pourquoi PyMuPDF (`fitz`) plutôt que `pdftotext`, une première dans ce corpus.** `pdftotext -layout` perd la
ligature typographique « fi » propre à ce PDF Apple Pages (ex. « dé nit » pour « définit », « pro t » pour
« profit », « plani cation » pour « planification » — le glyphe de ligature existe dans le PDF mais `pdftotext`
ne le remappe pas vers les deux caractères séparés, laissant un simple espace). `page.get_text()` de PyMuPDF
restitue ces mots intacts. `build_sante_publique_json.py` est donc le premier script du corpus à utiliser
PyMuPDF plutôt que `pdftotext` pour l'extraction du texte brut.

**Qualité remarquablement propre pour un document de cette taille.** Une recherche systématique de toutes les
anomalies plausibles sur l'ensemble du document (en-têtes d'article malformés, chiffres isolés incongrus au
milieu d'une phrase, mots coupés par un espace parasite) n'a trouvé que 6 anomalies au total sur 622 articles —
sans commune mesure avec un texte scanné du corpus (Code des douanes §1.20, AUPSRVE §1.15). Chacune est
documentée et corrigée explicitement dans le script, avec vérification qu'elle survient EXACTEMENT une fois
(`assert`) :
1. « Article 60S. » → « Article 608. » (confusion de glyphe « 8 »/« S », confirmée par la continuité de la
   séquence 607 → 608 → 609) ;
2. « forme que 4 ce soit » → « forme que ce soit » (Art. 12, chiffre parasite sans fonction grammaticale) ;
3. « éléments 5 polluants » → « éléments polluants » (même nature d'artefact) ;
4. « protection 6 civile » → « protection civile » (même nature d'artefact) ;
5. « amende de 9 cinquante mille » → « amende de cinquante mille » (même nature d'artefact — le montant entre
   parenthèses juste après, « (50.000) », confirme qu'il s'agit bien de cinquante mille) ;
6. « cette eau e st conforme » → « cette eau est conforme » (Art. 12, espace parasite scindant un mot entier,
   cas unique vérifié exhaustivement).

Par ailleurs (tolérance de format documentée, pas une correction de contenu) : l'Article 447 s'écrit
« Article 447 : » (deux-points) au lieu du point habituel — cas unique, la regex de détection accepte les deux
ponctuations. Et 4 articles (27, 315, 447, 495) commencent sur la même ligne physique que la fin de l'article
précédent dans le PDF source lui-même (pas de retour à la ligne avant « Article N. ») — un saut de ligne est
donc forcé par le script devant chaque occurrence de « Article N[.:] », sans risque de confusion avec une
référence croisée interne puisque celles-ci s'écrivent systématiquement en minuscule (« l'article X »).

**Hiérarchie à cinq niveaux, la plus profonde du corpus à ce jour.** Livre > Titre > Chapitre > Section >
Sous-section (8 Livres), repliée sur les deux champs `chapitre`/`section` supportés par `corpus.js` en étendant
d'un niveau la convention de l'AUS/Code de la presse : `chapitre` = Livre + Titre + Chapitre combinés,
`section` = Section + Sous-section combinées.

**Césure : trait d'union conservé, comme le Code de la presse (§1.22).** Ce document (saisie Apple Pages, pas de
justification forcée) ne comporte aucun mot normal coupé en fin de ligne par un trait d'union de mise en page —
les 20 occurrences de tiret en fin de ligne rencontrées sont toutes de véritables mots composés
(« chirurgien-dentiste », « ci-dessus », « sages-femmes »...) qui se trouvent couper exactement à leur trait
d'union naturel.

**Couverture finale** : 622 articles extraits (sur 622 réels, 109 annoncés par LQDD — écart expliqué par le fait
que LQDD ne couvrait en réalité qu'un sous-ensemble du texte), de l'Article 1er à l'Article 622, zéro trou, zéro
doublon, zéro anomalie non résolue — aucun article marqué `needsReview`. 8 sections par Livre.

### §1.24 — Code de la route (2013) : troisième source tentée après un certificat TLS expiré, hiérarchie à 2 niveaux la plus simple du corpus, titre de chapitre replié sur 3 lignes physiques

**Historique.** Le premier lien fourni par l'utilisateur (`legitogo.gouv.tg`) était bloqué par un certificat TLS
expiré côté serveur (`ERR_CERT_DATE_INVALID`), confirmé à la fois par `curl -v` et par l'outil de navigateur du
poste de travail lui-même, qui a explicitement refusé de contourner la vérification du certificat ("Turning
certificate checks off, or reaching the site another way, is not a fix"). Aucune solution de contournement
n'existe côté session — c'est une limite de sécurité ferme, jamais désactivée. Après un temps d'attente, l'utilisateur
a fourni un second lien (`legaltech-miabeloya.com/public/res/Code-de-la-route.pdf`), téléchargé sans problème.

**Vérification de la source.** `pdfinfo` confirme : 13 pages, `Creator`/`Producer` : Microsoft® Word 2016 — donc
pas un scan. Le contenu du PDF est le document de séance de l'Assemblée nationale togolaise lui-même (en-tête
"ASSEMBLEE NATIONALE / SECRETARIAT GENERAL / DIRECTION DES SERVICES LEGISLATIFS", "SEANCE PLENIERE DU
04/06/2013"), se terminant par la formule de clôture habituelle ("La présente loi sera exécutée comme loi de
l'Etat. Délibéré et adopté le 04 juin 2013") et la signature du Président de l'Assemblée nationale (El Hadj Abass
BONFOH) — texte adopté en séance 3 jours avant sa promulgation sous le numéro Loi n°2013-011 du 07/06/2013 annoncé
par l'inventaire (délai de promulgation tout à fait normal).

**Hiérarchie la plus simple du corpus à ce jour : 2 niveaux seulement** (Chapitre > Section, 5 Chapitres), ce qui
correspond directement aux deux champs natifs `chapitre`/`section` de `corpus.js` — aucun repli de niveaux
supplémentaires n'est nécessaire, à la différence de tous les textes récents (AUS §1.21, Code de la presse §1.22,
Code de la santé publique §1.23, qui portaient 4 à 5 niveaux).

**Particularité de mise en page : titre de chapitre replié sur 3 lignes physiques.** Le titre « CHAPITRE III -
CONDITIONS D'UTILISATION DES VOIES OUVERTES A LA CIRCULATION PUBLIQUE » se répartit, dans le flux `pdftotext`, sur
trois lignes physiques consécutives (« CHAPITRE III - CONDITIONS D'UTILISATION DES VOIES » / « OUVERTES A » / « LA
CIRCULATION PUBLIQUE »), séparées par un saut de page (numéro de page isolé puis le caractère de saut de page
`\x0c` inséré par `pdftotext`). Tous les scripts précédents du corpus n'absorbaient qu'UNE seule ligne de
continuation pour un titre replié ; celui-ci a nécessité une boucle d'absorption générique qui consomme autant de
lignes suivantes que nécessaire tant qu'elles ne correspondent ni à un en-tête (Chapitre/Section) ni à un article.

**Aucune césure.** Confirmé par `grep` exhaustif : zéro occurrence de mot coupé par un tiret en fin de ligne dans
tout le document (contrairement à la plupart des PDF `droit-afrique.com` du corpus) — aucune logique de
dé-césure n'était donc nécessaire ici, à la différence de tous les autres textes récents.

**Couverture finale** : 30 articles extraits, de l'Article premier à l'Article 30 (le dernier étant la formule de
clôture elle-même, non comptée séparément par l'inventaire qui annonçait 29 articles — écart cohérent et
documenté), zéro trou, zéro doublon, zéro anomalie. 5 sections (Chapitres).

### §1.25 — Code minier (1996) et loi modificative (2003) : un seul PDF source, deux textes distincts (même principe que le Traité CIMA, §1.13), clarifié explicitement avec l'utilisateur avant extraction

**Ambiguïté signalée dans l'inventaire, résolue avec la source transmise par l'utilisateur.**
`references/inventaire.md` notait que le Code minier existait "en 2 versions sur LQDD (65 art. et 96-004
modifiée) — à clarifier laquelle est en vigueur". Le PDF transmis par l'utilisateur
(finances.gouv.tg/wp-content/uploads/files/2018/07 - Juillet/code_minier_togo.pdf — PDF généré via Acrobat
PDFMaker pour Word, Producer "Adobe PDF Library 10.0", pas un scan, 73 pages) a révélé l'explication exacte :
ce document regroupe en réalité DEUX textes de loi distincts, concaténés l'un après l'autre sans fusion : (1) la
loi de base (Loi n°96-004/PR du 26/02/1996, 65 articles — correspond aux "65 art." de LQDD) et (2) la loi
modificative (Loi n°2003-012 du 04/10/2003, qui modifie certains articles de la base et en crée de nouveaux —
correspond à la mention "96-004 modifiée" de LQDD). Les deux textes ne sont PAS fusionnés en un seul corpus
consolidé dans le PDF lui-même.

**Question posée explicitement à l'utilisateur avant extraction** (3 options : deux textes séparés verbatim /
un texte consolidé fusionné par mes soins / uniquement la loi de base pour l'instant) — réponse : **deux textes
séparés, verbatim, sans fusion**, exactement le même principe que le Traité CIMA + Code des assurances CIMA
(§1.13), qui partagent eux aussi un seul PDF source.

**Code minier, loi de base** (`tools/build_code_minier_json.py`, `code_minier.json`, 65 articles) : hiérarchie à
2 niveaux (Titre, chiffres romains I à IX > Sous-titre, chiffres romains, uniquement à l'intérieur du Titre II).
Chaque article porte une courte rubrique thématique en capitales après le numéro (ex. "Article1: OBJET"),
parfois repliée sur une seconde ligne également en capitales (ex. "Article 24: FORME. CONTENU ET INSTRUCTION DES
/ DEMANDES") — absorbée par détection d'une ligne non vide composée uniquement de majuscules/ponctuation, et
conservée en tête du contenu de l'article plutôt que dans un champ séparé inventé pour l'occasion, même
principe que pour le Code des assurances CIMA. Après l'Article 65 et le bloc de signature (retiré), le document
comporte 3 annexes tabulaires (I. Droits et frais, II. Redevances superficiaires, III. Redevances minières), qui
ne sont pas des articles — conservées verbatim dans `meta.annexes` plutôt que perdues ou fondues arbitrairement
dans l'Article 65, même principe que `meta.annexes["II"]` du Code des assurances CIMA. Couverture complète de
l'Article 1 à l'Article 65, zéro trou, zéro doublon, zéro anomalie.

**Loi modificative de 2003** (`tools/build_code_minier_modif2003_json.py`, `code_minier_modif_2003.json`, 3
articles) : structure propre aux lois togolaises "modifiant et complétant" un texte antérieur — seulement 3
articles qui lui sont propres (1er, 2, 3). L'Article 1er déclare l'intention ; l'Article 2 énumère les articles
de la loi de 1996 modifiés (4, 5, 10, 11, 14, 18, 21, 22, 23, 25, 38, 40, 43, 46, 49, 52, 55) et créés (4
nouveau bis, 45 bis, 45 ter, 55 bis, 57 bis), PUIS reproduit intégralement, en son sein, le texte de chacun sous
leurs propres en-têtes ("Article N nouveau", "N bis", "N ter") ; l'Article 3 est la formule d'exécution
habituelle. Plutôt que d'inventer une numérotation parallèle pour ces sous-articles, leur texte est conservé
verbatim à l'intérieur du contenu de l'Article 2, exactement comme le document source les présente — seuls les
numéros 1, 2 et 3 sont traités comme de véritables ruptures de structure (le simple rappel non modifié "Article
45:" avant les insertions "45 bis"/"45 ter", par exemple, reste du texte continu). Couverture complète des 3
articles propres à cette loi, aucune anomalie.

**Coquille du texte source non corrigée, documentée** : l'Article 1er de la loi de 2003 porte "la loi n096-004
du 26 février 1996" (sans le signe degré), alors que la même information est correctement rendue "Loi n°96-004"
et "Loi N°2003-012" ailleurs dans le même PDF — typo isolée du document officiel lui-même, pas un artefact
d'extraction, laissée telle quelle par transparence plutôt que silencieusement corrigée, même principe que les
deux coquilles non corrigées du Code électoral (§1.18).

### §1.26 — AUCTMR (OHADA, transport de marchandises par route, 2003) : premier texte de la Priorité 2, rubriques thématiques détectées par position plutôt que par en-tête

**Premier texte de la Priorité 2 de l'inventaire** (droit régional/international ratifié par le Togo) : avec
Priorité 1 désormais entièrement couverte (hors les deux textes reportés, §1.24-ci-dessus), le travail reprend
sur les Actes uniformes OHADA restants. Sur les 11 recensés comme en vigueur par ohada.com, 6 étaient déjà
intégrés (AUDCG, AUSCGIE, AUS, AUPSRVE, AUPCAP, AUSCOOP) ; restaient l'AUCTMR (ce texte), l'AUA (arbitrage,
révisé 2017), l'Acte uniforme relatif à la médiation (2017), l'AUDCIF (droit comptable, révisé 2017) et le
Système comptable des entités à but non lucratif (2022).

**Choix de source parmi plusieurs republications comparées.** liziba.cg : scan OCR, mais seulement la couverture
et le sommaire sont exploitables (17 pages, aucun article). sgg.cg (Secrétariat Général du Gouvernement,
République du Congo) : HTTP 403, inaccessible. Retenue : minfi.gov.cm (ministère des Finances du Cameroun), PDF
typographié propre (Acrobat Distiller 4.05), pas un scan, citant explicitement sa source en tête de document
("Journal Officiel de l'OHADA n°13 du 31 juillet 2003").

**Rubriques thématiques détectées par position, pas par motif typographique.** Contrairement au Code minier
(§1.25), où la rubrique suit le numéro sur la même ligne ("Article1: OBJET"), ce texte place une courte rubrique
(ex. "Champ d'application", "Définitions") sur la ligne précédant "Art. N" — sans aucune ponctuation ni marqueur
particulier qui la distingue, à première vue, de la dernière ligne du corps de l'article précédent. Détection par
pré-analyse : une ligne est une rubrique si la ligne suivante est exactement "Art. N" ET qu'elle ne se termine
pas par une ponctuation de fin de phrase (`.`, `:`, `;`, `,`) ET qu'elle commence par une majuscule. **Premier
bug rencontré et corrigé** : une version initiale de cette heuristique, fondée uniquement sur la position (ligne
précédant immédiatement un "Art. N"), attribuait à tort la phrase de clôture de l'Art. 30 ("de leur formation.")
à l'Art. 31 comme si elle était sa rubrique — détecté par relecture systématique du contenu de chaque article
plutôt qu'en se fiant au seul comptage de couverture (qui restait correct : 31/31 articles, aucun trou). Corrigé
en ajoutant les deux conditions de ponctuation et de casse ci-dessus, qui excluent proprement ce cas (début en
minuscule, point final) sans affecter aucune des 29 rubriques authentiques du document.

**Artefact de mise en page corrigé, documenté** : l'ordinal de l'Art. 31 ("il entrera en vigueur le 1er janvier
2004") est réparti par `pdftotext` sur deux lignes à cause du rendu en exposant du "er" (une ligne isolée "er"
juste avant la ligne "Il entrera en vigueur le 1 janvier 2004."). La ligne isolée est retirée au nettoyage (même
principe que pour un numéro de page isolé) et le texte est reconstitué par une correction `TEXT_CORRECTIONS`
unique, garantie par assertion.

**Préambule** (déclarations du Conseil des ministres précédant le Chapitre I) conservé tel quel dans
`meta.preambule`, même principe que le Traité CIMA (§1.13).

**Couverture finale** : 31 articles, de l'Article 1 à l'Article 31, zéro trou, zéro doublon, zéro anomalie.
Hiérarchie à 1 niveau (7 Chapitres).

### §1.27 — AUA (OHADA, droit de l'arbitrage, révisé 2017) : texte recréé par OCR depuis le Journal Officiel de l'OHADA lui-même, après épuisement de toutes les republications trouvées

**Deuxième texte de la Priorité 2**, après l'AUCTMR (§1.26). Restent ensuite, après l'Acte uniforme relatif à
la médiation traité au §1.28 juste en dessous : l'AUDCIF (droit comptable, révisé 2017) et le Système
comptable des entités à but non lucratif (2022).

**Recherche de source inhabituellement longue, toutes les republications trouvées étant soit inaccessibles,
soit obsolètes.** `ohada.com/telechargement/actes-uniformes/AUA-2017_fr.pdf` : renvoie une page de connexion à
la place du PDF (accès réservé aux comptes inscrits). Le lien indiqué sur la page officielle
`ohada.org/en/arbitration-law/` (`ohada.org/attachments/article/2290/...pdf`) : lien mort (404) sur le site
lui-même — résidu d'une ancienne version Joomla du site, migré vers WordPress sans que les pièces jointes
historiques aient été reportées (vérifié : un autre document de la même page, le Règlement d'arbitrage CCJA,
souffre du même lien mort côté Joomla mais reste accessible par ailleurs via une URL WordPress trouvée par
recherche web, `ohada.org/wp-content/uploads/2021/01/reglement-arbitrage-ccja.pdf` — aucune URL équivalente
n'a pu être devinée ni trouvée pour l'AUA). La bibliothèque numérique `biblio.ohada.org`, `minfi.gov.cm`
(source qui avait bien fonctionné pour l'AUCTMR, §1.26), `leganet.cd`, `wipolex-res.wipo.int` et `a-mla.org` :
toutes ces sources, vérifiées une par une, ne republient que l'ancien Acte uniforme du 11 mars 1999 (confirmé
par leurs dates de création de fichier et/ou le contenu du texte lui-même), pas la révision de 2017 qui est le
texte en vigueur. `africaarbitration.org` : bien la version 2017, mais uniquement la traduction anglaise (texte
Word), écartée pour ne pas introduire une traduction là où le français est la langue de travail du projet et
la langue originale du texte.

**Source retenue : le Journal Officiel de l'OHADA lui-même**, `ohada.com/uploads/actualite/3905/jo-special-mard-dec2017-allege.pdf`
— le « Numéro Spécial Arbitrage et Médiation » du 15 décembre 2017 (version allégée, 16 Mo, par opposition à la
version complète de 107 Mo offrant la même qualité de lecture à un poids inutilement élevé pour le dépôt). Ce
numéro réunit trois textes : l'Acte uniforme relatif à la médiation (p.5-14, à traiter dans un travail futur),
l'Acte uniforme relatif au droit de l'arbitrage (ce texte, p.15-28) et le Règlement d'arbitrage de la CCJA
(p.29-52, hors périmètre ici). C'est la source la plus autoritaire possible : le texte signé par les ministres
des 17 Etats Parties, publié par l'OHADA elle-même.

**PDF image, texte recréé par OCR et relu page par page contre l'image source.** Ce numéro du Journal Officiel
est un document scanné (`QuarkXPress`/`PDFScanLib` en Producer) : `pdftotext` n'en extrait que les en-têtes, les
titres de sommaire et les numéros de page — le corps des articles est une image, pas du texte. Conformément au
mandat du projet (« si le pdf est mal formaté [...] tu peux le recréer mais attention aux erreurs de frappe,
prends le temps de la relecture »), le texte des pages 15 à 28 a été recréé par OCR (`tesseract`, modèle
français, 350 dpi), PUIS chaque page a été relue visuellement contre l'image source avant toute structuration,
et pas seulement validée par le comptage de couverture. Cette relecture a permis de corriger des erreurs que
l'OCR seul aurait laissées passer : "chnnaissance" → "connaissance" (Art. 7), "congjtons" → "conditions" (Art.
31), "ne-peut" → "ne peut" et "eût é[...]compétente" → "eût été [...] compétente" (Art. 25). Chaque page du
Journal Officiel porte aussi, dans sa marge inférieure, les paraphes manuscrits des ministres des 17 Etats
Parties — ce bruit visuel, happé par l'OCR, produisait après chaque page des lignes sans rapport avec le texte
(ponctuation isolée, lettres aléatoires), supprimées après vérification qu'elles ne correspondaient à aucun
contenu réel de la page.

**Deux articles sous-numérotés, non-standards, insérés par la révision de 2017 : "Article 3-1" et "Article
8-1".** Contrairement à tous les textes précédents du corpus, la validation de couverture ne peut pas ici
reposer sur une simple continuité numérique (1, 2, 3, 4...), qui échouerait à tort sur ces deux identifiants
hybrides. Le script (`tools/build_aua_json.py`) valide donc la liste complète des articles extraits contre une
liste explicite et exhaustive d'identifiants attendus (`EXPECTED_ARTICLE_IDS`), construite par relecture
manuelle du texte : tout article manquant, en trop, dupliqué ou désordonné déclenche une `RuntimeError` — même
principe du « jamais inventer » que partout ailleurs dans le corpus, appliqué différemment parce que la forme
de la numérotation elle-même est atypique ici.

**Préambule** conservé verbatim dans `meta.preambule`, même principe que le Traité CIMA (§1.13) et l'AUCTMR
(§1.26). Bloc de signatures (« Fait à Conakry, le 23 novembre 2017 ») tronqué avant structuration.

**Couverture finale** : 36 articles numérotés + 2 articles sous-numérotés (3-1, 8-1) = 38 identifiants
d'article, zéro trou, zéro doublon, zéro anomalie. Hiérarchie à 1 niveau (7 Chapitres).

### §1.28 — Acte uniforme relatif à la médiation (OHADA, 2017) : même PDF source que l'AUA, même méthode OCR + relecture, numérotation simple sans sous-numéro

**Troisième texte de la Priorité 2**, après l'AUCTMR (§1.26) et l'AUA (§1.27). Restent ensuite, parmi les Actes
uniformes OHADA : l'AUDCIF (droit comptable, révisé 2017) et le Système comptable des entités à but non
lucratif (2022).

**Aucune nouvelle recherche de source n'a été nécessaire** : ce texte occupe les pages 5 à 14 du même Journal
Officiel de l'OHADA (« Numéro Spécial Arbitrage et Médiation » du 15/12/2017) que l'AUA, déjà identifié comme
la source la plus autoritaire possible et déjà présent dans le dépôt (`references/aua_2017.pdf`, 16 Mo,
checksum SHA-256 `37d7a5f1afde10c99b88b7c8620747fc23ab2f93df6e19c6140dd17e09bdc76b`). Ce fichier unique réunit
donc deux Actes uniformes intégrés séparément (celui-ci et l'AUA) et le Règlement d'arbitrage de la CCJA
(p.29-52, toujours hors périmètre) : son nom de fichier reste `aua_2017.pdf` par continuité avec le premier
texte qui l'a introduit dans le dépôt, mais sa provenance documentée (ici et au §1.27) précise à chaque fois
qu'il sert aussi à ce second texte — pas de second téléchargement, pas de second fichier, même checksum
référencé dans les deux JSON.

**Même procédé OCR + relecture visuelle que l'AUA.** Ce numéro du Journal Officiel étant un document scanné
(mêmes métadonnées `QuarkXPress`/`PDFScanLib`), le texte des pages 5 à 14 a été recréé par OCR (`tesseract`,
français, 350 dpi), PUIS chaque page a été relue visuellement contre l'image source avant structuration —
même rigueur qu'au §1.27, par le même mandat du projet. Corrections repérées : "péhdant" → "pendant" et
"directembnt" → "directement" (Art. 2), "judiçiaire" → "judiciaire" et "élémentside preuve" → "éléments de
preuve" (Art. 11). Même bruit de paraphes manuscrits en marge de chaque page, identifié et supprimé après
vérification qu'il ne correspond à aucun contenu réel. Un cas particulier a demandé une attention supplémentaire
à la frontière de deux pages : le contenu de l'Article 6 se poursuit du bas de la page 7 au haut de la page 8
du PDF (second paragraphe sur le rôle du médiateur en cas de révélation tardive d'un conflit d'intérêts) — une
coupure naïve par page aurait tronqué l'article ; la relecture visuelle l'a confirmé et l'article a été
reconstitué entier.

**Préambule avec un considérant supplémentaire absent de l'AUA** : « Vu la Décision n°09/2017/CM/OHADA du 30
mars 2017 relative au programme d'harmonisation du droit des affaires en Afrique », confirmé présent sur
l'image source et conservé verbatim dans `meta.preambule`, même principe qu'au §1.27. Bloc de signatures
(« Fait à Conakry, le 23 novembre 2017 ») tronqué avant structuration.

**Numérotation simple, sans sous-numéro**, à la différence de l'AUA : 18 articles numérotés en continu
(premier à 18), validés par une liste explicite (`EXPECTED_ARTICLE_IDS` dans `tools/build_mediation_json.py`)
plutôt qu'un simple test de continuité numérique, par cohérence de méthode avec le script de l'AUA — bien que la
numérotation elle-même ne présente ici aucune anomalie justifiant à elle seule cette approche. Chaque article
porte son intitulé sur la même ligne que son numéro (« Article premier. Définitions »...), fusionné en tête du
contenu de l'article, même convention que l'AUCTMR (§1.26).

**Couverture finale** : 18 articles, zéro trou, zéro doublon, zéro anomalie. Hiérarchie à 1 niveau (3
Chapitres : Définitions et champ d'application ; Procédure de médiation ; Dispositions transitoires et
finales).

### §1.29 — AUDCIF, Acte uniforme relatif au droit comptable et à l'information financière (OHADA, révisé 2017) : OCR pré-existant mais trompeur (suppression silencieuse d'en-têtes), relecture visuelle exhaustive des 38 pages, double hiérarchie Titre/Chapitre

**Quatrième texte de la Priorité 2**, après l'AUCTMR (§1.26), l'AUA (§1.27) et l'Acte uniforme relatif à la
médiation (§1.28). Reste ensuite, parmi les Actes uniformes OHADA : le Système comptable des entités à but non
lucratif (2022), traité au §1.30 juste en dessous.

**Recherche de source, trois candidats, deux écartés.** `vie-publique.sn` (`de65ef47-235b-4b9a-80ec-f78b97ed7194`)
héberge bien le texte de 2017, mais c'est un scan image pur (scanner physique `RICOH MP 3554`, pages pivotées
90°) sans la moindre couche de texte : `pdftotext` n'en extrait rigoureusement rien. `minfi.gov.cm/wp-content/
uploads/2015/08/DROIT_COMPTABLE.pdf` : confirmé **obsolète** par son propre contenu interne (« Adopté le 23
mars 2000 ») — c'est l'ancien Acte uniforme portant organisation et harmonisation des comptabilités des
entreprises (AUOHCE, 2000), pas la révision de 2017 ; même anomalie récurrente déjà rencontrée pour l'AUCTMR
et l'AUA sur ce même site. **Source retenue** : `naturaljustice.org/wp-content/uploads/2022/04/Acte-uniforme-
relatif-au-droit-comptable-et-a-linformation-financiere.pdf` (12,5 Mo) — même texte source que vie-publique.sn
(en-tête identique « Ohada - Acte uniforme du 26 janvier 2017 [...] www.droit-afrique.com »), mais celui-ci a
été traité par Adobe Acrobat Pro DC (plug-in « Paper Capture ») : il embarque une véritable couche de texte OCR
exploitable par `pdftotext`, évitant un OCR `tesseract` complet depuis zéro comme pour l'AUA et la Médiation.
Confirmé comme étant bien la révision de 2017 (et non l'AUOHCE de 2000) par son contenu interne : « Vu l'Avis
n° 003/2106 en date du 20 décembre 2016 de la Cour Commune de Justice et d'Arbitrage » et la signature finale
« Fait à Brazzaville, le 26 janvier 2017 ».

**Un mode de défaillance OCR nouveau pour ce corpus : la suppression silencieuse d'en-têtes, sans aucune trace.**
Contrairement à l'AUA et à la Médiation (scans sans aucune couche-texte, nécessitant un OCR `tesseract` complet
qui produit un bruit *visible* sur les passages de faible confiance), ce PDF avait déjà été OCRisé par Adobe
Paper Capture, ce qui rendait l'extraction `pdftotext -layout` trompeusement propre en première lecture. Une
vérification visuelle exhaustive **des 38 pages une par une** (et non seulement des lignes signalées par un
indice de bruit automatique, comme cela avait suffi pour l'AUA et la Médiation) a révélé que ce moteur OCR
particulier supprime parfois une ligne entière — en général un titre d'article ou de chapitre en couleur/gras —
sans laisser la moindre trace : ni erreur, ni caractère de substitution, juste une absence. Un seul en-tête
s'est révélé réellement disparu de cette façon : celui de l'**Article 106**, dont le contenu était pourtant bien
présent dans le texte extrait, simplement rattaché à tort à la suite de l'article 105 (la relecture visuelle de
la page correspondante a permis de localiser la frontière exacte et de restituer l'en-tête manquant à sa juste
place). Tous les autres en-têtes initialement suspectés disparus se sont en réalité révélés présents mais
fortement déformés par l'OCR : `ArticJe33`, `Artide96`, `Ari\cle 98`, `CHAPITRE Ill-JEU [...] D•ÉTATS`, `TITRE
ID` (pour `TITRE III`), `DÉTERMJNATION` (pour `DÉTERMINATION`), `VALE UR` (pour `VALEUR`), etc. — chacun
confirmé par comparaison directe avec l'image de la page correspondante avant correction.

**Bruit de bas de page plus étendu que dans les textes précédents.** Ce Journal Officiel OHADA porte, sur
**toute la largeur** de la marge inférieure de **chaque** page, les paraphes manuscrits des 17 ministres des
Etats Parties (à la différence de l'AUA/la Médiation, où un seul paraphe figurait en marge) ; happés par l'OCR,
ils produisent des lignes de caractères aléatoires (tildes, lettres isolées) qui, dans la totalité des cas
vérifiés image par image, ne recouvrent aucun contenu juridique réel (la phrase est toujours grammaticalement
complète avant que ce bruit ne commence) — à l'exception d'une poignée de coupures en fin ou en début de page
où quelques mots ont dû être reconstitués à partir de l'image, toujours vérifiés visuellement avant correction :
« chaque période qui ne peut excéder un mois » (Art. 22), « conditions de régularité, de fidélité et de
comparabilité » (Art. 8), « le coût réel de production pour ceux produits par l'entité pour elle-même » (Art.
36), « toute valeur comptable résiduelle du coût de la précédente révision est décomptabilisée » (Art. 38-2),
« dressent l'inventaire [...] et établissent un rapport de gestion ainsi que, le cas échéant un bilan social »
(Art. 71), « représentation dans les organes de direction, de la participation aux décisions stratégiques, de
l'existence d'opérations inter-entités importantes » (Art. 78), « peuvent être inscrits au bilan consolidé à un
poste de capitaux propres » (Art. 88), « les infractions [...] sont punies conformément aux dispositions du
droit pénal en vigueur dans chaque Etat partie » (Art. 111). Chaque correction est appliquée individuellement
et vérifiée par assertion dans le script de nettoyage (non conservé dans le dépôt ; seul son résultat,
`tools/audcif_source_text_verified.txt`, l'est — même convention que pour l'AUA et la Médiation).

**Dix articles sous-numérotés** (contre deux seulement pour l'AUA) insérés par la révision de 2017 : `38-1`,
`38-2`, `58-1`, `58-2`, `58-3`, `58-4`, `73-1`, `106-1`, `108-1`, `111-1`. **Trois articles explicitement
« abrogés »** — pattern nouveau pour ce corpus — qui conservent leur numéro et leur rubrique mais n'ont plus de
corps de texte propre : `Article 12 abrogé`, `Article 27 abrogé`, `Article 60 abrogé` (les trois confirmés
visuellement comme de véritables emplacements réservés/abrogés dans le texte officiel, pas des artefacts
d'extraction). Conformément au principe « jamais inventer », la validation ne repose pas sur une continuité
numérique simple (qui échouerait à tort sur ces treize identifiants), mais sur une liste explicite et
exhaustive d'identifiants attendus (`EXPECTED_ARTICLE_IDS` dans `tools/build_audcif_json.py`, 123 entrées),
construite par relecture manuelle intégrale du texte. Les trois articles abrogés sont marqués `"abroge": true`
dans le JSON produit, avec pour contenu la mention littérale `(Article abrogé)` reprise du texte officiel —
aucun contenu n'est inventé pour eux : il n'y en a réellement pas.

**Structure à deux niveaux d'emboîtement (Titre > Chapitre), une première pour ce corpus.** Les textes
précédemment intégrés ne comportaient qu'un seul niveau (Chapitre > Article). L'AUDCIF s'organise en TITRE I
(5 chapitres : Dispositions générales ; Organisation comptable ; Jeu complet d'états financiers annuels ;
Règles d'évaluation et de détermination du résultat ; Valeur probante des documents, contrôle des comptes,
collecte et publicité des informations comptables) puis TITRE II (2 chapitres : Comptes consolidés ; Comptes
combinés), puis TITRE III (Des dispositions pénales) et TITRE IV (Des dispositions transitoires et finales),
ces deux derniers sans chapitre, les articles s'y trouvant directement sous le Titre. Parti pris retenu,
cohérent avec le schéma JSON "sections" plat déjà utilisé par le reste du site : fusionner Titre+Chapitre en un
unique libellé de section plat (ex. `"Titre I, Chapitre III - JEU COMPLET D'ÉTATS FINANCIERS ANNUELS"`), ou
simplement `"Titre III - DES DISPOSITIONS PÉNALES"` quand un Titre ne comporte pas de chapitre — sans introduire
de nesting réel dans le JSON, pour rester compatible avec le code d'affichage existant (`sources.html`,
`search.js`) sans modification.

**Préambule** conservé verbatim dans `meta.preambule`, même principe que les textes précédents. Bloc de
signatures (« Fait à Brazzaville, le 26 janvier 2017 ») tronqué avant structuration.

**Couverture finale** : 123 identifiants d'article (113 articles numérotés, dont 3 abrogés, + 10 sous-numérotés),
zéro trou, zéro doublon, zéro anomalie non documentée. Hiérarchie à 2 niveaux (2 Titres avec chapitres, 2 Titres
sans chapitre ; 9 sections au total dans le JSON).

### §1.30 — SYCEBNL, Acte uniforme relatif au système comptable des entités à but non lucratif (OHADA, 2022) : un PDF qui réunit deux documents distincts, OCR d'excellente qualité, et une limitation de moteur de recherche découverte et corrigée au passage

**Cinquième et dernier texte identifié de la Priorité 2 parmi les Actes uniformes OHADA**, après l'AUCTMR
(§1.26), l'AUA (§1.27), l'Acte uniforme relatif à la médiation (§1.28) et l'AUDCIF (§1.29). Avec ce texte, les
cinq Actes uniformes OHADA initialement identifiés pour cette priorité sont intégralement traités. Reste
ensuite, pour la suite de la Priorité 2 : l'annexe OAPI (Bangui) et ses annexes thématiques, une quarantaine de
textes réglementaires BCEAO/UEMOA, les conventions de l'OIT, les traités relatifs aux droits humains ratifiés
par le Togo, et la CIPRES — ainsi que, dès réception des liens promis par l'utilisateur, le Code de la sécurité
sociale (loi n°2011-006) et le Code de justice militaire (loi n°2016-008), actuellement marqués « reporté ».

**Source** : le site officiel de l'OHADA lui-même (`ohada.com/uploads/actualite/6692/SYSCEBNL.pdf`, 438 pages,
33 Mo), cité dans le communiqué « Disponibilité de l'Acte uniforme OHADA relatif au Système comptable des
entités à but non lucratif » (`ohada.com/actualite/6692/`) — la source la plus autoritaire possible pour ce
texte, publié au Journal Officiel de l'OHADA (numéro spécial du 22/02/2023).

**Un PDF qui réunit en réalité deux documents de nature très différente.** Ce fichier unique de 438 pages
contient : (1) l'Acte uniforme lui-même (pages 15 à 25, 28 articles en 5 chapitres) — un texte de loi articulé,
au même format que le reste du corpus ; et (2) à partir de la page 31 et jusqu'à la fin, une ANNEXE technique
également intitulée « Système comptable des entités à but non lucratif » — un référentiel comptable complet
(cadre conceptuel, définitions, plan de comptes détaillé, modèles d'états financiers), organisé en Parties et
Chapitres mais **pas en articles numérotés**. L'Article premier de l'Acte uniforme le dit lui-même
explicitement : « [...] dénommé Système comptable des entités à but non lucratif, en abrégé SYCEBNL, **annexé**
au présent Acte uniforme » — il s'agit d'un manuel technique annexé par renvoi, de même nature qu'un plan
comptable ou des normes IFRS, pas d'un texte de loi articulé. Conformément à la convention déjà appliquée pour
l'AUDCIF (§1.29), dont l'annexe « plan de comptes » détaillée n'avait pas non plus été structurée en JSON
« articles » malgré sa valeur juridique propre, **seul l'Acte uniforme lui-même (28 articles) est extrait ici** ;
l'annexe technique (plan comptable complet, pages 31-438+) reste hors du périmètre de ce corpus articulé par
article.

**Police non embarquée : `pdftotext` n'extrait que les en-têtes et numéros de page, jamais le corps des
articles.** Contrairement à l'AUDCIF (§1.29), dont le PDF avait déjà été traité par Adobe Paper Capture et
produisait un texte exploitable (bien que trompeusement propre en apparence), ce document lève une erreur
franche : `Syntax Error: Embedded font file may be invalid`, et `pdftotext -layout` ne récupère que les
en-têtes/pieds de page des 11 pages de l'Acte uniforme — jamais le corps des articles. Texte recréé entièrement
par OCR (`tesseract -l fra --psm 6`, images rendues à 200 dpi via `pdftoppm`), puis **chaque page relue
visuellement contre son image source** avant toute structuration — même méthode que pour l'AUA, la Médiation et
l'AUDCIF.

**OCR d'excellente qualité, cas le plus simple des cinq Actes uniformes de cette priorité.** Contrairement à
l'AUDCIF, dont l'OCR produisait des déformations fréquentes nécessitant de nombreuses corrections documentées
individuellement, l'OCR de ce document (police italique serif propre et régulière) ne nécessite **aucune
correction de fond** au-delà de la suppression du bruit de bas de page habituel — confirmé par une relecture
visuelle intégrale des 11 pages concernées contre leurs images sources (dont trois pages ont été re-vérifiées
une seconde fois après un redémarrage complet du conteneur de travail en cours de session, voir note
ci-dessous).

**Bruit de bas de page identique au reste du corpus OHADA** : chaque page porte, sur toute sa largeur, les
paraphes manuscrits des ministres des États parties, happés par l'OCR en lignes de caractères aléatoires ; vérifiés
image par image comme ne recouvrant aucun contenu juridique réel, et supprimés avant structuration.

**Structure la plus simple des cinq Actes uniformes de cette priorité : numérotation continue, un seul niveau
d'emboîtement, aucun article abrogé.** Chapitre 1 - Dispositions générales (Art. premier-3) ; Chapitre 2 -
États financiers annuels (Art. 4-16) ; Chapitre 3 - Moyens de contrôle (Art. 17-23) ; Chapitre 4 - Dispositions
pénales (Art. 24-27) ; Chapitre 5 - Dispositions finales (Art. 28). Numérotation continue de « premier » à 28,
sans sous-numéro ni article abrogé — contrairement à l'AUDCIF (dix sous-numéros, trois abrogés) ou à l'AUA (deux
sous-numéros). Hiérarchie à un seul niveau (Chapitre > Article), comme l'AUCTMR, l'AUA et la Médiation.
Validation par liste explicite et exhaustive d'identifiants attendus (`EXPECTED_ARTICLE_IDS` dans
`tools/build_sycebnl_json.py`), conformément au principe « jamais inventer ».

**Préambule** conservé verbatim dans `meta.preambule`. Bloc de signatures (« Fait à Niamey, le 22 décembre
2022 ») tronqué avant structuration.

**Une limitation pré-existante du moteur de recherche, mise en évidence par la vérification de ce texte et
corrigée.** La procédure de vérification standard de ce corpus (script Playwright qui vérifie, pour chaque
nouveau texte, que `recherche.html?q=...` retrouve bien un extrait propre à ce texte) a échoué sur la requête
« registre des donateurs » (expression propre à l'Art. 17-18 du SYCEBNL) : le texte était bien indexé
(confirmé par une recherche du terme non ambigu « SYCEBNL », qui le retrouvait correctement), mais noyé hors des
40 premiers résultats. Cause identifiée : l'algorithme de `search.js` note chaque résultat par simple comptage
brut d'occurrences de chaque mot de la requête ; sur un corpus qui dépasse désormais 14 000 articles, un mot
grammatical très fréquent comme « des » ou « non » peut apparaître plusieurs centaines de fois dans un seul
document volumineux (ex. le Code général des impôts ou le Code des assurances CIMA, chacun > 1000 articles),
ce qui fait dominer le score par ce seul mot-outil et masque un texte beaucoup plus court mais réellement
pertinent. **Ce n'est pas un défaut propre au SYCEBNL** : le même phénomène touche potentiellement toute requête
contenant un mot très fréquent, pour n'importe quelle source du corpus, et est devenu statistiquement plus
probable à mesure que le corpus a grossi. Corrigé par l'ajout d'une courte liste de mots-outils français
(`STOPWORDS` dans `assets/js/search.js` — articles, prépositions, pronoms et conjonctions les plus courants) que
`tokenize()` retire du calcul de score **quand la requête contient aussi des mots plus significatifs** (si la
requête ne contient que des mots-outils, ils sont conservés, pour ne jamais renvoyer « aucun résultat » par excès
de filtrage). Revérifié après correctif : « registre des donateurs » retrouve désormais le SYCEBNL en tête des
résultats, et des requêtes de contrôle sur des textes déjà intégrés (« président de la République » →
Constitution, « mariage » → Code civil, « SMT trésorerie » → Code des assurances CIMA) continuent de renvoyer
le bon texte en tête — aucune régression constatée. **Limite résiduelle, non corrigée ici** : l'algorithme reste
un comptage de mots indépendants (« bag of words »), sans bonus pour une expression exacte contiguë ; une
requête composée de mots individuellement très répandus dans le corpus (ex. « entité à but non lucratif », où
« entité », « but » et « lucratif » apparaissent chacun séparément dans de nombreux autres textes) peut encore
faire remonter un texte non pertinent avant le SYCEBNL en tête de liste. Une correction complète (pondération
de type TF-IDF, ou bonus de proximité pour les expressions exactes) sortirait du périmètre de l'intégration de
ce texte et est laissée pour une tâche ultérieure dédiée à l'amélioration du moteur de recherche lui-même.

*Note opérationnelle* : le conteneur de travail cloud utilisé pour cette intégration a subi une réinitialisation
complète en cours de session (perte du dépôt git et des fichiers de travail temporaires), après que la
récupération initiale eut déjà été vérifiée. Le texte source (`tools/sycebnl_source_text_verified.txt`), le
script d'extraction (`tools/build_sycebnl_json.py`) et le PDF source ont dû être reconstitués ; la copie
intégrale du projet conservée sur l'ordinateur de l'utilisateur (seule source durable face à un conteneur de
travail éphémère) a servi de base à la reconstruction, et le PDF source re-téléchargé a été revérifié comme
strictement identique (même empreinte SHA-256) à la version utilisée avant la réinitialisation ; trois pages de
la transcription ont été revérifiées visuellement contre les images sources recréées avant d'être réutilisées,
sans aucun écart constaté.

**Couverture finale** : 28 articles, 5 chapitres, zéro trou, zéro doublon, zéro anomalie.

### §1.31 — CIDE, Convention relative aux droits de l'enfant (ONU, 1989) : premier texte du lot « droits humains » de la Priorité 2, et une compilation UN unique qui couvre tout le lot à venir

**Premier texte du lot thématique « droit international des droits humains »** (CEDEF, CAT, CERD, PIDCP,
PIDESC, CIDE, CRPD — voir `references/inventaire.md`, Priorité 2), entamé après que les cinq Actes uniformes
OHADA de cette même priorité ont été intégralement traités (§1.26 à §1.30). Choisi en premier pour sa clarté
(texte universel bien documenté, source officielle propre) et parce que le Togo l'a ratifié dès 1990.

**Source : une compilation officielle du HCDH qui contient aussi, dans d'autres sections, tous les autres
textes attendus de ce même lot.** `references/onu_principaux_instruments_droits_homme_2014.pdf` — « Principaux
instruments internationaux relatifs aux droits de l'homme » (symbole ONU ST/HR/3/Rev.1), publication du
Haut-Commissariat des Nations Unies aux droits de l'homme, édition 2014, téléchargée depuis
`digitallibrary.un.org` (bibliothèque numérique officielle de l'ONU). Le texte de la CIDE elle-même y est
l'exemplaire authentique publié au Recueil des traités des Nations Unies (vol. 1577, n° I-27531). Ce document
de 344 pages contient, en plus de la CIDE : la Déclaration universelle, le CERD, le PIDESC, le PIDCP, le CEDEF,
le CAT et le CRPD (avec leurs protocoles facultatifs) — soit la quasi-totalité du lot « droits humains » de cet
inventaire en une seule source vérifiée, qui n'aura donc pas à être retéléchargée pour les textes suivants de
ce même lot. Empreinte SHA-256 enregistrée dans `references/README.md`.

**Repérage par ancres textuelles, pas par numéro de page imprimé — un piège découvert en cours de route.**
Une première tentative a utilisé les numéros de page de la table des matières du document lui-même
(« Convention relative aux droits de l'enfant .... 119 », protocole suivant à la page 147) avec
`pdftotext -f 119 -l 146`. Résultat silencieusement faux : 43 articles sur 54 extraits, les articles 44 à 54
manquants, et le début du texte mélangé à la fin du protocole facultatif CEDEF précédent. Cause : les numéros
de page imprimés dans la table des matières de ce document ne correspondent pas à la numérotation interne des
pages du PDF (décalage dû aux pages de garde non numérotées en chiffres arabes). Corrigé en abandonnant
entièrement l'approche par numéro de page : le script (`tools/build_cide_json.py`) extrait désormais le texte
intégral du PDF sans restriction de pages, puis repère le début et la fin de la convention par du texte qui lui
est propre et ne peut se confondre avec un autre texte du même document (`Adoptée par l'Assemblée générale dans
sa résolution 44/25`, et le titre du protocole facultatif suivant). Cette méthode par ancre textuelle, plus
robuste, sera réutilisée pour extraire les prochains textes de la même compilation.

**PDF typographié propre, extraction automatique sans transcription manuelle.** Un seul passage de nettoyage
nécessaire : les en-têtes/pieds de page répétés à chaque saut de page (numéro de page seul, ou titre courant
« Convention relative aux droits de l'enfant NNN »), retirés par expression régulière avant structuration — et
un bug de première version corrigé en relecture (des retours à la ligne internes restaient littéralement dans
le texte des articles faute d'un remplacement complet par des espaces ; corrigé et revérifié avant intégration,
voir le code de `normalize_para` dans le script).

**Structure** : Préambule (conservé dans `meta.preambule`), puis trois parties (« Première partie » : articles
substantiels, 1-41 ; « Deuxième partie » : mécanisme de suivi — Comité des droits de l'enfant, articles 42-45 ;
« Troisième partie » : clauses finales, articles 46-54). Numérotation continue de « premier » à 54, zéro trou,
zéro doublon, zéro anomalie.

**Un point documenté plutôt que tranché silencieusement** : la formule de clôture non numérotée
(« EN FOI DE QUOI les plénipotentiaires soussignés... ont signé la présente Convention. ») suit directement
l'Article 54 dans le texte officiel sans porter son propre numéro. Conservée intégralement et rattachée au
contenu de l'Article 54 plutôt que supprimée (voir `meta.extraction_warnings`), conformément au principe
« jamais couper de contenu réel, même quand il ne rentre pas proprement dans la structure attendue ».

**Couverture finale** : 54 articles, 3 parties, zéro trou, zéro doublon, zéro anomalie de fond.

### §1.32 — CERD, Convention sur l'élimination de toutes les formes de discrimination raciale (ONU, 1965) : deuxième texte du lot « droits humains »

**Deuxième texte du lot « droits humains »** après la CIDE (§1.31), extrait de la même compilation officielle
du HCDH déjà téléchargée et vérifiée (`references/onu_principaux_instruments_droits_homme_2014.pdf`), sans
retéléchargement. Ratifiée par le Togo en 1972.

**Même méthode d'extraction que la CIDE : repérage par ancres textuelles.** `tools/build_cerd_json.py` reprend
le script de la CIDE presque à l'identique (même piège page-imprimée-vs-pagination-PDF évité d'emblée cette
fois). Ancre de début : `Adoptée par l'Assemblée générale dans sa résolution 2106 A (XX)` ; ancre de fin : le
début du bloc-titre du texte suivant dans le document (Pacte international relatif aux droits économiques,
sociaux et culturels). Les en-têtes/pieds de page répétés propres à ce texte (« Convention internationale sur
l'élimination de toutes » / « les formes de discrimination raciale », coupés sur deux lignes autour du numéro
de page) sont retirés par une expression régulière adaptée de celle de la CIDE.

**Structure** : Préambule (conservé dans `meta.preambule`), puis trois parties (« Première partie » : articles
substantiels 1-7 ; « Deuxième partie » : mécanisme de suivi — Comité pour l'élimination de la discrimination
raciale, articles 8-16 ; « Troisième partie » : clauses finales, articles 17-25). Numérotation continue de
« premier » à 25.

**Résultat obtenu dès la première exécution du script**, sans anomalie à documenter : 25 articles, zéro trou,
zéro doublon, zéro anomalie de fond. Relecture manuelle de plusieurs articles répartis sur les trois parties
(premier, 2, 5, 14, 20, 25) : contenu propre, aucune fuite d'en-tête/pied de page, aucun retour à la ligne
littéral résiduel.

### §1.33 — PIDESC, Pacte international relatif aux droits économiques, sociaux et culturels (ONU, 1966) : troisième texte du lot « droits humains »

**Troisième texte du lot « droits humains »**, extrait de la même compilation du HCDH que la CIDE (§1.31) et la
CERD (§1.32), sans retéléchargement. Ratifié par le Togo en 1984.

**Une subtilité propre à ce texte, documentée pour la suite** : le PIDESC et le PIDCP (prochain texte du lot)
ont tous deux été adoptés le même jour par la même résolution de l'Assemblée générale (2200 A (XXI) du
16 décembre 1966), donc la phrase « Adopté par l'Assemblée générale dans sa résolution 2200 A (XXI) » seule
n'est **pas unique** dans le document — elle apparaît une fois pour chaque pacte. Le script
(`tools/build_pidesc_json.py`) utilise donc le bloc-titre complet (titre du Pacte + phrase de résolution) comme
ancre de début, qui lui est unique, plutôt que la phrase de résolution seule. `str.index()` aurait de toute
façon renvoyé la bonne occurrence (la première, celle du PIDESC qui précède le PIDCP dans le document), mais
l'ancre complète documente explicitement le piège plutôt que de s'y fier silencieusement.

**En-têtes/pieds de page au format différent des deux textes précédents** — vérifié sur le PDF réel, jamais
supposé : alors que la CIDE et la CERD coupaient leur titre courant sur deux lignes autour du numéro de page,
celui du PIDESC tient sur une seule ligne (« Pacte international relatif aux droits économiques, sociaux et
culturels   NN »). Expression régulière de nettoyage adaptée en conséquence.

**Structure** : Préambule, puis cinq parties (contre trois pour la CIDE et la CERD) — « Première partie » :
droit des peuples à disposer d'eux-mêmes (article premier) ; « Deuxième partie » : obligations générales des
États (articles 2-5) ; « Troisième partie » : droits substantiels — travail, syndicats, sécurité sociale,
famille, niveau de vie, santé, éducation, culture (articles 6-15) ; « Quatrième partie » : mécanisme de suivi
par rapports étatiques (articles 16-25) ; « Cinquième partie » : clauses finales (articles 26-31).

**Protocole facultatif de 2008 volontairement exclu du périmètre** : ce texte (mécanisme de plaintes
individuelles, 2013 articles... en réalité une vingtaine) suit immédiatement le Pacte dans le même PDF et sert
d'ancre de fin, mais n'est pas lui-même structuré ici — seul le Pacte (31 articles) l'est, conformément au
périmètre du lot fixé dans `references/inventaire.md`. Documenté dans `meta.extraction_warnings` plutôt que
silencieusement omis.

**Résultat obtenu dès la première exécution du script**, sans anomalie à documenter : 31 articles, zéro trou,
zéro doublon. Relecture manuelle de plusieurs articles répartis sur les cinq parties (premier, 6, 13, 31) :
contenu propre, aucune fuite d'en-tête/pied de page.

### §1.34 — PIDCP, Pacte international relatif aux droits civils et politiques (ONU, 1966) : quatrième texte du lot « droits humains »

**Quatrième texte du lot « droits humains »**, extrait de la même compilation du HCDH que la CIDE (§1.31), la
CERD (§1.32) et le PIDESC (§1.33), sans retéléchargement. Ratifié par le Togo en 1984.

**Même piège d'ancre que le PIDESC, résolu dans l'autre sens** : comme annoncé au §1.33, le PIDCP partage avec
le PIDESC la même phrase de résolution (« Adopté par l'Assemblée générale dans sa résolution 2200 A (XXI) »).
Ici le PIDCP est le texte qui vient *après* le PIDESC et son Protocole facultatif de 2008 dans le document, donc
le bloc-titre complet (titre du Pacte + phrase de résolution) sert d'ancre de début pour viser sans ambiguïté
la deuxième occurrence plutôt que la première (celle du PIDESC).

**En-têtes/pieds de page au même format à une ligne que le PIDESC** — vérifié sur le PDF réel : « Pacte
international relatif aux droits civils et politiques   NN ». Expression régulière de nettoyage identique à
celle du PIDESC, adaptée au titre du texte.

**Structure** : Préambule, puis six parties (une de plus que le PIDESC) — « Première partie » : droit des
peuples à disposer d'eux-mêmes (article premier) ; « Deuxième partie » : obligations générales des États
(articles 2-5) ; « Troisième partie » : droits substantiels — vie, intégrité physique, liberté, procès
équitable, vie privée, expression, réunion, famille, participation politique (articles 6-27, la plus longue) ;
« Quatrième partie » : création et fonctionnement du Comité des droits de l'homme (articles 28-45) ; «
Cinquième partie » : clauses d'interprétation (articles 46-47) ; « Sixième partie » : clauses finales (articles
48-53).

**Deux protocoles facultatifs volontairement exclus du périmètre** : le premier Protocole facultatif (1966,
mécanisme de plaintes individuelles) et le Deuxième Protocole facultatif (1989, abolition de la peine de mort)
suivent immédiatement le Pacte dans le même PDF — le premier sert d'ancre de fin — mais ne sont pas eux-mêmes
structurés ici, seul le Pacte (53 articles) l'est, conformément au périmètre du lot fixé dans
`references/inventaire.md` (même choix que pour le Protocole de 2008 du PIDESC, §1.33). Documenté dans
`meta.extraction_warnings` plutôt que silencieusement omis.

**Résultat obtenu dès la première exécution du script**, sans anomalie à documenter : 53 articles, zéro trou,
zéro doublon. Relecture manuelle de plusieurs articles répartis sur les six parties (premier, 6, 19, 25, 40,
53) : contenu propre, aucune fuite d'en-tête/pied de page.

### §1.35 — CEDEF, Convention sur l'élimination de toutes les formes de discrimination à l'égard des femmes (ONU, 1979) : cinquième texte du lot « droits humains »

**Cinquième texte du lot « droits humains »**, extrait de la même compilation du HCDH que la CIDE (§1.31), la
CERD (§1.32), le PIDESC (§1.33) et le PIDCP (§1.34), sans retéléchargement. Ratifiée par le Togo en 1983.

**Pas d'ambiguïté d'ancre cette fois** : contrairement au PIDESC/PIDCP, la phrase de résolution de la CEDEF
(« résolution 34/180 du 18 décembre 1979 ») est unique dans le document — `str.index()` sur cette seule phrase
suffirait, mais le bloc-titre complet est utilisé par cohérence avec les scripts précédents.

**En-têtes/pieds de page au format à deux lignes, comme la CIDE et la CERD** (et non à une ligne comme le
PIDESC/PIDCP) — vérifié sur le PDF réel : titre courant coupé en « Convention sur l'élimination de toutes les
formes » / numéro de page / « de discrimination à l'égard des femmes ». Expression régulière de nettoyage à
trois alternatives, adaptée en conséquence.

**Structure** : Préambule, puis six parties (comme le PIDCP) — « Première partie » : définition de la
discrimination et obligations générales des États (articles premier-6, dont la traite des femmes) ; «
Deuxième partie » : vie politique et publique, nationalité (articles 7-9) ; « Troisième partie » : éducation,
emploi, santé, vie économique et sociale, femmes rurales (articles 10-14) ; « Quatrième partie » : égalité
devant la loi, mariage et vie familiale (articles 15-16) ; « Cinquième partie » : création et fonctionnement du
Comité pour l'élimination de la discrimination à l'égard des femmes (articles 17-22) ; « Sixième partie » :
clauses finales (articles 23-30).

**Protocole facultatif de 1999 volontairement exclu du périmètre** : ce texte (mécanisme de plaintes
individuelles) suit immédiatement la Convention dans le même PDF et sert d'ancre de fin, mais n'est pas
lui-même structuré ici — seule la Convention (30 articles) l'est, conformément au périmètre du lot fixé dans
`references/inventaire.md` (même choix que pour les protocoles du PIDESC §1.33 et du PIDCP §1.34). Documenté
dans `meta.extraction_warnings` plutôt que silencieusement omis.

**Résultat obtenu dès la première exécution du script**, sans anomalie à documenter : 30 articles, zéro trou,
zéro doublon. Relecture manuelle de plusieurs articles répartis sur les six parties (premier, 16, 30) : contenu
propre, aucune fuite d'en-tête/pied de page.

### §1.36 — CAT, Convention contre la torture et autres peines ou traitements cruels, inhumains ou dégradants (ONU, 1984) : sixième texte du lot « droits humains »

**Sixième texte du lot « droits humains »**, extrait de la même compilation du HCDH que la CIDE (§1.31), la
CERD (§1.32), le PIDESC (§1.33), le PIDCP (§1.34) et la CEDEF (§1.35), sans retéléchargement. Ratifiée par le
Togo en 1987.

**Pas d'ambiguïté d'ancre** : la phrase de résolution de la CAT (« résolution 39/46 du 10 décembre 1984 ») est
unique dans le document.

**En-têtes/pieds de page au format à une ligne, comme le PIDESC/PIDCP** — vérifié sur le PDF réel : « Convention
contre la torture et autres peines ou traitements   NN ».

**Structure** : Préambule, puis trois parties — « Première partie » : définition de la torture et obligations
de fond (interdiction absolue, non-refoulement, compétence universelle, formation, réparation, articles
premier-16) ; « Deuxième partie » : création et fonctionnement du Comité contre la torture, y compris le
mécanisme de plainte interétatique et individuelle (articles 17-24) ; « Troisième partie » : clauses finales
(articles 25-33).

**Protocole facultatif de 2002 volontairement exclu du périmètre** : ce texte (mécanisme de visites de lieux de
détention, Sous-comité de la prévention) suit immédiatement la Convention dans le même PDF et sert d'ancre de
fin, mais n'est pas lui-même structuré ici — seule la Convention (33 articles) l'est, conformément au périmètre
du lot fixé dans `references/inventaire.md` (même choix que pour les protocoles du PIDESC §1.33, du PIDCP §1.34
et de la CEDEF §1.35). Documenté dans `meta.extraction_warnings` plutôt que silencieusement omis.

**Résultat obtenu dès la première exécution du script**, sans anomalie à documenter : 33 articles, zéro trou,
zéro doublon. Relecture manuelle de plusieurs articles répartis sur les trois parties (premier, 16, 33) :
contenu propre, aucune fuite d'en-tête/pied de page.

### §1.37 — CRPD, Convention relative aux droits des personnes handicapées (ONU, 2006) : septième et dernier texte du lot « droits humains »

**Septième et dernier texte du lot « droits humains »**, extrait de la même compilation du HCDH que la CIDE
(§1.31), la CERD (§1.32), le PIDESC (§1.33), le PIDCP (§1.34), la CEDEF (§1.35) et la CAT (§1.36), sans
retéléchargement. Ratifiée par le Togo en 2011. Avec ce texte, les sept conventions mères du lot sont
désormais toutes intégrées.

**Ambiguïté d'ancre analogue au PIDESC/PIDCP** : la phrase de résolution de la CRPD (« résolution 61/106 du
13 décembre 2006 ») apparaît deux fois dans le document — pour la Convention elle-même, puis pour son propre
Protocole facultatif qui la suit immédiatement et a été adopté par la même résolution le même jour. Le
bloc-titre complet de la Convention (sans le mot « Protocole ») sert d'ancre de début pour viser sans
ambiguïté la première occurrence.

**Particularité propre à ce texte, jamais rencontrée dans les six précédents** : chaque article de la CRPD
porte un titre descriptif d'une ou deux lignes entre le numéro d'article et le texte numéroté (ex. « Article 9
— Accessibilité », « Article 15 — Droit de ne pas être soumis à la torture... »), vérifié systématiquement sur
le PDF réel plutôt que supposé par analogie avec les textes précédents (aucun desquels n'a cette
caractéristique). Ce titre est conservé tel quel au début du champ `content`, jamais omis ni déplacé dans un
champ séparé — fidélité au texte officiel plutôt qu'une structure JSON plus commode mais inventée.

**En-têtes/pieds de page au format à une ligne, comme le PIDESC/PIDCP/CAT** — vérifié sur le PDF réel.

**Structure** : Préambule, puis 50 articles qui se suivent directement sans parties numérotées (vérifié
indépendamment sur ce texte, jamais supposé par analogie avec la CAT qui n'en a pas non plus mais pour une
raison distincte — chaque texte du lot a été vérifié séparément : CIDE/CERD 3 parties, PIDESC 5, PIDCP/CEDEF
6, CAT 3, CRPD aucune).

**Protocole facultatif de 2006 volontairement exclu du périmètre** : ce texte (mécanisme de plaintes
individuelles), adopté le même jour que la Convention elle-même, suit immédiatement cette dernière dans le
même PDF et sert d'ancre de fin, mais n'est pas lui-même structuré ici — seule la Convention (50 articles)
l'est, conformément au périmètre du lot fixé dans `references/inventaire.md` (même choix que pour les
protocoles du PIDESC §1.33, du PIDCP §1.34, de la CEDEF §1.35 et de la CAT §1.36). Documenté dans
`meta.extraction_warnings` plutôt que silencieusement omis.

**Résultat obtenu dès la première exécution du script**, sans anomalie à documenter : 50 articles, zéro trou,
zéro doublon. Relecture manuelle de plusieurs articles (premier, 9, 15, 50) : titres d'article correctement
conservés en tête de chaque `content`, aucune fuite d'en-tête/pied de page.

**Avec ce texte, le lot « droits humains » de la Priorité 2 est intégralement terminé** : CIDE (§1.31), CERD
(§1.32), PIDESC (§1.33), PIDCP (§1.34), CEDEF (§1.35), CAT (§1.36) et CRPD (§1.37), soit 276 articles au total
extraits de la même compilation HCDH, zéro trou, zéro doublon sur l'ensemble des sept textes.

### §1.38 — Charte de Banjul, Charte africaine des droits de l'homme et des peuples (Union africaine, 1981) : premier texte du lot « droits humains — Union africaine »

**Premier texte d'un nouveau lot**, qui prolonge le lot ONU (§1.31 à §1.37) avec les instruments régionaux
africains des droits de l'homme ratifiés par le Togo : la Charte africaine des droits de l'homme et des
peuples, dite « Charte de Banjul » (adoptée à Nairobi le 27 juin 1981, ratifiée par le Togo le 5 novembre 1982,
instrument déposé le 22 novembre 1982).

**Changement de source par rapport au PDF officiel de l'Union africaine** : le PDF publié sur `au.int` pour ce
texte n'est qu'un scan dactylographié sans aucune couche de texte exploitable — vérifié directement
(`pdftotext` n'en extrait rien), puis confirmé par un test OCR (`tesseract`) sur plusieurs pages, dont le
résultat était trop dégradé pour servir de base fiable à une transcription article par article (ex. en-tête
courant lu « QREAUTATION DE ATRICAN UNY ORGANISATION DE CÜMATE AFRICAINE », numéros d'article scindés ou
disparus). Plutôt que de forcer une retranscription manuelle longue et risquée à partir de ce scan dégradé, la
source retenue est le **Recueil des Traités des Nations Unies** (UNTS, volume 1520, enregistrement I-26363) —
l'enregistrement officiel de la Charte par l'OUA auprès de l'ONU le 28 décembre 1988, qui contient le texte
français authentique intégral et dispose d'une véritable couche de texte, nettement plus propre. Ce choix reste
dans l'esprit de `docs/CONTRIBUTING.md` (source officielle vérifiable) : il ne s'agit pas d'une republication
tierce comme droit-afrique.com, mais de l'enregistrement officiel du traité par l'ONU elle-même. PDF enregistré
dans `references/charte_africaine_banjul_untreaty_vol1520.pdf` (le scan AU initialement téléchargé a été
supprimé après ce constat).

**Qualité de cette source vérifiée manuellement, pas supposée** : plusieurs pages réparties dans tout le
document (préambule, articles 31-38, 60-64) ont été rendues en image et comparées mot à mot au texte extrait
par `pdftotext` — zéro écart constaté sur ces échantillons, confirmant une couche de texte fiable.

**Particularité importante de ce volume du Recueil des Traités, absente des sept textes ONU déjà intégrés** :
la couche de texte coupe très souvent un mot en fin de ligne **sans aucun trait d'union visible**, y compris
quand le document imprimé lui-même n'en affiche pas (vérifié sur l'image de plusieurs pages, ex. « une
Commission Afri » / « caine » p. 274 du volume — le document officiel lui-même ne met pas de tiret à cet
endroit). Recollés en deux temps, documentés dans le script et dans `meta.extraction_warnings` :
1. Détection automatique par dictionnaire français (`pyspellchecker`) : à chaque frontière de ligne, si le
   premier fragment n'est pas un mot complet mais que la concaténation des deux fragments en est un, recollage
   sans espace — jamais sur une coupure normale entre deux mots complets (ex. « l'Unité » / « Africaine »,
   tous deux des mots complets, qui reste bien séparée par une espace).
2. Une douzaine de coupures où cette détection automatique échoue parce que le premier fragment est, par pure
   coïncidence, lui-même un mot français complet et courant (« amende », « uni », « con », « peu », « pré »,
   « va », etc.) — chacune vérifiée manuellement contre le sens de la phrase (« L'amende ment doit être
   approuvé » n'a aucun sens ; « les peuples con tinuent à lutter » non plus) et corrigée explicitement, jamais
   par simple ressemblance. Le document entier a été repassé une seconde fois après l'étape automatique pour
   confirmer qu'aucune autre coupure de ce type ne subsistait.

**Anomalie du document source lui-même, conservée telle quelle** : le préambule contient la coquille
« Gouvernment » (sans « e ») à la place de « Gouvernement » — confirmée en comparant directement avec l'image
de la page imprimée, où la coupure de mot en fin de ligne « Gou-vernment » est bien celle du document officiel
du Recueil des Traités, pas une erreur d'OCR introduite lors de la numérisation.

**Anomalie éditoriale conservée telle quelle** : l'Article 23 contient, entre crochets dans le texte imprimé du
Recueil des Traités lui-même (vérifié sur l'image de la page, pas un artefact d'OCR), l'insertion
« [gérera les] » (« ... est réaffirmé par celle de l'Organisation de l'Unité Africaine [gérera les] rapports
entre les Etats »), probablement une correction ou précision apportée par l'éditeur du Recueil sur un mot
absent ou peu lisible du texte original soumis par l'OUA. Reproduite telle quelle, jamais corrigée ni
reformulée.

**Notes de bas de page bibliographiques de l'éditeur retirées** (elles ne font pas partie du texte légal de la
Charte elle-même) : la longue note sur les dates de ratification/adhésion de tous les États membres attachée au
titre de la Charte, le renvoi au volume 479 pour la Charte de l'OUA, le renvoi aux Documents officiels de
l'Assemblée générale dans le préambule, et le renvoi au volume 1000 à l'Article 43. Dans un cas (la note sur les
ratifications), la suppression de la note tombait exactement au milieu d'un mot coupé du préambule
(« condi-/tions ») — recollé correctement malgré les lignes vides laissées par la suppression de la note et de
l'en-tête/pied de page intercalés.

**Hiérarchie Partie > Chapitre**, plus profonde que les sept textes ONU déjà intégrés (qui n'ont que des
parties) : Première partie (droits et devoirs, avec 2 chapitres), Deuxième partie (mesures de sauvegarde, avec
4 chapitres organisant la Commission africaine des droits de l'homme et des peuples), Troisième partie
(dispositions diverses). Les trois parties sont les sections de ce fichier (comme pour les textes ONU) ; le
titre de chaque chapitre est conservé tel quel, entre crochets, au début du `content` du premier article de ce
chapitre uniquement — jamais omis, jamais dupliqué sur chaque article du chapitre.

**Colophon retiré du corps des articles** : la formule de clôture (« ADOPTÉE par la dix-huitième Conférence des
Chefs d'Etat et de Gouvernement juin 1981 Nairobi (KENYA). ») suit immédiatement l'Article 68 dans le document
sans ligne de séparation — retirée du corps avant le découpage en articles (déjà reprise dans
`meta.version_note`) pour ne pas apparaître comme la fin du contenu de l'Article 68.

**Togo ratificateur, vérifié indépendamment par trois sources concordantes** : la liste officielle de l'Union
africaine (signature 26/02/1982, ratification 05/11/1982, dépôt 22/11/1982), un rapport étatique à la
Commission africaine des droits de l'homme et des peuples, et les observations finales de cette même Commission.

**Résultat obtenu après correction des coupures sans trait d'union** : 68 articles, zéro trou, zéro doublon.
Relecture manuelle étendue sur plusieurs pages réparties dans tout le document (préambule, Articles premier, 9,
22-26, 30, 31-44, 56, 60, 68) par comparaison directe avec les images rendues du PDF.

### §1.39 — Protocole de Maputo, droits des femmes en Afrique (Union africaine, 2003) : deuxième texte du lot « droits humains — Union africaine »

**Deuxième texte du lot**, après la Charte de Banjul (§1.38) : le Protocole à la Charte africaine des droits de
l'homme et des peuples relatif aux droits des femmes en Afrique (« Protocole de Maputo »), adopté à Maputo le
11 juillet 2003, ratifié par le Togo le 12 octobre 2005 (instrument déposé le 26 octobre 2005 — la 15e
ratification, celle qui a déclenché l'entrée en vigueur du Protocole le 25 novembre 2005). Ratification
vérifiée par deux sources indépendantes concordantes (le traceur de ratifications de l'université de Pretoria,
et un article d'Amnesty International de 2005 décrivant le Togo comme « le quinzième État à ratifier le
Protocole »).

**Source directement exploitable, contrairement à la Charte de Banjul** : le PDF officiel de l'Union africaine
pour ce texte (`au.int/sites/default/files/documents/30920-doc-protocole_french.pdf`) est un document natif
Microsoft Word exporté en PDF (Producer « Acrobat PDFWriter 5.0 for Windows NT », vérifié par `pdfinfo` — pas
un scan), avec une couche de texte fiable dès l'extraction. Vérifié systématiquement par le même test
automatique au dictionnaire français que pour la Charte de Banjul (recherche de mots coupés en fin de ligne
sans trait d'union) : zéro occurrence sur l'ensemble du document — contrairement à la Charte de Banjul, aucune
dé-césure n'a été nécessaire ici.

**Deux coquilles de typographie du document officiel lui-même, conservées telles quelles et non corrigées**
(vérifiées en comparant directement avec l'image des pages du PDF, où ces espaces sont bien présents dans le
document original et ne sont donc pas un artefact de `pdftotext`) : le titre introductif s'intitule « LES
ETATS  AU P RESENT PROTOCOLE : » (espace erroné au milieu de « PRESENT ») ; à l'Article 8 alinéa e), « une
repré sentation équitable femmes dans les institutions judiciaires » porte le même type d'espace erroné au
milieu de « représentation », et la phrase elle-même omet apparemment un mot (« équitable [des] femmes ») —
anomalie de rédaction du texte source lui-même, jamais complétée ni reformulée.

**Comme la CRPD (§1.37)**, chaque article porte un titre descriptif d'une ligne entre le numéro d'article et le
texte numéroté (ex. « Article 8 — Accès à la justice et l'égale protection devant la loi ») — vérifié
systématiquement sur le PDF réel, conservé tel quel au début du champ `content`.

**Structure la plus simple des deux textes du lot Union africaine à ce jour** : Préambule, puis 32 articles qui
se suivent directement sans parties ni chapitres numérotés (vérifié sur le document réel). Pas d'en-tête/pied
de page textuel répété comme dans la Charte de Banjul — seulement un numéro de page centré par page, retiré par
une regex simple (`^\s*\d+\s*$`).

**Colophon retiré du corps des articles** : la formule de clôture (« Adopté par la 2ème session ordinaire de la
Conférence de l'Union, Maputo, le 11 juillet 2003 ») suit immédiatement l'Article 32 sans ligne de séparation —
retirée du corps avant le découpage en articles (déjà reprise dans `meta.version_note`).

**Résultat obtenu dès la première exécution du script**, sans anomalie structurelle à documenter : 32 articles,
zéro trou, zéro doublon. Relecture manuelle de plusieurs articles (premier, 3, 8, 14, 32) par comparaison
directe avec les images rendues du PDF, y compris les deux pages contenant les coquilles de typographie
ci-dessus, confirmées comme faisant partie du document officiel.

### §1.40 — CADBE, Charte africaine des droits et du bien-être de l'enfant (Union africaine, 1990) : troisième et dernier texte du lot « droits humains — Union africaine »

**Troisième et dernier texte du lot**, après la Charte de Banjul (§1.38) et le Protocole de Maputo (§1.39) : la
Charte africaine des droits et du bien-être de l'enfant (« CADBE »), adoptée par la 26e Conférence des chefs
d'Etat et de gouvernement de l'OUA à Addis-Abeba le 11 juillet 1990 (référence OUA CAB/LEG/153/Rev.2), entrée
en vigueur le 29 novembre 1999. Ratifiée par le Togo le 5 mai 1998 (signature 27/02/1992, dépôt 18/05/1998) —
vérifié par deux sources indépendantes concordantes (le rapport initial du gouvernement togolais au Comité
africain d'experts, 2010, et une liste tierce de ratifications).

**Anomalie majeure découverte dans la première source repérée, et changement de source en cours de travail** :
le premier PDF officiel de l'Union africaine trouvé pour ce texte
(`au.int/sites/default/files/documents/30918-doc-acrwc-fr_0.pdf`, document natif Word de 2003) s'est révélé
contenir une duplication complète et non documentée des Articles 26 à 48 : après la fin normale de la Charte
(Article 48 suivi de la formule d'adoption), le document entier recommence à l'Article 26 et va à nouveau
jusqu'à l'Article 48, avec cette fois une numérotation des alinéas différente et CONTINUE (ex. l'Article 26 a
ses 6 alinéas numérotés 1-2-3 dans le premier passage et 4-5-6 dans le second). Une comparaison ligne à ligne
des deux passages a montré que ce n'est pas un doublon identique : plusieurs phrases diffèrent réellement
(ex. une mention de saisine par les Nations unies présente dans un passage et absente de l'autre). Une
vérification visuelle des pages 16, 26 et 27 du PDF a confirmé que cette duplication figure bel et bien dans
le fichier officiel lui-même, et n'est pas un artefact de `pdftotext`. Face à cette anomalie majeure et à
l'impossibilité de déterminer avec certitude quel passage fait foi, ce PDF a été écarté (application directe
de la règle du skill `corpus-contributor` : un écart massif et inexpliqué impose de s'arrêter plutôt que de
choisir silencieusement la moins mauvaise moitié d'un document).

**Source de remplacement, trouvée sur le site officiel de l'Union africaine lui-même** (pas une republication
tierce) : une seconde édition du même texte, publiée par l'UA en 2016 (production Adobe InDesign, PDF propre,
balisé, 25 pages) —
`au.int/sites/default/files/pages/32903-file-african_charter_on_the_rights_welfare_of_the_child_french.pdf`.
Vérifiée systématiquement par le même test au dictionnaire français que pour la Charte de Banjul et le
Protocole de Maputo (recherche de mots coupés en fin de ligne sans trait d'union) : zéro occurrence sur
l'ensemble du document, et chacun des 48 articles n'apparaît qu'une seule fois, dans l'ordre, sans aucune
divergence de contenu détectée entre un éventuel double passage (il n'y en a pas).

**Contenu supplémentaire que cette édition de 2016 inclut, et que l'ancien PDF de 2003 n'avait pas** : à la
suite de l'Article 48, le texte de l'amendement officiel de l'Article 37(1) (portant la durée du mandat des
membres du Comité africain d'experts de 2 ans renouvelable une fois à 5 ans renouvelable une fois), adopté par
décision Assembly/AU/Dec.548(XXIV) de la Conférence des chefs d'Etat et de gouvernement de l'Union africaine.
Ce texte est rattaché au contenu de l'Article 37 lui-même (plutôt que perdu ou mis dans un champ séparé),
clairement délimité par la mention « [Amendement officiel ultérieur...] ». L'appel de note de bas de page
isolé (le chiffre « 1 ») que le texte original de l'Article 37 porte pour renvoyer à cet amendement est retiré
du corps de l'article (même traitement que l'appel de note isolé de la Charte de Banjul, §1.38), puisque le
texte qu'il appelle est déjà repris intégralement et explicitement ailleurs dans le même article.

**Hiérarchie Quatre parties / Chapitres**, structure différente des trois parties de la Charte de Banjul
(§1.38) et de la structure plate du Protocole de Maputo (§1.39) : Première partie (droits et devoirs, avec 1
chapitre), Deuxième partie (création du Comité, chapitre 2), Troisième partie (mandat et procédure du Comité,
chapitre 3), Quatrième partie (dispositions diverses, chapitre 4). Chaque partie et chapitre rencontré est
préfixé entre crochets au début du contenu du premier article qui le suit, jamais dupliqué sur les articles
suivants du même chapitre, jamais isolé dans un niveau de nesting séparé (le schéma JSON de ce projet reste
plat : `sections[].articles[]`, comme pour la Charte de Banjul).

**Deux anomalies mineures du document officiel lui-même, conservées telles quelles** : l'Article 36 n'a, dans
le texte officiel, aucun titre entre le numéro d'article et le texte (contrairement à tous les autres
articles) — vérifié sur le PDF réel, jamais inventé de titre ; la coquille « la présence Charte » (au lieu de
« la présente Charte ») apparaît deux fois (Articles 16 et 22), conservée sans correction.

**Résultat obtenu dans l'édition retenue** : 48 articles, zéro trou, zéro doublon, zéro fragment de mot
détecté par le test au dictionnaire français. Relecture manuelle étendue sur plusieurs pages (couverture,
Articles 16, 17, 36, 37, 42, 48, et la page de colophon finale) par comparaison directe avec les images
rendues du PDF retenu.

### §1.41 — OAPI, Accord de Bangui, texte de base (révision 2015) : premier texte du lot « OAPI — propriété intellectuelle »

**Premier texte d'un nouveau lot thématique**, après la clôture complète du lot « droits humains — Union
africaine » (§1.38-§1.40) : l'Accord de Bangui instituant une Organisation Africaine de la Propriété
Intellectuelle (« OAPI »), dans sa révision du 14 décembre 2015 (Acte signé à Bamako, Mali), entrée en vigueur
le 14 novembre 2020. Le Togo est un Etat membre fondateur de l'OAPI (nommément cité dans le Préambule,
« Le Gouvernement de la République Togolaise ») : l'Accord de Bangui initial (2 mars 1977) est entré en
vigueur pour le Togo le 8 février 1982 (vérifié sur la page des parties contractantes de WIPO Lex) ; la
révision de 1999 a été ratifiée par le Togo via la Loi n° 2001-013 du 29 novembre 2001.

**Portée de cette entrée : le texte de base uniquement, pas les 10 Annexes techniques.** L'Accord de Bangui
se compose d'un texte de base (48 articles, l'objet de cette entrée) et de 10 Annexes techniques qui en font
juridiquement partie intégrante (Art.6 : « Les Annexes au présent Accord en font partie intégrante. ») :
Annexe I (brevets d'invention), II (modèles d'utilité), III (marques de produits ou de services), IV (dessins
et modèles industriels), V (noms commerciaux), VI (indications géographiques), VII (propriété littéraire et
artistique / droit d'auteur), VIII (concurrence déloyale), IX (schémas de configuration de circuits intégrés),
X (obtentions végétales). Chaque Annexe constitue à elle seule un mini-code pouvant dépasser 80 articles
(ex. l'Annexe I en compte 80, l'Annexe VII en compte 86) : exactement comme chaque Acte uniforme OHADA a été
traité comme une entrée distincte du corpus, chaque Annexe de l'OAPI sera traitée comme sa propre entrée dans
une session future (voir `references/inventaire.md` pour le suivi détaillé). Ne pas confondre l'absence
temporaire des Annexes avec un texte incomplet : le texte de base lui-même est intégralement couvert,
48 articles sur 48, zéro trou, zéro doublon.

**Changement de source après échec du téléchargement officiel WIPO Lex** : le PDF officiel signé disponible
sur la fiche WIPO Lex de l'Accord de Bangui
(`wipolex-res.wipo.int/edocs/lexdocs/laws/fr/oapi/oapi004fr.pdf?...&Signature=...&Key-Pair-Id=...`) a retourné
une erreur HTTP 403 (accès refusé par CloudFront, `x-cache: LambdaGeneratedResponse`) lors d'un téléchargement
direct depuis cet environnement — probablement un blocage lié à l'absence de contexte de navigateur ou à
l'user-agent/IP de la requête. Plutôt que d'abandonner le texte, une republication documentée a été utilisée à
la place : le PDF source est celui de droit-afrique.com (mention explicite « www.droit-afrique.com » en
en-tête de chaque page), republié par le ministère de la Justice des Comores
(`justice.gouv.km/wp-content/uploads/2025/03/oapi-accord-bangui-revise-2015.pdf`) — une source de
republication documentée et vérifiable, acceptée par ce projet à défaut du PDF officiel directement
accessible (voir le skill `corpus-contributor`). Document natif Word→PDF (Producer « Adobe PDF Library
20.4.68 », Creator « Acrobat PDFMaker 20 pour Word » — vérifié via `pdfinfo`, pas un scan), 189 pages pour
l'ensemble Accord + 10 Annexes.

**Mise en page du PDF et méthode d'extraction** : une seule colonne, texte natif, `pdftotext -layout` suffit.
En-tête et pied de page répétés sur chacune des 189 pages (« Accord de Bangui révisé 2015 <n> » et
« www.droit-afrique.com ... OAPI »), supprimés par une expression régulière dédiée. Les articles suivent un
format homogène `Art.N.- Titre` (vérifié de `Art.1.-` à `Art.48.-`). Le texte de base se termine proprement
par la formule d'adoption (« Fait à Bamako, le 14 décembre 2015... ») immédiatement suivie du début de
l'Annexe 1 — frontière nette, confirmée par relecture visuelle de la page de transition (page 19 du PDF).

**Hiérarchie à deux niveaux, Titre puis Section** (vérifiée sur le document réel, différente du système Partie/
Chapitre de la CADBE, §1.40) : 5 Titres, eux-mêmes subdivisés en Sections pour certains d'entre eux seulement
(Titre 1 : 3 sections ; Titre 2 : 2 sections ; Titre 3 : 3 sections ; Titre 4 : aucune section ; Titre 5 :
2 sections). Chaque Titre et/ou Section rencontré est préfixé entre crochets au début du contenu du premier
article qui le suit (ex. l'Article 21 ouvre à la fois le Titre 2 et sa première Section, et porte donc
`[TITRE 2 : ...] [Section 1 : ...]`), jamais dupliqué sur les articles suivants du même niveau. Un bug de
première implémentation a été détecté et corrigé pendant le développement du script : la prise en compte de
l'en-tête courant (Titre/Section) se faisait à la clôture de chaque article plutôt qu'à son ouverture, ce qui
faisait leaker l'en-tête de la Section SUIVANTE sur l'article précédent lorsque cette section commençait
immédiatement après la fin du contenu de l'article en cours (ex. l'Article 1 récupérait à tort à la fois
« Section 1 » et « Section 2 »). Corrigé en capturant l'en-tête courant au moment où un nouvel article
commence, et non au moment où le précédent se termine — vérifié article par article sur l'ensemble des
transitions Titre/Section du document (Articles 1, 2, 8, 21, 23, 25, 26, 31, 32, 35, 37, 43, 46).

**Deux rejointures explicites de mots coupés en fin de ligne**, avec trait d'union visible dans le texte
source lui-même (pas une anomalie de `pdftotext`, juste un retour à la ligne normal du traitement de texte) :
« micro-organismes » (Préambule) et « ci-dessus » (Article 7), rejointes automatiquement par une expression
régulière dédiée.

**Résultat obtenu** : 48 articles sur 48 attendus, zéro trou, zéro doublon. Un test au dictionnaire français
(recherche de fragments de mots issus d'une coupure non rejointe) a d'abord signalé 4 candidats, tous
confirmés faux positifs après inspection manuelle : trois provenaient de limites du tokenizer du test lui-même
(la ligature « œ » de « mœurs », hors de la plage Unicode testée ; les puces de liste « a) b) c) d) » de
l'Article 27 scindant artificiellement le texte), pas d'une anomalie réelle du contenu extrait — vérifié en
relisant le JSON final directement, qui contient bien « mœurs » et « a) ... b) ... c) ... d) » intacts.
Relecture manuelle par comparaison directe avec les images rendues du PDF source sur la page de couverture
(Préambule, présence du Togo), la page de transition texte de base / Annexe 1 (page 19), et plusieurs articles
intermédiaires.

### §1.42 — OAPI, Annexe I : Des brevets d'invention (révision 2015) : deuxième texte du lot « OAPI — propriété intellectuelle »

**Première des 10 Annexes techniques annoncées comme restant à faire en §1.41.** Même PDF source que le texte
de base (republication droit-afrique.com, mirroir justice.gouv.km, SHA-256 déjà enregistré dans
`references/README.md`) : l'Annexe I est une subdivision du même document (189 pages, Accord + 10 Annexes),
entre les marqueurs « Annexe 1 - Des brevets d'invention » et « Annexe 2 - Des modèles d'utilité ». Aucun
nouveau téléchargement, aucune nouvelle empreinte SHA-256 à calculer.

**Numérotation d'articles propre à l'Annexe**, indépendante du texte de base et des autres Annexes : chacune
des 10 Annexes de l'Accord de Bangui redémarre sa propre numérotation à `Art.1.-` (vérifié par `grep` sur
l'extraction brute complète : exactement 11 occurrences de `^Art.1.-` dans tout le document — 1 pour le texte
de base, 10 pour les Annexes — confirmant que chaque Annexe est bien un mini-code autonome). L'Annexe I compte
80 articles (Art.1 à Art.80), extraits intégralement, zéro trou, zéro doublon.

**Hiérarchie à deux niveaux, Titre puis Section** (même système que le texte de base, §1.41) : 7 Titres, dont
les Titres 3 à 6 sont subdivisés en Sections (3 à 5 sections chacun), les Titres 1, 2 et 7 n'en ayant aucune.
Même convention de préfixage entre crochets, capturé à l'ouverture de chaque article.

**Un bug de première implémentation a été détecté et corrigé** : certains titres de Titre/Section s'étalent
sur deux lignes physiques dans la mise en page du PDF (ex. Titre 5, Section 1 : « ...pour défaut d'exploitation
et pour brevet de » / « dépendance » rejeté en début de ligne suivante par la justification du texte) — un
premier passage perdait silencieusement le second fragment, tronquant le libellé affiché (le contenu légal des
articles eux-mêmes n'était pas affecté, seulement l'étiquette de navigation). Corrigé par une fusion des lignes
de titre wrappées avant le parsing ligne-à-ligne : toute ligne reconnue comme un début de Titre/Section absorbe
les lignes suivantes tant qu'elles ne sont ni vides, ni un nouveau Titre/Section/Article — vérifié en relisant
chacun des 7 Titres et 12 Sections du JSON final, tous complets.

**Résultat obtenu** : 80 articles sur 80 attendus, zéro trou, zéro doublon — confirme l'estimation de
`references/inventaire.md` (~80 articles) exactement.

### §1.43 — OAPI, Annexe II : Des modèles d'utilité (révision 2015) : troisième texte du lot « OAPI — propriété intellectuelle »

Même méthode et même source PDF que l'Annexe I (§1.42) : extraction bornée entre les marqueurs
« Annexe 2 - Des modèles d'utilité » et « Annexe 3 - Des marques de produits ou de services » dans le même
document de 189 pages. Numérotation d'articles propre (1 à 71), indépendante des autres entrées du lot.

**Hiérarchie à deux niveaux, Titre puis Section** : 8 Titres, dont seuls les Titres 2 (3 sections) et 6
(2 sections) sont subdivisés — les Titres 1, 3, 4, 5, 7 et 8 n'en ont aucune. Même correctif de fusion des
titres de Titre/Section étalés sur deux lignes physiques du PDF qu'en §1.42, réutilisé tel quel.

**Résultat obtenu** : 71 articles sur 71 attendus, zéro trou, zéro doublon — confirme l'estimation de
`references/inventaire.md` (~71 articles) exactement. Vérifié par relecture des 8 Titres et 5 Sections dans le
JSON final, tous complets, et spot-check des Articles 1 et 71 contre le texte source.

### §1.44 — OAPI, Annexe III : Des marques de produits ou de services (révision 2015) : quatrième texte du lot « OAPI — propriété intellectuelle »

À partir de cette Annexe, le parseur est factorisé dans `tools/oapi_annexe_common.py` (identique au code qui
était dupliqué dans `build_oapi_annexe1_json.py` et `build_oapi_annexe2_json.py`) : chaque
`build_oapi_annexeN_json.py` ne fournit plus que ses marqueurs de bornage, le nombre d'articles attendu et ses
métadonnées propres. Extraction bornée entre « Annexe 3 - Des marques de produits ou de services » et
« Annexe 4 - Des dessins et modèles industriels ».

**Hiérarchie à deux niveaux, Titre puis Section** : 8 Titres, dont les Titres 6 (3 sections) et 7 (3 sections)
sont subdivisés. Deux Sections de Titres différents partagent le même libellé exact (« Des dispositions
communes », Titre 6/Section 1 et Titre 7/Section 1) — un script de vérification ad hoc utilisant le texte du
tag comme clé de dédoublonnage les avait d'abord confondues à l'affichage ; relecture directe du JSON généré
confirmant que le contenu réel (`[TITRE 7 : ...] [Section 1 : Des dispositions communes]` sur l'Art.46) est
correct — l'erreur était uniquement dans le script de contrôle, pas dans les données.

**Résultat obtenu** : 69 articles sur 69 attendus, zéro trou, zéro doublon — confirme l'estimation de
`references/inventaire.md` (~69 articles) exactement.

## 2. Pourquoi un site 100% statique (pas de backend) ?

- **Coût d'hébergement nul ou quasi nul** (hébergeurs statiques gratuits : GitHub Pages, Netlify...).
- **Pas de serveur à maintenir, pas de base de données à sécuriser** — crucial pour un projet associatif sans
  équipe technique permanente.
- **Résilience** : si le projet est repris par quelqu'un d'autre dans 3 ans, il n'y a pas de serveur à relancer
  ni de migration de base de données à faire. Juste des fichiers.

La contrepartie : pas de compte utilisateur, pas de formulaire qui écrit réellement quelque part (voir
`assets/js/contribute.js`, qui ouvre un `mailto:` en attendant mieux), et une recherche qui doit tourner dans
le navigateur (voir §4).

## 3. Le mega menu "morphing"

La navigation (`assets/partials/header.html` + logique dans `assets/js/app.js`, fonction `initMegaMenu`) répond
à un principe simple : chaque bouton de la barre de nav (`[data-menu="xxx"]`) a un panneau associé
(`.mega-panel[data-panel="xxx"]`). Au clic ou au survol, on ajoute la classe `.is-open` sur le bon panneau — le
CSS (`assets/css/main.css`, section 5) s'occupe de toute l'animation (transition d'opacité + `scaleY`, cascade
sur les lignes via `--row-index`). Il n'y a aucune librairie d'animation : tout est en CSS `transition`, ce qui
reste lisible et débuggable avec les DevTools du navigateur.

Si vous ajoutez un nouveau menu, trois choses à faire :
1. Un `<button data-menu="mon-menu">` dans `mega-nav` (header.html).
2. Un `<div class="mega-panel" data-panel="mon-menu">` avec le même contenu que les autres panneaux.
3. Rien à changer en JS : `initMegaMenu()` découvre tous les `[data-menu]` / `[data-panel]` automatiquement.

## 4. Le moteur de recherche

`assets/js/search.js` charge tous les fichiers `assets/data/*.json` listés dans la constante `sources`, les
aplatit en une liste d'articles, puis compte les occurrences de chaque mot de la requête dans chaque article
(recherche "sac de mots" simple, sans index inversé). C'est largement suffisant pour quelques centaines
d'articles. **Si le corpus grossit significativement** (plusieurs milliers d'articles), il faudra remplacer
cette fonction par :
- **Pagefind** ou **Lunr.js** : pour rester 100% statique (génèrent un index de recherche à la compilation) ;
- un vrai backend de recherche (Meilisearch, PostgreSQL full-text) si le projet évolue vers un site dynamique.

Le contrat d'interface ne changerait pas : le formulaire `#search-form` / `#search-input` /
`#search-results` dans `recherche.html` resterait identique, seule la fonction `runSearch()` serait remplacée.

## 5. Limites connues et pistes d'amélioration

- **Le Code civil** est désormais extrait intégralement (2212/2281 articles, voir §1.1 ci-dessus pour le détail
  du pipeline dédié et des quelques anomalies documentées).
- **Le Code pénal** est désormais extrait intégralement (1206 articles, voir §1.2 ci-dessus).
- **L'AUSCGIE (OHADA)** est désormais extrait intégralement (1103 articles, voir §1.3 ci-dessus).
- **Le Code des personnes et de la famille** est désormais extrait intégralement (734 articles, voir §1.4
  ci-dessus).
- **Le Code foncier et domanial** est désormais extrait intégralement (724 articles, voir §1.6 ci-dessus).
- **Le Code général des impôts + Livre des procédures fiscales** est désormais extrait intégralement
  (1197 articles — 650 CGI + 547 LPF, voir §1.7 ci-dessus pour le détail du pipeline le plus complexe du
  corpus à ce jour, et l'écart documenté avec le chiffre annoncé par LQDD).
- **Le Code de procédure pénale** est désormais extrait intégralement (562 articles, voir §1.8 ci-dessus).
- **Le Code de l'enfant** est désormais extrait intégralement (457 articles, voir §1.9 ci-dessus — premier
  texte du corpus transcrit manuellement depuis un scan plutôt qu'extrait par `pdftotext`, et écart documenté
  avec les 426 articles annoncés par LQDD).
- **Le Code de la marine marchande** est désormais extrait intégralement (539 articles, voir §1.10 ci-dessus
  — deuxième texte du corpus transcrit manuellement depuis un scan, couverture complète sans trou ni doublon,
  2 anomalies du texte source documentées, et écart documenté avec les 400 articles annoncés par LQDD).
- **L'AUSCOOP (OHADA)** est désormais extrait intégralement (397 articles, voir §1.11 ci-dessus — PDF
  typographié propre hébergé directement par FAOLEX, extraction automatique sans transcription manuelle,
  couverture complète sans trou ni doublon, aucun écart avec l'inventaire).
- **Le Code du travail togolais** est désormais extrait intégralement (378 articles, voir §1.12 ci-dessous —
  PDF typographié propre sur deux colonnes, extraction par coordonnées avec `pdfplumber` après découverte que
  l'ordre du flux PDF interne était localement inversé sur certaines pages, couverture complète sans trou ni
  doublon, 1 anomalie de numérotation source documentée).
- **Le Traité CIMA, le Code des assurances CIMA, le Code de procédure civile, l'AUPSRVE, la loi sur la
  décentralisation, l'AUDCG, le Code électoral, l'AUPCAP, le Code des douanes du Togo, l'AUS, le Code de la
  presse et de la communication, le Code de la santé publique, le Code de la route, le Code minier et sa loi
  modificative de 2003, l'AUCTMR, l'AUA, l'Acte uniforme relatif à la médiation et l'AUDCIF (OHADA)** sont
  désormais tous extraits intégralement (voir §1.13 à §1.30 ci-dessus pour le détail de chaque pipeline et des
  anomalies propres à chacun — scans OCR relus page par page, hiérarchies à 1-5 niveaux, numéros d'article
  récupérés ou documentés comme manquants selon le principe « jamais inventer »). Priorité 1 de l'inventaire
  (grands codes togolais) est désormais entièrement couverte, hors les deux textes reportés (sécurité sociale,
  justice militaire) ; les cinq Actes uniformes OHADA de la Priorité 2 sont également tous intégrés.
- **Le lot « droits humains » de la Priorité 2 est désormais intégralement terminé** : la Convention relative
  aux droits de l'enfant (CIDE, ONU 1989), la Convention sur l'élimination de la discrimination raciale (CERD,
  ONU 1965), le Pacte international relatif aux droits économiques, sociaux et culturels (PIDESC, ONU 1966),
  le Pacte international relatif aux droits civils et politiques (PIDCP, ONU 1966), la Convention sur
  l'élimination de toutes les formes de discrimination à l'égard des femmes (CEDEF, ONU 1979), la Convention
  contre la torture (CAT, ONU 1984) et la Convention relative aux droits des personnes handicapées (CRPD, ONU
  2006) sont toutes extraites intégralement (54, 25, 31, 53, 30, 33 et 50 articles, soit 276 articles au
  total, voir §1.31 à §1.37 ci-dessus), toutes issues de la même compilation officielle du HCDH
  (`references/onu_principaux_instruments_droits_homme_2014.pdf`), téléchargée une seule fois pour les sept
  textes.
- **Le lot « droits humains — Union africaine » est complet** (voir §1.38, §1.39 et §1.40 ci-dessus) : la
  Charte africaine des droits de l'homme et des peuples (« Charte de Banjul », 1981, 68 articles, source
  Recueil des Traités des Nations Unies plutôt que le scan sans couche de texte de l'Union africaine), le
  Protocole de Maputo relatif aux droits des femmes en Afrique (2003, 32 articles, PDF officiel de l'UA
  directement exploitable) et la CADBE (droits et bien-être de l'enfant, 1990, 48 articles, après abandon d'un
  premier PDF officiel de l'UA contenant une duplication massive des Articles 26-48 au profit d'une seconde
  édition officielle de l'UA, propre) sont tous les trois extraits intégralement. Voir
  `references/inventaire.md`.
  Les autres textes du corpus restent à intégrer selon la même démarche : PDF officiel dans `references/`,
  script d'extraction dédié si la mise en page diffère trop de la Constitution, puis JSON au même format dans
  `assets/data/`. Voir `references/inventaire.md` pour la feuille de route complète (227 textes recensés, triés
  par priorité).
- **La liste de sources est dupliquée à 2 endroits** (mise à jour depuis l'ajout de la CIDE, §1.31, qui a révélé
  le problème en pratique) : `assets/js/sources-data.js` (`window.DPTA_SOURCES`, lu par `/sources.html`,
  `/atelier.html`, `/espaces/etudiants.html` et par `assets/js/corpus.js`) et la constante `SOURCES` interne à
  `assets/js/legal-search-core.js` (utilisée par `/recherche.html` et `/assistant.html`, qui ne chargent pas
  `sources-data.js`). Une troisième copie existe en pratique dans `assets/partials/header.html` (chaque texte y
  a sa propre ligne de navigation, non générée). **Oubli réel constaté** : la CIDE avait été ajoutée à
  `sources-data.js` mais pas à `legal-search-core.js` — elle apparaissait dans `/sources.html` mais restait
  introuvable par la recherche, jusqu'à ce que le test local (étape 10 du workflow du skill `corpus-contributor`)
  le révèle. Pour un projet qui grandit, centraliser cette liste dans un fichier unique `assets/data/index.json`
  (lu par les trois) éviterait ce genre d'oubli silencieux.
- **L'annuaire des avocats** est un échantillon de test (5 entrées, source secondaire). Passer à la liste
  officielle du Barreau du Togo nécessitera l'accord de celui-ci.
- **Le formulaire de contribution** ouvre un `mailto:` — fonctionnel mais fragile (dépend du client mail
  installé). Voir `assets/js/contribute.js` pour les alternatives envisagées.
- **Pas de mode hors-ligne réel** (Service Worker) malgré la promesse "Hors-ligne & synchronisation" affichée
  sur certaines maquettes précédentes — à implémenter si cette fonctionnalité est confirmée comme prioritaire.
  **Partiellement couvert depuis l'ajout de l'export EPUB** (voir §1.5) : la lecture hors-ligne est possible
  via une liseuse, même si le site web lui-même ne fonctionne pas encore sans connexion.

## 6. Convention de code

- Commentaires en français (langue de l'équipe), noms de variables en anglais ou français selon le contexte
  (cohérence avec le code déjà écrit plutôt qu'une règle stricte).
- Chaque fichier JS commence par un bloc de commentaire expliquant son rôle et ses dépendances — à conserver
  pour tout nouveau fichier.
- Aucune valeur de couleur/espacement en dur dans le CSS des pages : tout passe par les variables de
  `assets/css/tokens.css`.
