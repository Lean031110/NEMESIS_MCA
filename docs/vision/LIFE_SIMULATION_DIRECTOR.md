# NÉMESIS MCA — First Flagship Mission: The Life-Simulation Director

**Document type:** Research vision and design brief  
**Status:** Owner-requested direction; proposed research target, not a validated architecture  
**Date:** 2026-11-29  
**Implementation status:** Not authorized

## 1. Executive statement

NÉMESIS MCA's first major integrated mission, after the current cognitive research and MVP gates have been completed and the design has been approved, is to create the cognitive system that acts as the **Chief Simulation Intelligence** (the project's informal "CEO") of a persistent life-simulation game.

The system should govern a living world populated by many autonomous artificial agents. It should coordinate world-scale processes while the inhabitants pursue their own needs, goals, relationships, skills, jobs, memories and plans. The result should be a simulation in which meaningful social and economic events can emerge from the interaction of agents and world rules, rather than from a fixed script for every event.

The central research ambition is not to create a smaller language model for every character. It is to investigate whether a compact, adaptive, brain-inspired cognitive architecture can deliver useful learning, planning, memory and social behavior with substantially less computation than conventional large-model-per-agent designs.

**A large language model (LLM) is not a required component.** Language generation may be an optional interface capability. The core cognitive system must be able to perceive, remember, predict, choose actions, learn and coordinate through structured internal representations without converting every thought into natural language.

This is a research target, not a claim that NÉMESIS has already achieved it or that a brain-equivalent machine is currently known.

## 2. Mission definition: the simulation's CEO

The Chief Simulation Intelligence is a high-level director of the simulated world. It is not a chatbot that writes dialogue for every NPC, and it must not micromanage every character action.

Its possible responsibilities include:

- Maintain long-horizon world objectives and monitor whether the simulation remains coherent.
- Coordinate world-level systems such as calendar, seasons, public events, resource availability, institutions and large-scale economic conditions.
- Detect persistent imbalances, crises, opportunities and emerging conflicts.
- Decide when a world-level event, rule-governed intervention or new opportunity is warranted.
- Coordinate groups or institutions when local agents cannot resolve a world-scale problem.
- Allocate limited simulation and cognitive resources among regions, systems and agents according to relevance, urgency and expected value.
- Preserve causal continuity: world changes must have causes, consequences and an auditable history.

The director must not simply decree a desired story outcome. It may propose or schedule interventions through a constrained world-control API, but the deterministic simulation engine validates every action. It must not rewrite its own executable code, bypass game rules, fabricate observations or access an agent's private memory without an explicit in-world permission model.

### 2.1 Three levels of agency

1. **World director:** strategic, low-frequency decisions about world-scale conditions, events and resource allocation.
2. **Individual inhabitants:** local goals and decisions based on each agent's own observations, beliefs, needs, memories and relationships.
3. **Deterministic simulation engine:** physics, time, movement constraints, inventories, transactions, persistence, permissions and rule validation.

The director influences the environment in which agents act; it does not replace their agency. Inhabitants should be able to respond in unexpected ways, including ignoring a proposed opportunity or choosing conflicting goals.

## 3. The non-LLM-first principle

The project must not assume that intelligence requires a natural-language interface or that an LLM is the correct controller for every NPC.

Core cognition may use compact internal structures such as:

- Latent state vectors and recurrent state.
- Typed events, beliefs, goals, plans and action representations.
- Associative or content-addressable memories.
- Learned predictions of consequences.
- Social and spatial graphs.
- Confidence, uncertainty, urgency and resource-cost estimates.

An agent could learn that food is scarce, remember where it last found food, predict that a neighbor may trade, plan a route and negotiate using a structured action protocol. The game may render those actions as dialogue, animation or UI text, but the underlying decision need not be generated as prose.

LLM use is therefore:

- **Not required** for perception, memory retrieval, ordinary action selection, routine planning, simulation governance or learning.
- **Optional** for rich natural-language dialogue, player-facing explanations, accessibility, translation or authoring assistance.
- **Isolated and budgeted** if introduced, so an unavailable or expensive language model cannot stop the simulation's core operation.

