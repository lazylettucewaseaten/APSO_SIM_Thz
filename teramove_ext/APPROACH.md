# TeraMove extension: approach and architecture

This note explains, in simple terms, everything the new paper adds on top of TeraMove and
how the parts fit together. It describes the approach only. The numbers are in
`RESULTS.md`, and the code map is in Sec. 12.

Contents:
1. The new paper in one paragraph
2. What TeraMove already does (the base we reuse)
3. What TeraMove leaves open
4. Architecture of the extended system
5. Block A: user association (why it needs no algorithm)
6. Block B: joint power control and sleep (JPS)
7. Block C: sentinel APs (optional)
8. Block D: service while the APs move (transition model and smart transit)
9. Block E: move scheduling (earliest safe start, ESS)
10. Block F: handover and energy accounting
11. Experiments, metrics and limits
12. Code map and how to run
13. Glossary
14. Throughput: rate model and rate-aware JPS

---

## 1. The new paper in one paragraph

TeraMove keeps indoor THz users covered when a crowd blocks the links. It does this by
re-steering beams, changing AP heights and, if needed, moving the APs. The new paper keeps
all of TeraMove and asks three new questions:
1. Once coverage is restored, how much power can the APs save?
2. What happens to the users **while** the APs are moving?
3. How many users must switch AP (handover), and what does that cost?

Our answers are three new blocks:
- **JPS:** idle APs sleep, and the other APs use only the power they need.
- **Smart transit:** while an AP moves, it picks the better of its old and new beam, and
  power control keeps running.
- **ESS (earliest safe start):** each AP starts its move at the earliest time that does not
  push coverage below its level before the move.

User association needs no new algorithm. We prove that serving each user from its
strongest AP is always optimal in this model. So association simply follows from where
the APs are and how much power they use. We count the handovers it causes and keep them
low.

---

## 2. What TeraMove already does (the base we reuse)

Nothing in this part is changed. The extension imports it as it is.

| Step | What it does | Code |
|---|---|---|
| Floor model | 32 x 20 grid of 1 m cells, walls and cubicles, users at 1.0 m height | `chsr_sim/config.py`, `teramove_eval/run.py` (WALLS) |
| Channel | 300 GHz free-space loss, ITU-R absorption, wall loss, flat-top sector antenna, noise of -64 dBm | `chsr_sim/physics.py` |
| Human blockage | A density map D_h(c) in [0, 1] per cell (from LiDAR in practice, from a synthetic crowd model in the evaluation). A link loses up to 20 dB if the beam passes below head height (1.6 m) through crowded cells | `chsr_sim/physics.py`, `teramove_eval/run.py` (density) |
| Coverage | A user is covered if its SINR is at least 5 dB. Coverage = covered crowd density / total crowd density | `teramove_eval/run_short.py` (coverage) |
| MILP | Picks the fewest APs (14) and their 3D spots and azimuths for full coverage of the empty floor | run once; never re-run |
| Commissioning | Starting layout of all dynamic runs: the 14 MILP positions | `run_short.commissioned` |
| 4-tier cascade | Tier 1: do nothing if coverage >= 90%. Tier 2: change beam azimuth and width only. Tier 3: also change AP height. Tier 4: also move APs on the floor (with a crowd-aware greedy seed) | `chsr_sim/optimizer.py`, `chsr_sim/greedy_seed.py`, `run_short.step_arm` |
| HPSO | The particle swarm that searches each tier, with the short-paper fitness (coverage, density coverage, bonus, movement and clustering penalties) | `chsr_sim/optimizer.apso_optimize` |
| Hungarian matching | Decides which old AP goes to which new spot so the total movement is smallest | `chsr_sim/optimizer.hungarian_reassign` |

**Output of the base for one crowd shift:** an old layout L0 and a new layout L1. AP i of
L0 becomes AP i of L1 (the Hungarian matching fixes this pairing). Each AP has a position
(x, y, z), an azimuth phi and a beamwidth alpha.

The tests check that the extension reproduces the short-paper coverages exactly, so all
new blocks act on exactly the same layouts and crowds as the short paper.

---

## 3. What TeraMove leaves open

1. **Energy.** Every AP stays awake and sends at full power (20 dBm), even an AP that
   serves no user.
