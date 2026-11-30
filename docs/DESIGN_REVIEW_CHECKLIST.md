# NÉMESIS MCA — Design Review Checklist

Use this checklist when reviewing the research and architecture proposal.

## Scientific integrity
- [ ] Claims are supported by traceable sources.
- [ ] Preprints and peer-reviewed results are distinguished.
- [ ] Prior art is searched across adjacent terminology.
- [ ] Novelty claims are scoped and cautious.
- [ ] Hypotheses are falsifiable.
- [ ] Negative results and limitations are acknowledged.

## Architecture
- [ ] Components have explicit responsibilities.
- [ ] Interfaces and event schemas are specified.
- [ ] Neural and non-neural mechanisms are separated.
- [ ] No component exists solely to make the architecture look sophisticated.
- [ ] The renderer is separate from cognition.
- [ ] Perceptual boundaries prevent hidden-state leakage.
- [ ] Memory tracks provenance and uncertainty.
- [ ] Growth is bounded and reversible.
- [ ] The intended artifact, host, persistent memory and world have separate boundaries.
- [ ] Module activation can be event-driven or multi-rate without unbounded scheduling.
- [ ] Modules can be validated and frozen one at a time.

## Efficiency
- [ ] Resource budgets state assumptions.
- [ ] CPU-only execution is considered.
- [ ] CPU, RAM, IO, latency and storage are measurable.
- [ ] Energy claims require direct measurement.
- [ ] Baselines use equivalent conditions.
- [ ] Capability is evaluated alongside resource consumption.
- [ ] NVMe is used for persistent indexed memory, not as a drop-in replacement for active RAM.
- [ ] GPU is optional and its transfer costs are included.

## Experimental quality
- [ ] Baselines and ablations are included.
- [ ] Tasks test transfer and retention, not only memorization.
- [ ] Repeated runs and seeds are planned.
- [ ] Metrics and acceptance criteria are defined in advance.
- [ ] Failure conditions are explicit.
- [ ] Results can be reproduced.
- [ ] Observer/logging overhead is excluded or measured in official benchmarks.

## Practicality and governance
- [ ] MVP is small enough for a modest computer.
- [ ] Dependencies and licenses are audited.
- [ ] Offline operation is possible after setup.
- [ ] No paid service is mandatory.
- [ ] Development milestones are testable.
- [ ] Three-agent file boundaries and review responsibilities are explicit.
- [ ] Only one cognitive module is in active implementation/integration.
- [ ] GitHub Actions and Hugging Face usage states actual free-tier limitations.
- [ ] CI and remote compute are optional; local reproduction remains possible.

## Approval
- [ ] All required deliverables are present.
- [ ] Open questions are clearly listed.
- [ ] Owner has reviewed and explicitly approved implementation.
