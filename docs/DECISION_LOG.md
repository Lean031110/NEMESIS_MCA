# Decision Log

Record significant research and engineering decisions here. Do not silently convert assumptions into decisions.

Use this format:

## DEC-000 — [Short title]

- **Status:** Proposed / Accepted / Rejected / Superseded
- **Date:**
- **Context:**
- **Decision:**
- **Alternatives considered:**
- **Evidence and sources:**
- **Consequences and risks:**
- **Owner approval:** Pending / Approved / Not required

---

## Initial project constraints

### DEC-001 — Research before implementation

- **Status:** Accepted
- **Context:** The project needs a defensible architecture before code is written.
- **Decision:** The initial phase is research and design only. Implementation requires explicit project-owner approval.
- **Consequences:** Agents must not create prototypes, training scripts, or simulation code during the design phase.
- **Owner approval:** Project owner requested repository initialization for the research/design phase.

### DEC-002 — Local-first and no mandatory paid services

- **Status:** Accepted
- **Context:** The project should be accessible on modest hardware and remain usable offline.
- **Decision:** No paid API, cloud compute, subscription, or hosted inference service may be a mandatory dependency.
- **Consequences:** Optional accelerators may be discussed, but a CPU-only path must be designed.
- **Owner approval:** Project owner requirement.

### DEC-003 — Modular cognition with sequential acceptance gates

- **Status:** Accepted
- **Date:** 2026-11-30
- **Context:** A monolithic or simultaneously developed cognitive system makes failures difficult to isolate and increases integration risk.
- **Decision:** NÉMESIS will be specified as cooperating modules (perception, neural/representational core, memory, learning, decision, metabolism and adaptation, with optional modules justified by evidence). Cognitive modules are integrated one at a time. Each module needs a frozen contract, tests, resource measurements, baseline comparison and owner/reviewer acceptance before the next module enters active integration. Perception is the first planned cognitive module; a small protocol/test foundation precedes it.
- **Alternatives considered:** Build all modules together; follow the old F1–F7 grouped phases unchanged; begin with a full world or large network.
- **Evidence and sources:** Existing Documents 2–5 already favor small modules, event-driven activation, a memory system, a metabolic scheduler and falsifiable experiments. The new sequencing is an owner-approved project constraint, not an empirical claim that Perception is universally the best first module.
- **Consequences and risks:** The roadmap is more sequential and may take longer in calendar time, but produces smaller reviewable units and clearer attribution of failures.
- **Owner approval:** Approved at the architectural-direction level; detailed module algorithms remain experimental.

### DEC-004 — Portable cognitive artifact and separate host/world

- **Status:** Accepted
- **Date:** 2026-11-30
- **Context:** The trained AI should be distributable as one unit and runnable by a separate program on Windows or Linux, while remaining independent of the training world.
- **Decision:** Target a portable single-file NÉMESIS Cognitive Artifact (.nca) containing module topology, learned parameters, explicit initial knowledge, versioned schemas, integrity hashes and training metadata. A platform-specific NÉMESIS Host loads that artifact. Persistent lived experience/memory is stored separately and versioned. The world and Observer are external services/programs connected through contracts.
- **Alternatives considered:** Bundle the complete game and AI into one executable; keep a Python environment as the final distribution; design a custom ISA/virtual machine immediately.
- **Evidence and sources:** This is a packaging and separation decision, not evidence of a new runtime. Native executables are platform-specific; a platform-neutral artifact plus platform-specific host best matches the requirement.
- **Consequences and risks:** Exact container format and runtime language remain open until a small prototype is benchmarked. The .nca artifact is not a universal executable.
- **Owner approval:** Approved target behavior; implementation details pending.

### DEC-005 — Hierarchical memory with NVMe for persistence, not hot computation

- **Status:** Accepted
- **Date:** 2026-11-30
- **Context:** The project must reduce RAM pressure without sacrificing response time.
- **Decision:** Keep immediate state and active module weights in RAM; store durable episodes, semantic records, indexes, checkpoints and dormant module weights on NVMe; retrieve indexed blocks on demand. CPU caches/registers are hardware-managed and are not treated as an application-controlled storage tier.
- **Alternatives considered:** Store all working state on disk; keep the entire accumulated memory permanently resident in RAM.
- **Evidence and sources:** Computer memory hierarchy and the existing Document 2 design support indexed external memory; actual latency and cache benefits must be measured on target hardware.
- **Consequences and risks:** Excessively frequent random disk reads or module swapping can erase any memory savings. Benchmarks must include IO latency and capability, not just RAM.
- **Owner approval:** Approved principle; cache sizes and eviction policy pending experiments.

### DEC-006 — Three independent workstreams with one active cognitive module