2. **Service during the move.** A Tier-4 move takes about a minute or more at 0.2 m/s.
   The short paper jumps straight from L0 to L1. It never looks at the users while the
   APs travel. When all APs leave at once, many users lose their old AP before the new
   AP arrives, so coverage dips during the move.
3. **Handovers.** After a move, many users are served by a different AP. The short paper
   treats this switch as instant and free. In practice a THz handover needs beam
   re-training, which interrupts the link for a short time.

**Goal of the new paper:** after a crowd shift, restore coverage as TeraMove does, while
- keeping coverage during the move at or above its level before the move,
- counting and limiting handovers, and
- using as little energy as possible (radio and motors).

---

## 4. Architecture of the extended system

### 4.1 Full pipeline for one crowd shift

`[base]` = unchanged TeraMove, `[NEW]` = added in this paper.

```
              crowd sensing (LiDAR) -> human density map D_h        [base]
                               |
                               v
   current layout L0 ---> coverage check (Tier 1)                    [base]
                               |  below 90%
                               v
              4-tier HPSO cascade + Hungarian matching               [base]
                               |
                               v
                    new layout L1 (same APs, new spots/beams)
                               |
          +--------------------+---------------------+
          |                                          |
          v                                          v
   Block E: ESS move scheduler  [NEW]       Block B: JPS on L1  [NEW]
   "when does each AP start?"               "who sleeps, how much power?"
          |                                          |
          v                                          |
   Block D: move with smart transit [NEW]           |
   (beam choice + JPS at every second)              |
          |                                          |
          +--------------------+---------------------+
                               |
                               v
             network runs on L1 with JPS powers until the next shift
                               |
                               v
   Block F: accounting [NEW]: coverage over time, outage, handovers,
            handover interruption, radio + motor energy

   Block A (association) [NEW, proof]: at every moment every user is served by
   its strongest AP. This is proven optimal, so it is a rule, not an optimizer.
   Block C (sentinel APs) [NEW, optional]: a JPS variant that keeps some empty
   floor covered.
```

### 4.2 What each new block decides

| Block | Question it answers | Inputs | Output | Runs |
|---|---|---|---|---|
| A. Association | Which AP serves each user? | gains, powers | serving AP per cell | everywhere (a rule) |
| B. JPS | Which APs sleep, and at what power do the others send? | one layout, crowd | power factor p[a] in [0, 1] per AP | on L0, on L1, and every second of a move |
| C. Sentinel | How much empty floor do we keep covered? | layout, crowd, floor_keep | powers that also cover empty cells | optional variant of JPS |
| D. Smart transit | What does a moving AP do on the way? | L0, L1, start times | gains and powers at every time point | during the move |
| E. ESS | When does each AP start moving? | L0, L1, crowd | start time per AP | once per move, before it starts |
| F. Accounting | What did the move cost? | trace of the move | coverage, outage, handovers, energy | after simulation |

### 4.3 How the blocks share one model

All blocks use one shared object: the **gain matrix** G[a, c]. It is the power (mW) that
cell c receives from AP a at full power, with the short-paper channel model and the
current crowd. With a power factor p[a] for each AP:

```
received power from AP a at cell c  = p[a] * G[a, c]
serving AP of cell c                = the AP with the largest p[a] * G[a, c]   (Block A)
SINR of cell c                      = own signal / (noise + all other APs' signals)
covered                             = SINR >= 5 dB
```

All APs share one channel and send all the time, as in the short paper, so every awake AP
interferes with every cell.

Computing G is the slow part (ray tracing through walls and crowd). The code caches the
part that does not depend on the beam (per AP position and crowd), so switching a beam or
changing a power is cheap. This is what makes it possible to check a move second by
second.

---

## 5. Block A: user association (why it needs no algorithm)

**Simple idea:** a user's SINR goes up when its own signal goes up. So the best AP for a
user is always its strongest AP. Also, with a 5 dB threshold, two APs can never both be
good enough for the same user, because each would need to be about 3 times stronger than
the other.

For a cell c, write S_a for the power it gets from AP a and T for the total from all APs:

`SINR_a = S_a / (N + T - S_a)`

