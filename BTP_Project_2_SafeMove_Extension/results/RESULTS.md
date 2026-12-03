# SafeMove and TeraMove-H: Results

All numbers below come from the stored simulation results:

* Stage B, SafeMove: `code/teramove_ext/results/{tiers,temporal,density}.json` (240 moves),
  summarized by `code/teramove_ext/make_paper.py` into `paper/numbers.tex`;
* Stage A, TeraMove-H: `code/results/*.json` (30 seeds per experiment), summarized by
  `code/plots/make_paper_assets.py` into `paper/teramove_h/numbers.tex` and `paper/teramove_h/tables/`.

Grey figures in `figures_grey/` are re-plotted from the same JSON files by
`report_src/make_figures.py`; the colour figures in `figures/` come from
`code/teramove_ext/make_assets.py`. Values are means; `±` is the half-width of the 95 %
Student-t confidence interval. Paired comparisons use the Wilcoxon signed-rank test on the same
crowds (common random numbers). The full tables of every experiment are in
[`RESULTS_detailed.md`](RESULTS_detailed.md).

---

## Part A. TeraMove-H (hybrid THz + Wi-Fi, association and power)

Setup: 120 people (59.3 active users on average), demand 1 Gb/s per user, 14 THz APs on per-room
rails, 4 fixed Wi-Fi APs, 30 seeds.

### A1. Main comparison

| Method | Satisfied users (%) | Displacement (m) | THz power (W) | THz APs off |
|---|---|---|---|---|
| Static network | 44.8 ± 3.1 | 0.0 | 1.40 | 0.0 |
| Wi-Fi only | 6.8 ± 0.2 | 0.0 | 0.00 | 14.0 |
| TeraMove | 50.9 ± 2.5 | 11.8 | 1.40 | 0.0 |
| THz-only cascade | 77.2 ± 2.5 | 25.8 | 0.55 | 4.2 |
| Threshold offload | 83.0 ± 2.8 | 23.3 | 0.51 | 4.3 |
| Flat PSO | 78.3 ± 2.5 | 22.4 | 0.45 | 4.4 |
| Flat GA | 87.3 ± 2.7 | 30.4 | 0.61 | 3.9 |
| **TeraMove-H** | **84.4 ± 2.6** | 24.7 | 0.53 | 4.0 |

* TeraMove-H is +39.6 pp over the static network; re-association alone (T0) gives 51.6 %, the beam
  stage without movement 58.9 %.
* The Wi-Fi layer adds 7.2 pp (THz-only cascade 77.2 %).
* The flat GA serves 2.9 pp more users but moves the APs 30.4 m instead of 24.7 m; TeraMove-H moves
  18.8 % less. The two are points on a service-movement trade-off.
* TeraMove's fitness targets density-weighted grid coverage and it has no Wi-Fi layer, so under the
  "satisfied users at 1 Gb/s" metric it reaches 50.9 %.

**Meaning.** Electronic steps (association, Wi-Fi offload, power control) and moving APs both
matter; the escalation uses the cheap steps first.

Figures: `figures_grey/h_main.png`, `figures_grey/h_layout_grey.png`.

### A2. Power control

| Quantity | Value |
|---|---|
| THz APs switched off | 4.0 of 14 |
| Total THz transmit power | 1.40 W → 0.53 W (−62.1 %) |
| Satisfaction / displacement without power control | 84.4 % / 24.7 m (identical) |

**Meaning.** Yates minimum-power control changes only the power, never the users served.
Figure: `figures_grey/h_power.png`.

### A3. Association optimality (1800 instances against the exact ILP)

| Demand (Gb/s) | 0.1 | 0.25 | 0.5 | 1 | 2 |
|---|---|---|---|---|---|
| Greedy optimal (%) | 56.7 | 74.7 | 89.2 | 100.0 | 100.0 |
| PACE optimal (%) | 97.2 | 99.7 | 100.0 | 100.0 | 100.0 |
| PACE certified (%) | 56.4 | 70.6 | 84.7 | 100.0 | 100.0 |
| Users short, greedy | 320 | 123 | 40 | 0 | 0 |
| Users short, PACE | 11 | 1 | 0 | 0 | 0 |