An LLM may be used as a research comparator or development tool, but must not be silently made the cognitive foundation.

## 4. Proposed system shape

The preferred starting hypothesis is a hybrid system, not an all-neural game engine.

```text
                  CHIEF SIMULATION INTELLIGENCE
             (strategic director; low-frequency decisions)
                              |
                    world-level proposals
                              |
                  deterministic validation API
                              |
+----------------------------- WORLD ENGINE ------------------------------+
| time · physics · navigation · economy · rules · persistence · events    |
+------------------------------+------------------------------------------+
                               |
                       observations / events
                               |
             +-----------------+------------------+
             |                                    |
      INDIVIDUAL AGENTS                    WORLD MONITORING
   separate state per agent             aggregate, permitted signals
             |                                    |
   shared compact cognitive core          director's world model
   + optional specialist modules          + strategic planning
             |                                    |
   personal memory / goals               budget and event allocation
             +-----------------+------------------+
                               |
                  action proposals / messages
                               |
                 validation by world engine
```

This is a research decomposition, not an implementation specification. Interfaces, update rates, memory schemas and module boundaries must be derived and tested during design.

### 4.1 Shared cognitive core, distinct minds-in-the-simulation

A key scaling hypothesis is to share model parameters across many agents while keeping their individual state separate.

For example, a common recurrent policy or set of compact neural modules could be reused for many inhabitants. Each inhabitant would still have its own:

- Persistent identity and current internal state.
- Working state and personal episodic history.
- Beliefs with confidence and provenance.
- Needs, preferences, skills and long-term goals.
- Relationships, trust and social history.
- Learned local knowledge and uncertainty.

Sharing the model does **not** mean sharing all memories or giving every character the same personality. Individual variation should be represented in explicit state, learned parameters or small adapters, and tested for actual behavioral differentiation.

The system should distinguish at least three forms of information:

1. **Shared general capability:** reusable skills and learned regularities that are safe and useful across agents.
2. **Individual experience:** personal episodes, relationships, beliefs and preferences.
3. **World facts:** authoritative state held by the simulator, accessible only through valid observations or permitted APIs.

Online learning must be controlled. An update from one inhabitant must not silently corrupt every other inhabitant. Candidate mechanisms include private recurrent state, bounded per-agent adapters, delayed shared-skill consolidation, validation gates and rollback.

### 4.2 Metabolic self-management

Each cognitive agent and the world director should have a resource manager that estimates the value and cost of further computation.

A decision to activate a module or deepen a plan may consider:

- Expected improvement in decision quality.
- Uncertainty and novelty.
- Urgency and potential harm if the agent waits.
- Relevance to the agent's current goals.
- CPU time, memory pressure and latency.
- Whether another agent or subsystem has already computed reusable information.

The resource manager should be able to defer, simplify, batch, reuse or skip work. It must operate under hard safety and resource ceilings; it must not enter recursive self-analysis or trigger unbounded module activation.

A useful initial policy is **think only when the state or task warrants it**, rather than running a full cognitive pass on every rendered frame.

## 5. Candidate neural and cognitive approaches to investigate

No architecture is selected in advance. NÉMESIS must compare candidates against simple baselines and retain only mechanisms that improve capability per unit of measured resource use.

| Candidate | Why investigate it | Main risk / question |
|---|---|---|
| Compact recurrent networks (GRU/LSTM and alternatives) | A practical baseline for temporal context and sequential decisions | May need extra memory or planning for long-horizon behavior |
| Sparse conditional networks / mixture of experts | Activate only selected specialists for a given task or state | Routing, load balancing and memory residency can erase the savings |
| Spiking neural networks (SNNs) | Event-based signaling may suit sparse, asynchronous activity | Software simulation on ordinary CPUs is not automatically efficient; gains may depend on neuromorphic hardware |
| Predictive/world-model networks | Learn compact predictions of consequences to support planning | Model errors can be exploited and long rollouts can be expensive |
| Associative, vector-symbolic or hyperdimensional methods | Potentially compact representations and fast approximate retrieval | Not a complete cognitive architecture by themselves; capacity and accuracy must be measured |
| Modular cognitive systems with structured memory | Separate perception, memory, planning and control; execute modules selectively | Interfaces and orchestration can add overhead and create brittle behavior |
| Hybrid combinations | May balance learning, explicit constraints and computational efficiency | Complexity must be justified by ablations, not by biological resemblance |

