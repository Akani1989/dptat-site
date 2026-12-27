# Serveur MCP — Droit Pour Tous Au Togo

Un serveur [MCP](https://modelcontextprotocol.io) (Model Context Protocol)
qui expose le corpus juridique togolais vérifié du projet — les mêmes
fichiers JSON que le site public — à n'importe quel assistant IA compatible
MCP (Claude Desktop, Claude Code, etc.), sous forme d'outils interrogeables
en langage naturel.

**Ce n'est pas une IA qui répond au droit togolais.** C'est une couche de
recherche sur des données réelles : chaque outil renvoie le texte officiel
exact stocké dans le corpus (avec sa source et son empreinte SHA-256),
jamais une reformulation ni une réponse inventée. C'est l'assistant qui
s'y connecte (Claude, par exemple) qui lit ces résultats et répond —
exactement comme il lirait une page du site.

Ce serveur est **optionnel et à part** du site public : le site reste
100 % statique, gratuit et sans serveur. Ce programme, lui, tourne en
local sur la machine de celui qui veut interroger le corpus depuis son
assistant IA plutôt que depuis un navigateur.

## Installation

```bash
cd tools/mcp_server
pip install -r requirements.txt
```

Testez qu'il démarre correctement (il doit afficher le nombre de textes
chargés, puis attendre — c'est normal, un serveur MCP en stdio ne sert à
rien lancé seul dans un terminal, il faut un client MCP pour lui parler) :

```bash
python3 server.py
# [dptat-mcp] 32 textes chargés depuis .../assets/data (14314 articles), 5 avocats.
# (Ctrl+C pour quitter)
```

## Connexion depuis Claude Code

```bash
claude mcp add dptat-corpus -- python3 /chemin/absolu/vers/dptat-site/tools/mcp_server/server.py
```

(Remplacez le chemin par l'emplacement réel du dépôt cloné sur votre machine.)

## Connexion depuis Claude Desktop

Éditez le fichier de configuration MCP de Claude Desktop (menu Réglages →
Développeur → Modifier la config, ou directement le fichier
`claude_desktop_config.json`) et ajoutez :

```json
{
  "mcpServers": {
    "dptat-corpus": {
      "command": "python3",
      "args": ["/chemin/absolu/vers/dptat-site/tools/mcp_server/server.py"]
    }
  }
}
```

Puis redémarrez Claude Desktop. Le serveur apparaît ensuite dans la liste
des outils disponibles (icône 🔌/outils de la conversation).

## Outils exposés

| Outil | Rôle |
|---|---|
| `lister_textes` | Liste les 31 textes de loi (32 fichiers — le Code minier et sa modification de 2003 sont deux fichiers pour un même texte), avec leur code, leur titre, leur nombre d'articles et leur empreinte SHA-256. |
| `chercher_articles` | Recherche plein texte dans tout le corpus (ou un texte précis via `code`) — renvoie les vrais articles qui correspondent, jamais un résumé. |
| `obtenir_article` | Renvoie le texte exact d'un article précis (`code` + `numero`). |
| `obtenir_texte_integral` | Renvoie un texte de loi complet, paginé par tranches d'articles (pour éviter de saturer le contexte sur les textes longs comme le Code civil). |
| `verifier_source` | Renvoie la provenance complète d'un texte : loi, Journal Officiel, empreinte SHA-256, méthode d'extraction. |
| `chercher_avocat` | Recherche dans l'annuaire des avocats référencés (ville, spécialité, nom). |

## Variable d'environnement

- `DPTAT_DATA_DIR` : pour pointer vers un autre dossier de corpus que
  `assets/data` du dépôt (utile si vous testez une nouvelle version du
  corpus avant de la fusionner). Par défaut, le serveur trouve tout seul
  le dossier `assets/data` du dépôt où il se trouve.

## Pourquoi pas directement dans le site public ?

Un serveur MCP est un programme qui tourne (en local, ou hébergé) — ce
n'est pas un fichier statique. L'intégrer au site public casserait sa
promesse principale : zéro serveur, zéro coût d'hébergement, utilisable
hors ligne. Ce dossier reste donc un outil à part, pour qui veut aller
plus loin, exactement comme `tools/corpus_parser` (le parseur Rust) est
un outil de contribution à part du site lui-même.
