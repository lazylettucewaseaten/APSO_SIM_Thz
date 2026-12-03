# SafeMove: Architecture, System Model and Throughput Update

A plain-language report on the TeraMove extension paper (now called **SafeMove**) and its
simulation, with focus on the newest addition: measuring throughput (data rate) and not only coverage.

---

## 1. Summary

**The base (TeraMove).** When a crowd blocks THz links, TeraMove restores coverage by changing AP
beams, AP heights, or, as a last step, moving the APs on ceiling rails. It only looks at the final
layout.

**The new paper (SafeMove)** keeps TeraMove exactly as it is and adds three things:

1. **A proof about association.** With a 5 dB SINR threshold, only one AP can ever serve a given spot.
   So "connect each user to its strongest AP" is always the best choice, and no extra algorithm is needed.
2. **A safe move schedule (ESS) with smart transit.** Each AP starts moving at the earliest time that
   does not let coverage drop below what it was before the move. A moving AP may switch to its new beam
   once, when that helps.
3. **Rate-aware power saving (RA-JPS).** APs with no users go to sleep. The other APs lower their power
   to the smallest value that still keeps 90% of each user's speed and at least 5 Gb/s per user
   (100% of the speed while the APs are moving).

**What adding throughput changed.** Before, everything was judged by coverage only. Adding
throughput (data rate) showed that the old power-saving rule kept coverage but slowed users down.
The update replaced it with RA-JPS, which saves the same power with much less slowdown.

| Headline result (240 simulated moves) | Value |
|---|---|
| Moves where SafeMove keeps coverage at or above its starting value | 99% (TeraMove: 4%) |
| Data lost during the move, vs TeraMove | 15.1% less |
| Time without service (outage) during the move, vs TeraMove | 18.5% less |
| Move duration, vs TeraMove | 1.04 times as long |
| RA-JPS: power saved / throughput lost | 25.1% / 3.1% |
| Old rule (3 dB margin): power saved / throughput lost | 25.6% / 8.8% |
| Energy per delivered bit over a 10-minute crowd stay | 22.1% lower |

---

## 2. System architecture

### 2.1 What happens when the crowd changes

```
 SENSE & TRIGGER
 +---------------------+      +-------------------------------+
 | Crowd sensing       |----->| Coverage check                |
 | LiDAR -> density    |      | coverage >= 90%? keep layout  |
 | map D_h per cell    |      +-------------------------------+
 +---------------------+                      | coverage < 90%
                                              v
 TERAMOVE PLACEMENT (unchanged)
 +-------------------+   +---------------------------+   +-------------------+
 | MILP (offline)    |-->| 4-tier particle swarm     |-->| Hungarian matching|
 | fewest APs: 14    |   | T2 beam, T3 height, T4 move|  | old AP -> new spot|
 +-------------------+   +---------------------------+   +-------------------+
                                              |
                                  old layout L0, new layout L1
                                              v
 SAFEMOVE CONTROL (new)
 +-------------------+
 | ESS scheduler     |  start time for each AP (runs once, before the move)
 +-------------------+
          |
          v
 +---------------------------- every 1 second of the move ----------------------+
 |  Move APs along     -->  Smart transit     -->  Signal table  -->  Strongest |
 |  straight lines          (old or new beam,      G[AP, cell]       AP serves  |
 |  at 0.2 m/s              switch at most once)                     each cell  |
 |       ^                                                              |       |
 |       +---------- powers for next step <---- RA-JPS (keep 100%) <----+       |
 +------------------------------------------------------------------------------+
          | after all APs arrive
          v
 +-----------------------------------------------+
 | Steady state on L1: RA-JPS (keep 90%, 5 Gb/s) |  until the crowd changes again
 +-----------------------------------------------+
          |
          v
 ACCOUNTING (per move)
 +--------------+  +---------------------+  +--------------+  +------------------+
 | Coverage &   |  | Throughput (new):   |  | Handovers    |  | Energy: radio +  |
 | outage time  |  | user rates, data    |  | x 20 ms each |  | motors, J per bit|
 |              |  | lost vs final layout|  |              |  |                  |
 +--------------+  +---------------------+  +--------------+  +------------------+
          |
          v
 OUTPUTS:  simulation results -> result tables and figures -> numbers in the SafeMove paper
```

### 2.2 What each part decides

