#!/usr/bin/env python3
"""Genera results/SUMMARY.md con las tablas cuantitativas de la batería.

Solo lectura de los JSON de results/: ningún número se inventa; todo
proviene de las corridas reales.
"""
import json
import os
import statistics as st

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = os.path.join(ROOT, "results")


def load(tid):
    with open(os.path.join(R, f"{tid}.json"), encoding="utf-8") as f:
        return json.load(f)


def m(vals, nd=3):
    vals = [v for v in vals if v is not None]
    if not vals:
        return "—"
    return f"{st.mean(vals):.{nd}f}"


def ms(vals, nd=3):
    vals = [v for v in vals if v is not None]
    if not vals:
        return "—"
    if len(vals) < 2:
        return f"{st.mean(vals):.{nd}f}"
    return f"{st.mean(vals):.{nd}f}±{st.stdev(vals):.{nd}f}"


out = []
w = out.append
w("# NEMESIS MICROVERSE v0.1.0 — Resumen cuantitativo de la batería\n")
w("Todos los valores provienen de `results/*.json` (corridas reales,"
  " semillas 11/22/33 salvo indicación).\n")

# ---------------- T01-T03 ----------------
for tid in ("T01", "T02", "T03"):
    d = load(tid)
    w(f"\n## {tid} — {d['name']}\n")
    w("| semilla | A01 forrajeo | A02 forrajeo | A01 picks✓ | A02 picks✓ |"
      " sonda comida A01 | sonda comida A02 |")
    w("|---|---|---|---|---|---|---|")
    for r in d["runs"]:
        s = r["summary"]
        w(f"| {r['seed']} | {m([s['foraging_success'].get('NEMESIS-A01')])} "
          f"| {m([s['foraging_success'].get('NEMESIS-A02')])} "
          f"| {s['picks_ok'].get('NEMESIS-A01', 0)} "
          f"| {s['picks_ok'].get('NEMESIS-A02', 0)} "
          f"| {'✓' if s['probe_food']['NEMESIS-A01']['correct'] else '✗'} "
          f"| {'✓' if s['probe_food']['NEMESIS-A02']['correct'] else '✗'} |")

# ---------------- T04 ----------------
d = load("T04")
w(f"\n## T04 — {d['name']}\n")
w("| condición | éxito comunicación (media±desv) |")
w("|---|---|")
for cond, c in d["conditions"].items():
    rates = [r["summary"]["comm"]["success_rate"] for r in c["runs"]]
    w(f"| {cond} | {ms(rates)} |")

# ---------------- T05 ----------------
d = load("T05")
w(f"\n## T05 — {d['name']}\n")
w("| condición | semilla | éxito antes del cambio | éxito después |"
  " rondas de adaptación | generalización (reservados) |")
w("|---|---|---|---|---|---|")
for cond in ("direct", "factored"):
    for r in d["conditions"][cond]["runs"]:
        s = r["summary"]
        b, a = s.get("before_swap", {}), s.get("after_swap", {})
        w(f"| {cond} | {r['seed']} | {m([b.get('success_rate')])} "
          f"| {m([a.get('success_rate')])} | {s.get('adaptation_rounds') or '>resto'} "
          f"| {m([a.get('holdout_success_rate')])} |")
w("| shared (tablas expertas) | semilla | éxito primeros 200 mensajes |")
w("|---|---|---|")
for r in d["conditions"]["shared_expert_tables"]["runs"]:
    w(f"| shared | {r['seed']} | "
      f"{m([r['summary'].get('first300_success')])} |")

# ---------------- T06 ----------------
d = load("T06")
w(f"\n## T06 — {d['name']}\n")
w("| semilla | hechos antes | hechos después | filas Q restauradas |"
  " sonda correcta | forrajeo 300t (reiniciado) | forrajeo 300t (nuevo) |")
w("|---|---|---|---|---|---|---|")
for r in d["runs"]:
    w(f"| {r['seed']} | {r['facts_before_restart']} "
      f"| {r['facts_after_restart']} | {r['q_rows_restored']} "
      f"| {'✓' if r['probe_after_restart']['correct'] else '✗'} "
      f"| {m([r['foraging_first300_restarted']])} "
      f"| {m([r['foraging_first300_fresh']])} |")

# ---------------- T07 ----------------
d = load("T07")
w(f"\n## T07 — {d['name']}\n")
w("| semilla | modo de herencia | forrajeo primeros 500t | picks✓ 500t |"
  " forrajeo final |")
w("|---|---|---|---|---|")
for r in d["runs"]:
    for mode, c in r["children"].items():
        w(f"| {r['seed']} | {mode} | {m([c['child_foraging_first500']])} "
          f"| {c['child_picks_first500']} | {m([c['final_foraging']])} |")

