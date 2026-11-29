# Propuesta de integración futura

## Estado

Diseño propuesto, no implementación del producto. El código experimental queda exclusivamente en `research/identity_grounding_lab/`. Esta propuesta no sustituye el contrato canónico de observación ni modifica los módulos actuales de NÉMESIS. Solo una revisión posterior del propietario podría autorizar una rama de integración.

## Principios

1. El módulo solo recibe paquetes de observación válidos según el contrato perceptivo de NÉMESIS. No recibe ID del mundo, clase semántica, ubicación no observada, lista de ocluidos ni resultado de acción no ejecutada.
2. Identidad individual, categoría visual y referente lingüístico son consultas distintas. “Se parece a un objeto conocido” no equivale a “es el mismo individuo”.
3. Las hipótesis pueden permanecer múltiples o sin resolver. La abstención es salida normal, no error que se repara inventando un ID.
4. Evidencia y procedencia son append-only; los prototipos derivados se reconstruyen desde observaciones y pueden retirarse sin borrar el episodio de origen.
5. No se añaden redes o búsqueda activa sin mejora medida contra prototipo y continuidad simples.

## Interfaz propuesta

Pseudotipo conceptual; nombres y tipos definitivos se decidirían al integrar:

```python
@dataclass(frozen=True)
class IdentityObservation:
    packet_id: str               # ref opaca del paquete; no identidad estable
    episode_index: int           # reloj local del agente, no tiempo verdadero
    percepts: tuple[Percept, ...] # rasgos/geometría realmente visibles
    local_tracks: tuple[TrackCue, ...] = ()  # continuidad observada dentro de ventana
    utterance: str | None = None # transcripción que ya entrega obs/2
    candidates: tuple[VisibleCandidate, ...] = ()

@dataclass(frozen=True)
class IdentityHypothesis:
    hypothesis_ref: str          # creado por el módulo, scoped, no world ID
    posterior: float             # validado/calibrado en un set independiente
    evidence_refs: tuple[str, ...]
    alternative_refs: tuple[str, ...]

@dataclass(frozen=True)
class DisambiguationAction:
    action: str                  # e.g. observe_again, move_viewpoint, ask
    target_ref: str | None       # solo candidato visible/recordado del módulo
    expected_information_gain: float | None
    estimated_cost_ms: float | None

@dataclass(frozen=True)
class IdentityDecision:
    status: Literal["linked", "new_hypothesis", "ambiguous", "abstain"]
    hypotheses: tuple[IdentityHypothesis, ...]
    confidence: float | None
    suggested_action: DisambiguationAction | None
    reason_code: str
```

Flujo de consulta: `observe(packet) -> IdentityDecision`; puede consultar registros visibles por procedencia con `recall(query) -> tuple[MemoryRecord, ...]`. La acción sugerida no se considera ejecutada hasta que el planificador la ejecute. El mundo devuelve entonces una nueva observación a través del mismo canal perceptivo. La llamada `update(observation, decision, observed_outcome)` solo recibe resultado si fue observado por sensores; nunca recibe estado interno del simulador. Actualiza episodios, evidencia de hipótesis, vínculos temporales y trazas. Si se ejecuta una acción, el resultado devuelto por el mundo debe pasar primero por percepción.

## Política de decisión

Calcular candidatos con combinación de (a) distancia en rasgos y prototipos; (b) compatibilidad temporal/espacial con incertidumbre; (c) evidencia de procedencia episódica; y (d) consistencia con palabra-referente aprendida. No convertir una similitud individual en certeza. Mantener puntuaciones separadas por fuente y calibrarlas con observaciones retenidas por identidad/condición.

- **Vincular** solo si la hipótesis superior supera un umbral calibrado y un margen sobre la alternativa.
- **Nueva hipótesis** si la novedad es alta y no hay candidato compatible; no debe afirmar categoría aprendida.
- **Ambiguo/abstención** si hay candidatos casi equivalentes, cambio fuera de distribución, o evidencia temporal contradictoria.
- **Acción sugerida** si el valor esperado de información supera coste estimado y la acción es ejecutable: cambiar punto de vista, acercarse, esperar movimiento, inspeccionar señal acústica ya perceptible o pedir aclaración al interlocutor. Sin acción informativa disponible, abstenerse.