| Part | Question it answers | When it runs |
|---|---|---|
| Association | Which AP serves each spot? | always (it is a rule) |
| RA-JPS | Which APs sleep, and how much power do the others use? | every second of a move, and after it |
| Smart transit | Should a moving AP use its old or new beam? | every second of a move |
| ESS | When should each AP start moving? | once, before the move (about 34 s of computing) |
| Accounting | What did the move cost? | after the simulation |

---

## 3. System model (the formulas)

### 3.1 Symbols

| Symbol | Meaning | Value |
|---|---|---|
| c | a 1 m x 1 m floor cell (user stands at its centre, 1 m high) | 32 x 20 = 640 cells |
| a | an AP, described by position (x, y, z), beam direction and beam width | 14 APs |
| D_h(c) | how crowded cell c is, from 0 to 1 | 9 random circular crowds of radius 2 m |
| P(c,a) | signal power cell c gets from AP a at full power | from the channel model |
| p_a | power level of AP a, from 0 (asleep) to 1 (full = 20 dBm = 0.1 W) | chosen by RA-JPS |
| N0 | noise | -64 dBm |
| threshold | SINR needed to count as covered | 5 dB |
| B, SE_max | bandwidth, top speed per Hz (64-QAM limit) | 10 GHz, 6 b/s/Hz |
| N | number of users | 50 (assumed) |
| rho, R_min | share of speed kept, minimum speed per user | 90% (100% during moves), 5 Gb/s |
| v, dt | AP speed, simulation step | 0.2 m/s, 1 s |

### 3.2 Base model from TeraMove

- **Path loss:** free-space loss + molecular absorption + wall losses.
- **Human blockage:** a beam passing below head height (1.6 m) through crowded cells loses up to 20 dB:
  ```
  L_block = 20 dB x [ 1 - product over cells on the path of (1 - D_h(c) x below_head(c)) ]
  ```
- **Antenna:** flat-top beam; a narrower beam gives more gain: `G_max = 30 + 10 log10(60 / beamwidth) dBi`.
- **MILP (run once):** pick the fewest AP spots so that enough users reach the threshold, counting
  interference from all chosen APs. Result: 14 APs.
- **Particle swarm fitness (tiers 2 to 4):**
  `F = w_c x coverage + w_d x crowd coverage + bonus - beta x movement - gamma x clustering`.
- **Hungarian matching:** pair old and new AP spots so the total travel distance is smallest.

### 3.3 SINR, coverage and association

All APs share one channel, so every awake AP adds interference everywhere:

```
SINR(c, a) = p_a x P(c,a) / ( N0 + sum over other APs b of p_b x P(c,b) )

serving AP of c = the AP with the largest p_a x P(c,a)

coverage = sum of D_h(c) over covered cells / sum of D_h(c) over all cells
```

**Why the strongest AP is always right.** Suppose two APs A and B both gave cell c an SINR of at
least 0 dB (signal >= everything else). Then A's signal is larger than B's plus noise, and B's signal
is larger than A's plus noise. Both cannot be true. So at a threshold of 0 dB or more, only the
strongest AP can ever serve a cell, whatever the layout or power levels. The simulation agrees: 0% of
the crowd ever has two usable APs at 5 dB.

### 3.4 Data-rate model (new)

```
link rate of cell c   = B x min( log2(1 + SINR), SE_max )   if SINR >= 5 dB, else 0
users in cell c       = N x D_h(c) / sum of D_h
users of AP a (N_a)   = sum of users in the cells AP a covers
speed of one user     = link rate / max(N_a, 1)      (each AP splits its time equally)
total throughput      = sum over cells of users x user speed
```

The SE_max cap means speed stops growing above about 18 dB SINR. Equal time-sharing is the same as
proportional-fair scheduling here, because links are fixed and every user always has data to send.
The study reports total throughput, average speed per user, the speed of the slowest 5% of users,
fairness (Jain index) and the share of users below 5 Gb/s.

### 3.5 Power and energy model

```
power drawn by an awake AP  = P_static + p_a x 0.1 W / PA_efficiency
power drawn by a sleeping AP = P_sleep
motor power while moving     = P_act
```

Assumed values: PA efficiency 2%, P_static 2 W, P_sleep 0.2 W, P_act 10 W. At full power each AP
draws 2 + 5 = 7 W, so 14 APs draw 98 W. Because THz amplifiers are so inefficient, the radio part is
71% of the total, so lowering transmit power matters more than sleeping.

Energy of one adaptation is counted from the start of the move until the crowd changes again
(10 minutes): radio during the move + radio after the move + motors. Energy per bit is that energy
divided by the data delivered over the same time.

