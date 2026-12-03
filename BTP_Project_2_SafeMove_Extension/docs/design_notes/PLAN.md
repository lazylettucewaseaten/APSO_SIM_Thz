# TeraMove extension: power, sleep and transition-aware handover (plan)

Written 2026-11-10, after Phase 0 tests (scratchpad scripts phase0*.py).

## 1. Goal

Keep the original TeraMove unchanged (Sec. III channel model, density map, MILP layout,
commissioning, Tiers 1 to 4 with HPSO, greedy seed, Hungarian matching) and add:

1. AP power control and sleep (energy).
2. A handover model: every change of a user's serving AP is counted and costs an interruption.
3. Transition-aware movement: service is evaluated while APs move, and the move is
   scheduled so that users keep service.

User association is not a decision variable. In this model the strongest AP is optimal and
unique for every layout, crowd and power vector (proof: `TeraHertz-short/association_proof/`).

## 2. Phase 0 evidence (30 tier crowds unless stated)

| Finding | Number |
|---|---|
| Radiated power with minimum-power control, Tier 1 / Tier 4 | -75% / -50%, coverage unchanged |
| APs that serve no crowd cell (can sleep), Tiers 1-3 / Tier 4 | about 6.5 of 14 / 0.1 of 14 |
| Load-aware association gain (full-buffer and load-coupled) | 0.0 pp in every crowd |
| Crowd weight that changes AP because of the Tier-4 move | 24.2% |
| Parallel move (current assumption): duration, lowest coverage, outage per served user | 73.8 s, 27.2% (start 44.0%), 24 s |
| One AP at a time, idle first: duration, lowest coverage, outage | 417.5 s, 42.3%, 158 s |

## 3. Model additions (Sec. III physics unchanged)

* **Power.** Each AP has a power factor p_a in {0} U [p_min, 1] of 20 dBm; p_a = 0 is sleep.
  The simulator already applies a per-AP `power` field.
* **Energy.** Awake AP: P_static + p_tx / eta_PA; sleeping AP: P_sleep; movement:
  P_act * distance / v. P_static, eta_PA, P_sleep and P_act have no validated THz source,
  so every result is given over a sweep.
* **Handover.** A handover is a change of the serving AP of a crowd cell between two time
  steps while the cell stays covered. Each one costs t_HO of interruption (beam training;
  swept). A3-style hysteresis (margin H dB) for the temporal experiment.
* **Transition.** APs move on straight 3D lines at v = 0.2 m/s. Time step 1 s. The crowd is
  frozen during a move. Coverage, serving AP and handovers are recorded at every step.

## 4. Algorithms

* **JPS: joint power and sleep (per snapshot).** Strongest-AP association; APs that serve
  no crowd cell sleep; Yates fixed point gives the minimum powers that keep every served
  cell at SINR >= 5 dB + margin. Starting from full power the iteration decreases
  monotonically and converges; coverage never drops.
* **Wave scheduler (main new algorithm).** Input: the matched start and end layouts.
  Output: start times of the AP moves, grouped in waves. APs are taken in priority order
  (idle APs first, then by the coverage they add on arrival); an AP joins the current wave
  if the simulated coverage during the wave stays at or above the starting coverage,
  otherwise it waits for the next wave. Objective: short makespan and low outage with no
  dip below the start.
* **Transit power control.** A moving AP that serves no user while in transit sleeps, so it
  does not interfere.
* **Beam tracking in transit (optional).** A moving AP re-steers its beam at each step to
  keep its current users.
* **Handover-aware fitness (optional).** HPSO fitness minus kappa * (handover weight).

## 5. Experiments (new runner `teramove_eval/run_ext.py`, results in `results_ext/`)

* Scenarios: tiers (30 crowds), temporal (3 shifts x 30 seeds), density levels (4 x 30),
  same seeds and crowd model as the short paper.
* Arms: TeraMove (full power, parallel move); + JPS; + wave scheduler; + transit power
  control; full system; one-AP-at-a-time; flat PSO and GA with the same post-processing.
* Metrics: final coverage; lowest coverage and outage-seconds during the move; makespan;
  handovers and multi-handovers; radiated and network power; energy over the crowd
  dwell time including actuation; sleeping APs; displacement; runtime.
* Sweeps: t_HO, P_static, eta_PA, P_act, v.
* Statistics: 95% CIs and Wilcoxon tests, as in the short paper.

## 6. Code (no existing file changes)

| File | Content |
|---|---|
| `chsr_sim/power.py` | gain matrix (via physics internals), Yates, JPS |
| `chsr_sim/transition.py` | transition simulator, handover counting, wave scheduler, transit power control |
| `teramove_eval/run_ext.py` | experiments |
| `teramove_eval/make_ext_assets.py` | figures, tables, number macros |
| `tests/test_ext.py` | Yates monotonicity and feasibility, coverage never drops, scheduler never dips below start, reproduction of short-paper coverages |

## 7. Schedule

| Phase | Work | Time |
|---|---|---|
| 1 | power.py, transition.py, tests | 1 day |
| 2 | run_ext.py, full runs | 0.5 to 1 day |
| 3 | figures, tables, macros | 0.5 day |
| 4 | paper | 1 to 2 days |

## 8. Risks

* The wave scheduler may not beat both baselines on makespan and dip together; then it is
  reported as a Pareto trade-off.
* The transit model (AP transmits while moving, beam kept until arrival) must be stated;
  beam tracking and transit sleep are the controls that address it.
* t_HO and the THz power numbers are uncertain; sweeps cover them.
