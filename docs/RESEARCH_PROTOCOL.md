# Research Protocol and Scientific Standards

## 1. Search strategy

Search primary and secondary literature across relevant terms, including but not limited to:

- developmental robotics; developmental learning; embodied cognition
- event-driven computation; sparse neural computation; conditional computation
- spiking neural networks; local learning rules; neuromorphic computing
- continual/lifelong learning; catastrophic forgetting; replay; consolidation
- associative memory; episodic memory; semantic memory; memory compression
- intrinsic motivation; curiosity; information gain; empowerment
- world models; model-based reinforcement learning; counterfactual planning
- modular networks; dynamic architecture; progressive networks; mixture of experts
- adaptive computation; early exit; conditional execution; resource-aware learning
- metacognition; self-monitoring; learning-to-learn; meta-learning

Search related terms in adjacent fields. Record search date, databases, queries, inclusion criteria, and exclusion criteria.

## 2. Source quality

Prioritize:
1. Peer-reviewed papers and established conference proceedings.
2. Carefully documented preprints, clearly labeled as preprints.
3. Official project papers and technical reports.
4. Reproducible open-source implementations.
5. Patents and technical disclosures for prior-art awareness.
6. Secondary commentary only for orientation, not as sole evidence.

For each source record:
- Full title and authors.
- Year and publication venue/status.
- DOI, arXiv ID, or stable URL.
- Date accessed.
- Main claim relevant to NÉMESIS.
- Evidence type and limitations.
- Code/data availability and license, if applicable.

## 3. Novelty assessment

For each proposed contribution:
- Define the mechanism precisely.
- Identify alternate names and related terminology.
- Search papers, citations, repositories, benchmarks, and patents.
- Identify the closest prior approaches.
- Explain the exact difference, if any.
- State whether novelty is established, plausible but unverified, or not supported.

Never use absolute claims such as "nobody has done this" without a defensible systematic review. Prefer scoped statements such as "we did not find an implementation combining X and Y under conditions Z in the sources searched as of [date]."

## 4. Hypothesis quality

Every hypothesis must specify:
- Independent variable.
- Dependent variable(s).
- Controlled variables.
- Baseline(s).
- Experimental environment and task.
- Sample size or repeated-run plan.
- Evaluation metrics.
- Expected result.
- Null or competing explanation.
- Failure threshold.

## 5. Fair comparisons

Compare systems under matched:
- Hardware.
- Environment and observations.
- Training data and interaction budget.
- Number of trials and random seeds.
- Evaluation tasks.
- Hyperparameter tuning effort.

Report both capability and resource consumption. A lower resource number is not an improvement if task performance collapses.

## 6. Required resource metrics

At minimum:
- Peak and average RAM.
- CPU utilization and CPU time.
- Wall-clock latency per decision.
- Events processed per second.
- Number of active modules/units.
- Parameters and persistent memory size.
- Energy use when a reliable meter is available.
- Performance per resource unit, with the formula stated.

Do not infer energy efficiency solely from FLOPs, sparsity, or CPU utilization.

## 7. Reproducibility

Record:
- Code commit or release.
- Dependency versions.
- Operating system and hardware.
- Configuration files.
- Random seeds.
- Dataset/environment version.
- Exact commands.
- Raw results and analysis scripts.

Keep raw results separate from interpreted summaries. Do not discard negative results.

## 8. Safety and developmental framing

The virtual character is a simulated agent. Avoid claims of real child development, consciousness, emotions, or subjective experience. The world should be a controlled research environment, not a substitute for human subjects research. If future work involves real people or sensitive data, stop and obtain appropriate ethical and legal review.