### 3.6 Problem 1: how much power each AP should use

Goal: use the least network power while every covered crowd cell stays covered and keeps its
target speed.

```
minimise   total network power
such that  SINR(c) >= target(c)   for every covered crowd cell c
           APs that serve no crowd cell are asleep
```

RA-JPS solves it in three steps:

1. **Sleep:** every AP that serves no covered crowd cell goes to sleep.
2. **Set a target for each cell** (the largest of three needs, but never above the full-power SINR):
   ```
   target(c) = min( SINR at full power,
                    max( 5 dB,
                         SINR that keeps rho of the cell's speed,      -> 2^(rho x SE_c) - 1
                         SINR that gives every user R_min ) )          -> 2^(R_min x N_a / B) - 1
   ```
3. **Lower the powers step by step (Yates method):** start at full power and repeat until nothing
   changes:
   ```
   p_a = the largest, over AP a's cells, of  target(c) x (noise + interference at c) / P(c,a)
   ```

Why it is safe: full power always meets the targets, so the powers only go down and settle at the
lowest values that work. Every covered cell keeps its AP and stays covered. **RA-JPS never lowers
coverage and never causes a handover.**

Why the old rule was worse: the old rule asked every cell for the same "5 dB + 3 dB margin". An AP
with one weak user could not lower its power at all, while an AP with only strong users was cut a lot,
and those strong users lost speed. RA-JPS cuts every AP a little instead of a few APs a lot, which
saves the same power with less slowdown.

Power rules compared in the study:

| Rule | Target per cell |
|---|---|
| Full power | no control, all APs on |
| Sleep only | idle APs off, others at full power |
| Uniform margin (0, 3, 6, 9 dB) | 5 dB + margin, same for all |
| Rate-preserving (keep 100%) | 18 dB cap point, so no user loses speed |
| Keep a share (50 to 95%) | keep that share of each cell's speed |
| Rate floor (1 to 20 Gb/s) | each user gets at least that speed |
| **RA-JPS** (used in the paper) | keep 90% **and** at least 5 Gb/s |

### 3.7 Problem 2: when each AP should start moving

Each AP moves in a straight line at 0.2 m/s. The crowd is assumed to stand still during the move.

```
minimise   time until the last AP arrives
such that  coverage at every second >= coverage before the move (C0)
```

ESS is a step-by-step (greedy) way to solve this. It does not guarantee the shortest move:

1. Take the APs in some order.
2. For each AP, try start times: 0, then the arrival time of each AP already placed.
   Pick the first start time where coverage stays at or above the floor for the rest of the move.
   Only later seconds need checking, because starting an AP at time t changes nothing before t.
3. An AP that fits nowhere waits for the next round, when more arrival times exist.
4. If no waiting AP fits, start the one that causes the smallest dip ("forced") and lower the floor
   to that dip.
5. Do this for three orders (least-busy AP first, longest move first, shortest move first). Keep the
   schedule with the fewest forced starts, then the earliest finish.

**Guarantee:** if nothing is forced, coverage never falls below its starting value. The move is never
longer than moving one AP at a time. ESS checks coverage at full power; RA-JPS can only raise it.

**Smart transit:** each second, each moving AP that still has its old beam tries its new beam and
keeps it if coverage goes up. It switches at most once, which limits handovers.

### 3.8 How a move is measured

- **Outage:** time a user has no service although the final layout would serve them.
- **Data lost:** data the final layout at full power would have delivered from second 0 (what TeraMove
  silently assumes), minus data actually delivered during the move.
- **Handover:** a covered user whose serving AP changes; each one interrupts that user for 20 ms.
- **Energy:** as in 3.5.

### 3.9 The full picture

Put together, SafeMove tries to use the least energy while coverage never drops during the move,
each user keeps a set share of their speed, and the move is no longer than moving APs one by one.
The paper splits this into Problem 2 (ESS picks start times), a per-second beam choice, and Problem 1
(RA-JPS picks powers each second). The split works because RA-JPS can only raise coverage, so the
schedule chosen by ESS stays safe.

---

## 4. What adding throughput changed

