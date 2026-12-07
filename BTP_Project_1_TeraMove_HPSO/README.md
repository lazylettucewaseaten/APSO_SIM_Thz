# TeraMove: Context-Aware Reconfiguration of Indoor THz Access Points

**B.Tech Project, Department of Computer Science and Engineering, IIT Bhilai (July – December 2026)**

| | |
|---|---|
| Team | Ashish Ranjan (12340370), Arpit Bhomia (12340340) |
| Supervisor | Dr. Anand M. Baswade |
| Report | [`Report_v3.pdf`](Report_v3.pdf) (latest, source in `report_src_v3/`) · earlier versions [`Report_v2.pdf`](Report_v2.pdf), [`Report.pdf`](Report.pdf) |
| Presentation | [`Presentation.pptx`](Presentation.pptx) (PDF: [`Presentation.pdf`](Presentation.pdf)) |
| Paper | [`paper/main.pdf`](paper/main.pdf) |

## Summary

Terahertz (THz) links need a clear line of sight, so indoors the people who use the network are
also what blocks it. TeraMove keeps an indoor THz network working as crowds form and move. It
starts from a minimum-AP layout found by an earlier MILP study and, whenever a human-density map
shows that coverage has fallen below 90 %, adapts the access points with a **four-tier cascade**:

1. **Tier 1** – check coverage, do nothing if it is enough;
2. **Tier 2** – steer the beams (azimuth and beamwidth), no movement;
3. **Tier 3** – also change AP heights (2.0–3.0 m);
4. **Tier 4** – move APs anywhere on the ceiling (full 3D repositioning).

Each tier is solved by one **tier-constrained (hierarchical) particle swarm optimizer, HPSO**,
that only unlocks that tier's variables. Tier 4 is seeded with a **crowd-aware greedy layout**,
and a **Hungarian assignment** decides which AP goes to which new position so that the total
travel is minimal.

Key results (30 crowds per experiment): a crowd lowers coverage to **44.0 %**; beams and heights
recover only **+6.8 pp**; full repositioning restores **99.0 %** and meets the target for every
crowd at **83.5 m** of movement, which the Hungarian matching reduces by **20.5 %**. Over three
crowd shifts TeraMove keeps **98.9 %** coverage, against 59.8 % (standard PSO) and 61.5 % (GA).
See [`results/RESULTS.md`](results/RESULTS.md).

## Built upon (baseline)

| Baseline | Location | What we take from it |
|---|---|---|
| **MILP placement of THz APs** (prior study on the same floor) | [`baseline/milp_code/`](baseline/milp_code/), [`baseline/MILP_baseline_paper.pdf`](baseline/MILP_baseline_paper.pdf) | The 14-AP initial layout (positions, heights, azimuths), the floor plan with walls, the 5 dB SINR threshold and the coverage target. |

**New in this project:** the simulator `code/chsr_sim` (physical model, crowd model, SINR maps),
the four-tier cascade, the tier-constrained PSO, the crowd-aware greedy seed, the Hungarian
displacement minimisation, the comparison methods (standard PSO, GA, nearest-neighbour), the
evaluation pipeline `code/teramove_eval`, the interactive dashboard, the tests and the paper.

## Folder structure

```
BTP_Project_1_TeraMove_HPSO/
├── README.md                  this file
├── Report.pdf                 B.Tech project report
├── Presentation.pptx / .pdf   final presentation (30 min)
├── baseline/                  MILP placement study (prior work, the baseline)
│   ├── milp_code/             MILP code (PuLP): SINR/coverage, beamwidth, height, mobility studies
│   └── MILP_baseline_paper.pdf
├── code/
│   ├── chsr_sim/              simulator and optimizers (main package)
│   ├── teramove_eval/         experiments, raw results (JSON), figure/number generation
│   ├── studies/               early prototype and study scripts (July–September 2026)
│   ├── demo/                  FastAPI back end + React dashboard
│   ├── tests/                 unit tests (12)
│   ├── requirements.txt
│   └── pytest.ini
├── paper/                     research paper (LaTeX source, figures, tables, PDF)
│   └── long_version/          extended version of the paper
├── results/                   RESULTS.md, colour figures, earlier studies, demo video
├── docs/                      proof-of-concept document, demo video script
├── report_src/                LaTeX source of the report, TikZ diagrams, figure script
└── presentation_src/          slide builder (python-pptx) and assets
```