1. SINR_a grows with S_a, so the strongest AP gives the best SINR.
2. Two APs a and b would both reach 5 dB (3.16 in linear terms) only if S_a > 3.16 S_b and
   S_b > 3.16 S_a at the same time, which is impossible.

**Result:** every cell has at most one AP that can serve it, and that AP is its strongest
AP. This holds for every layout, every crowd and every power setting, also while APs
move. So "serve from the strongest AP" is optimal and unique, and optimizing association
cannot add coverage in this model.

**What this means for the paper:**
- Association is a rule, not a decision variable.
- Association still **changes** when the layout or the powers change. Each change is a
  **handover**, and the extension counts handovers and keeps them low (Blocks B, D, E, F).

The full proof is in `TeraHertz-short/association_proof/` (a one-page and a four-page
version).

---

## 6. Block B: joint power control and sleep (JPS)

**Simple idea:** after the layout is fixed, look at which APs actually serve someone.
Switch off the ones that serve nobody. Then turn down the others until each user has just
enough SINR plus a safety margin.

### 6.1 Steps

Input: one layout and one crowd (gain matrix G, crowd weights w).

1. **Find the users to keep.** At full power, find the crowd cells (w > 0) that are
   covered, and their strongest AP.
2. **Sleep.** Every AP that serves none of those cells goes to sleep (p = 0).
3. **Set an SINR target per kept cell:**
   `target_c = min(gamma * margin, SINR_c at full power)`, and never below gamma.
   gamma is the 5 dB threshold; the margin is 3 dB in the main setting.
4. **Find the smallest powers that meet every target** with Yates' iteration, started at
   full power:
   ```
   repeat:
       for every awake AP a:
           p[a] = largest, over the cells c it serves, of
                  target_c * (noise + interference at c with current powers) / G[a, c]
   until the powers stop changing
   ```
   In words: each AP sends just enough for its hardest user, given what the others send.
   When an AP lowers its power, it also lowers the interference for everyone else, so the
   others can go lower too. The loop repeats this until nothing changes.

### 6.2 Why it is safe

- The update is a "standard interference function" (Yates 1995). Started from full power,
  which always meets the targets, the powers only go down and settle at the smallest
  powers that meet all targets.
- No target is above the SINR at full power, so a solution always exists.
- Every kept user stays covered and keeps the same AP (Block A), so **coverage never drops
  and JPS creates no handover**.
- Coverage can even rise: lower powers mean less interference, so some users that were
  just below the threshold can now pass it.
- The lowest target is set a tiny bit (0.0004 dB) above 5 dB, so rounding in the simulator
  cannot drop a cell that sits exactly on the threshold.

### 6.3 The margin

A user held at exactly 5 dB fails as soon as anything changes (a person steps in, a small
error in the map). The margin keeps headroom. A bigger margin is more robust but saves
less power. We report 0, 3 and 6 dB.

### 6.4 Where JPS runs

- On the old layout L0 and on the new layout L1 (to compare power before and after).
- On the layout of every tier (Tier 1 to 4), to see power per tier.
- At every time point of a move with smart transit (Block D).
- On L1 for the rest of the crowd's stay, until the next crowd shift.

---

## 7. Block C: sentinel APs (optional)

**The problem:** coverage counts only cells that have people (weighted by D_h). A sleeping
AP no longer covers the empty parts of the floor. That cost is invisible to the coverage
metric, but a person walking into an empty area would have no service.

**The fix:** a setting `floor_keep` in [0, 1] that keeps part of the empty floor covered.
1. The awake APs also keep their covered empty cells covered, at SINR >= 5 dB (no margin).
2. If that is not enough, idle APs are woken up one at a time, those covering the most
   empty cells first, until the kept cells reach `floor_keep` times the cells covered at
   full power.
3. Yates then runs on crowd cells and kept empty cells together.

- `floor_keep = 0` is plain JPS.
- `floor_keep = 1` keeps every cell of the floor that full power covers.
- Values in between trade energy for floor coverage.

So the results also report **floor coverage**: the share of all 640 cells covered,
crowded or not.

---

## 8. Block D: service while the APs move

### 8.1 Transition model (how a move is simulated)

A move goes from L0 to L1.
- **Motion:** AP i starts at time start[i] and moves on a straight 3D line from its old
  spot to its new spot at 0.2 m/s (the rail speed of the short paper). Its travel time is
  distance / 0.2.