* Overall: PACE optimal in 99.4 % of instances (greedy 84.1 %), certified in 82.3 %; every
  certificate is correct.
* Shortfall summed over all instances: greedy 483 users, PACE 12 (−97.5 %). PACE better in 282
  instances, worse in none. Worst case: PACE 2 users short (96.6 % of optimum), greedy 7 (87.0 %).
* Slot cuts make the bound tight: LP floor equals the optimum in 35.7 % of instances without cuts,
  94.8 % with them.
* Median run time: greedy 0.27 ms, PACE 0.62 ms, exact ILP 34.0 ms.

Figure: `figures_grey/h_assoc.png`.

### A4. Demand regime, drifting crowds and sensing error

* At 0.1 Gb/s re-association alone serves 94.2 % and 80 % of snapshots need no movement; at
  2 Gb/s it serves 41.7 % and every snapshot needs movement.
* TeraMove-H beats threshold offload by 1.8, 2.0, 1.5, 0.9 pp at 0.1, 0.25, 0.5, 1 Gb/s
  (p < 10⁻³); at 2 Gb/s −0.1 pp (p = 0.64).
* In 98.7 % of the 457 escalated snapshots the PACE bound proves that no association could reach
  the target.
* Drifting crowd (6 epochs): TeraMove-H 87.9 % with 77.5 m cumulative movement; flat GA 90.1 %
  with 97.2 m; TeraMove 53.9 %; static 43.0 %.
* Position error σ = 0 / 0.25 / 0.5 / 1 m: satisfaction 84.4 / 68.0 / 63.6 / 62.8 %.

Figures: `figures_grey/h_regime.png`, `figures_grey/h_regime_map_grey.png`.

---

## Part B. SafeMove (service during the move, power, energy)

Setup: the TeraMove simulator and layouts, unchanged (reproduced exactly, largest coverage
difference 0.0). 240 moves: Tiers (30), Temporal (30 × 3 = 90), Density (4 levels × 30 = 120).
50 users, rate floor 5 Gb/s, 10 GHz, spectral-efficiency cap 6 b/s/Hz, AP speed 0.2 m/s,
time step 1 s. Coverage before a move: 40.1 % on average.

### B1. Service during the move (all 240 moves)

| Schedule | Lowest coverage (%) | Moves with a dip | Outage per user (s) | Data lost (Tb) | Lowest throughput (Gb/s) | Duration (s) |
|---|---|---|---|---|---|---|
| TeraMove (all APs at once) | 25.3 ± 1.4 | 96 % | 25.1 ± 1.1 | 10.12 ± 0.46 | 186 | 81.0 ± 3.7 |
| One at a time | 37.5 ± 1.4 | 47 % | 189.7 ± 10.2 | 62.76 ± 4.22 | 252 | 473.7 ± 19.4 |
| Waves | 40.1 ± 1.6 | 3 % | 41.4 ± 2.2 | 15.64 ± 1.00 | 246 | 145.0 ± 9.0 |
| All at once + smart transit + RA-JPS | 32.0 ± 1.4 | 72 % | 20.3 ± 1.0 | 8.41 ± 0.45 | 225 | 81.0 ± 3.7 |
| **SafeMove** (ESS + smart transit + RA-JPS) | **40.8 ± 1.6** | **1 %** | **20.5 ± 1.0** | **8.60 ± 0.49** | **246** | **84.0 ± 3.9** |
| ESS + smart, uniform 3 dB margin | 40.7 | 1 % | 20.4 | 11.98 (+18.3 %) | 224 | 84.0 |
| ESS + smart, share kept ρ = 90 % | 40.7 | 1 % | 20.5 | 9.92 (−2.1 %) | 235 | 84.0 |

* SafeMove vs TeraMove: coverage kept in 99 % of moves (TeraMove 4 %, average dip 14.9 pp);
  outage −18.5 %, data lost −15.1 %, duration × 1.04 (all p < 0.001).
