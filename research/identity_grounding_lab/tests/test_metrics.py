"""Tests de métricas v2: cobertura, exactitud selectiva, riesgo,
FMR/FSR por pares, calibración y curva riesgo-cobertura."""

from lab.metrics import (coverage_metrics, expected_calibration_error,
                         language_metrics, pairwise_prf, risk_coverage_curve)


def _e(frame, true, pred, action="MATCH", p=-1.0, episode=0, hyp_dist=()):
    return {"frame": frame, "det_idx": 0, "true": true, "pred": pred,
            "hypothesis": None, "action": action, "p": p,
            "hyp_dist": list(hyp_dist), "episode": episode}


def test_pairwise_perfect():
    r = pairwise_prf(["a", "a", "b", "b"], [1, 1, 2, 2])
    assert r["precision"] == 1.0 and r["recall"] == 1.0
    assert r["f1"] == 1.0


def test_pairwise_all_merged():
    r = pairwise_prf(["a", "b", "c"], [1, 1, 1])
    assert r["precision"] == 0.0
    assert r["recall"] == 1.0


# ---------------------------------------------------------------------------

def test_coverage_and_selective_accuracy_basic():
    log = [_e(0, "a", 1), _e(1, "a", 1), _e(2, "b", 2),
           _e(3, "b", None, "ABSTAIN", hyp_dist=[(1, 0.5), (2, 0.5)])]
    m = coverage_metrics(log)
    assert m["n_opportunities"] == 4
    assert m["n_recognitions"] == 3
    assert m["n_abstentions"] == 1
    assert abs(m["coverage"] - 0.75) < 1e-9
    assert abs(m["abstain_rate"] - 0.25) < 1e-9
    # 3 confirmadas correctas (regla incremental sin contradicción)
    assert m["n_correct"] == 3
    assert m["selective_accuracy"] == 1.0
    assert m["selective_risk"] == 0.0
    assert m["n_abst_with_multi_candidates"] == 1


def test_selective_risk_counts_false_merge():
    """A en instancia 1; luego B en instancia 1 → decisión incorrecta."""
    log = [_e(0, "a", 1), _e(1, "a", 1), _e(2, "a", 1),
           _e(3, "b", 1)]
    m = coverage_metrics(log)
    assert m["n_incorrect"] == 1
    assert abs(m["selective_risk"] - 0.25) < 1e-9
    # pares predichos-misma que cruzan entidades: fusión errónea
    assert m["false_merge_rate"] > 0


def test_new_correct_only_if_novel():
    """NEW correcto si la entidad no estaba reclamada; incorrecto si la
    entidad ya tenía otra instancia (separación)."""
    log = [_e(0, "a", 1), _e(1, "a", 1),
           _e(2, "a", 2, "NEW")]          # a ya estaba en 1 → error
    m = coverage_metrics(log)
    assert m["n_incorrect"] == 1


def test_full_abstention_is_not_victory():
    """Un sistema que siempre abstiene: cobertura 0, y las métricas de
    calidad son None (no se le puede premiar con FMR=0). La vista
    completa penaliza la falta de cobertura: el par verdadero-misma
    entidad nunca se captura (recall_all 0)."""
    log = [_e(0, "a", None, "ABSTAIN"), _e(1, "a", None, "ABSTAIN")]
    m = coverage_metrics(log)
    assert m["coverage"] == 0.0
    assert m["selective_accuracy"] is None
    assert m["selective_risk"] is None
    # la vista completa sí penaliza la falta de cobertura
    assert m["recall_all"] == 0.0


def test_duplicate_frame_assignments_counted():
    """Dos decisiones confirmadas con la MISMA instancia en un frame:
    debe contarse (y es 0 por construcción en los sistemas v2)."""
    log = [_e(0, "a", 1), _e(0, "b", 1)]
    m = coverage_metrics(log)
    assert m["duplicate_frame_assignments"] == 1


def test_track_recovery():
    """Entidad re-reconocida tras hueco >= 3 frames con la misma
    instancia → recuperación de seguimiento."""
    log = [_e(0, "a", 1), _e(1, "a", 1), _e(10, "a", 1)]
    m = coverage_metrics(log)
    assert m["n_gap_opportunities"] == 1
    assert m["track_recovery_rate"] == 1.0


def test_calibration_fields():
    log = []
    for i in range(30):
        log.append(_e(i, "a", 1, "MATCH", p=0.9))
    m = coverage_metrics(log)
    assert m["n_calib"] == 30
    assert m["ece"] is not None and m["brier"] is not None
    assert "reliability_bins" in m


def test_risk_coverage_curve_monotone_coverage():
    """Al subir tau, la cobertura no aumenta (se abstienen los MATCH de
    menor confianza)."""
    log = []
    for i in range(60):
        p = 0.5 + (i % 10) * 0.05
        log.append(_e(i, "a" if i % 2 else "b", 1 + (i % 2),
                      "MATCH", p=p))
    curve = risk_coverage_curve(log)
    covs = [pt["coverage"] for pt in curve]
    assert all(covs[i] >= covs[i + 1] - 1e-9 for i in range(len(covs) - 1))


def test_ece_perfect_and_overconfident():
    assert expected_calibration_error([0.0] * 10 + [1.0] * 10,
                                      [0] * 10 + [1] * 10) == 0.0
    assert expected_calibration_error([1.0] * 10, [0] * 10) == 1.0


def test_language_metrics_with_coverage():
    qs = [
        {"words": ["kato"], "correct": [0], "answered": 0, "order": [0, 1]},
        {"words": ["roja"], "correct": [1, 2], "answered": None,
         "order": [1, 2, 0]},
        {"words": ["caja"], "correct": [2], "answered": 1, "order": [1, 2, 0]},
    ]
    m = language_metrics(qs)
    assert abs(m["lang_acc"] - 1 / 3) < 1e-9
    assert abs(m["lang_abstain"] - 1 / 3) < 1e-9
    assert abs(m["lang_coverage"] - 2 / 3) < 1e-9
    # respondidas: 1 correcta de 2 → selectiva 0.5
    assert abs(m["lang_selective_acc"] - 0.5) < 1e-9
    # MRR: q1 r1 (1.0) + q3 correcto en r2 (0.5) + q2 abstiene pero su
    # orden ranquea (1.0) → media sobre las 3
    assert m["lang_mrr"] is not None