- **Beam-only change:** an AP that does not move but changes azimuth or beamwidth switches
  at its start time, because electronic steering is instant.
- **Crowd:** frozen during the move (the crowd shift that triggered the move has already
  happened).
- **Time points:** every 1 s, plus every start time and every arrival time. The schedulers
  (Block E) check exactly the same time points as the simulator, so a schedule that passes
  the check also passes in the simulation.

At every time point the simulator builds the layout at that moment, computes G, and then
finds coverage, the serving AP of every cell, and the power of every AP.

### 8.2 Plain transit (what the short paper implicitly assumes)

Every AP sends at full power, and a moving AP keeps its **old** beam until it arrives.
The old beam points at the old area, which the AP is leaving.

### 8.3 Smart transit (proposed)

At every time point:
1. **One-time beam switch.** A moving AP starts with its old beam. At each time point, if
   it has not switched yet, we try its new beam. If that raises coverage, it switches and
   keeps the new beam for the rest of the move. This is tried AP by AP (greedy, in index
   order). Steering is electronic, so the switch is instant.
   - Why only one switch: letting the beam flip back and forth would move users between
     APs again and again, which means more handovers.
2. **JPS** (Block B) on the gains of that moment: APs that serve nobody right now sleep,
   and the others send only what they need. This never lowers coverage.

Because the switch at time t depends on what happened before t, the scheduler replays the
move from t = 0 whenever it checks a schedule. So the check and the final simulation see
exactly the same beams.

---

## 9. Block E: move scheduling (earliest safe start, ESS)

### 9.1 Why scheduling matters

**The floor** = the coverage just before the move (all APs at L0, full power). We want
coverage to stay at or above the floor during the whole move.

- **All at once (parallel, current TeraMove):** fastest, but every AP leaves its users at
  the same time. For a while, users have neither the old AP (gone) nor the new AP (not
  there yet), so coverage dips.
- **One at a time (sequential):** gentle, but very slow (the move times add up), and it can
  still dip.
- **Waves:** APs move in groups. An AP joins the current group if coverage stays above the
  floor while the group moves. The next group waits until the whole current group has
  arrived. Safe, but the waiting makes it slow.

ESS keeps the safety of waves without the waiting: no groups, every AP starts as soon as
it is safe for it.

### 9.2 How ESS works (simple version)

Think of each AP as asking: "If I leave now, does anyone lose service below the floor at
any moment until the whole move ends?" If not, it leaves now. If yes, it waits until
another AP arrives (each arrival can bring new coverage to the area) and asks again.

```
pending = APs that change (move or beam), in a chosen order
while pending is not empty:
    for each AP i in pending:
        candidate start times = 0 and the arrival time of every AP already scheduled
        for t in the candidates, earliest first:
            tentatively start i at t
            check coverage at every time point from t to the end of the move
                (points before t cannot change: i is still at its old place)
            if coverage >= floor at all of them:
                keep start time t for i; remove i from pending; stop
        (if no candidate works, i waits; later arrivals give it later start times)
    if nobody in pending could be placed in this pass:
        place the (AP, start time) with the smallest dip   <- a "forced" placement
        from now on the schedule may not go below that dip either
```

- **Three AP orders** are tried, and the schedule with the fewest forced placements, then
  the earliest finish, is kept:
  1. priority: idle APs first, then APs that serve the least crowd at L0;
  2. longest move first;
  3. shortest move first.
- **The check uses smart beam choice at full power.** JPS during the move can only raise
  coverage, so the real coverage stays at or above the floor (unless a placement was
  forced; the results report how often).
- **Planning cost:** tens of seconds per move on one CPU core, which is small next to the
  move itself.

### 9.3 Small example (illustration only)

Three APs must move: A serves nobody, B serves crowd 1, C serves crowd 2. B's new spot
also covers crowd 2.
- t = 0: A leaves at once (it serves nobody, so nothing drops). B leaving now would drop
  crowd 1, so B waits. C leaving now would drop crowd 2, so C waits.
- A arrives at t = 40 s and now covers crowd 1 from its new spot. B can leave at 40 s.
- B arrives at t = 90 s and covers crowd 2. C can leave at 90 s.