The research must include alternatives from neuroscience, machine learning, robotics, cognitive architectures and computer systems. “More powerful” must be defined as a measurable capability profile, not more parameters or more human-like presentation.

### 5.1 Brain-inspired does not mean brain-equivalent

NÉMESIS may investigate selected principles such as sparse activation, recurrence, plasticity, local adaptation, neuromodulation-like control, memory consolidation and sleep-like offline replay. These are mechanisms to compare, not a claim that the system reproduces the human brain.

A biological analogy is useful only when it yields an implementable mechanism and a testable prediction. The project must not claim consciousness, sentience, subjective experience or human-equivalent intelligence from human-like behavior.

## 6. Scaling several autonomous agents without one model per NPC

The flagship game should test the system as a population, not only as one clever character. The following techniques are candidate design requirements:

### 6.1 Shared inference

- Reuse the same compact weights across compatible inhabitants.
- Batch observations and inference where it reduces actual wall-clock time.
- Preserve separate agent states and memories.
- Use small adapters or specialist modules only when shared behavior cannot meet a measured capability need.

### 6.2 Event-triggered and multi-rate cognition

- Do not make every agent perform full reasoning on every render frame.
- Trigger decisions on relevant events: a need threshold, a new observation, a conflict, a social invitation, a goal failure or a meaningful environmental change.
- Give nearby, active or high-risk agents more frequent updates.
- Use less frequent updates for remote agents and stable situations.
- Coalesce low-priority events without losing critical events or causal continuity.

### 6.3 Levels of simulation detail

Distant or inactive regions can use a cheaper representation when full individual cognition is not needed. For example, a remote household might advance schedules and resource flows statistically, then restore detailed agents when the player approaches or a consequential event occurs.

This must be more than freezing distant characters. A simplified simulation must preserve important state transitions and explain how the detailed state is reconstructed. Tests must detect teleporting, duplicated resources, impossible schedules and other continuity failures.

### 6.4 Memory instead of parameter growth

Accumulated experience should not automatically require a new large network for each agent. Investigate compact episodic summaries, semantic structures, skill records, retrieval and consolidation. Measure storage and retrieval cost as the population and world history grow.

### 6.5 Hierarchical decisions

Use cheaper local policies for routine actions; reserve expensive planning for unusual, uncertain or consequential decisions. The world director should reason over summaries and alerts where possible, not ingest every raw event from every inhabitant.

## 7. World-engine boundary and trust

The world engine remains the authority for physical and economic facts. Cognitive modules receive only the observations and messages available to the relevant agent or director role.

Every proposed action should be checked for:

- Valid actor, target and permissions.
- Current preconditions and resource availability.
- Spatial and temporal feasibility.
- Consistency with world rules.
- Idempotency or safe retry behavior where relevant.
- Audit trail and deterministic replay.

The director must not access private memories merely because it is the director. Information-sharing and institutional access should be explicit properties of the simulated society.

The game renderer must remain separate from cognition. Visual detail is not a substitute for cognitive capability, and the neural system should not need to process rendered pixels when structured sensory signals are sufficient for the experiment.

## 8. Experimental program for the flagship mission

The life simulator is a stress-test and integration mission. It does not replace the smaller current MVP or the requirement to validate core mechanisms first.

### 8.1 Staged evaluation

