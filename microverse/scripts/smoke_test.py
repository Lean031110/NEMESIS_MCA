#!/usr/bin/env python3
"""Prueba de humo: ejecuta 400 ticks del simulador y muestra métricas."""
import json
import os
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from nemesis.simulator import Simulator  # noqa: E402


def main():
    with open(os.path.join(ROOT, "configs", "default.json"), encoding="utf-8") as f:
        config = json.load(f)
    with tempfile.TemporaryDirectory() as tmp:
        db = os.path.join(tmp, "smoke.db")
        t0 = time.perf_counter()
        sim = Simulator(config, db, seed=42)
        sim.run(400)
        elapsed = time.perf_counter() - t0
        m = sim.metrics.to_dict()
        print(f"ticks={sim.tick} elapsed={elapsed:.2f}s "
              f"({400 / elapsed:.0f} ticks/s)")
        print("foraging:", m["foraging_success"])
        print("comm_success:", sim.game.metrics(sim.agents[0])["success_rate"]
              if sim.game else None)
        print("picks ok/fail:", m["pick_ok"], m["pick_fail"])
        print("avg_energy:", m["avg_energy"])
        for a in sim.agents:
            st = a.memory.stats()
            print(a.id, "memory:", st["counts"], "verified:",
                  sim.verified_facts(a))
        print("region B unlocked:", sim.region_b_unlocked)
        sim.close()


if __name__ == "__main__":
    main()
