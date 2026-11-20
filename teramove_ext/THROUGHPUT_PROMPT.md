# Prompt: throughput study for the TeraMove extension

Work in `teramove_ext/`. Read `APPROACH.md`, `PLAN.md`, `RESULTS.md`, `config.py`, `power.py`,
`transition.py`, `run.py` and `make_assets.py` first, end to end, before writing anything.
Also read `teramove_h/network.py` (`thz_capacity`), `teramove_h/config.py` (THz terms) and
`teramove_h/association.py` (airtime model): reuse their rate model instead of inventing one.

## Context

Every result of the extension so far is about **coverage** (share of crowd weight with
SINR >= 5 dB), outage time, handovers and energy. Nothing measures **throughput**. That is a
gap, and it may change the story:

- JPS (power control + sleep) lowers each AP to the minimum power that keeps its cells at
  SINR >= 5 dB + margin. Coverage does not drop, but SINR is pushed down towards the
  threshold, so per-user rate probably drops. Sleeping APs also remove interference, which
  raises SINR for some cells. The net effect on throughput is unknown.
- Sleep concentrates users on fewer APs, so the airtime share per user drops.
- Smart transit, ESS and the parallel move give similar coverage curves but may give
  different data delivered during the move.
- Each handover costs t_HO of interruption; that is lost data, not only lost time.
- Phase 0 found 0.0 pp gain from load-aware association **for coverage**. That may not hold
  for throughput, where load matters.

Goal: add throughput as a first-class metric everywhere coverage is measured today, find
how each block of the extension (JPS, margin, sentinels, schedules, smart transit,
handovers, crowd density) changes it, and say honestly where it helps and where it hurts.

## Rate model (state every assumption in `config.py` with an ASSUMED tag where unvalidated)

1. Spectral efficiency per cell: `se = min(log2(1 + SINR), SE_MAX)` if SINR >= 5 dB, else 0.
   Use `SE_MAX = 6 b/s/Hz` and `B = 10 GHz` as in `teramove_h/config.py`. The noise in
   `chsr_sim/config.py` (-64 dBm = -174 + 100 + 10 dB NF) already assumes 10 GHz; if B is
   swept, the noise must scale with it.
2. Link rate `c = B * se`. SINR comes from `power.serve(G, p)`; do not recompute physics.
3. Load: each crowd cell holds users in proportion to its density weight. Set the total
   user count N_USERS in `config.py` (ASSUMED, sweep e.g. 20, 50, 100). Each AP time-shares
   its airtime among its users (equal airtime, as in `teramove_h/association.py`), so a user
   in cell c served by AP a gets `c_c * 1 / N_a`. Also report the proportional-fair and the
   equal-rate (max-min) split as a check; pick one as the main metric and say why.
4. Metrics per snapshot: sum throughput (Gb/s), mean user throughput, 5th-percentile user
   throughput (cell-edge, the one reviewers care about), Jain fairness, share of users
   below a rate target R_MIN (ASSUMED, sweep e.g. 1, 5, 10 Gb/s), and mean SINR / mean SE
   of served users.
5. During a move: the same metrics on every time step of `transition.simulate`, plus
   **data delivered during the move** (integral of sum throughput, Gb) and **data lost**
   versus a reference that is at its final layout from t = 0. Subtract handover
   interruption: a user with a handover loses t_HO of its rate at that step.

## Questions to answer (one table or figure each)

Q1. JPS vs full power on every tier layout and every margin (0, 3, 6 dB): how much sum,
    mean and 5th-percentile throughput is lost for the radiated-power saving? Is the
    loss driven by lower SINR, by SE cap no longer binding, or by fewer awake APs?
    Separate the three effects (e.g. run JPS without sleep, and sleep without power cut).
Q2. A throughput-aware variant of JPS: Yates target set from a rate target instead of the
    SINR margin, `gamma_c = max(gamma, 2^(R_c/B) - 1)` (as `teramove_h/power.py` does).
    Trace the energy-vs-throughput Pareto front over margin and R_MIN. This is the main new
    result if JPS turns out to cost throughput.
Q3. Sentinel APs (floor_keep 0, 0.5, 0.8, 1): what do they do to throughput (more awake
    APs = more airtime but more interference)?
Q4. Schedules (parallel, parallel_smart, sequential, waves, ess_smart): throughput trace
    during the move, minimum sum throughput, data delivered and data lost during the move,
    5th-percentile during the move. Does the coverage ranking hold for throughput?
Q5. Handovers: data lost to handover interruption over t_HO in {5, 20, 100} ms, next to
    data lost to outage. Is handover cost still negligible when measured in bits?
Q6. Crowd density (4 levels): how throughput per user scales with crowd size and how much
    of the gap is load (airtime) vs blockage (SINR).
Q7. Association: re-test load-aware association (e.g. the `teramove_h` GAP / PACE solver or
    a simple max-min re-association) for throughput, since strongest-AP is only proven
    optimal for coverage. Report the gain or confirm zero, either is a finding.
Q8. Sensitivity: N_USERS, SE_MAX (4.5, 6, 8), B (5, 10, 20 GHz), R_MIN. One parameter at a
    time, main setting otherwise.

## Rules

- Do not change existing behaviour. Coverage numbers in `RESULTS.md` must reproduce exactly;
  add a test for that. New code goes in one new module (e.g. `teramove_ext/throughput.py`)
  plus extra keys in the `event()` output of `run.py`. Reuse `serve`, `gain_matrix`, `jps`,
  `yates`, `Move` and `simulate`; extend `simulate` with an optional rate callback rather
  than copying it.
- Same seeds, crowds and common random numbers as the existing experiments. Mean +- 95% CI
  and paired Wilcoxon tests, same as `RESULTS.md`.
- Add one small check in `tests/test_ext.py`: throughput is zero for uncovered cells, never
  exceeds B * SE_MAX per AP, and full power with no sleep reproduces the plain SINR rates.
- Figures and tables through `make_assets.py`; add a "Throughput" section to `RESULTS.md`
  and a short section to `APPROACH.md`. Keep the existing figure style.
- Start with a Phase 0: a scratchpad script on 5 tier crowds that answers Q1 and Q4
  roughly. Show me those numbers and a one-paragraph read before the full runs, because
  they decide whether Q2 (throughput-aware JPS) becomes the headline.
- Report negative results plainly. If JPS costs 40% of cell-edge throughput, say so and
  quantify the trade-off; do not hide it behind coverage.
- Every value with no THz source (N_USERS, R_MIN, traffic split) is ASSUMED and swept.

## Deliverables

1. `teramove_ext/throughput.py`, changes to `run.py`, `make_assets.py`, `config.py`, tests.
2. `results/*.json` with the new keys; full rerun log.
3. RESULTS.md section with tables for Q1-Q8 and figures: throughput-vs-power Pareto
   (Q2), throughput trace during the move per schedule (Q4), CDF of user throughput
   full power vs JPS (Q1), data lost per cause (Q5), throughput vs crowd level (Q6).
4. A five-line summary at the top: what throughput adds to the paper's claims and what
   it weakens.
