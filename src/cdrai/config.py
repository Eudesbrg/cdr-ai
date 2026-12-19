"""Configuration locale de l'outil (fichier JSON dans le dossier de l'utilisateur)."""
from __future__ import annotations

import ipaddress
import json
import os
import sys
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path
from urllib.parse import urlparse

BACKENDS = {
    # nom : URL par défaut de l'API compatible OpenAI
    "ollama": "http://127.0.0.1:11434/v1",
    "llamacpp": "http://127.0.0.1:8080/v1",
}

DEFAULT_MODEL = "qwen3:30b-a3b"


def is_local_url(url: str) -> bool:
    """Vrai si l'adresse désigne ce PC (localhost, 127.0.0.1, ::1)."""
    host = urlparse(url).hostname or ""
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def app_home() -> Path:
    """Dossier de l'application : %APPDATA%\\cdr-ai sous Windows, ~/.config/cdr-ai ailleurs.

    La variable d'environnement CDRAI_HOME permet de le déplacer.
    """
    if env := os.environ.get("CDRAI_HOME"):
        return Path(env)
    if sys.platform == "win32" and (appdata := os.environ.get("APPDATA")):
        return Path(appdata) / "cdr-ai"
    return Path.home() / ".config" / "cdr-ai"


@dataclass
class LLMSettings:
    backend: str = "ollama"
    base_url: str = BACKENDS["ollama"]
    model: str = DEFAULT_MODEL
    temperature: float = 0.1
    context_tokens: int = 16384
    timeout_s: float = 300.0
    # Par sécurité, seul un serveur sur ce PC est accepté.
    allow_remote: bool = False

    def validate(self) -> None:
        if self.backend not in BACKENDS:
            raise ValueError(f"Moteur inconnu : {self.backend!r} (choix : {', '.join(BACKENDS)})")
        if not 0.0 <= self.temperature <= 2.0:
            raise ValueError("La température doit être comprise entre 0 et 2.")
        if self.context_tokens < 2048:
            raise ValueError("Le contexte doit être d'au moins 2048 jetons.")
        if self.timeout_s <= 0:
            raise ValueError("Le délai d'attente doit être positif.")
        if not self.allow_remote and not is_local_url(self.base_url):
            raise ValueError(
                f"Adresse refusée : {self.base_url}. Seul un serveur sur ce PC "
                "(localhost ou 127.0.0.1) est autorisé."
            )


@dataclass
class Config:
    llm: LLMSettings = field(default_factory=LLMSettings)

    @property
    def path(self) -> Path:
        return app_home() / "config.json"

    @classmethod
    def load(cls) -> "Config":
        path = app_home() / "config.json"
        if not path.exists():
            return cls()
        raw = json.loads(path.read_text(encoding="utf-8"))
        known = {f.name for f in fields(LLMSettings)}
        llm = LLMSettings(**{k: v for k, v in raw.get("llm", {}).items() if k in known})
        llm.validate()
        return cls(llm=llm)

    def save(self) -> Path:
        self.llm.validate()
        path = self.path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"llm": asdict(self.llm)}, indent=2, ensure_ascii=False), encoding="utf-8")
        return path
