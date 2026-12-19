"""Client du serveur LLM local (Ollama ou llama.cpp, API compatible OpenAI).

Le client refuse toute adresse qui n'est pas sur ce PC, sauf si allow_remote est activé :
les données d'enquête ne doivent jamais quitter la machine.
"""
from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from typing import Any

import httpx

from cdrai.config import LLMSettings


class LLMError(RuntimeError):
    """Erreur lisible par l'enquêteur."""


@dataclass
class HealthReport:
    server_ok: bool
    model_available: bool
    models: list[str] = field(default_factory=list)
    latency_ms: float | None = None
    error: str | None = None

    @property
    def ok(self) -> bool:
        return self.server_ok and self.model_available


class LLMClient:
    def __init__(self, settings: LLMSettings, transport: httpx.BaseTransport | None = None):
        try:
            settings.validate()
        except ValueError as e:
            raise LLMError(str(e)) from e
        self.settings = settings
        self._http = httpx.Client(
            base_url=settings.base_url.rstrip("/"),
            timeout=settings.timeout_s,
            transport=transport,
            trust_env=False,  # ignore les proxys système : tout reste local
        )

    def close(self) -> None:
        self._http.close()

    def __enter__(self) -> "LLMClient":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    # --- état du serveur -------------------------------------------------
    def list_models(self) -> list[str]:
        try:
            r = self._http.get("/models")
            r.raise_for_status()
        except httpx.ConnectError as e:
            raise LLMError(self._unreachable_message()) from e
        except httpx.HTTPError as e:
            raise LLMError(f"Le serveur LLM a répondu une erreur : {e}") from e
        return [m["id"] for m in r.json().get("data", []) if "id" in m]

    def health(self) -> HealthReport:
        start = time.perf_counter()
        try:
            models = self.list_models()
        except LLMError as e:
            return HealthReport(server_ok=False, model_available=False, error=str(e))
        latency = (time.perf_counter() - start) * 1000
        available = self._model_matches(models)
        error = None if available else (
            f"Le modèle {self.settings.model!r} n'est pas installé. "
            f"Modèles présents : {', '.join(models) or 'aucun'}."
        )
        return HealthReport(True, available, models, round(latency, 1), error)

    # --- génération ------------------------------------------------------
    def chat(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None = None) -> dict[str, Any]:
        """Envoie une conversation et renvoie le message de l'assistant (content et tool_calls)."""
        body: dict[str, Any] = {
            "model": self.settings.model,
            "messages": messages,
            "temperature": self.settings.temperature,
            "stream": False,
        }
        if tools:
            body["tools"] = tools
        if self.settings.backend == "ollama":
            body["options"] = {"num_ctx": self.settings.context_tokens}
        try:
            r = self._http.post("/chat/completions", json=body)
            r.raise_for_status()
        except httpx.ConnectError as e:
            raise LLMError(self._unreachable_message()) from e
        except httpx.TimeoutException as e:
            raise LLMError(
                f"Pas de réponse du modèle après {self.settings.timeout_s:.0f} s. "
                "Le PC est peut-être trop chargé : fermez les applications lourdes."
            ) from e
        except httpx.HTTPStatusError as e:
            raise LLMError(f"Le serveur LLM a refusé la requête ({e.response.status_code}) : {e.response.text[:300]}") from e
        try:
            message = r.json()["choices"][0]["message"]
        except (KeyError, IndexError, ValueError) as e:
            raise LLMError("Réponse du serveur LLM illisible.") from e
        for call in message.get("tool_calls") or []:
            args = call.get("function", {}).get("arguments")
            if isinstance(args, str):
                try:
                    call["function"]["arguments"] = json.loads(args or "{}")
                except json.JSONDecodeError:
                    pass  # laissé tel quel, l'appelant décidera
        return message

    # --- utilitaires -----------------------------------------------------
    def _model_matches(self, models: list[str]) -> bool:
        wanted = self.settings.model
        # Ollama ajoute ":latest" quand aucune variante n'est précisée.
        return wanted in models or (":" not in wanted and f"{wanted}:latest" in models)

    def _unreachable_message(self) -> str:
        hint = {
            "ollama": "Lancez Ollama (icône dans la barre des tâches, ou « ollama serve »).",
            "llamacpp": "Lancez llama-server avec votre fichier .gguf.",
        }[self.settings.backend]
        return f"Serveur LLM injoignable à {self.settings.base_url}. {hint}"
