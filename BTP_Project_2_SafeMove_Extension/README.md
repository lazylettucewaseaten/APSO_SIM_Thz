# SafeMove: User Association, Power Control and Move Scheduling for Movable Indoor THz Access Points

*An extension of TeraMove*

**B.Tech Project, Department of Computer Science and Engineering, IIT Bhilai (July – December 2026)**

| | |
|---|---|
| Team | Arpit Kumar (12340350), Saurav Gupta (12341940) |
| Supervisor | Dr. Anand M. Baswade |
| Report | [`Report_v4.pdf`](Report_v4.pdf) (latest, source in `report_src_v4/`) · earlier versions [`Report_v3.pdf`](Report_v3.pdf), [`Report_v2.pdf`](Report_v2.pdf) and [`Report.pdf`](Report.pdf) |
| Presentation | [`Presentation.pptx`](Presentation.pptx) (PDF: [`Presentation.pdf`](Presentation.pdf)) |
| Project paper | [`Paper_v2.pdf`](Paper_v2.pdf) (latest, source in `paper/project_paper_v2/`) · earlier version [`Paper.pdf`](Paper.pdf) |
| Papers | SafeMove: [`paper/main.pdf`](paper/main.pdf) · TeraMove-H: [`paper/teramove_h/main.pdf`](paper/teramove_h/main.pdf) · Association proof: [`paper/association_proof/association_proof.pdf`](paper/association_proof/association_proof.pdf) |

## Summary

Terahertz (THz) access points (APs) need a clear line of sight, so indoors the people who use the
network are also what blocks it. The TeraMove project (Project 1) restores coverage by steering
beams, changing AP heights and, as a last step, moving the APs on ceiling rails. This project asks
what a real deployment needs beyond the right final layout, in two stages:

1. **Stage A – TeraMove-H.** Adds four fixed Wi-Fi APs and two electronic steps that run before any
   AP moves: an airtime-aware user association solved by **PACE** (Lagrangian airtime prices,
   slot cuts and ejection chains) and **Yates minimum-power control with sleep**. An escalation
   tries re-association, then power control, then beams, and only then moves APs.
2. **Stage B – SafeMove.** Keeps the TeraMove placement unchanged and looks *inside* the move. A
   **proof** shows that the strongest AP is the optimal association at an SINR threshold of 0 dB
   or more; the **ESS** scheduler with **smart transit** starts each AP at the earliest time that
   keeps coverage at its value before the move; **RA-JPS** puts idle APs to sleep and lowers the
   others with per-user targets that keep 90 % of each user's rate.

Key results: PACE finds the exact optimum in **99.4 %** of 1800 association instances (greedy
84.1 %); TeraMove-H satisfies **84.4 %** of users at 1 Gb/s (static network 44.8 %) and cuts THz
power by **62.1 %**. Over 240 moves SafeMove keeps coverage at or above its starting value in
**99 %** of moves (all APs at once: 4 %), with **18.5 %** less outage and **15.1 %** less lost data
for a move only **1.04×** as long; RA-JPS saves **25.1 %** of network power for a **3.1 %**
throughput loss (uniform 3 dB margin: 8.8 %), and energy per bit falls by **22.1 %**.
See [`results/RESULTS.md`](results/RESULTS.md).

## Built upon (baseline)

| Baseline | Location | What we take from it |
|---|---|---|
| **MILP placement of THz APs** (prior study) | [`baseline/milp_code/`](baseline/milp_code/), [`baseline/MILP_baseline_paper.pdf`](baseline/MILP_baseline_paper.pdf) | The 14-AP layout (positions, heights, azimuths), the floor plan, the 5 dB SINR threshold |
| **TeraMove: 4-tier HPSO cascade** (Project 1, Ashish Ranjan and Arpit Bhomia) | [`code/chsr_sim/`](code/chsr_sim/), [`code/teramove_eval/`](code/teramove_eval/) | The simulator (channel, crowd, SINR), the tier-constrained PSO, the greedy seed, the Hungarian matching and the Tiers / Temporal / Density experiments, used unchanged |

**New in this project:** the TeraMove-H simulator and methods (`code/teramove_h/`: hybrid THz/Wi-Fi
model with individual people, PACE, exact and LP association baselines, Yates power control, GA
search on per-room rails, the escalation), its experiments and figures (`code/experiments/`,
`code/plots/`), the SafeMove package (`code/teramove_ext/`: gain matrix, strongest-AP rule, JPS
and RA-JPS, transition simulator, ESS, waves, smart transit, throughput, handover and energy
accounting), the association proof, 67 tests, two papers, the report and the slides.

## Folder structure