## Main code files

| File | What it does |
|---|---|
| `code/chsr_sim/config.py` | All model and optimizer parameters |
| `code/chsr_sim/environment.py` | Floor plan with walls and materials, synthetic crowd generator |
| `code/chsr_sim/physics.py` | Path loss, absorption, walls, sector antenna gain, human blockage, SINR and coverage maps (Numba) |
| `code/chsr_sim/optimizer.py` | Tier-constrained PSO (`apso_optimize`), fitness, particle decoding, Hungarian matching |
| `code/chsr_sim/greedy_seed.py` | Crowd-aware greedy layout that seeds the Tier-4 swarm |
| `code/chsr_sim/baselines.py` | Standard (flat) PSO, genetic algorithm, nearest-neighbour matching |
| `code/chsr_sim/visualization.py` | Floor, density, AP placement and SINR plots |
| `code/teramove_eval/run_short.py` | All experiments of the paper/report (commission, tiers, temporal, density), 30 seeds, parallel |
| `code/teramove_eval/make_short_assets.py` | Paper figures, tables and number macros from the raw results |
| `code/teramove_eval/run.py` | Shared helpers and the extended evaluation (convergence, weight sensitivity) |
| `code/demo/api.py`, `code/demo/dashboard/` | Interactive demonstration (FastAPI + React) |
| `code/tests/test_legacy_fixes.py` | Unit tests of the physical model and the optimizer |
| `report_src/make_figures.py` | Colour figures of the report |

## Setup and how to run

Python 3.10+.

```bash
cd code
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt pytest pulp

python -m pytest -q tests                                   # 12 passed

PYTHONPATH=. python -m teramove_eval.run_short --exp all    # all experiments, ~40 min on 16 cores
PYTHONPATH=. python -m teramove_eval.make_short_assets      # writes ../paper/figures, tables, numbers.tex
```

Single experiments: `--exp commission | tiers | temporal | density`. Environment variables:
`TM_SEEDS` (number of seeds, default 30), `TM_RESULTS` (output folder).

Report and slides:

```bash
python report_src/make_figures.py                           # report figures (run from the project root)
cd report_src && pdflatex main.tex && pdflatex main.tex     # Report
python presentation_src/build_deck.py                       # Presentation.pptx (needs python-pptx)
```

Interactive demo:

```bash
cd code/studies && PYTHONPATH=.. python ../demo/api.py      # back end on http://localhost:8000
cd code/demo/dashboard && npm install && npm run dev        # dashboard
```

The report uses Times (as in IEEE publications). The slides use the free font *EB Garamond*.

## Results at a glance

| Experiment | Key number |
|---|---|
| Coverage of the MILP layout under a crowd | 44.0 % |
| After Tier 2 / Tier 3 / Tier 4 | 48.3 % / 50.8 % / 99.0 % |
| Tier-4 movement, Hungarian vs nearest-neighbour | 83.5 m vs 105.0 m (−20.5 %) |
| Three crowd shifts: TeraMove / standard PSO / GA | 98.9 % / 59.8 % / 61.5 % |
| One step, all crowd sizes: TeraMove / PSO / GA | 97.6 % / 62.9 % / 64.5 % |

## Follow-on work

The SafeMove project (Arpit Kumar and Saurav Gupta) builds on this code and the MILP baseline and
adds coverage-safe move scheduling, rate-aware power control with sleep, and a study of user
association.