# ---------------- T08 ----------------
d = load("T08")
w(f"\n## T08 — {d['name']}\n")
w("| presupuesto | forrajeo A01 | filas episódicas | filas semánticas |"
  " sondeos correctos | base (KB) |")
w("|---|---|---|---|---|---|")
for cond, c in d["conditions"].items():
    f = [r["summary"]["foraging_success"].get("NEMESIS-A01") for r in c["runs"]]
    ep = [r["summary"]["memory"]["NEMESIS-A01"]["counts"]["episodic"] for r in c["runs"]]
    sem = [r["summary"]["memory"]["NEMESIS-A01"]["counts"]["semantic"] for r in c["runs"]]
    probe = sum(1 for r in c["runs"]
                if r["summary"]["probe_food"]["NEMESIS-A01"]["correct"])
    db = [r["db_bytes"] / 1024 for r in c["runs"]]
    w(f"| {cond} | {ms(f)} | {m(ep,1)} | {m(sem,1)} | {probe}/3 | {m(db,0)} |")

# ---------------- T09 ----------------
d = load("T09")
w(f"\n## T09 — {d['name']}\n")
w("| condición | radio | ruido | forrajeo A01 | picks✓ A01 | cobertura A01 |")
w("|---|---|---|---|---|---|")
for cond, c in d["conditions"].items():
    f = [r["summary"]["foraging_success"].get("NEMESIS-A01") for r in c["runs"]]
    pk = [r["summary"]["picks_ok"].get("NEMESIS-A01", 0) for r in c["runs"]]
    cov = [r["summary"]["coverage"]["NEMESIS-A01"] for r in c["runs"]]
    w(f"| {cond} | {c['radius']} | {c['noise']} | {ms(f)} | {m(pk,1)} | {ms(cov)} |")

# ---------------- T10 ----------------
d = load("T10")
w(f"\n## T10 — {d['name']}\n")
w(f"RSS máximo del proceso completo de la batería: "
  f"{d['process_rss_kb']/1024:.1f} MB\n")
w("| condición | CPU (s, 3000 ticks) | ticks/s | pico Python (MB) | base (KB) |")
w("|---|---|---|---|---|")
for cond, c in d["conditions"].items():
    cpu = [r["cpu_seconds"] for r in c["runs"]]
    tps = [r["ticks_per_second"] for r in c["runs"]]
    pm = [r["tracemalloc_peak_mb"] for r in c["runs"] if r.get("tracemalloc_peak_mb")]
    db = [r["db_bytes"] / 1024 for r in c["runs"]]
    w(f"| {cond} | {ms(cpu,2)} | {m(tps,0)} | {m(pm,2)} | {m(db,0)} |")

# ---------------- M01 ----------------
d = load("M01")
w(f"\n## M01 — {d['name']}\n")
w("| arquitectura | forrajeo A01 | sondeos | t. recuperación (ms) |"
  " filas epi/sem/soc/proc |")
w("|---|---|---|---|---|")
for cond, c in d["conditions"].items():
    f = [r["summary"]["foraging_success"].get("NEMESIS-A01") for r in c["runs"]]
    probe = sum(1 for r in c["runs"]
                if r["summary"]["probe_food"]["NEMESIS-A01"]["correct"])
    tms = [r["summary"]["probe_food"]["NEMESIS-A01"]["ms"] for r in c["runs"]]
    counts = c["runs"][0]["summary"]["memory"]["NEMESIS-A01"]["counts"]
    w(f"| {cond} | {ms(f)} | {probe}/3 | {m(tms)} "
      f"| {counts['episodic']}/{counts['semantic']}/"
      f"{counts['social']}/{counts['procedural']} |")

# ---------------- S01 ----------------
d = load("S01")
w(f"\n## S01 — {d['name']}\n")
w("| semilla | desbloqueo región B (tick) | forrajeo final A01/A02 |"
  " comunicación final | hechos verificados |")
w("|---|---|---|---|---|")
for r in d["runs"]:
    s = r["summary"]
    fin = s["final"]
    w(f"| {r['seed']} | {s['unlocked_at'] or 'no desbloqueada'} "
      f"| {m([fin['foraging_success'].get('NEMESIS-A01')])} / "
      f"{m([fin['foraging_success'].get('NEMESIS-A02')])} "
      f"| {m([fin['comm']['success_rate']])} "
      f"| {fin['verified_facts']['NEMESIS-A01']}/{fin['verified_facts']['NEMESIS-A02']} |")

with open(os.path.join(R, "SUMMARY.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(out) + "\n")
print("results/SUMMARY.md generado")
