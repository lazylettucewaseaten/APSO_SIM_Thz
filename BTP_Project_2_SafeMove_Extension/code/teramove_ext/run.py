"""Experiments of the TeraMove extension (power, sleep, transition-aware handover).

The AP layouts come from the unchanged short-paper pipeline (teramove_eval.run_short):
same seeds, same crowds, same cascade.  On every adaptation event (start layout L0, end
layout L1, crowd) we then evaluate, with common random numbers:
  * JPS (power control + sleep) at L0 and at L1, for every SINR margin;
  * JPS with sentinel APs (floor_keep) at L1, main margin;
  * the move L0 -> L1 under five schedules (transit policy in brackets):
      parallel           all APs move at once (plain; short-paper assumption)
      parallel_smart     all APs move at once (smart: beam choice + JPS during the move)
      sequential         one AP at a time (plain; reference)
      waves              wave scheduler (plain)
      ess_smart          earliest-safe-start scheduler (smart; proposed)
  * handovers caused by the move (instant view and during the move).

Experiments:
  tiers     30 crowds (9 clusters), the commissioned layout, all tiers forced (Table II)
  temporal  30 seeds x 3 crowd shifts, TeraMove arm of the short paper
  density   4 crowd levels x 30 crowds, one adaptation from the commissioned layout

Usage: PYTHONPATH=. .venv/bin/python -m teramove_ext.run [--exp all|tiers|temporal|density]
Results: teramove_ext/results/<exp>.json
"""
import argparse
import json
import time
from pathlib import Path

import numpy as np

from chsr_sim.greedy_seed import greedy_seed
from chsr_sim.optimizer import apso_optimize, hungarian_reassign
from teramove_eval.run import DENSITY_LEVELS, WALLS, density, pmap, set_weights
from teramove_eval.run_short import (DEN_CROWD, N_SEEDS, SEQ_CROWD, TIER_CROWD, commissioned,
                                     coverage, step_arm)

from . import config as X
from . import throughput as TH
from .power import gain_matrix, jps, serve, GAMMA
from .transition import durations, earliest_safe, parallel, sequential, simulate, waves

RES = Path(__file__).resolve().parent / "results"
RES.mkdir(exist_ok=True)
SCHEDULES = ("parallel", "parallel_smart", "sequential", "waves", "ess_smart")
FLOOR_KEEP = (0.0, 0.5, 0.8, 1.0)


def jps_summary(G, w):
    out = {}
    for m in X.MARGIN_SWEEP_DB:
        r = jps(G, w, m)
        out[str(m)] = {k: r[k] for k in ("cov_full", "cov", "floor_full", "floor", "ptx_w", "n_awake")}
        out[str(m)]["sum_p"] = float(r["p"].sum())
    return out


def sentinel_summary(G, w):
    out = {}
    for f in FLOOR_KEEP:
        r = jps(G, w, X.MARGIN_DB, floor_keep=f)
        out[str(f)] = {k: r[k] for k in ("cov_full", "cov", "floor_full", "floor", "ptx_w", "n_awake")}
        out[str(f)]["sum_p"] = float(r["p"].sum())
    return out


def instant_handovers(G0, G1, w):
    """Crowd weight served before and after the move, and the part of it that changes AP
    (the short paper assumes this switch is instant and free)."""
    n = G0.shape[0]
    a0, s0 = serve(G0, np.ones(n))
    a1, s1 = serve(G1, np.ones(n))
    both = (s0 >= GAMMA * (1 - 1e-9)) & (s1 >= GAMMA * (1 - 1e-9)) & (w > 0)
    W = w.sum()
    return {"kept": float(w[both].sum() / W), "switch": float(w[both & (a0 != a1)].sum() / W)}


def event(L0, L1, dens, keep_trace=False, n_users=X.N_USERS):
    """Everything measured on one adaptation event.  The thr* keys and the "thr" entry of
    every schedule hold the throughput study (throughput.py); n_users is the user count."""
    w = np.ascontiguousarray(dens, float).ravel()
    G0, G1 = gain_matrix(L0, dens), gain_matrix(L1, dens)
    out = {"cov0": coverage(L0, dens), "cov1": coverage(L1, dens),
           "disp": float(durations(L0, L1).sum() * X.SPEED),
           "jps0": jps_summary(G0, w), "jps1": jps_summary(G1, w),
           "sentinel1": sentinel_summary(G1, w),
           "instant": instant_handovers(G0, G1, w),
           "n_users": n_users,
           "thr0": TH.snapshot(G0, w, n_users, small=True),
           "thr1": TH.snapshot(G1, w, n_users, hist=TH.HIST),
           "thr_sentinel1": TH.sentinel(G1, w, FLOOR_KEEP, n_users),
           "thr_sweep1": TH.sweeps(G1, w, n_users),
           "assoc1": TH.assoc_check(G1, w, n_users)}
    t = time.perf_counter()
    st_w, n_waves, forced = waves(L0, L1, dens)
    out["waves_info"] = {"n_waves": n_waves, "forced": forced, "plan_s": time.perf_counter() - t}
    t = time.perf_counter()
    st_e, forced_e = earliest_safe(L0, L1, dens, smart=True)
    out["ess_info"] = {"forced": forced_e, "plan_s": time.perf_counter() - t}
    plan = {"parallel": (parallel(L0, L1, dens), False),
            "parallel_smart": (parallel(L0, L1, dens), True),
            "sequential": (sequential(L0, L1, dens), False),
            "waves": (st_w, False), "ess_smart": (st_e, True)}
    out["sched"] = {}
    for name in SCHEDULES:
        st, smart = plan[name]
        r = simulate(L0, L1, dens, st, smart=smart,
                     rate=TH.MoveRates(G1, w, n_users, smart, keep_trace))
        if not keep_trace:
            r.pop("trace"); r.pop("times")
        out["sched"][name] = r
    return out