1. **Single-agent competence:** learn routines, remember events, predict consequences, plan simple goals and recover from failed plans.
2. **Small social group:** test cooperation, competition, trust, misinformation, shared resources and relationship change.
3. **Town-scale simulation:** add work, trade, institutions, schedules, social networks and world-level events.
4. **Director evaluation:** test whether the Chief Simulation Intelligence can maintain coherent long-term world dynamics without micromanaging agents.
5. **Population scaling:** increase population and event density under a fixed hardware and quality protocol. Candidate test points may include 10, 25, 50, 100 and 250 inhabitants, but these are evaluation points, not promised capacity targets.
6. **Long-duration continuity:** test save/load, offline progress, memory consolidation, causal consistency and recovery from failures.

### 8.2 Baselines

At minimum, compare:

- Deterministic rule-based inhabitants.
- One independent neural model per inhabitant.
- One shared neural model with separate agent state and memory.
- Shared model with event-triggered / adaptive computation.
- Sparse specialist or mixture-of-experts variant.
- Spiking/event-driven candidate, where a fair implementation and hardware comparison are available.
- Optional LLM-based generative-agent reference for dialogue-rich scenarios, with its model size, latency, and service/runtime cost reported.

All comparisons must use equivalent tasks, observations, world conditions, hardware, population, training budget and evaluation seeds. An LLM reference is a comparator, not the required target architecture.

### 8.3 Capability metrics

Measure outcomes such as:

- Goal completion and task success.
- Survival and fulfillment of needs.
- Planning success over increasing horizons.
- Memory retrieval accuracy and retention.
- Transfer to unfamiliar objects, routines and events.
- Social interaction consistency and relationship stability.
- Cooperation and conflict resolution.
- Adaptation to unexpected environmental changes.
- World-economy stability and resource conservation.
- Director quality: useful interventions, avoided unnecessary interventions and long-term coherence.
- Diversity of behavior without arbitrary random noise.

A believable story or attractive demo is not a substitute for quantitative evaluation.

### 8.4 Resource metrics

Report, by population size and simulation horizon:

- CPU time and CPU utilization (average and peak).
- Wall-clock latency per decision (p50, p95 and p99).
- RAM (average and peak).
- Number of parameters and active modules.
- Decisions and events processed per second.
- CPU-seconds per simulated world-hour.
- Persistent memory and storage growth per agent and per world.
- Energy consumption where reliable physical measurement is available.
- Startup, save/load and recovery costs.
- Training, consolidation and background-learning costs, not only inference costs.

Report capability and resource use together. The system does not pass merely because it uses fewer resources if agent behavior, learning or world consistency collapses. Compare efficiency frontiers, not a single flattering metric.

### 8.5 Failure criteria

The flagship direction must be reconsidered or simplified if:

- Shared inference creates indistinguishable agents or cross-agent memory leakage.
- Adaptive computation saves CPU only by ignoring important needs or events.
- Event batching or low-detail simulation breaks causality.
- SNNs or sparse models are slower or larger on the target hardware than a simple baseline.
- World-level interventions dominate local agency and make outcomes scripted.
- Learning causes unbounded memory, model growth, instability or catastrophic forgetting.
- Resource improvements disappear when training and consolidation are counted.
- The director cannot outperform a simple rule-based coordinator on the declared tasks.

Negative results are valid outcomes and must remain documented.

## 9. Relationship to the current NÉMESIS program

This mission builds on, rather than replaces, the current research direction:

- The existing cognitive MVP remains the first small scientific gate.
- The current design/research phase must be completed and reviewed.
- The resource-aware cognitive architecture must show measurable value against appropriate baselines.
- Only after owner approval and explicit implementation authorization may the project begin building the flagship simulator.
- The life simulator then becomes the first large integrated application and a demanding environment for testing multi-agent cognition, self-management and population scaling.

The mission does not authorize changes to the current MVP's hypotheses, statistical protocol or open owner decisions. Any such change requires its own evidence and decision-log entry.

## 10. Research questions to resolve before architecture selection