- **Status:** Accepted
- **Date:** 2026-11-30
- **Context:** Parallel agents are desired, but overlapping ownership can cause conflicting changes.
- **Decision:** Assign Agent A to cognition, Agent B to NÉMESIS WORLD, and Agent C to efficiency/experiments/CI. They may work in parallel on disjoint deliverables. Only one cognitive module can be in active implementation/integration at a time. Module interfaces and acceptance criteria cannot be changed unilaterally.
- **Alternatives considered:** Three agents editing the same codebase freely; one agent for the entire project.
- **Evidence and sources:** Project governance and engineering-risk control; this is a workflow decision rather than a scientific claim.
- **Consequences and risks:** Requires explicit branch/file ownership and a coordinator. Parallel research may proceed even while a module waits for acceptance.
- **Owner approval:** Approved.

### DEC-007 — Free CI first; hosted compute is optional and quota-bound

- **Status:** Accepted
- **Date:** 2026-11-30
- **Context:** The owner currently lacks local compute resources for large experiments and wants to make use of free GitHub and Hugging Face resources.
- **Decision:** Use GitHub Actions on the public repository for bounded tests, CPU smoke experiments, reproducibility and benchmark checks. Use Hugging Face Hub for versioned datasets/artifacts and Static Spaces for static presentation where useful. Treat free GPU/compute as opportunistic, quota-bound and nonessential; never design a core experiment that requires it.
- **Alternatives considered:** Depend on always-available free GPU; use paid cloud compute by default; run all experiments only on the local machine.
- **Evidence and sources:** Official GitHub Actions billing documentation and Hugging Face Spaces/ZeroGPU documentation, recorded in docs/experiments/COMPUTE_AND_FREE_CI_POLICY.md and docs/research/SOURCE_REGISTER.md.
- **Consequences and risks:** Remote CI cannot replace long-running local profiling or energy measurement. Free service policies and quotas can change.
- **Owner approval:** Approved.


### DEC-008 — Patio-Lab 0 como laboratorio independiente y reusable

- **Status:** Accepted for the research branch; owner review pending for integration.
- **Date:** 2026-12-01
- **Context:** La investigación requiere un entorno visual pequeño, reproducible y separado del núcleo cognitivo y del producto.
- **Decision:** Crear `labs/patio-vision/` como laboratorio CPU-first, sin dependencias externas obligatorias, con estado verdadero, renderer, sensor, evaluador, replay y métricas separados. El primer mundo será una habitación conectada a un patio con un agente y cinco familias de objetos.
- **Alternatives considered:** Godot como dependencia inmediata; un simulador urbano; una implementación centrada en un modelo aprendido.
- **Evidence and sources:** `docs/vision/VISUAL_PERCEPTION_RESEARCH.md`, `docs/world/PATIO_LAB_0_SPEC.md` y `docs/experiments/PATIO_VISION_LAB_PROTOCOL.md`.
- **Consequences and risks:** El raster PPM y el baseline clásico son deliberadamente modestos; todavía no prueban reconocimiento semántico ni eficiencia frente a redes. La estructura permite sustituir renderer y algoritmos sin rehacer el mundo.
- **Owner approval:** El prompt de misión autoriza expresamente el laboratorio independiente; integración con módulos cognitivos sigue prohibida.

### DEC-009 — Baseline determinista antes de modelos aprendidos

- **Status:** Accepted provisionally; experimental alternatives remain open.
- **Date:** 2026-12-01
- **Context:** La comparación científica encontró que las cifras externas de CNN, Transformers y object-centric no son transferibles automáticamente a pixel-art CPU-first.
- **Decision:** Empezar por reglas de escena, raster local, observación filtrada y métricas/replay; evaluar después MobileNetV3-Small, híbridos, slots y autosupervisión sólo si existe una carencia concreta y bajo el mismo presupuesto.
- **Alternatives considered:** Adoptar Transformer o Slot Attention como arquitectura inicial por novedad o semejanza biológica.
- **Evidence and sources:** `docs/vision/VISUAL_PERCEPTION_RESEARCH.md` y `.research/`.
- **Consequences and risks:** El baseline puede tener poca capacidad semántica, pero permite atribuir fallos y auditar fugas. Ninguna hipótesis se considera validada por el smoke test.
- **Owner approval:** Pending.

### DEC-010 — Excepción limitada para implementar y validar F0