* 5th-percentile user rate during the move: 1.83 Gb/s vs 1.38 Gb/s.
* The only dips (1 %) follow a forced placement (0.8 % of moves). ESS planning: 34.1 s per move on
  one core.
* Tier-4 move (30 crowds): coverage falls from 44.0 % to 27.1 % when all APs leave at once;
  SafeMove's lowest is 44.2 %. Per experiment, lowest coverage TeraMove → SafeMove:
  27.1 → 44.2 % (Tiers), 24.6 → 33.7 % (Temporal), 25.4 → 45.2 % (Density).

**Meaning.** The order of the moves decides whether users are worse off during the move. The
power rule during the move matters as much: a 3 dB margin loses 18.3 % *more* data than
TeraMove although coverage is the same, so SafeMove keeps 100 % of each user's rate in transit.

Figures: `move_coverage.png`, `move_throughput.png`, `schedules.png`, `per_experiment.png`,
`dip_cdf.png`, `crowd_map_grey.png`.

### B2. Power rules after the move (240 layouts)

| Power rule | Awake APs | Radiated (W) | Network power saved | Sum throughput | 5th-pct. user rate |
|---|---|---|---|---|---|
| Full power (TeraMove) | 14.0 | 1.40 | – (98.0 W) | – (532 Gb/s) | – (3.02 Gb/s) |
| Sleep only | 12.4 | 1.24 | 11.2 % | +0.2 % | 0.0 % |
| JPS, 0 dB margin | 12.4 | 0.63 | 42.1 % | −18.0 % | −7.0 % |
| JPS, 3 dB margin | 12.4 | 0.96 | 25.6 % | −8.8 % | +1.3 % |
| JPS, 6 dB margin | 12.4 | 1.07 | 19.8 % | −4.3 % | +0.9 % |
| RA-JPS, ρ = 100 % | 12.4 | 1.18 | 14.4 % | +0.3 % | +0.2 % |
| **RA-JPS, ρ = 90 %, 5 Gb/s floor** | 12.4 | 0.97 | **25.1 %** | **−3.1 %** | +1.2 % |

* 29.0 % of served users are above the 18 dB cap at full power; without the cap the 3 dB loss
  would be 12.1 %.
* RA-JPS saves 54.9 % on Tier-1 layouts (6.5 APs sleep) and 16.9 % on Tier-4 layouts (0.1 sleep).

Sensitivity (throughput loss / power saved):

| Setting | 3 dB margin | RA-JPS |
|---|---|---|
| Main (10 GHz, cap 6 b/s/Hz, 50 users) | 8.8 % / 25.6 % | 3.1 % / 25.1 % |
| Cap 8 b/s/Hz | 11.3 % / 25.6 % | 3.9 % / 23.6 % |
| Cap 4.5 b/s/Hz | 5.5 % / 25.6 % | 2.7 % / 26.9 % |
| Bandwidth 20 GHz | 10.7 % / 28.0 % | 4.2 % / 29.8 % |
| Bandwidth 5 GHz | 11.2 % / 35.5 % | 2.0 % / 23.2 % |
| 100 users | 9.2 % / 25.6 % | 2.0 % / 20.3 % |
| 20 users | 7.0 % / 25.6 % | 3.5 % / 28.8 % |

**Meaning.** Sleep is free; the throughput cost comes from lowering power. Per-user targets that
keep a share of each user's rate save the same power for about a third of the loss.

Figures: `power_rules.png`, `power_front.png`.

### B3. Handovers and association

| Interruption per handover | TeraMove: data lost | SafeMove: data lost | Share of outage loss |
|---|---|---|---|
| 5 ms | 0.89 Gb | 1.15 Gb | about 0.01 % |
| 20 ms (main) | 3.56 Gb | 4.59 Gb | about 0.03–0.05 % |
| 100 ms | 17.81 Gb | 22.96 Gb | about 0.15–0.25 % |

* A move makes 23.9 % of the crowd change AP; handovers per user 0.24 (TeraMove) and 0.33
  (SafeMove; all-at-once with smart transit 0.31).
