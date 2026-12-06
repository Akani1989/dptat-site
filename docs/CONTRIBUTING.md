# Contribuer

Merci de vouloir contribuer à **Droit Pour Tous Au Togo**. Ce document couvre deux types de contributions très
différents : le **contenu** (textes de loi, fiches de l'annuaire) et le **code** (le site lui-même).

## Contribuer au contenu (textes de loi, annuaire)

La règle non négociable du projet : **toute information publiée doit être rattachée à une source officielle
vérifiable**. Concrètement :

- Un nouvel article ou une correction de texte doit citer : le nom du document, sa référence officielle
  (numéro de loi, date, Journal Officiel), et si possible un lien vers le PDF original.
- Une fiche d'avocat ou de cabinet doit s'appuyer sur une source publique (site du Barreau, annuaire officiel,
  document administratif) — jamais une simple déclaration non vérifiée.
- Si une information ne peut pas être vérifiée, elle n'est **pas publiée**, ou elle est explicitement marquée
  comme non vérifiée / "à vérifier" (voir le champ `needsReview` dans les fichiers `assets/data/*.json`).

Pour soumettre : passer par le formulaire de la page `contribuer.html`, ou ouvrir une Issue / Pull Request si
vous avez accès au dépôt Git du projet.

## Contribuer au code

Pas de build step, pas de dépendances à installer pour modifier le site : voir `README.md` section 3
("Lancer le site en local"). Quelques règles pour que le projet reste maintenable par n'importe qui :

1. **Pas de framework caché.** Si une page a besoin d'interactivité, écrivez du JavaScript vanilla dans
   `assets/js/`, documenté en tête de fichier (voir les fichiers existants comme modèle).
2. **Pas de valeur de design en dur.** Les couleurs, espacements, rayons de bordure passent par les variables
   de `assets/css/tokens.css`.
3. **Commentez le "pourquoi", pas juste le "quoi".** Le code dit déjà ce qu'il fait ; les commentaires doivent
   expliquer les décisions qui ne sont pas évidentes (ex : pourquoi `fetch()` plutôt qu'un `<iframe>`, pourquoi
   deux étapes dans le pipeline de données — voir `docs/ARCHITECTURE.md`).
4. **Le parseur Rust (`tools/corpus_parser`) ne doit jamais "deviner".** Un passage ambigu du texte source doit
   être marqué `needs_review: true` plutôt qu'interprété. C'est le principe fondateur du projet, hérité de son
   tout premier prototype — ne pas y déroger pour gagner du temps.
5. **Testez avec le vrai document avant de faire confiance au parseur.** Les regex qui fonctionnent sur la
   Constitution ne fonctionnent pas forcément sur un autre texte (voir les limites connues du Code civil dans
   `docs/ARCHITECTURE.md` §5). Toujours valider sur un extrait du PDF réel, jamais sur un exemple inventé.

## Processus de revue

Toute contribution (contenu ou code) touchant aux données juridiques affichées devrait idéalement être relue
par une deuxième personne avant publication, en particulier pour vérifier l'exactitude de la source citée.
