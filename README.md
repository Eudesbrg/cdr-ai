# CDR AI

Outil personnel, 100 % hors ligne, d'analyse de fichiers CDR pour les enquêtes :
gestion des cas, import des CDR, analyses, assistant IA local et rapport Word.

Les fonctionnalités sont développées une par une, après validation, dans l'ordre
de la liste des fonctionnalités du projet.

## État

| ID | Fonctionnalité | État |
| --- | --- | --- |
| D1 | Serveur LLM local | en revue |

## Installation (développement)

Python 3.11 ou plus récent.

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
pytest
```

## Serveur LLM local (D1)

Voir [docs/installation-llm.md](docs/installation-llm.md) pour installer Ollama et le modèle.

```powershell
cdrai llm config                       # afficher la configuration
cdrai llm config --model qwen3:30b-a3b # choisir le modèle
cdrai llm status                       # serveur joignable ? modèle installé ?
cdrai llm test                         # réponse simple + appel d'outil, avec durées
```

La configuration est stockée dans `%APPDATA%\cdr-ai\config.json`
(`CDRAI_HOME` permet de changer ce dossier).

## Règles de sécurité

- Le client LLM refuse toute adresse qui n'est pas sur ce PC (`localhost`, `127.0.0.1`, `::1`).
- Il ignore les proxys système.
- Aucune donnée d'enquête n'est versionnée : `cases/`, `data/`, `*.csv`, `*.zip`, `*.docx` sont exclus par `.gitignore`.
