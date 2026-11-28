"""NÉMESIS MCA — Identity Grounding Lab.

Self-contained, CPU-only, offline research laboratory that studies whether a
small artificial agent can learn, from experience alone (no hidden identifiers,
no semantic labels), to:

  1. identify persistent entities (re-identification),
  2. build a memory of instances across time and episodes,
  3. ground language reference (words -> entities).

The lab implements a synthetic pixel-art world, seven identity systems
(oracle + seven comparison systems), seven mandatory scenarios, a language
grounding module, automated tests and reproducible multi-seed experiments.

Only numpy + Python stdlib are required at runtime.
"""

__version__ = "2.0.0"
