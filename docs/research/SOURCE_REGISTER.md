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


## Fuentes incorporadas para Patio Vision Lab

| ID | Title | Authors | Year | Venue/status | DOI/arXiv/stable URL | Accessed | Evidence type | Relevant claim | Limitations | Code/data/license |
|---|---|---|---:|---|---|---|---|---|---|---|
| SRC-PV-0001 | A Computational Approach to Edge Detection | John Canny | 1986 | IEEE TPAMI | https://doi.org/10.1109/TPAMI.1986.4767851 | 2026-12-01 | Peer-reviewed | Criterios de detección, localización y respuesta única para el baseline clásico. | No aporta semántica ni garantiza rendimiento en pixel-art. | Paper |
| SRC-PV-0002 | MobileNets: Efficient Convolutional Neural Networks for Mobile Vision Applications | Andrew G. Howard et al. | 2017 | arXiv/preprint | https://arxiv.org/abs/1704.04861 | 2026-12-01 | Preprint | Convoluciones depthwise separable como alternativa compacta. | Cifras externas no son benchmarks de Patio. | Paper |
| SRC-PV-0003 | Searching for MobileNetV3 | Andrew Howard et al. | 2019 | arXiv/preprint | https://arxiv.org/abs/1905.02244 | 2026-12-01 | Preprint | Trade-offs de MobileNetV3, resolución, alpha y medición móvil. | Hardware/dataset externos; requiere benchmark local. | Paper |
| SRC-PV-0004 | Object-Centric Learning with Slot Attention | Francesco Locatello et al. | 2020 | arXiv/preprint | https://arxiv.org/abs/2006.15055 | 2026-12-01 | Preprint | Slots permutables y descubrimiento de entidades como hipótesis posterior. | Slots no garantizan objetos correctos; coste y K abiertos. | Paper/code linked |
| SRC-PV-0005 | Simple Online and Realtime Tracking | Alex Bewley et al. | 2016 | arXiv/preprint | https://arxiv.org/abs/1602.00763 | 2026-12-01 | Preprint | Kalman + asignación IoU como referencia de tracking explicable. | Oclusiones largas y sprites requieren evaluación propia. | Paper |
| SRC-PV-0006 | Revisiting active perception | Ruzena Bajcsy et al. | 2017 | Review | https://pmc.ncbi.nlm.nih.gov/articles/PMC6954017/ | 2026-12-01 | Secondary | Cambiar punto de vista como mecanismo para resolver oclusión bajo coste. | No prueba la política propuesta en Patio. | Review |
| SRC-PV-0007 | VICReg: Variance-Invariance-Covariance Regularization | Adrien Bardes et al. | 2022 | arXiv/preprint | https://arxiv.org/abs/2105.04906 | 2026-12-01 | Preprint | Candidato autosupervisado sin negativos con regularización explícita. | No demuestra utilidad en pixel-art ni CPU local. | Paper |
| SRC-PV-0008 | Deterministic Implementations for Reproducibility in Deep Reinforcement Learning | A. Nagarajan, S. Warnell, P. Stone | 2018 | arXiv/preprint | https://arxiv.org/abs/1809.05676 | 2026-12-01 | Preprint | Controlar RNG y distinguir determinismo de replicabilidad. | Contexto RL; se usa como guía metodológica. | Paper |