# ---------------------------------------------------------------- experiments
def _tiers_task(seed):
    """Same as run_short._tiers_task (force_all), keeping the layout of every tier."""
    set_weights("D")
    np.random.seed(seed)
    L0, _ = commissioned()
    dens = density(TIER_CROWD + seed)
    w = np.ascontiguousarray(dens, float).ravel()
    prev, cur = [dict(r) for r in L0], L0
    tiers = {1: {"coverage": coverage(L0, dens), "jps": jps_summary(gain_matrix(L0, dens), w),
                 "thr": TH.snapshot(gain_matrix(L0, dens), w)}}
    placed = L0
    for tier in (2, 3, 4):
        sd = greedy_seed(cur, dens, WALLS) if tier == 4 else None
        cur = apso_optimize(cur, dens, WALLS, tier=tier, prev_routers=prev, verbose=False,
                            seed_routers=sd)
        placed = hungarian_reassign(prev, cur)
        tiers[tier] = {"coverage": coverage(placed, dens),
                       "jps": jps_summary(gain_matrix(placed, dens), w),
                       "thr": TH.snapshot(gain_matrix(placed, dens), w)}
    out = {"seed": seed, "tiers": tiers, "event": event(L0, placed, dens, keep_trace=True)}
    if seed == 0:                                   # for the crowd map figure
        out["map"] = {"L0": L0, "L1": placed, "density": np.asarray(dens).tolist(),
                      "p0": jps(gain_matrix(L0, dens), w)["p"].tolist(),
                      "p1": jps(gain_matrix(placed, dens), w)["p"].tolist()}
    return out


def _temporal_task(seed):
    """Same as run_short._temporal_task for the 'teramove' arm."""
    set_weights("D")
    np.random.seed(seed)
    routers, serving = commissioned()
    steps = []
    for t in range(3):
        dens = density(SEQ_CROWD + 3 * seed + t)
        before = [dict(r) for r in routers]
        routers, c1, log = step_arm("teramove", routers, dens, serving)
        ev = event(before, routers, dens)
        ev.update({"t": t, "tier": log[-1]["tier"] if log else None, "cov_after": c1})
        steps.append(ev)
    return {"seed": seed, "steps": steps}


def _density_task(args):
    """Same as run_short._density_task for the 'teramove' arm."""
    level, seed = args
    set_weights("D")
    np.random.seed(seed)
    routers, serving = commissioned()
    dens = density(DEN_CROWD + seed, DENSITY_LEVELS[level])
    new, c1, log = step_arm("teramove", routers, dens, serving)
    # users scale with the crowd size (number of clusters); thr1_fixn keeps the user count
    # of the default crowd, which separates the load effect from the blockage effect
    ev = event(routers, new, dens, n_users=X.N_USERS * DENSITY_LEVELS[level] / X.REF_CLUSTERS)
    w = np.ascontiguousarray(dens, float).ravel()
    ev["thr1_fixn"] = TH.snapshot(gain_matrix(new, dens), w, X.N_USERS, small=True)
    ev.update({"level": level, "seed": seed, "tier": log[-1]["tier"] if log else None,
               "cov_after": c1})
    return ev


def save(name, obj):
    (RES / f"{name}.json").write_text(json.dumps(obj, default=float))


EXPS = {
    "tiers": lambda: save("tiers", pmap(_tiers_task, list(range(N_SEEDS)))),
    "temporal": lambda: save("temporal", pmap(_temporal_task, list(range(N_SEEDS)))),
    "density": lambda: save("density", pmap(_density_task, [(lv, s) for lv in DENSITY_LEVELS
                                                            for s in range(N_SEEDS)])),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp", default="all", choices=["all"] + list(EXPS))
    a = ap.parse_args()
    for name in (EXPS if a.exp == "all" else [a.exp]):
        t0 = time.time()
        EXPS[name]()
        print(f"{name}: {time.time() - t0:.0f} s", flush=True)


if __name__ == "__main__":
    main()
