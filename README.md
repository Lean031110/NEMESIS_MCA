# NÉMESIS MCA

**Metabolic Cognitive Architecture — research and development project**

NÉMESIS MCA is an experimental research project investigating whether an artificial agent can develop increasingly capable cognition through experience while keeping computational cost low and controlled.

The project combines research into:
- Event-driven and sparse computation.
- Adaptive computational budgeting ("metabolic" resource management).
- Continual learning and memory consolidation.
- Curiosity-driven exploration and world models.
- Modular cognitive systems with controlled growth.
- A persistent 2D virtual world in which an agent can learn through limited perception and interaction.

> **Scientific caution:** NÉMESIS is a research hypothesis, not a demonstrated new form of intelligence. Similar mechanisms already exist in the literature. Novelty must be established through a careful state-of-the-art and prior-art review, and claims must be supported by reproducible experiments. Human-like behavior does not establish consciousness or subjective experience.

## Current status

**Phase: research and architecture design only.**

The owner has approved a clearer direction for modular, sequential development and three parallel workstreams. This repository update is documentation and planning only. It does not authorize implementation, training scripts, simulation code, or runtime construction.

## Start here

1. Read [AGENTS.md](AGENTS.md) before doing any work.
2. Read [docs/PROJECT_CHARTER.md](docs/PROJECT_CHARTER.md).
3. Follow [docs/RESEARCH_PROTOCOL.md](docs/RESEARCH_PROTOCOL.md).
4. Read the [owner direction (2026-11-30)](docs/vision/OWNER_DIRECTION_2026-11-30.md).
5. Read the [modular cognitive architecture](docs/design/MODULAR_COGNITIVE_ARCHITECTURE.md).
6. Follow the [sequential module roadmap](docs/planning/SEQUENTIAL_MODULE_ROADMAP.md).
7. Read the [Patio and Observer specification](docs/design/PATIO_WORLD_AND_OBSERVER.md).
8. Use the [three-agent workstreams](docs/planning/THREE_AGENT_WORKSTREAMS.md) and [compute/free-CI policy](docs/experiments/COMPUTE_AND_FREE_CI_POLICY.md).
9. Produce the deliverables listed in [docs/DELIVERABLES.md](docs/DELIVERABLES.md).
10. Record major choices in [docs/DECISION_LOG.md](docs/DECISION_LOG.md).

## Fundamental research question

> **Can we create an artificial neural architecture whose components are as small and computationally efficient as possible, yet which, through interaction and learning over time, develops increasingly complex cognitive capabilities collectively?**

This is the central question NÉMESIS MCA must answer. It asks whether a population of minimal, adaptive neural components can acquire capabilities through their interactions, rather than relying on one large, monolithic model. The architecture must be evaluated as a whole: the capabilities of individual components, the capabilities that arise from their interaction, and the computational cost of both.

### Primary deployment objective: run locally on ordinary hardware

The first major engineering constraint is that the resulting AI should run locally on conventional hardware. CPU-only execution is mandatory as a baseline; GPU acceleration is optional and must be justified by measurements. The research must set and measure explicit budgets for RAM, CPU time, latency, storage, battery/energy use and thermal behavior. It must measure capability and resource consumption together: an architecture is not more efficient if it saves resources by losing the ability to learn or solve tasks.

The target distribution model is a single portable cognitive artifact (provisionally .nca) loaded by a separate NÉMESIS Host for Windows or Linux. Persistent personal experience/memory and the virtual world remain outside that artifact. The same cognitive artifact should be usable with different environments that implement the versioned observation/action contract.

## Current architecture direction

NÉMESIS is planned as a modular cognitive system rather than one always-active network. The first planned modules are perception, neural/representational core, memory, learning, decision, metabolic resource management and adaptation. Other modules (curiosity, consolidation, introspection, social cognition or language) are added only when a clear task and measurable benefit justify them.

**Modules are integrated one at a time.** The first cognitive module proposed for validation is Perception because every later capability depends on trustworthy observations and strict information boundaries. A small platform/test harness is built first, but it is not counted as a cognitive module.

The project maintains three parallel workstreams:
- **Cognition:** research and development of the current cognitive module.
- **World:** NÉMESIS WORLD — El Patio, sensors, objects, actions and learning tasks.
- **Efficiency and evidence:** benchmarks, ablations, reproducibility, CI and resource measurement.

The workstreams can operate in parallel, but only one cognitive module can be in active implementation/integration at a time.

## NÉMESIS WORLD — El Patio

The initial environment is a small 2D pixel-art training world. It begins with one agent, a small room/patio, a handful of objects and simple actions. Its purpose is to test perception and early learning, not to simulate a whole city immediately.

Later stages may add rooms, buildings, streets, NPCs and larger social systems. The same interface will also support separate learning environments such as a library, reading tasks, research tasks and tool use. The world is a training/evaluation environment, not a permanent dependency of the final AI or its host.

## NÉMESIS Observer

A separate local observer will provide read-only views of:
- the virtual world;
- neural activity and active/dormant modules;
- memory and retrieval;
- decisions and action outcomes;
- CPU, RAM, GPU, NVMe and latency;
- evaluations, benchmarks and an event timeline.

The Observer must not fabricate internal thoughts or interfere with official benchmark runs.

## Principles

- Evidence before novelty claims.
- Measure capability and resource use together.
- Prefer the simplest mechanism that works.
- Separate programmed priors from acquired knowledge.
- Preserve provenance and uncertainty in memory.
- Respect the agent's perceptual limits.
- Reproducibility over impressive demonstrations.
- Local-first, offline-capable, and free-to-use tooling wherever practical.
- Build and validate one cognitive module at a time.
- Do not turn NVMe into a substitute for active RAM; use it for persistent, indexed, on-demand memory.

## Repository structure

The initial research documents 1–7 remain useful background. New direction and planning documents are grouped under:
- docs/vision/ — owner-approved project direction;
- docs/design/ — architecture, world and Observer contracts;
- docs/planning/ — sequential module gates and three-agent responsibilities;
- docs/experiments/ — evaluation and compute/CI policies;
- docs/research/ — literature and source register.

The implementation structure will be created only after the design is reviewed and the owner explicitly authorizes implementation.


## Laboratorio visual independiente

La rama de investigación `research/patio-vision-lab` contiene [NÉMESIS Visual Research Lab — Patio](labs/patio-vision/). Es un laboratorio CPU-first, local y sin dependencias externas obligatorias para estudiar percepción visual antes de integrar cualquier módulo cognitivo. Su especificación está en [Patio-Lab 0](docs/world/PATIO_LAB_0_SPEC.md), el contrato en [VISUAL_PERCEPTION_CONTRACT.md](docs/design/VISUAL_PERCEPTION_CONTRACT.md) y el protocolo en [PATIO_VISION_LAB_PROTOCOL.md](docs/experiments/PATIO_VISION_LAB_PROTOCOL.md).

El primer smoke test sólo verifica determinismo, separación básica entre observación y ground truth, y replay reproducible. No constituye validación de visión ni autoriza el núcleo cognitivo.