La regla debe optimizar cobertura bajo un límite de falsa fusión predefinido, no exactitud sin considerar cobertura. Para un prototipo, el objetivo de seguridad inicial sería falsa fusión ≤1 % en validación específica de ambigüedad; la precisión general se optimizaría luego. Ese valor es propuesta de integración, no resultado medido aquí.

## Relación con otros módulos

**Percepción:** entrega entidades visibles candidatas con rasgos no semánticos, oclusión parcial solo como fracción visible y referencias de frame locales. Una caída de detección impide que memoria interprete la ausencia como desaparición.

**Predictor:** consume hipótesis de identidad y distribución de siguiente estado/evento, no IDs verdaderos. Predice movimiento condicional a una hipótesis y su incertidumbre. Si varias identidades explican la secuencia, conserva mezcla o solicitud de observación adicional. El predictor puede recomendar qué transición separa hipótesis, pero no confirmar identidad por sí solo.

**Curiosidad:** recibe la ganancia informativa esperada y coste de las acciones sugeridas. Debe competir por el presupuesto como cualquier operación. El módulo de identidad estima utilidad diagnóstica local; no fija objetivos nuevos ni cambia política de seguridad.

**Memoria episódica:** registra paquete visible, decisión, alternativas, confianza, acción sugerida, acción efectivamente ejecutada, observación posterior y procedencia. Los episodios se conservan append-only de acuerdo con el contrato actual. Una tabla de hipótesis y enlaces proporciona recuperación eficiente sin guardar todas las imágenes crudas indefinidamente.

**Memoria semántica:** almacena la asociación palabra–característica/categoría como creencia con evidencia. Un vínculo semántico no fuerza identidad individual. Conflictos y contraejemplos decrementan confianza o mantienen varias creencias.

**Metabolismo:** costea CPU y bytes reales, latencia p95, recuperación, entrenamiento/consolidación y acciones físicas. Hacer búsqueda total sobre memoria no es coste cero; índices y compresión se medirán contra capacidad y recuperación.

## Complejidad y costes

Para d rasgos, E hipótesis en búsqueda lineal y K candidatos, una comparación cuesta O(dE) y el grounding O(dK). Indexación o búsqueda aproximada puede omitirse inicialmente mientras E sea pequeño; antes de añadir índice se debe demostrar perfil de latencia real. Un registro compacto sugerido almacena id aleatorio local, vector cuantizado de d dimensiones, covarianza resumida, contador, últimos eventos/track local y procedencia. No hay evidencia de un tamaño real del payload en este spike.

**Estimación de implementación posterior (no medida):** contrato/adaptador y pruebas de no-fuga: 8–12 h; gestor incremental de hipótesis y procedencia: 12–20 h; integración de query/actualización con memoria episodica: 8–16 h; evaluación en escenas instrumentadas con sprites renderizados y seeds: 16–24 h; profiling/documentación: 8–12 h. Total orientativo: 52–84 h de ingeniería, sin contar construir anotaciones o sensor/percepción. Si ya existe una interfaz de memoria compatible, el mínimo podría bajar; la incertidumbre principal es calibración del detector/encoder y definición de acciones que el entorno permita.

## Puertas antes de integrar

1. Dataset de sprites renderizados con split por entidad, diseño visual y condición, más conjuntos de contrafactuales byte-idénticos para el cerebro.
2. Tests que inspeccionen serialización y API y prueben que ningún ID oculto atraviesa el puente.
3. Prototipo y baselines manuales medidos; red pequeña solo si hay una brecha reproducible.
4. Curva cobertura–falsa fusión, calibración retenida, decisión abierta-set para entidades nuevas, ablations temporal/apariencia/memoria/active view.
5. Coste medido en el hardware objetivo: CPU por observación, entrenamiento/replay, RSS, bytes en SQLite y p95/p99.
6. Evaluación con usuarios/robot real en un escenario estrecho si corresponde; ningún resultado sintético debe describirse como inteligencia general.