Parallel would start all three at t = 0 and drop both crowds for a while. In this small
case ESS gives the same order as one at a time. The difference shows with many APs: one
at a time makes every AP wait for the one before it, while ESS starts all APs that are
safe to move together at the same time.

### 9.4 The proposed system in one line

**Proposed = ESS (when each AP moves) + smart transit (what it does on the way) + JPS on
the final layout (how the network runs afterwards).**

---

## 10. Block F: handover and energy accounting

### 10.1 Handovers

- **Handover during a move:** a crowd cell that is covered at two consecutive time points
  but has a different serving AP. Reported per user (weighted by D_h). We also report the
  share of users with two or more handovers.
- **Handover interruption:** handovers x t_HO, where t_HO is the beam re-training time
  (20 ms in the main setting, swept from 5 to 100 ms).
- **Instant view (what the short paper hides):** the crowd weight that is served both
  before and after the move, and the part of it whose AP changes.

JPS creates no handover (Block B). Handovers come only from moving APs and beam
switches, which is why smart transit allows one switch per AP.

### 10.2 Energy model

Every AP draws:
- **Awake:** P_static + p * P_max / eta_PA. p is the power factor, P_max = 0.1 W (20 dBm),
  eta_PA is the power-amplifier efficiency, and P_static covers baseband, oscillator and
  converters.
- **Asleep:** P_sleep.
- **While its motor runs:** P_act, in addition.

Energy of one adaptation event, over a horizon H from the start of the move:

```
E = sum over the move of [ awake APs * (P_static + p * P_max / eta_PA)
                          + sleeping APs * P_sleep ] * time step
  + (H - T_move) * network power after the move       (full power, or JPS)
  + P_act * total motor running time of all APs
```

- **During the move:** plain transit uses p = 1 for every AP; smart transit uses the JPS
  powers at each time point.
- **Horizon H:** the time the crowd stays (dwell time, 600 s in the main setting). If a
  schedule's move is longer, H is extended so all schedules of the same event are compared
  over the same time.
- **Arms compared:**
  - TeraMove: parallel move, plain transit, full power after;
  - TeraMove + JPS: parallel move, plain transit, JPS after;
  - Proposed: ESS, smart transit, JPS after.
- **Assumed values:** no measured power data exist for a 300 GHz AP. Published 300 GHz
  power amplifiers reach only about 0.1 to 4% efficiency. The main setting is therefore an
  assumption: eta_PA = 2%, P_static = 2 W, P_sleep = 0.2 W, P_act = 10 W.
- **Sweeps:** every energy result is repeated for eta_PA (1 to 20%), P_static (0.5 to 5 W),
  P_act (2 to 30 W), dwell time (2 to 60 min) and margin (0, 3, 6 dB). The simulation
  stores the time integrals (awake time, power time, motor time), so a sweep only
  recomputes the sum and needs no new simulation.

---

## 11. Experiments, metrics and limits

### 11.1 Experiments

Same seeds and crowd draws as the short paper. Every arm sees the same layouts and crowds
(common random numbers), so differences come only from the method.

| Experiment | Events | Old layout to new layout |
|---|---|---|
| Tiers | 30 crowds (9 clusters) | commissioned layout to Tier 4 (all tiers forced, as in Table II); JPS on every tier's layout |
| Temporal | 30 seeds x 3 crowd shifts | layout before each shift to TeraMove's layout after it |
| Density | 4 crowd levels x 30 crowds | commissioned layout to TeraMove's layout |

On every event we record:
- JPS at L0 and at L1, for each margin;
- JPS with sentinels at L1 (floor_keep 0, 0.5, 0.8, 1);
- the instant handovers;
- five move arms:

| Arm | Schedule | Transit |
|---|---|---|
| TeraMove (current) | parallel | plain |
| Parallel smart | parallel | smart |
| One at a time | sequential | plain |
| Waves | waves | plain |
| **Proposed** | **ESS** | **smart** |

### 11.2 Metrics of a move

| Metric | Meaning |
|---|---|
| Lowest coverage, dip | how far coverage falls below the floor (coverage before the move) |
| Mean coverage | time average of coverage during the move |
| Outage per user (s) | time, weighted by D_h, that cells covered at the end of the move are not covered |
| Duration | time until the last AP arrives |
| Handovers per user | see Sec. 10.1 |
| Forced placements | how often ESS could not keep the floor |
| Planning time | wall time of the ESS planner |
| Energy | see Sec. 10.2 |

