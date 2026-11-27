# NÉMESIS MCA — Project Charter

## Vision

Investigate and build, if evidence supports it, a compact artificial cognitive architecture that develops useful capabilities through interaction with a persistent virtual environment while managing its own computational expenditure.

NÉMESIS is not intended to reproduce a biological human brain. It is an artificial agent inspired by selected ideas from cognitive science, developmental robotics, machine learning, and neuroscience.

## Primary research question

Can an agent with a small initial computational footprint learn incrementally from experience, preserve useful knowledge, adapt to unfamiliar situations, and allocate computation selectively without its resource requirements growing in direct proportion to accumulated experience?

## Research hypotheses

These are hypotheses to test, not established facts:

- H1 — Adaptive computation: an agent that learns when and where to allocate computation can reduce measured resource use while maintaining task performance against an appropriate baseline.
- H2 — Event-driven processing: processing only relevant state changes can reduce unnecessary computation in environments with long periods of low novelty.
- H3 — Structured episodic-to-semantic consolidation: a memory system that extracts reusable knowledge while retaining provenance can improve retrieval and generalization under bounded storage.
- H4 — Selective curiosity: choosing exploratory actions by expected learning value relative to computational and environmental cost can improve learning efficiency.
- H5 — Modular growth: adding or specializing small modules only when justified by persistent capability gaps can improve capacity per unit of resource cost.
- H6 — Offline consolidation: selective replay and counterfactual simulation during low-activity periods can improve retention or planning without requiring continuous full-world simulation.

Each hypothesis must have measurable outcomes, competing explanations, baselines, ablations, and explicit failure criteria.

## Non-goals

- Claiming to create consciousness, sentience, or a human-equivalent mind.
- Claiming to recreate a real child's psychology.
- Using a large language model as an unquestioned cognitive substitute.
- Maximizing parameter count or visual realism.
- Building a complete city before validating the cognitive core.
- Treating emergent-looking behavior as proof of understanding.
- Making novelty claims without prior-art research.

## Target virtual environment

A persistent, modest 2D pixel-art world, initially small and instrumented. It may eventually contain a home, family members, neighbors, school, park, streets, shops, animals, objects, weather, schedules, and social interactions.

The environment must distinguish:
1. The complete simulator state.
2. The agent's actual observations.
3. The agent's internal beliefs and memories.
4. The renderer's visual representation.

The cognitive system must only receive information available through its configured sensors or communication channels.

## Initial developmental framing

The first demonstration may use an agent placed in a world with a nominal developmental starting point equivalent to a five-year-old character. This is a simulation design choice, not a claim of biological equivalence.

All initial knowledge, skills, language, memories, and programmed priors must be explicitly documented. The system must distinguish prior initialization from knowledge acquired during the experiment.

## Constraints

- Local-first and offline-capable after dependencies are obtained.
- No mandatory paid APIs, cloud compute, subscriptions, or hosted inference.
- Prototype should target a modest CPU-only computer, with 8 GB RAM as a minimum design target and 16 GB preferred.
- GPU acceleration is optional, not a prerequisite.
- Keep renderer and cognitive engine decoupled.
- Prefer Python for research prototypes and Godot for the 2D environment, subject to evidence and benchmarking.
- Use permissively licensed dependencies where practical; audit every license before adoption.

## Definition of success for the design phase

The design phase is complete only when:
- The state of the art and prior art are documented.
- Novelty claims are carefully scoped.
- A coherent architecture is specified.
- A small, feasible MVP is defined.
- Baselines and experiments can test the core hypotheses.
- Resource budgets and assumptions are explicit.
- Risks and failure criteria are documented.
- The owner has reviewed and approved the design.

## Project owner approval gate

No implementation phase begins until the project owner explicitly approves the design deliverables and authorizes implementation.