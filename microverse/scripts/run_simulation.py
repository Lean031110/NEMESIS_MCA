#!/usr/bin/env python3
"""Simulación headless de NEMESIS MICROVERSE desde la línea de comandos.

Ejemplo:
    python3 scripts/run_simulation.py --seed 42 --ticks 5000 --db data/demo.db
"""
import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from nemesis.experiments import load_base_config  # noqa: E402
from nemesis.simulator import Simulator, deep_merge  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=os.path.join(ROOT, "configs",
                                                         "default.json"))
    parser.add_argument("--override", type=str, default=None,
                        help="JSON con anulaciones de configuración")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--ticks", type=int, default=5000)
    parser.add_argument("--db", default=os.path.join(ROOT, "data", "microverse.db"))
    parser.add_argument("--progress", type=int, default=1000)
    args = parser.parse_args()

    with open(args.config, encoding="utf-8") as f:
        config = json.load(f)
    if args.override:
        config = deep_merge(config, json.loads(args.override))

    sim = Simulator(config, args.db, seed=args.seed)
    print(f"[MICROVERSE] Semilla {args.seed}, {args.ticks} ticks, "
          f"base: {args.db}")
    for phase in range(args.ticks // args.progress):
        sim.run(args.progress)
        m = sim.metrics.to_dict()
        comm = sim.game.metrics(sim.agents[0])["success_rate"] if sim.game else None
        print(f"  tick {sim.tick}: forrajeo="
              f"{ {k: round(v, 3) for k, v in m['foraging_success'].items() if v is not None} }"
              f" comunicación={round(comm, 3) if comm else '—'}"
              f" región_B={'abierta' if sim.region_b_unlocked else 'bloqueada'}")
    rest = args.ticks - (args.ticks // args.progress) * args.progress
    if rest:
        sim.run(rest)

    report = sim.capability_report()
    print("\n[MICROVERSE] Informe de capacidades final:")
    print(json.dumps({k: v for k, v in report.items() if k != 'tick'},
                     indent=2, ensure_ascii=False))
    sim.close()


if __name__ == "__main__":
    main()