```
BTP_Project_2_SafeMove_Extension/
├── README.md                  this file
├── Report.pdf                 B.Tech project report (45 pages)
├── Presentation.pptx / .pdf   final presentation (30 min)
├── baseline/                  MILP placement study (prior work)
│   ├── milp_code/             MILP code (PuLP): SINR/coverage, beamwidth, height, mobility studies
│   └── MILP_baseline_paper.pdf
├── code/
│   ├── chsr_sim/              TeraMove simulator and HPSO (baseline, unchanged)
│   ├── teramove_eval/         TeraMove experiments and stored results (baseline, unchanged)
│   ├── teramove_h/            Stage A: TeraMove-H simulator, PACE, power control, escalation
│   ├── experiments/           Stage A experiments E1–E6
│   ├── plots/                 Stage A paper figures, tables and numbers
│   ├── results/               Stage A raw results (JSON) and commissioned layout
│   ├── teramove_ext/          Stage B: SafeMove (power, transition, throughput, energy, runs, figures)
│   ├── tests/                 Stage A and simulator tests
│   ├── requirements.txt
│   └── pytest.ini
├── paper/                     SafeMove paper (main.tex/pdf, numbers.tex, figures)
│   ├── teramove_h/            TeraMove-H paper
│   └── association_proof/     proof that the strongest AP is the optimal association
├── results/                   RESULTS.md, RESULTS_detailed.md, figures (colour)
├── docs/                      design notes (approach, plans, technical note) and research notes
├── report_src/                LaTeX source of the report, TikZ diagrams, figure script
└── presentation_src/          slide builder (python-pptx), diagrams, charts, photos
```

## Main code files

| File | What it does |
|---|---|
| `code/teramove_h/association.py` | Greedy GAP, **PACE**, exact ILP and LP bounds (HiGHS), max-SINR and threshold-offload rules |
| `code/teramove_h/power.py` | Per-user SINR targets from airtime slack, Yates minimum-power iteration |
| `code/teramove_h/evaluator.py` | Inner problem: association, sleep rounds, power control |
| `code/teramove_h/cascade.py` | TeraMove-H escalation and every baseline and ablation |
| `code/teramove_h/optimizer.py` | GA and PSO search (flat or tier-restricted), Hungarian matching per room |
| `code/teramove_h/channel.py`, `network.py`, `crowd.py`, `antenna.py` | Refined THz and Wi-Fi link model, crowd of bodies, SINR and capacity |
| `code/experiments/run_experiments.py` | Stage A experiments: model check, main, regime, temporal, association, sensing |
| `code/plots/make_paper_assets.py` | Stage A figures, tables and `paper/teramove_h/numbers.tex` |
| `code/teramove_ext/power.py` | Gain matrix, strongest-AP rule, Yates, JPS, network power |
| `code/teramove_ext/transition.py` | Move simulator (plain and smart transit), handovers, schedules incl. **ESS** |
| `code/teramove_ext/throughput.py` | Rate model, throughput metrics, **RA-JPS** targets, association check |
| `code/teramove_ext/energy.py` | Energy of one adaptation |
| `code/teramove_ext/run.py` | Stage B experiments (Tiers, Temporal, Density; 240 moves) |
| `code/teramove_ext/make_assets.py` | Stage B figures and detailed results tables |
| `code/teramove_ext/make_paper.py` | `paper/numbers.tex` and the SafeMove paper figures |
| `report_src/make_figures.py` | Colour figures of the report |
| `presentation_src/build_deck.py` | Builds `Presentation.pptx` |

## Setup and how to run

Python 3.10+.

```bash
cd code
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt          # add pulp only for the MILP baseline

python -m pytest -q -p no:cacheprovider tests teramove_ext/tests     # 67 passed (~18 s)
```

Stage B, SafeMove:

```bash
PYTHONPATH=. python -m teramove_ext.run --exp all     # 240 moves, ~25 min; teramove_ext/results/*.json
PYTHONPATH=. python -m teramove_ext.make_assets       # teramove_ext/figures, teramove_ext/RESULTS.md
PYTHONPATH=. python -m teramove_ext.make_paper        # ../paper/numbers.tex and ../paper/figures
```

Single experiments: `--exp tiers | temporal | density`.

Stage A, TeraMove-H:

```bash
PYTHONPATH=. python -m experiments.run_experiments --exp all   # ~1.4 h on 22 cores; results/*.json
PYTHONPATH=. python plots/make_paper_assets.py                 # ../paper/teramove_h/{figures,tables,numbers.tex}
```

Single experiments: `--exp legacy main regime temporal assoc sensing`. Environment variables:
`TMH_SEEDS` (default 30), `TMH_RESULTS` (default `results/`).

Report and slides (from the project folder):

```bash
python report_src/make_figures.py                          # report charts from the stored JSON
cd report_src && pdflatex main.tex && pdflatex main.tex    # Report
cd ../presentation_src && sh build_diagrams.sh && python build_deck.py   # Presentation.pptx
soffice --headless --convert-to pdf ../Presentation.pptx --outdir ..    # Presentation.pdf
```

The report uses Times (as in IEEE publications). The slides use the free font *EB Garamond*.

## Results at a glance

| Experiment | Key number |
|---|---|
| PACE / greedy exactly optimal (1800 instances) | 99.4 % / 84.1 % |
| Satisfied users at 1 Gb/s: static / TeraMove-H | 44.8 % / 84.4 % |
| THz transmit power with minimum-power control | 1.40 W → 0.53 W (−62.1 %) |
| Moves keeping coverage at the starting value: all at once / SafeMove | 4 % / 99 % |
| SafeMove vs all at once: outage, data lost, duration | −18.5 %, −15.1 %, × 1.04 |
| Power saved / throughput lost: 3 dB margin vs RA-JPS | 25.6 % / 8.8 % vs 25.1 % / 3.1 % |
| Energy per delivered bit, 10-minute dwell | −22.1 % |
