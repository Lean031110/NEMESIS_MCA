# Scientific Source Register

Add one entry per source used in project decisions or material technical claims.

| ID | Title | Authors | Year | Venue/status | DOI/arXiv/stable URL | Accessed | Evidence type | Relevant claim | Limitations | Code/data/license |
|---|---|---|---:|---|---|---|---|---|---|---|
| SRC-0001 | Template example — replace before use | — | — | — | — | — | — | — | — | — |
| SRC-0002 | Billing and usage — GitHub Actions | GitHub Docs | current docs | Official documentation | https://docs.github.com/en/actions/concepts/billing-and-usage | 2026-11-30 | Official documentation | Standard GitHub-hosted runners are free for public repositories; private repositories use plan-dependent included compute/storage and may incur charges beyond it. | Usage limits, runner availability and policy still apply; this does not make Actions a long-running experiment server. | Documentation; no code license claim. |
| SRC-0003 | Spaces Overview | Hugging Face Docs | current docs | Official documentation | https://huggingface.co/docs/hub/spaces-overview | 2026-11-30 | Official documentation | Static Spaces are free; CPU Basic is listed as 2 vCPU/16 GB/50 GB, but compute-backed Gradio/Docker Spaces require an eligible paid plan under current docs. | Product and account eligibility can change; do not assume free CPU execution. | Documentation; see current account/plan rules. |
| SRC-0004 | Spaces ZeroGPU | Hugging Face Docs | current docs | Official documentation | https://huggingface.co/docs/hub/spaces-zerogpu | 2026-11-30 | Official documentation | ZeroGPU provides dynamic shared GPU with a daily quota; current documentation lists 5 minutes included for Free accounts. | Quota, queue priority and eligibility apply; not suitable as a guaranteed long-running training resource. | Documentation; verify quota before each experiment. |

## Evidence labels

- **Peer-reviewed:** Published in a peer-reviewed venue.
- **Preprint:** Not necessarily peer-reviewed; identify the repository.
- **Technical report:** Institutional or project report.
- **Implementation:** Source code or reproducible software.
- **Official documentation:** Product or API documentation; not independent scientific evidence.
- **Patent:** Patent application or grant; not proof of scientific effectiveness.
- **Secondary:** Review, article or commentary.

Do not use this register as a list of papers merely collected. Each source must be connected to a specific claim, design choice or open question. Product availability and free-tier limits must be rechecked when used.