Statistics: mean +- 95% confidence interval (t-distribution), and paired Wilcoxon tests of
the proposed arm against TeraMove.

### 11.3 Limits

1. **Assumed energy numbers.** The sweeps show how the conclusions depend on them.
2. **Frozen crowd.** People do not move during the AP move.
3. **Coarse beam choice in transit.** A moving AP only chooses between its old and new
   beam, once. A full beam search every second could raise coverage more, but would add
   handovers. Not implemented.
4. **Forced placements.** When no start time keeps the floor, ESS accepts the smallest
   dip. The results report how often.
5. **Sleep and empty floor.** Sleep removes coverage of empty areas; sentinel APs restore
   it at an energy cost.
6. **Discrete crowd shifts.** Crowds change as snapshots, so handover hysteresis (3GPP A3
   style), which matters for continuous motion, is not modeled.
7. **One shared channel, full buffer.** Same as the short paper. Under this model
   association is trivial (Block A); a multi-channel or load-aware model would make it a
   real decision again.

---

## 12. Code map and how to run

### 12.1 Files

```
teramove_ext/
  config.py        all new parameters and sweeps (assumed values marked ASSUMED)
  power.py         Blocks A, B, C: gain matrix, strongest-AP rule, Yates, JPS,
                   sentinel option, network power
  transition.py    Blocks D, E: transition simulator (plain and smart), handover
                   counting, schedules (parallel, sequential, waves, ESS)
  energy.py        Block F: energy of one event from stored quantities
  throughput.py    Sec. 14: rate model, throughput metrics, rate-aware JPS targets,
                   rate callback for the move, association check
  run.py           experiments (tiers, temporal, density) -> results/*.json
  make_assets.py   figures/ and RESULTS.md (statistics, energy sweeps, tables)
  tests/test_ext.py
  PLAN.md          plan written before implementation
  APPROACH.md      this file
  RESULTS.md       generated results
```

### 12.2 Who calls whom

```
run.py
  _tiers_task / _temporal_task / _density_task
     |  base: commissioned(), density(), apso_optimize() / step_arm(), hungarian_reassign()
     |        -> L0, L1, crowd
     v
  event(L0, L1, crowd)
     |-- power.gain_matrix(L0), gain_matrix(L1)
     |-- power.jps(...)           for margins 0/3/6 dB      (Block B)
     |-- power.jps(floor_keep=..)  sentinel sweep            (Block C)
     |-- instant_handovers(...)                              (Block F)
     |-- transition.waves(...)
     |-- transition.earliest_safe(..., smart=True)          (Block E)
     |-- transition.simulate(L0, L1, crowd, start, smart,   (Block D)
     |        rate=throughput.MoveRates(...))  for each of the 5 arms
     |-- throughput.snapshot / sentinel / sweeps / assoc_check   (Sec. 14)
     v
  results/<exp>.json
     v
make_assets.py
     |-- energy.event_energy(...)  per arm and per sweep value (Block F)
     v
  figures/*.pdf, *.png, RESULTS.md
```

### 12.3 Main functions

| Function | File | What it does |
|---|---|---|
| `gain_matrix(L, dens)` | power.py | G[a, c] at full power, with cached ray tracing |
| `serve(G, p)` | power.py | strongest AP and SINR of every cell |
| `coverage(G, p, w)` | power.py | density-weighted coverage and covered mask |
| `yates(...)` | power.py | smallest powers that meet the SINR targets |
| `jps(G, w, margin, floor_keep)` | power.py | sleep + power control (+ sentinels) |
| `network_power(...)` | power.py | power draw of the whole AP network |
| `durations(L0, L1)` | transition.py | travel time of every AP |
| `layout_at(...)` | transition.py | where every AP is at time t |
| `Move.gains(...)` | transition.py | gains at time t, with the one-time beam switch |
| `simulate(...)` | transition.py | runs a move and returns all metrics and the trace |
| `parallel`, `sequential`, `waves`, `earliest_safe` | transition.py | the four schedules |
| `event_energy(...)` | energy.py | energy of one event |
| `state(G, p, w)` | throughput.py | link rate, users and user rate of every cell |
| `metrics(state)` | throughput.py | sum, mean, 5th percentile, fairness, users below R_MIN |
| `keep_target`, `rate_target`, `ra_target` | throughput.py | SINR targets of the rate-aware JPS |
| `snapshot(G, w)` | throughput.py | metrics and power of every power rule on one layout |
| `MoveRates` | throughput.py | throughput at every time point of a move (callback of `simulate`) |
| `assoc_check(G, w)` | throughput.py | tests whether another association could raise the rate |