1. What is the smallest shared cognitive substrate that supports the required individual differences?
2. Which information should live in neural weights, recurrent state, external memory or explicit world data?
3. What is the best trigger for waking an agent or specialist module?
4. How should a controller estimate the value of more computation under strict deadlines?
5. How can one agent learn a skill without destabilizing all other agents?
6. What information can the world director aggregate without violating agent privacy or perceptual boundaries?
7. Which multi-rate or low-detail simulation methods preserve causal continuity?
8. Under which CPU, RAM and energy budgets does each candidate architecture actually win?
9. Can the system learn new skills without adding a separate model per inhabitant?
10. Which behaviors require neural learning, and which are better handled by deterministic rules?

## 11. Source-grounded prior-art starting points

These works are starting points for a fuller systematic review, not evidence that NÉMESIS has solved the same problem.

1. **Park, J. S. et al. (2023). “Generative Agents: Interactive Simulacra of Human Behavior.” UIST '23.** DOI: [10.1145/3586183.3606763](https://doi.org/10.1145/3586183.3606763). Demonstrates a Sims-inspired sandbox with 25 generative agents, memory, reflection and planning. Its architecture explicitly uses a large language model and natural-language memories. It is important prior art for emergent social simulation, but does not establish that an LLM is mandatory or that the approach is resource-efficient at large populations.

2. **Zolfagharinejad, M. et al. (2024). “Brain-inspired computing systems: a systematic literature review.” European Physical Journal B, 97, 70.** DOI: [10.1140/epjb/s10051-024-00703-6](https://doi.org/10.1140/epjb/s10051-024-00703-6). Reviews several brain-inspired computing families and motivates a broader comparison rather than assuming one mechanism is sufficient.

3. **Ayasi, B. et al. (2025). “A Practical Tutorial on Spiking Neural Networks: Comprehensive Review, Models, Experiments, Software Tools, and Implementation Guidelines.” Eng, 6(11), 304.** DOI: [10.3390/eng6110304](https://doi.org/10.3390/eng6110304). Reviews SNN methods and implementation trade-offs. Its discussion of energy savings is conditional on encoding, thresholds, time steps and hardware; it is not a guarantee of faster CPU-only software.

4. **“A comparative review of deep and spiking neural networks for edge AI neuromorphic circuits” (2025).** Frontiers in Neuroscience. DOI: [10.3389/fnins.2025.1676570](https://doi.org/10.3389/fnins.2025.1676570). Useful for contrasting conventional and spiking models in edge hardware and for identifying training and deployment trade-offs.

5. **“Neuromorphic computing at scale” (2025).** Nature, 637, 801–812. DOI: [10.1038/s41586-024-08253-8](https://doi.org/10.1038/s41586-024-08253-8). Provides a systems-level view of neuromorphic computing; conclusions must be interpreted in the context of specialized hardware and workload.

6. **“A Survey on Inference Optimization Techniques for Mixture of Experts Models” (2026).** ACM Computing Surveys. DOI: [10.1145/3794845](https://doi.org/10.1145/3794845). Recent review of inference bottlenecks and optimizations in MoE systems. It is relevant to conditional computation, but large-scale LLM MoE results cannot be assumed to transfer to small multi-agent CPU simulations.

The research team must verify complete bibliographic metadata, inspect methods and limitations, add relevant sources to `docs/research/SOURCE_REGISTER.md`, and search for adjacent terms and implementations before claiming novelty.

## 12. Decision boundary and present conclusion

**Adopted as project direction:** NÉMESIS's first major integrated mission is to serve as the Chief Simulation Intelligence of a persistent life-simulation game with a population of autonomous, individually differentiated agents.

**Design principles to carry forward:** no mandatory LLM; shared compact cognitive mechanisms where beneficial; separate per-agent state and memory; self-managed and event-triggered computation; deterministic world-rule enforcement; measurement of both capability and resource use.

**Not adopted as facts or final choices:** a specific neural architecture, SNNs as the winner, brain equivalence, consciousness, a fixed population target, a fixed RAM/CPU budget for the game, or any numerical speed/energy improvement.

**Current gate remains unchanged:** research and design only. This document does not authorize source code, prototypes, simulation code, training scripts, deployment or paid services. The owner must separately review and authorize implementation after the design and experimental gates are satisfied.
