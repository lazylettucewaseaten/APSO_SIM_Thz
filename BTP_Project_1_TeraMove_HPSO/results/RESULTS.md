# TeraMove: Results

All numbers below come from the raw simulation results in
`code/teramove_eval/results_short/*.json` (30 independent seeds per experiment).
They are computed by `code/teramove_eval/make_short_assets.py` (paper) and
`report_src/make_figures.py` (grey figures in `figures_grey/`). Values are means; where shown,
`±` is the half-width of the 95 % Student-t confidence interval. Paired comparisons use the
two-sided Wilcoxon signed-rank test on the same crowds.

Setup in short: 32 m × 20 m × 3 m floor of the IIT Bhilai engineering building, 300 GHz,
10 GHz bandwidth, 20 dBm per AP, 14 APs from the MILP baseline, 5 dB SINR threshold,
90 % coverage target, synthetic crowds of circular clusters (radius 2 m).
"Coverage" means density-weighted coverage: the share of *people* whose cell reaches 5 dB SINR.

---

## 1. Static baseline (MILP layout)

| Quantity | Value |
|---|---|
| APs needed by the MILP for 100 % coverage (5 dB SINR) | 14 |
| APs for 90 % coverage, SINR threshold 1 dB → 5 dB | 9 → 10 |
| APs for 90 % coverage, narrow (60–75°) vs wide (90–120°) beams | 15 vs 10 |
| Peak SINR gain from variable AP height (2.0–3.0 m) | +20 % |
| Empty-floor coverage of the commissioned layout in our simulator | 97.5 % |

Figure: `figures_grey/grey_thz_sinr_heatmap.png`, `figures_grey/fig_milp.png`.

## 2. Effect of a crowd on the static layout

| Quantity | Value |
|---|---|
| Coverage of the commissioned layout under a 9-cluster crowd | **44.0 %** |
| Same crowds, if human-body loss is switched off | 97.7 % |
| Share of the crowd whose design-time AP is still the strongest | 98.9 % |

**Meaning.** The crowd, not the layout, causes the outage, and switching users to another AP
cannot help, because the other APs are blocked too.

## 3. Contribution of each tier (experiment *Tiers*, 30 crowds, all tiers forced)

| Tier | Coverage (%) | Gain (pp) | Total movement (m) | Actuation (s) | Optimizer time (s, 1 core) |
|---|---|---|---|---|---|
| Baseline | 44.0 ± 3.2 | – | 0.0 | 0 | – |
| Tier 2 (beams) | 48.3 ± 3.2 | +4.3 | 0.0 | 0 | 3.6 |
| Tier 3 (height) | 50.8 ± 3.1 | +2.5 | 1.4 | 2.9 | 3.9 |
| Tier 4 (3D move) | **99.0 ± 0.4** | +48.2 | 83.5 | 73.8 | 66.8 |

* Tier 4 meets the 90 % target on **100 %** of the crowds.
* Tier 2 gives 7.8 % of the total improvement at zero physical cost.
* Hungarian matching vs nearest-neighbour matching, Tier-4 movement: **83.5 m vs 105.0 m**
  (−20.5 %, Wilcoxon p < 0.001), coverage unchanged.

**Meaning (Q1, Q2).** In dense crowds, beams and heights saturate (+6.8 pp together). Only
repositioning restores the target. It costs about 83.5 m of total movement and about a minute of
actuation; the Hungarian step removes one fifth of the movement for free.

Figures: `fig_tiers.png`, `fig_tiers_box.png`, `fig_hungarian.png`, `fig_runtime.png`.

## 4. Three crowd shifts in a row (experiment *Temporal*, 30 runs × 3 steps)

Coverage before → after adaptation (%), and total movement over the three steps.

| Method | t0 | t1 | t2 | Mean coverage | Total movement |
|---|---|---|---|---|---|
| Static layout | 42.7 | 43.1 | 43.3 | 43.0 % | 0 m |
| Re-association + Tier 2 | 42.7 → 47.0 | 43.0 → 48.0 | 43.5 → 48.4 | 47.8 % | 0 m |
| Standard PSO | 42.7 → 54.4 | 41.0 → 62.9 | 37.3 → 62.0 | 59.8 % | 47.0 m |
| Genetic algorithm | 42.7 → 58.3 | 36.5 → 64.0 | 30.9 → 62.2 | 61.5 % | 124.3 m |
| **TeraMove** | 42.7 → **98.9** | 28.5 → **99.0** | 27.1 → **98.7** | **98.9 %** | 265.0 m |

TeraMove reaches Tier 4 at every step and meets the target in 100 % of the steps. Movement per
step: 87.5 m, 89.2 m, 88.3 m. Coverage *before* adapting falls at t1 and t2 because the layout of
the previous step was tuned for a different crowd.

Figure: `fig_temporal.png`.

## 5. All methods against crowd size (experiment *Density*, 4 levels × 30 crowds)

Coverage (%) after one adaptation step; total movement (m) in brackets.

| Method | 3 clusters | 6 clusters | 9 clusters | 12 clusters | All |
|---|---|---|---|---|---|
| Static layout | 49.4 | 45.7 | 43.0 | 40.6 | 44.7 |
| Static + re-association | 49.4 | 45.7 | 43.0 | 40.6 | 44.7 |
| Re-association + Tier 2 | 57.6 | 51.1 | 47.5 | 44.7 | 50.2 |
| Standard PSO | 79.5 (25.0) | 64.7 (13.6) | 57.7 (12.1) | 49.9 (8.4) | 62.9 (14.8) |
| Genetic algorithm | 82.8 (39.2) | 62.1 (24.3) | 59.0 (26.7) | 54.0 (24.9) | 64.5 (28.8) |
| **TeraMove** | **96.4** (150.9) | **99.7** (96.5) | **99.0** (83.4) | **95.3** (78.7) | **97.6** (102.4) |

* TeraMove meets the 90 % target in 99.2 % of the events; PSO and GA are significantly lower
  (Wilcoxon p < 0.001 for both).
* The extra movement of TeraMove buys about 35 pp of coverage over standard PSO.

Figures: `fig_density.png`, `fig_tradeoff.png`.

## 6. One adaptation, step by step (run shown in the paper, step t0)

Commissioned layout → crowd arrives → coverage 41.2 % → TeraMove re-angles and moves the APs by
75.4 m in total → coverage 97.6 %.
Figures: `grey_fig2a_aps_before.png` … `grey_fig2f_sinr_after.png`.

## 7. Optimizer convergence (extended evaluation)

Best fitness of standard PSO and GA over 60 iterations, 30 runs each
(`code/teramove_eval/results/convergence.json`). Both rise slowly with wide confidence bands,
which is why TeraMove restricts the search per tier and seeds Tier 4.
Figure: `fig_convergence.png`.

---

## Folder contents

| Path | Content |
|---|---|
| `figures_grey/` | Grey, book-style figures used in the report and slides |
| `earlier_studies/` | Plots, logs and tables from the first prototype phase (July–September 2026): fitness-weight configurations A–D, greedy vs swarm, interactive runs. Superseded by the final evaluation above. |
| `media/TeraMove_demo.mp4` | Screen recording of the interactive demonstration |
| `../code/teramove_eval/results_short/` | Raw JSON results of the final evaluation |
| `../code/teramove_eval/results/` | Raw JSON results of the extended evaluation (convergence, weight sensitivity) |