* At 5 dB no cell has two usable APs (largest crowd share: 0.00 %). PACE and a proportional-fair
  re-association move no user. At −5 dB, 0.28 % of the crowd gets a choice, for a 0.12 % gain.

**Meaning.** Handovers are cheap in bits; association in the single-channel THz model has no
choice to make, as the proof in `paper/association_proof/` shows.

### B4. Energy over a 10-minute crowd dwell time

| System (rule during move / after move) | Energy | Saved | Data | Energy per bit | Change |
|---|---|---|---|---|---|
| TeraMove: all at once, full / full | 66.1 kJ | – | – | 0.231 nJ/bit | – |
| TeraMove + 3 dB rule after | 51.8 kJ | 20.4 % | −7.9 % | 0.185 nJ/bit | −13.6 % |
| ESS + smart, 3 dB / 3 dB | 48.3 kJ | 25.5 % | −8.4 % | 0.170 nJ/bit | −18.6 % |
| **SafeMove: ρ 100 % / ρ 90 %** | **49.3 kJ** | **23.8 %** | **−2.2 %** | **0.163 nJ/bit** | **−22.1 %** |
| ESS + smart, ρ 90 % / ρ 90 % | 48.6 kJ | 24.9 % | −2.6 % | 0.161 nJ/bit | −22.8 % |

Assumed hardware (swept): PA efficiency 2 %, static 2 W, sleep 0.2 W, actuator 10 W. Saving of
SafeMove: 26.8 % at 1 % PA efficiency, 13.0 % at 20 %; 26.7 % at 0.5 W static, 20.6 % at 5 W.

Figure: `energy.png`.

### B5. Crowd size (Density experiment)

| Crowd | Users | Link rate (Gb/s) | Users per busy AP | Mean user rate (Gb/s) | 5th pct. (Gb/s) | RA-JPS power saved |
|---|---|---|---|---|---|---|
| Low (3 clusters) | 17 | 43.0 | 3.0 | 14.2 | 3.4 | 66 % |
| Medium (6) | 33 | 42.5 | 3.2 | 13.1 | 3.8 | 38 % |
| High (9) | 50 | 42.7 | 3.6 | 11.9 | 3.3 | 17 % |
| Very dense (12) | 67 | 42.1 | 4.5 | 9.2 | 1.2 | 12 % |

**Meaning.** After the move the crowd no longer blocks served users (link rate about 43 Gb/s at
every level); users get slower only because more of them share each AP. Dense crowds need more
APs or bandwidth.

Figure: `crowd_levels.png`.

---

## Figures in `figures_grey/`

| File | What it shows |
|---|---|
| `h_layout_grey.png` | Commissioned hybrid deployment (14 THz sectors, 4 Wi-Fi APs) and one crowd over the THz SINR map |
| `h_main.png` | TeraMove-H vs all baselines: satisfied users and total AP displacement |
| `h_power.png` | Total THz transmit power and APs switched off per method |
| `h_assoc.png` | Share of instances where greedy and PACE are optimal and where PACE certifies optimality |
| `h_regime.png` | Satisfied users against demand for four methods |
| `h_regime_map_grey.png` | Regime map: satisfaction, share solved without movement, displacement (demand × crowd size) |
| `crowd_map_grey.png` | One Tier-4 move: crowd density, APs before and after, sleeping APs, move arrows |
| `move_coverage.png` | Mean coverage over time during the Tier-4 move for three schedules |
| `move_throughput.png` | Mean sum throughput over time during the Tier-4 move |
| `schedules.png` | Lowest coverage, outage, data lost and duration of the five schedules (240 moves) |
| `per_experiment.png` | TeraMove vs SafeMove in each experiment (lowest coverage, outage, data lost) |
| `dip_cdf.png` | Distribution of the dip below the starting coverage over all moves |
| `power_rules.png` | Network power saved and throughput lost by each power rule |
| `power_front.png` | Throughput change against power saved for margin, rate-floor and RA-JPS families |
| `energy.png` | Energy per adaptation and energy per delivered bit for four systems |
| `crowd_levels.png` | User rate and RA-JPS power saving per crowd size |
