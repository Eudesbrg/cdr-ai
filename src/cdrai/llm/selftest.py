"""Vérification rapide du modèle : réponse en français et appel d'outil."""
from __future__ import annotations

import time
from dataclasses import dataclass

from .client import LLMClient

OUTIL_TEST = {
    "type": "function",
    "function": {
        "name": "compter_appels",
        "description": "Compte les appels d'un numéro de téléphone dans les CDR du cas.",
        "parameters": {
            "type": "object",
            "properties": {"numero": {"type": "string", "description": "Numéro au format international, ex. +2290100000000"}},
            "required": ["numero"],
        },
    },
}


@dataclass
class SelfTestResult:
    name: str
    passed: bool
    seconds: float
    detail: str


def run_selftest(client: LLMClient) -> list[SelfTestResult]:
    results = []

    t = time.perf_counter()
    msg = client.chat([{"role": "user", "content": "Réponds uniquement par le mot : prêt"}])
    text = (msg.get("content") or "").strip().lower()
    results.append(SelfTestResult("Réponse simple", "prêt" in text or "pret" in text, time.perf_counter() - t, text[:80] or "(vide)"))

    t = time.perf_counter()
    msg = client.chat(
        [{"role": "user", "content": "Combien d'appels a passé le +2290100000000 ? Utilise l'outil."}],
        tools=[OUTIL_TEST],
    )
    calls = msg.get("tool_calls") or []
    ok = bool(calls) and calls[0].get("function", {}).get("name") == "compter_appels" and \
        "2290100000000" in str(calls[0]["function"].get("arguments", ""))
    detail = f"{calls[0]['function']['name']}({calls[0]['function'].get('arguments')})" if calls else "aucun appel d'outil"
    results.append(SelfTestResult("Appel d'outil", ok, time.perf_counter() - t, detail))
    return results
