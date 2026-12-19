# Installer le modèle local (Windows)

Le modèle tourne avec **Ollama**, qui expose une API locale sur `http://127.0.0.1:11434`.
llama.cpp (`llama-server`) est aussi pris en charge.

## 1. Installer Ollama

1. Télécharger l'installeur Windows sur https://ollama.com/download (sur un PC connecté).
2. Lancer `OllamaSetup.exe`. Ollama démarre ensuite tout seul (icône dans la barre des tâches).

## 2. Télécharger le modèle

```powershell
ollama pull qwen3:30b-a3b   # modèle conseillé (MoE, environ 19 Go)
ollama pull qwen3:8b        # solution de secours plus légère (environ 5 Go)
```

### PC sans Internet

Télécharger les modèles sur un PC connecté, puis copier le dossier
`%USERPROFILE%\.ollama\models` vers le même emplacement sur le PC d'enquête.

## 3. Vérifier

```powershell
cdrai llm status
cdrai llm test
```

`cdrai llm test` vérifie que le modèle répond en français et sait appeler un outil.
C'est le minimum pour la suite. Le choix définitif du modèle se fera avec le banc
d'évaluation (H5).

## Conseils pour le ThinkPad P15v (32 Go de RAM, T1200 4 Go)

- Fermer le navigateur et les applications lourdes avant d'utiliser le modèle de 30B.
- Si les réponses dépassent le délai, augmenter le délai (`cdrai llm config --timeout 600`)
  ou passer au modèle de secours (`cdrai llm config --model qwen3:8b`).
- Réduire le contexte (`--context 8192`) diminue la mémoire utilisée.