- **Status:** Accepted for this branch and mission; cognitive implementation remains prohibited.
- **Date:** 2026-12-01
- **Context:** El propietario autorizó explícitamente completar la infraestructura experimental F0 de Patio Vision Lab, manteniendo fuera el núcleo cognitivo y los módulos de producción.
- **Decision:** Se permite implementar world, cámara, sensor 0.2, oclusión, Baseline 0 clásico, pruebas, benchmark e instrumentación CPU/RAM offline. No se permite implementar memoria, aprendizaje, decisiones, metabolismo, CNN, Slot Attention ni integración con Perception.
- **Alternatives considered:** Mantener sólo documentación; avanzar directamente a un modelo neuronal.
- **Evidence and sources:** Prompt del propietario del 2026-12-01; `AGENTS.md`; `docs/experiments/PATIO_VISION_LAB_PROTOCOL.md`.
- **Consequences and risks:** La excepción permite evidencia técnica reproducible, pero no convierte el laboratorio en producto ni valida una arquitectura cognitiva. Deben permanecer separados el agente, el ground truth y el evaluador.
- **Owner approval:** Explicit in current mission prompt.

### DEC-011 — Contrato sensorial 0.2 sin semilla ni estado privilegiado

- **Status:** Accepted provisionally; owner review pending.
- **Date:** 2026-12-01
- **Context:** El contrato 0.1 exponía la semilla y no definía una recuperación limpia de píxeles.
- **Decision:** `Observation` 0.2 entrega `world_id`, `episode_id`, tick, cámara local, `image_ref`, hash real de bytes RGB, eventos y procedencia. No entrega semilla, coordenadas globales, IDs, clases, máscaras ni hash del estado verdadero. El evaluador conserva el ground truth fuera del canal.
- **Alternatives considered:** Mantener la semilla para facilitar replay del agente; enviar bounding boxes estructuradas como canal principal.
- **Evidence and sources:** Prompt del propietario; `docs/design/VISUAL_PERCEPTION_CONTRACT.md`; pruebas de `labs/patio-vision/tests/test_lab.py`.
- **Consequences and risks:** El agente ya no puede reconstruir el mundo por semilla. El replay se conserva en manifiestos y archivos de experimento fuera de la observación.
- **Owner approval:** Explicit for this mission; final contract freeze pending.

### DEC-012 — Baseline 0 clásico y medición separada

- **Status:** Accepted as first experimental baseline; not a validated perception architecture.
- **Date:** 2026-12-01
- **Context:** La infraestructura previa generaba imágenes pero no detectaba regiones ni separaba costes.
- **Decision:** Usar segmentación por diferencia de colores de fondo, componentes conectados 4-conectados y descriptores de bbox, centroide, área, proporción y compactación; permitir abstención `unknown`. Medir render, percepción y evaluación por separado.
- **Alternatives considered:** Añadir una red neuronal antes de medir el baseline; usar el tiempo del evaluador como coste del agente.
- **Evidence and sources:** `docs/vision/VISUAL_PERCEPTION_RESEARCH.md`; Canny y fuentes del registro; benchmark F0 con semillas 7, 11 y 19.
- **Consequences and risks:** En la corrida inicial obtuvo precisión/recall 1.0 e IoU medio 0.5, con mediana p95 de render ~2.02 ms, percepción ~3.28 ms y RSS ~19.15 MB. La escena es pequeña y el matching depende del evaluador; se requieren más escenarios antes de cualquier promoción.
- **Owner approval:** Explicit for this mission; scientific acceptance pending.

### DEC-013 — F0.1: integridad sensorial, geometría y validación ampliada

- **Status:** Accepted for the scoped branch; no cognitive implementation authorized.
- **Date:** 2026-12-01
- **Context:** El propietario indicó que F0 no estaba cerrada y autorizó F0.1 para corregir renderer, oclusión, sensor, baseline, evaluator, pruebas y benchmark.
- **Decision:** Mantener `patio-vision/0.2`, usar máscaras completas por entidad, excluir el objetivo de los oclusores, recuperar bytes mediante sensor con SHA-256 y referencias seguras, separar `sensor/` de `private/`, evaluar boxes visibles con matching global y ejecutar una campaña mínima de 30 episodios × 100 frames con warm-up separado.
- **Alternatives considered:** Cerrar F0 con el piloto 3×5; aceptar rutas al baseline; usar cajas completas y matching greedy; tratar separación de directorios como sandbox.
- **Evidence and sources:** Prompt F0.1 del propietario; revisión independiente del 2026-12-01; 17 pruebas; campaña `f0.1-diverse`.
- **Consequences and risks:** El piloto corregido muestra precision/recall medianos 0.5/0.5; la campaña ampliada 0.5/0.2. El baseline tiene cobertura insuficiente en escenarios diversos. La separación filesystem no protege contra código arbitrario con permisos del sistema.
- **Owner approval:** Explicit in F0.1 prompt; closure remains bounded to infrastructure validation.