### 12.4 Tests (`tests/test_ext.py`)

- the short-paper coverages are reproduced exactly;
- the gain matrix matches the simulator;
- one-AP lemma (Block A) holds on real layouts;
- Yates is feasible and minimal;
- JPS never lowers coverage; sentinels keep the floor share;
- the transition starts at L0 and ends at L1;
- schedule order is correct;
- smart transit has the same end point, less energy and at most one switch per AP;
- ESS keeps the floor;
- the stored coverage, handover, outage and energy numbers did not change when the
  throughput study was added;
- the rate callback does not change any output of `simulate`;
- throughput is zero for uncovered cells, never above B x SE_MAX per AP, and at full power
  equals the rate of the simulator's SINR map;
- rate-preserving JPS never lowers a link rate, rate-aware JPS keeps the chosen share.

### 12.5 Run

```
PYTHONPATH=. .venv/bin/python -m pytest -q teramove_ext/tests
PYTHONPATH=. .venv/bin/python -m teramove_ext.run --exp all      # about 25 min
PYTHONPATH=. .venv/bin/python -m teramove_ext.make_assets
```

---

## 13. Glossary

| Term | Meaning |
|---|---|
| L0, L1 | AP layout before and after an adaptation |
| D_h(c), w | human density of cell c (blockage and demand weight) |
| G[a, c] | power cell c receives from AP a at full power |
| p[a] | power factor of AP a, from 0 (asleep) to 1 (full power) |
| gamma | SINR threshold, 5 dB |
| margin | extra SINR that JPS keeps above gamma (3 dB main) |
| floor | coverage just before the move; ESS keeps coverage at or above it |
| dip | how far coverage falls below the floor during a move |
| forced placement | an AP that ESS had to start even though coverage dips |
| plain / smart transit | old beam and full power on the way / one-time beam switch and JPS on the way |
| handover | a covered user whose serving AP changes |
| t_HO | interruption of one handover (beam re-training) |
| sentinel AP | an AP kept awake to cover empty floor |
| arm | one method compared in the experiments |
| link rate | rate of a cell if its AP served only that cell |
| SE cap | highest spectral efficiency the modulation can use (6 b/s/Hz) |
| R_MIN | rate target per user (5 Gb/s main, assumed) |
| rate-preserving JPS | JPS with the margin up to the SE-cap SINR: no user loses rate |
| rate-aware JPS | JPS that keeps a share of each cell's spectral efficiency and a rate floor |

---

## 14. Throughput: rate model and rate-aware JPS

Sections 5 to 10 only ask "is the user covered?" (SINR at least 5 dB). This section asks
"how much data does the user get?". It adds one module, `throughput.py`. Nothing in the
coverage study changes.

### 14.1 Why coverage is not enough

- JPS lowers each AP until its hardest user sits just above the threshold. Coverage stays
  the same, but the other users of that AP lose SINR, and a lower SINR means a lower rate.
- Sleep removes interference, which raises the SINR of some users.
- During a move, two schedules with the same coverage can deliver different amounts of data.
- A handover costs data, not only time.

### 14.2 Rate model

All of it sits on top of `power.serve`, so the physics is not computed again.

1. **Link rate of a cell.** `c = B * min(log2(1 + SINR), SE_MAX)` if SINR is at least 5 dB,
   else 0. B = 10 GHz and SE_MAX = 6 b/s/Hz, the values of `teramove_h`.
   - The noise of the simulator (-64 dBm) already assumes 10 GHz. When B is swept, the
     noise is scaled with it.
   - The SE cap means that any SINR above 18 dB is wasted: the rate cannot go higher.
