"""Métricas de evaluación (v2 — cobertura y calidad, juntas).

Corrección del sesgo de la v1: el F1 por pares como métrica única
premiaba a los sistemas que se abstienen mucho (un sistema que nunca
reconoce tiene cero falsas fusiones). La v2 evalúa CALIDAD y COBERTURA
de forma conjunta:

Cobertura
    proporción de oportunidades de reconocimiento en las que el agente
    decide responder (MATCH o NEW) en lugar de abstenerse.

Exactitud selectiva
    aciertos entre las decisiones respondidas (regla incremental por
    decisión, solo con información pasada; el evaluador nunca mira
    hacia delante).

Riesgo selectivo
    errores entre las decisiones respondidas (1 - exactitud selectiva).

Fusión / separación erróneas (por pares, sobre decisiones respondidas)
    FMR = pares predichos-misma-identidad que son entidades distintas /
    pares predichos-misma → 1 - precisión por pares.
    FSR = pares verdaderos-misma-entidad no capturados / pares
    verdaderos → 1 - recall por pares.

Calibración
    ECE y Brier sobre los posteriors declarados de los MATCH.

Curva riesgo-cobertura
    barrido del umbral de confianza: cuánto riesgo asume el agente al
    aumentar la cobertura.

Todas las métricas las calcula el EVALUADOR con la verdad privada; los
sistemas jamás la ven.
"""

from __future__ import annotations

from collections import Counter, defaultdict

import numpy as np


# ---------------------------------------------------------------------------
# Pairwise identity metrics
# ---------------------------------------------------------------------------