| Part | Change | Why |
|---|---|---|
| Parameters | Added bandwidth, speed cap, user count, minimum speed R_min, share kept, and their test ranges | inputs of the rate model |
| Power control | Accepts a separate target for each cell, and can run with or without sleep | allows speed-based targets, and separates the effect of sleep from the effect of lowering power |
| Move simulator | Accepts an optional "rate hook" that is called every second | measures throughput during a move without changing how the move is simulated |
| Throughput model | New: user speeds, metrics, all power-rule variants, parameter sweeps, association check | answers the eight throughput questions of the study |
| Experiments | Each move now also records throughput for every power rule and every schedule | new results for all 240 moves |
| Reporting | New throughput tables and figures; paper numbers and figures generated straight from the results | paper numbers always match the data |
| Tests | New checks, incl. "old coverage results unchanged" | proves the earlier results did not change |
| Paper | New SafeMove paper using RA-JPS | the story becomes "coverage-safe **and** rate-aware" |

How the paper's claims moved:

| Claim | Before (coverage only) | After (with throughput) |
|---|---|---|
| Power saving | 3 dB margin saves power, coverage kept | it slows users by 8.8%; RA-JPS slows them by only 3.1% for the same saving |
| Sleep | saves power | costs no speed at all (+0.2%); all slowdown comes from lowering power |
| Safe move schedule | better coverage during the move | with the 3 dB rule it loses 18.3% **more** data than TeraMove; with 100% kept during the move it loses 15.1% **less** |
| Handovers are cheap | measured in seconds | confirmed in bits: 3.6 Gb vs 12.2 Tb lost to outage per move |
| Strongest-AP association | best for coverage | also best for speed: smarter association moves 0 users |
| Energy | 25.5% saved | 25.5% saved but 8.4% less data; SafeMove saves 23.8% with only 2.2% less data |

---

## 5. Throughput results

All results are averages over 240 moves from three experiments: Tiers (30 crowds, Tier-4 move),
Temporal (30 runs x 3 crowd changes) and Density (3, 6, 9 and 12 crowd clusters, 30 each).
Every value has a 95% confidence interval, and differences are checked with Wilcoxon tests.

### 5.1 Power rules after the move

| Power rule | Awake APs | Power saved | Total throughput | Slowest 5% of users |
|---|---|---|---|---|
| Full power (TeraMove) | 14.0 | - | 532 Gb/s | 3.02 Gb/s |
| Sleep only | 12.4 | 11.2% | +0.2% | 0.0% |
| 0 dB margin | 12.4 | 42.1% | **-18.0%** | -7.0% |
| 3 dB margin (old rule) | 12.4 | 25.6% | **-8.8%** | +1.3% |
| 6 dB margin | 12.4 | 19.8% | -4.3% | +0.9% |
| Keep 100% | 12.4 | 14.4% | +0.3% | +0.2% |
| **RA-JPS, keep 90% + 5 Gb/s** | 12.4 | **25.1%** | **-3.1%** | +1.2% |

- The slowdown is smaller than the SINR drop suggests because 29% of users are above the 18 dB speed
  cap at full power, so they lose nothing at first. Without the cap, the 3 dB rule would lose 12.1%.
- At Tier 1, when many APs have no users, RA-JPS saves 54.9% and 6.5 APs sleep. After a Tier-4 move
  almost every AP has users (0.1 sleep), and it saves 16.9%.
- Keeping some empty floor covered ("sentinel APs", 50%) cuts the 3 dB slowdown from 8.8% to 4.8% for
  4.1 W more. This option is not used in the paper.

### 5.2 Service during the move

| Schedule | Lowest coverage | Moves with a dip | Outage | Data lost | Lowest throughput | Duration |
|---|---|---|---|---|---|---|
| TeraMove (all at once) | 25.3% | 96% | 25.1 s | 10.12 Tb | 186 Gb/s | 81 s |
| One AP at a time | 37.5% | 47% | 189.7 s | 62.76 Tb | 252 Gb/s | 474 s |
| Waves | 40.1% | 3% | 41.4 s | 15.64 Tb | 246 Gb/s | 145 s |
| All at once + smart + RA-JPS | 32.0% | 72% | 20.3 s | 8.41 Tb | 225 Gb/s | 81 s |
| **SafeMove** (ESS + smart, keep 100%) | **40.8%** | **1%** | **20.5 s** | **8.60 Tb** | **246 Gb/s** | **84 s** |
| ESS + smart, 3 dB rule | 40.7% | 1% | 20.4 s | 11.98 Tb (+18.3%) | 224 Gb/s | 84 s |
| ESS + smart, keep 90% | 40.7% | 1% | 20.5 s | 9.92 Tb (-2.1%) | 235 Gb/s | 84 s |