2. **Users.** N_USERS users (50, assumed) are spread over the crowd cells in proportion to
   the density weight. These are expected users, so a cell can hold 0.3 of a user.
3. **Sharing.** Each AP gives its users equal airtime. A user in cell c served by AP a gets
   `c / max(N_a, 1)`, where N_a is the number of users of that AP.
   - `max(N_a, 1)`: an AP with less than one expected user is idle part of the time, so a
     user never gets more than its link rate.
   - Proportional-fair scheduling gives the same split here, because the links do not
     change in time and every user always has data.
4. **Two checks.** The equal-rate split (every user of an AP gets the same rate) and the
   rate-demand model of `teramove_h` (a user needs airtime R_MIN / c, an AP has airtime 1).

### 14.3 Metrics

Per layout: sum throughput, mean per user, 5th-percentile user rate (cell-edge users),
Jain fairness, share of users below R_MIN, mean SINR and mean spectral efficiency of the
served users, and the share of users at the SE cap. A user with no link counts with rate 0.

Per move, at every time point of `transition.simulate`:
- sum throughput (lowest value and time average);
- **data delivered**, the integral of the sum throughput over the move;
- **data lost**, measured against a reference that sits at the final layout at full power
  from t = 0;
- the part of the loss that comes from users with no link (outage);
- the data lost to handovers: a user that changes AP loses t_HO of its rate;
- the 5th percentile of the mean rate each user gets during the move.

### 14.4 Rate-aware JPS

JPS (Block B) needs one number per covered cell: its SINR target. The coverage study uses
the same target for every cell, `threshold + margin`. The throughput study keeps the whole
algorithm (sleep, Yates) and only changes the target.

| Rule | Target of cell c | What it protects |
|---|---|---|
| SINR margin | threshold + margin | coverage |
| Rate-preserving | the SE-cap SINR (margin of 13 dB) | every user's full-power rate |
| Keep a share rho | SINR that gives rho times the cell's full-power spectral efficiency | a fixed share of every user's rate |
| Rate floor R | `max(gamma, 2^(R_c / B) - 1)` with `R_c = R * N_a` | users near the rate target |
| **Rate-aware (proposed)** | the larger of the last two | both |

In every rule the target is capped by the full-power SINR, so full power always meets it
and Yates always converges, exactly as in Block B.

Why the share rule beats the margin:
- With a margin, an AP that has one weak cell cannot go down at all, and an AP with only
  strong cells goes down a lot.
- The power saved per dB gets smaller as the cut gets deeper (the first 3 dB save half
  of the power, the next 3 dB a quarter).
- The rate lost per dB is about the same at any depth.
- So many shallow cuts save more power per lost bit than a few deep cuts. The share rule
  makes shallow cuts on all APs.

In the paper (`TeraHertz-short/extension_paper/`) the proposed system is called SafeMove. It uses the rate-aware rule with rho = 100% while the APs move (this is the same as the rate-preserving rule) and rho = 90% after the move, because the move is short and its users already lose service. With rho = 90% during the move it would lose almost as much data as the parallel move.

The rate floor is the same idea as `teramove_h/power.py`: the target is the SINR the user
needs for its rate, not a fixed margin.

### 14.5 Throughput during the move

`simulate` takes an optional rate callback (`MoveRates`). At every time point it gets the
gains and the powers of the arm and computes the rates. For a smart transit it also
computes the rates of the same beams under three other power rules: full power,
rate-preserving JPS and rate-aware JPS. This separates two effects:
- the schedule and the beam choice (which users have a link);
- the power rule (how fast each link is).

### 14.6 Association for throughput

The proof of Block A is about coverage. The same lemma covers throughput: a user can only
use an AP whose SINR reaches the rate threshold, and when that threshold is 0 dB or more,
at most one AP can reach it. So there is nothing to choose. `assoc_check` verifies this on
every layout with users drawn from the crowd, the PACE solver of `teramove_h` and a
proportional-fair re-association. It repeats the test with lower thresholds (0 dB and
-5 dB), which are outside the model, to show what the result depends on.

### 14.7 Assumed values

N_USERS, R_MIN and the traffic model (full buffer, users in proportion to the density) have
no THz source. They are marked ASSUMED in `config.py` and swept in `RESULTS.md`.
