# tools/corpus_parser

Outil Rust d'extraction brute et générique : un PDF de texte de loi →
un JSON plat d'articles (`articles.json`), première étape du pipeline à
deux étapes décrit dans `docs/ARCHITECTURE.md` (§1 « Vue d'ensemble »).

## Ce qu'il fait

1. Lit le PDF, calcule et affiche son empreinte SHA-256 (à comparer
   manuellement avec `references/README.md` avant toute utilisation du
   résultat — cet outil ne fait pas confiance aveuglément à un fichier).
2. Extrait le texte brut (crate `pdf-extract`).
3. Normalise les artefacts connus du corpus : puces en zone privée Unicode
   (U+F0B7/U+F020), césure typographique de fin de ligne.
4. Découpe le texte en articles à partir de motifs de numérotation
   français courants (« Article 1 », « Article premier », « Art. 12 »,
   sous-numéros à tiret « 120-1 », suffixes bis/ter/quater/quinquies) et
   suit la hiérarchie Titre/Chapitre/Section rencontrée.
5. Produit un rapport (nombre d'articles, trous/doublons de numérotation,
   articles marqués `needsReview`) — la même rigueur de vérification que
   celle déjà pratiquée à la main pour chaque texte du corpus existant.

## Ce qu'il ne fait PAS (hors périmètre assumé)

Comme détaillé dans `docs/ARCHITECTURE.md`, la très grande majorité des
31 textes déjà intégrés au corpus ont nécessité un traitement bien plus
spécifique que ce que cet outil générique peut couvrir : OCR (scans sans
couche de texte), mise en page à deux colonnes nécessitant une extraction
par coordonnées (PyMuPDF/pdfplumber), transcription manuelle intégrale,
etc. Cet outil **refuse explicitement** de produire un résultat dégradé
dans ces cas : il signale clairement pourquoi il ne peut pas traiter le
document (PDF sans texte extractible, structure PDF non supportée par la
bibliothèque d'extraction...) plutôt que de deviner ou d'inventer un
contenu. Pour ces cas, le processus réel reste, comme documenté, en
dehors de cet outil (scripts Python ad hoc, OCR, relecture manuelle).

Il ne produit pas non plus directement le format consommé par le site
(`assets/data/<texte>.json`) : cette mise en forme finale (regroupement
par section avec libellés lisibles, texte de provenance) reste du ressort
d'un script `tools/build_<texte>_json.py` par texte, à écrire séparément.

## Usage

```
cd tools/corpus_parser
cargo run --release -- ../../references/mon_nouveau_texte.pdf
# ou, pour choisir le fichier de sortie :
cargo run --release -- ../../references/mon_nouveau_texte.pdf --output articles.json
```

## Tests effectués (27/12/2026)

- Fichier réel du corpus (`references/sycebnl_2022.pdf`) : SHA-256
  vérifié identique à celui déjà enregistré dans
  `assets/data/sycebnl.json`. L'extraction de texte échoue proprement sur
  ce fichier précis (structure PDF non supportée par `pdf-extract` —
  panic interne à la bibliothèque, capturé et transformé en message
  d'erreur clair plutôt que de planter l'outil) : cohérent avec
  `docs/ARCHITECTURE.md` §1.30, qui documente ce texte comme ayant
  nécessité un traitement OCR spécifique, hors du périmètre générique de
  cet outil.
- PDF de test synthétique (texte fictif, non juridique, généré pour ce
  test uniquement) : 6 articles détectés correctement, y compris
  « Article premier » → `"1"`, un sous-numéro (`"4-1"`), un suffixe
  (`"5 bis"`), le suivi Titre/Chapitre, et la dé-césure d'un mot coupé en
  fin de ligne — reconstitué correctement en un seul mot.
