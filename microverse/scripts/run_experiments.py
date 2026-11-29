#!/usr/bin/env python3
"""Ejecuta la batería científica de experimentos de NEMESIS MICROVERSE.

Uso:
    python3 scripts/run_experiments.py                # batería completa
    python3 scripts/run_experiments.py --only T01,T02 # subconjunto
    python3 scripts/run_experiments.py --seeds 5,6,7  # otras semillas
"""
import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from nemesis.experiments import run_battery  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", type=str, default=None,
                        help="Lista de pruebas separadas por coma (T01..T10,M01)")
    parser.add_argument("--seeds", type=str, default=None,
                        help="Semillas separadas por coma (por defecto 11,22,33)")
    args = parser.parse_args()

    only = args.only.split(",") if args.only else None
    seeds = [int(s) for s in args.seeds.split(",")] if args.seeds else None
    results = run_battery(only=only, seeds=seeds)
    ok = sum(1 for r in results.values() if "error" not in r)
    print(f"\n[MICROVERSE] Batería terminada: {ok}/{len(results)} experimentos OK.")
    print(f"[MICROVERSE] Resultados en {os.path.join(ROOT, 'results')}")


if __name__ == "__main__":
    main()
