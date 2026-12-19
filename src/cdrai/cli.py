"""Ligne de commande : cdrai llm config | status | test."""
from __future__ import annotations

import argparse
import sys

from cdrai.config import BACKENDS, Config
from cdrai.llm import LLMClient, LLMError
from cdrai.llm.selftest import run_selftest


def cmd_config(args: argparse.Namespace) -> int:
    cfg = Config.load()
    llm = cfg.llm
    if args.backend:
        llm.backend = args.backend
        if not args.url:
            llm.base_url = BACKENDS[args.backend]
    if args.url:
        llm.base_url = args.url
    if args.model:
        llm.model = args.model
    if args.temperature is not None:
        llm.temperature = args.temperature
    if args.context is not None:
        llm.context_tokens = args.context
    if args.timeout is not None:
        llm.timeout_s = args.timeout
    changed = any(v is not None for v in (args.backend, args.url, args.model, args.temperature, args.context, args.timeout))
    if changed:
        path = cfg.save()
        print(f"Configuration enregistrée dans {path}")
    for k, v in vars(llm).items():
        print(f"  {k:15} {v}")
    return 0


def cmd_status(_: argparse.Namespace) -> int:
    cfg = Config.load()
    with LLMClient(cfg.llm) as client:
        rep = client.health()
    print(f"Serveur  : {'OK' if rep.server_ok else 'injoignable'} ({cfg.llm.base_url})")
    if rep.server_ok:
        print(f"Latence  : {rep.latency_ms} ms")
        print(f"Modèle   : {cfg.llm.model} {'installé' if rep.model_available else 'absent'}")
    if rep.error:
        print(f"\n{rep.error}")
    return 0 if rep.ok else 1


def cmd_test(_: argparse.Namespace) -> int:
    cfg = Config.load()
    with LLMClient(cfg.llm) as client:
        rep = client.health()
        if not rep.ok:
            print(rep.error)
            return 1
        print(f"Test du modèle {cfg.llm.model}…")
        results = run_selftest(client)
    for r in results:
        print(f"  [{'OK' if r.passed else 'ÉCHEC'}] {r.name} en {r.seconds:.1f} s : {r.detail}")
    return 0 if all(r.passed for r in results) else 1


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="cdrai", description="CDR AI, outil hors ligne d'analyse de CDR")
    sub = p.add_subparsers(dest="group", required=True)
    llm = sub.add_parser("llm", help="serveur LLM local").add_subparsers(dest="cmd", required=True)

    c = llm.add_parser("config", help="afficher ou modifier la configuration du modèle")
    c.add_argument("--backend", choices=sorted(BACKENDS))
    c.add_argument("--url", help="adresse de l'API, ex. http://127.0.0.1:11434/v1")
    c.add_argument("--model", help="nom du modèle, ex. qwen3:30b-a3b")
    c.add_argument("--temperature", type=float)
    c.add_argument("--context", type=int, help="taille du contexte en jetons")
    c.add_argument("--timeout", type=float, help="délai maximal d'une réponse, en secondes")
    c.set_defaults(func=cmd_config)
    llm.add_parser("status", help="vérifier que le serveur et le modèle sont prêts").set_defaults(func=cmd_status)
    llm.add_parser("test", help="tester une réponse et un appel d'outil").set_defaults(func=cmd_test)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (LLMError, ValueError) as e:
        print(f"Erreur : {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
