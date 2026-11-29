#!/usr/bin/env python3
"""Compacta results/*.json en results/battery_digest.json para versionar.

Conserva por experimento: hipótesis, semillas, iteraciones, métricas clave
por semilla y agregados. Los JSON completos se regeneran con la batería.
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = os.path.join(ROOT, "results")

digest = {}
for tid in ("T01", "T02", "T03", "T04", "T05", "T06", "T07", "T08", "T09",
            "T10", "M01", "S01"):
    path = os.path.join(R, f"{tid}.json")
    if not os.path.exists(path):
        continue
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    entry = {"name": d.get("name"), "hypothesis": d.get("hypothesis"),
             "meta": d.get("_meta")}

    def slim_summary(s):
        if "error" in s:
            return {"error": s["error"]}
        out = {"foraging_success": s.get("foraging_success"),
               "picks_ok": s.get("picks_ok"),
               "comm": ({"success_rate": s["comm"]["success_rate"],
                         "holdout": s["comm"]["holdout_success_rate"],
                         "stability": s["comm"]["symbol_stability"],
                         "ambiguity": s["comm"]["symbol_ambiguity"]}
                        if s.get("comm") else None),
               "probe_food": {k: v["correct"] for k, v in
                              (s.get("probe_food") or {}).items()},
               "memory_a01": (s.get("memory", {}).get("NEMESIS-A01", {})
                               .get("counts"))}
        return out

    if "conditions" in d:
        entry["conditions"] = {}
        for cond, c in d["conditions"].items():
            runs = []
            for r in c.get("runs", []):
                runs.append({"seed": r["seed"],
                             "cpu_seconds": r.get("cpu_seconds"),
                             "db_bytes": r.get("db_bytes"),
                             "summary": slim_summary(r.get("summary", {}))})
            entry["conditions"][cond] = {"runs": runs}
    elif "runs" in d:
        entry["runs"] = []
        for r in d["runs"]:
            if "summary" in r and "final" in r.get("summary", {}):  # S01
                entry["runs"].append({
                    "seed": r["seed"],
                    "unlocked_at": r["summary"].get("unlocked_at"),
                    "final": slim_summary(r["summary"]["final"])})
            elif "facts_before_restart" in r:  # T06
                entry["runs"].append({k: r[k] for k in (
                    "seed", "facts_before_restart", "facts_after_restart",
                    "q_rows_restored", "foraging_first300_restarted",
                    "foraging_first300_fresh")})
            elif "children" in r:  # T07
                entry["runs"].append({
                    "seed": r["seed"],
                    "parent_early": r["parent_early_foraging_first500"],
                    "children": {m: {"foraging500": c["child_foraging_first500"],
                                     "picks500": c["child_picks_first500"]}
                                 for m, c in r["children"].items()}})
            else:
                entry["runs"].append({"seed": r.get("seed"),
                                      "summary": slim_summary(r.get("summary", {})),
                                      "cpu_seconds": r.get("cpu_seconds"),
                                      "db_bytes": r.get("db_bytes")})
    if "process_rss_kb" in d:
        entry["process_rss_kb"] = d["process_rss_kb"]
    digest[tid] = entry

out = os.path.join(R, "battery_digest.json")
with open(out, "w", encoding="utf-8") as f:
    json.dump(digest, f, ensure_ascii=False, separators=(",", ":"))
print(f"{out} ({os.path.getsize(out)} bytes)")