Coverage before a move is 40.1% on average. When all APs leave at once, each AP stops serving its old
users before it reaches the new ones, so coverage drops to about 25%. SafeMove holds it at the
starting value. The 1% of moves that still dip are the 0.8% where ESS had to force a start. The
slowest 5% of users get 1.83 Gb/s with SafeMove against 1.38 Gb/s with TeraMove.

The power rule during the move matters as much as the schedule: with the same ESS schedule, the
3 dB rule loses more data than TeraMove. That is why SafeMove keeps 100% of each user's speed while
the APs are moving.

### 5.3 Handovers in bits

| Interruption per handover | TeraMove: data lost | SafeMove: data lost | Share of outage loss |
|---|---|---|---|
| 5 ms | 0.89 Gb | 1.15 Gb | about 0.01% |
| 20 ms (main) | 3.56 Gb | 4.59 Gb | about 0.03 to 0.05% |
| 100 ms | 17.81 Gb | 22.96 Gb | about 0.15 to 0.25% |

A move makes 23.9% of the crowd change AP. Handovers per user: 0.24 for TeraMove and 0.33 for
SafeMove. Even at 100 ms, this is tiny next to the roughly 12 Tb lost to outage per move.

### 5.4 Crowd size

| Crowd | Users | Link speed | Users per busy AP | Speed per user | Slowest 5% | Power saved by RA-JPS |
|---|---|---|---|---|---|---|
| Low (3 clusters) | 17 | 43.0 Gb/s | 3.0 | 14.2 Gb/s | 3.4 Gb/s | 66% |
| Medium (6) | 33 | 42.5 Gb/s | 3.2 | 13.1 Gb/s | 3.8 Gb/s | 38% |
| High (9) | 50 | 42.7 Gb/s | 3.6 | 11.9 Gb/s | 3.3 Gb/s | 17% |
| Very dense (12) | 67 | 42.1 Gb/s | 4.5 | 9.2 Gb/s | 1.2 Gb/s | 12% |

Link speed stays about the same at every crowd level, so after the move the crowd no longer blocks
the users who are served. Users get slower in big crowds only because more of them share each AP.
Dense crowds need more APs or more bandwidth; better power control cannot fix that.

### 5.5 Association

At 5 dB, no cell ever has two usable APs. The strongest-AP rule, the PACE solver and a fair
re-association all give the same result, and re-association moves 0 users. Only at -5 dB (outside
the model) does 0.28% of the crowd get a choice, for a 0.12% gain.

### 5.6 Changing the assumptions (one at a time)

| Setting | 3 dB rule: slowdown / power saved | RA-JPS: slowdown / power saved |
|---|---|---|
| Main (10 GHz, SE cap 6, 50 users) | 8.8% / 25.6% | 3.1% / 25.1% |
| SE cap 8 b/s/Hz | 11.3% / 25.6% | 3.9% / 23.6% |
| SE cap 4.5 b/s/Hz | 5.5% / 25.6% | 2.7% / 26.9% |
| Bandwidth 20 GHz | 10.7% / 28.0% | 4.2% / 29.8% |
| Bandwidth 5 GHz | 11.2% / 35.5% | 2.0% / 23.2% |
| 100 users | 9.2% / 25.6% | 2.0% / 20.3% |
| 20 users | 7.0% / 25.6% | 3.5% / 28.8% |

RA-JPS beats the uniform margin in every case. Keeping 100% of speed never loses anything.

### 5.7 Energy and data together (10-minute crowd stay)

| System (rule during move / after move) | Energy | Saved | Data change | Energy per bit | Change |
|---|---|---|---|---|---|
| TeraMove: all at once, full / full | 66.1 kJ | - | - | 0.231 nJ/bit | - |
| TeraMove + 3 dB rule after | 51.8 kJ | 20.4% | -7.9% | 0.185 nJ/bit | -13.6% |
| ESS + smart, 3 dB / 3 dB (old) | 48.3 kJ | 25.5% | -8.4% | 0.170 nJ/bit | -18.6% |
| **SafeMove: keep 100% / keep 90%** | **49.3 kJ** | **23.8%** | **-2.2%** | **0.163 nJ/bit** | **-22.1%** |
| ESS + smart, keep 90% / keep 90% | 48.6 kJ | 24.9% | -2.6% | 0.161 nJ/bit | -22.8% |

The saving depends on the assumed hardware: 26.8% at 1% amplifier efficiency and 13.0% at 20%;
26.7% at 0.5 W static power and 20.6% at 5 W.
