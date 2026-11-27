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
