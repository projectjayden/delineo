# Delineo Use Cases — Semester Research Repository

**Authors:** Jayden Zhang & Xuanyi Wang (Delineo Use Cases Team)

This repository documents a semester-long research program that runs the [JHU Delineo](https://delineo.jhu.edu/) mobility epidemic engine **locally** (no website or web server) to stress-test methods from Chang et al., [*Mobility network models of COVID-19 explain inequities and inform reopening*](https://doi.org/10.1038/s41586-020-2923-3) (*Nature* 589, 2021). The wrapper in `scripts/delineo_local.py` imports the engine from the neighboring `../Simulation` checkout, blocks network calls, and exports reproducible CSVs and provenance.

For setup details, output schemas, and pilot workflows, see **[docs/local-workflow.md](docs/local-workflow.md)**.

---

## Research progression (four stages)

| Stage | Focus | Highlights |
| --- | --- | --- |
| **1 — Usage study** | Map how Delineo is used in practice vs. published experiments | Chang-gap replication, ideas deck (`docs/ideas-study.md`) |
| **2 — Toy-world deep dive** | Occupancy caps, schedules, equal rotation on an 80-person synthetic world | 700+ CAP/DMP runs, validation tables (`docs/cap-deep-dive-methods.md`) |
| **3 — Three-city upscaling** | Real U.S. zones (Barnsdall OK, Silver Spring MD, …) at city scale | Cross-city cap vs. lockdown synthesis (`docs/city-scale-upscaling-report.md`) |
| **4 — Final capstone** | **5 U.S. cities**, **4 official DMP viruses** + **Delta/Omicron co-circulation**, **5 literature interventions** (*Science*, *Nature*, *PNAS*, *Nature Communications*, *Nature Human Behaviour*) | **~3,880+ validated local runs**, zero DMP fallbacks |

---

## Key deliverables

| Asset | Path |
| --- | --- |
| Final presentation (15-min amalgamation) | [`docs/Delineo-Final-Capstone.pptx`](docs/Delineo-Final-Capstone.pptx) |
| Final written report | [`docs/capstone-final-report.md`](docs/capstone-final-report.md) |
| Three-city upscaling report | [`docs/city-scale-upscaling-report.md`](docs/city-scale-upscaling-report.md) |
| CAP / DMP deep-dive methods | [`docs/cap-deep-dive-methods.md`](docs/cap-deep-dive-methods.md) |

Slide notes, PDFs, and per-study result trees live under `docs/` and `results/` respectively.

---

## Quick start

**Prerequisites:** Python 3.12, and `../Simulation` with `simulator/runner.py` (and DMP DB for `dmp_mode: required`).

```bash
cd delineo
python -m venv .venv
.venv/bin/pip install -r requirements-local-lock.txt

# Smoke-test the offline runner (synthetic 40-person teaching fixture)
.venv/bin/python scripts/delineo_local.py run --output runs/my-first-run

# Unit tests (8 tests)
.venv/bin/python -m unittest discover -s tests -v
```

On Windows, use `.venv\Scripts\python.exe` instead of `.venv/bin/python` (see [local-workflow.md](docs/local-workflow.md)).

**Example study pipelines** (after data prep; see each report for full flags):

```bash
.venv/bin/python -u scripts/cap_deep_study.py prepare && .venv/bin/python -u scripts/cap_deep_study.py execute
.venv/bin/python -u scripts/city_scale_study.py --zones 74 71 68
.venv/bin/python -u scripts/capstone_study.py prepare && .venv/bin/python -u scripts/capstone_study.py execute
```

Generated run outputs go to `runs/`; large local inputs under `data/local/` — both are gitignored.

---

## Repository layout

| Path | Purpose |
| --- | --- |
| `scripts/delineo_local.py` | Offline runner, validation, memory limits, CSV export |
| `scripts/*_study.py`, `analyze_*.py`, `build_*_deck.py` | Semester study drivers, analysis, and deck builders |
| `configs/` | Experiment JSON (teaching pilots, CAP/DMP arms, capstone zones) |
| `tests/` | Unit tests for the local wrapper |
| `docs/` | Reports, methods, and presentation decks |
| `results/` | Aggregated CSVs and figures per study |

Historical notebook (`delineo use_case-demo.ipynb`) and early slides (`xuanyi_jayden.pdf`) are preserved for context.