def pairwise_prf(true_ids: list, pred_ids: list) -> dict:
    ct = Counter(zip(true_ids, pred_ids))
    n_pred = Counter(pred_ids)
    n_true = Counter(true_ids)
    p_same_pred = sum(c * (c - 1) // 2 for c in n_pred.values())
    p_same_true = sum(c * (c - 1) // 2 for c in n_true.values())
    tp = sum(c * (c - 1) // 2 for c in ct.values())
    precision = tp / p_same_pred if p_same_pred else 1.0
    recall = tp / p_same_true if p_same_true else 1.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"precision": precision, "recall": recall, "f1": f1}


# ---------------------------------------------------------------------------
# Coverage + selective quality (primary block, v2)
# ---------------------------------------------------------------------------

def coverage_metrics(det_log: list) -> dict:
    """Bloque primario v2.

    det_log: {frame, true, pred (None si ABSTAIN), hypothesis, action,
    p, episode}. Regla de corrección por decisión: estrictamente
    incremental — cada decisión se puntúa solo con lo confirmado ANTES
    por el propio sistema.
    """
    n_opp = len(det_log)
    if n_opp == 0:
        return {"n_opportunities": 0}
    committed = [e for e in det_log if e["action"] in ("MATCH", "NEW")
                 and e.get("pred") is not None]
    n_abst = n_opp - len(committed)
    # mapas incrementales (solo pasado)
    inst_true_counts: dict = defaultdict(Counter)  # instance -> Counter(true)
    true_first_inst: dict = {}                     # true -> primera instancia
    n_correct = n_incorrect = 0
    n_match_correct = n_match_incorrect = 0
    p_vals: list[float] = []
    p_labels: list[int] = []
    for e in committed:
        t, inst, act = e["true"], e["pred"], e["action"]
        if act == "MATCH":
            counts = inst_true_counts[inst]
            tot = sum(counts.values())
            modal = counts.most_common(1)[0][0] if tot >= 1 else None
            ok = True if modal is None else (modal == t)
            if ok:
                n_match_correct += 1
            else:
                n_match_incorrect += 1
            if e.get("p", -1) >= 0:
                p_vals.append(float(e["p"]))
                p_labels.append(1 if ok else 0)
        else:  # NEW
            prev = true_first_inst.get(t)
            ok = prev is None or prev == inst
        if ok:
            n_correct += 1
        else:
            n_incorrect += 1
        inst_true_counts[inst][t] += 1
        true_first_inst.setdefault(t, inst)
    out = {
        "n_opportunities": n_opp,
        "n_recognitions": len(committed),
        "n_abstentions": n_abst,
        "n_correct": n_correct,
        "n_incorrect": n_incorrect,
        "coverage": len(committed) / n_opp,
        "abstain_rate": n_abst / n_opp,
        "selective_accuracy": (n_correct / len(committed)) if committed else None,
        "selective_risk": (n_incorrect / len(committed)) if committed else None,
        "n_match_correct": n_match_correct,
        "n_match_incorrect": n_match_incorrect,
    }
    # --- calidad por pares sobre decisiones respondidas ---
    if committed:
        prf = pairwise_prf([e["true"] for e in committed],
                           [e["pred"] for e in committed])
        out.update({
            "sel_precision": prf["precision"],
            "sel_recall": prf["recall"],
            "sel_f1": prf["f1"],
            "false_merge_rate": 1.0 - prf["precision"],
            "false_sep_rate": 1.0 - prf["recall"],
        })
    else:
        out.update({"sel_precision": None, "sel_recall": None,
                    "sel_f1": None, "false_merge_rate": None,
                    "false_sep_rate": None})
    # pares con predicción vacía cuentan como separación en la vista
    # completa (cobertura-sensible); funciona también sin confirmadas
    prf_all = pairwise_prf([e["true"] for e in det_log],
                           [e["pred"] if e["pred"] is not None
                            else ("__abst__", e["frame"], e.get("det_idx", 0))
                            for e in det_log])
    out["recall_all"] = prf_all["recall"]
    out["precision_all"] = prf_all["precision"]
    out["f1_all"] = prf_all["f1"]
    # --- asignaciones duplicadas dentro de un frame (debe ser 0) ---
    per_frame: dict = defaultdict(Counter)
    for e in committed:
        per_frame[e["frame"]][e["pred"]] += 1
    out["duplicate_frame_assignments"] = sum(
        1 for fr in per_frame.values() for c in fr.values() if c > 1)
    # --- recuperación de seguimiento (huecos >= 3 frames) ---
    last_inst: dict = {}
    n_gap_opp = n_recovered = 0
    for e in det_log:
        t, fr = e["true"], e["frame"]
        if t in last_inst and fr - last_inst[t][0] >= 3:
            n_gap_opp += 1
            if e["pred"] is not None and e["pred"] == last_inst[t][1]:
                n_recovered += 1
        if e["pred"] is not None:
            last_inst[t] = (fr, e["pred"])
    out["n_gap_opportunities"] = n_gap_opp
    out["track_recovery_rate"] = (n_recovered / n_gap_opp) if n_gap_opp else None
    # --- abstención con candidatas múltiples (ambigüedad conservada) ---
    abst = [e for e in det_log if e["action"] == "ABSTAIN"]
    out["n_abst_with_multi_candidates"] = sum(
        1 for e in abst if len(e.get("hyp_dist") or ()) >= 2)
    # --- calibración ---
    if len(p_vals) >= 20:
        out["ece"] = expected_calibration_error(p_vals, p_labels)
        out["brier"] = float(np.mean(
            (np.array(p_vals) - np.array(p_labels)) ** 2))
        out["reliability_bins"] = reliability_bins(p_vals, p_labels)
    else:
        out["ece"] = None
        out["brier"] = None
    out["n_calib"] = len(p_vals)
    return out


# ---------------------------------------------------------------------------
# Risk-coverage curve
# ---------------------------------------------------------------------------

def risk_coverage_curve(det_log: list, taus=None) -> list:
    """Curva riesgo-cobertura: umbral de confianza sobre los MATCH.

    Para cada tau: se responden los NEW (siempre comprometidos) y los
    MATCH con p >= tau; el resto cuenta como abstención. Solo tiene
    sentido para sistemas con posterior (B6/B7); los demás devuelven un
    punto.
    """
    if taus is None:
        taus = [0.0, 0.3, 0.45, 0.55, 0.65, 0.75, 0.85, 0.95]
    n = len(det_log)
    if n == 0:
        return []
    curve = []
    for tau in taus:
        sub = []
        for e in det_log:
            if e["action"] == "NEW":
                sub.append(e)
            elif e["action"] == "MATCH" and (e.get("p", -1) < 0 or
                                             e["p"] >= tau):
                sub.append(e)
        if not sub:
            continue
        cm = coverage_metrics(sub)
        curve.append({
            "tau": tau,
            "coverage": cm.get("coverage"),
            "selective_risk": cm.get("selective_risk"),
            "selective_accuracy": cm.get("selective_accuracy"),
        })
    return curve


# ---------------------------------------------------------------------------
# Calibration
# ---------------------------------------------------------------------------

def expected_calibration_error(p, y, n_bins: int = 10) -> float:
    p = np.asarray(p, dtype=float)
    y = np.asarray(y, dtype=int)
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    for b in range(n_bins):
        lo, hi = bins[b], bins[b + 1]
        m = (p > lo) & (p <= hi) if b > 0 else (p >= lo) & (p <= hi)
        if m.sum() == 0:
            continue
        ece += m.sum() / len(p) * abs(p[m].mean() - y[m].mean())
    return float(ece)


def reliability_bins(p, y, n_bins: int = 10) -> list:
    p = np.asarray(p, dtype=float)
    y = np.asarray(y, dtype=int)
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    out = []
    for b in range(n_bins):
        lo, hi = bins[b], bins[b + 1]
        m = (p > lo) & (p <= hi) if b > 0 else (p >= lo) & (p <= hi)
        if m.sum() == 0:
            continue
        out.append({"bin": f"{lo:.1f}-{hi:.1f}", "n": int(m.sum()),
                    "conf": float(p[m].mean()),
                    "acc": float(y[m].mean())})
    return out


# ---------------------------------------------------------------------------
# Language
# ---------------------------------------------------------------------------

def language_metrics(query_log: list) -> dict:
    """query_log: {words, correct(list), answered(int|None), order,
    episode}. La respuesta correcta la aporta el canal PRIVADO del
    evaluador; el agente solo ve las palabras."""
    if not query_log:
        return {"lang_acc": None, "lang_mrr": None, "lang_abstain": None,
                "lang_coverage": None, "lang_selective_acc": None}
    n = len(query_log)
    correct = sum(1 for q in query_log if q["answered"] is not None
                  and q["answered"] in q["correct"])
    abst = sum(1 for q in query_log if q["answered"] is None)
    answered = [q for q in query_log if q["answered"] is not None]
    sel_acc = (sum(1 for q in answered if q["answered"] in q["correct"])
               / len(answered)) if answered else None
    rr = []
    for q in query_log:
        order = q.get("order") or []
        rank = None
        for r, idx in enumerate(order, start=1):
            if idx in q["correct"]:
                rank = r
                break
        if rank is not None:
            rr.append(1.0 / rank)
    return {
        "lang_acc": correct / n,
        "lang_mrr": float(np.mean(rr)) if rr else None,
        "lang_abstain": abst / n,
        "lang_coverage": (n - abst) / n,
        "lang_selective_acc": sel_acc,
    }


# ---------------------------------------------------------------------------
# Misc
# ---------------------------------------------------------------------------

def forgetting(before: float, after: float) -> float:
    """Negativo = olvido (la exactitud cayó)."""
    return after - before
