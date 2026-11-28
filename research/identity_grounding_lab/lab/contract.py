"""Contrato público/privado del laboratorio (corrección crítica nº 1).

Defecto corregido: en la v1, las consultas lingüísticas del frame público
incluían la clave ``correct`` con la respuesta del evaluador. Aunque ningún
sistema la leyese activamente, el contrato perceptivo la entregaba: fuga
de información estructural.

Separación v2 en dos canales con tipos y esquemas distintos:

A. OBSERVACIÓN PÚBLICA (lo único que recibe ``observe()`` del agente):
   palabras escuchadas, parche RGB, posición relativa, movimiento
   aparente, dirección de mirada visible, tamaño aparente y tiempo
   transcurrido del episodio. Nada más.

B. DATOS PRIVADOS DEL EVALUADOR (canal exclusivo de métricas):
   identidades verdaderas, respuestas correctas de las consultas,
   etiquetas semánticas y clases reales. Nunca llegan a ``observe()``,
   al predictor, a la memoria ni a ningún módulo del agente.

La separación NO es una convención de nombres: ``validate_public_frame``
rechaza en tiempo de ejecución cualquier clave de la lista negra en
cualquier nivel del frame, y ``tests/test_negative_security.py``
demuestra que una fuga inyectada a propósito hace fallar la validación
(y con ella la suite).
"""

from __future__ import annotations

# Claves que jamás pueden aparecer en la observación pública. La lista es
# deliberadamente amplia: cualquier cosa que huela a verdad del evaluador.
PRIVATE_KEY_BLACKLIST = frozenset({
    "correct", "correct_idx", "correct_set", "correct_answer",
    "ground_truth", "groundtruth", "gt", "gt_ids",
    "true", "true_id", "true_ids", "true_entity", "true_entities",
    "label", "labels", "semantic", "semantics", "semantic_label",
    "klass", "real_class", "class_id",
    "eid", "entity_id", "answer", "answers", "solution", "solutions",
    "oracle", "oracle_truth", "_true_entities", "_oracle_truth",
    "target", "target_idx", "reward",
})

PUBLIC_FRAME_KEYS = frozenset({"t_obs", "episode", "detections",
                               "audibles", "queries"})
PUBLIC_DET_KEYS = frozenset({"patch", "rel", "motion", "facing",
                             "apparent_size", "t_obs"})
PUBLIC_AUD_KEYS = frozenset({"words", "src_rel", "t_obs"})
PUBLIC_QUERY_KEYS = frozenset({"words", "t_obs"})

# Canal privado del evaluador (nunca se valida como público).
PRIVATE_FRAME_KEYS = frozenset({"true_entities", "query_correct"})

ORACLE_TRUTH_KEY = "_oracle_truth"


class ContractViolation(RuntimeError):
    """Se intentó entregar al agente un frame con información privada."""


def _scan(obj, path: str, violations: list) -> None:
    if isinstance(obj, dict):
        for k, v in obj.items():
            if isinstance(k, str) and k.lower() in PRIVATE_KEY_BLACKLIST:
                violations.append(f"{path}.{k}")
            _scan(v, f"{path}.{k}", violations)
    elif isinstance(obj, (list, tuple)):
        for i, v in enumerate(obj):
            _scan(v, f"{path}[{i}]", violations)


def validate_public_frame(frame: dict) -> None:
    """Valida el contrato perceptivo. Lanza ContractViolation si el frame
    contiene información privada o un esquema inesperado."""
    if not isinstance(frame, dict):
        raise ContractViolation("el frame público debe ser dict")
    extra = set(frame.keys()) - PUBLIC_FRAME_KEYS
    if extra:
        raise ContractViolation(f"claves de frame no permitidas: {sorted(extra)}")
    violations: list[str] = []
    _scan(frame, "frame", violations)
    if violations:
        raise ContractViolation(
            "información privada en la observación pública: "
            + ", ".join(sorted(set(violations))))
    for d in frame["detections"]:
        if set(d.keys()) != PUBLIC_DET_KEYS:
            raise ContractViolation(
                f"esquema de detección inválido: {sorted(d.keys())}")
    for a in frame.get("audibles", []):
        if set(a.keys()) != PUBLIC_AUD_KEYS:
            raise ContractViolation(
                f"esquema de audible inválido: {sorted(a.keys())}")
    for q in frame.get("queries", []):
        if set(q.keys()) != PUBLIC_QUERY_KEYS:
            raise ContractViolation(
                f"esquema de query inválido: {sorted(q.keys())}")


def oracle_view(public: dict, private: dict) -> dict:
    """Vista SOLO para sistemas de evaluación (ORACLE y estrategia
    'oracle' de E9, límites superiores declarados).

    El frame público se valida ANTES de crear esta vista; la vista
    resultante contiene la verdad y por eso mismo debe ser rechazada por
    ``validate_public_frame`` si alguien intentase dársela a un agente
    normal (lo comprueba test_negative_security).
    """
    view = {k: (list(v) if k == "queries" else v) for k, v in public.items()}
    view[ORACLE_TRUTH_KEY] = list(private["true_entities"])
    return view
