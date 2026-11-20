"""Joint power control and sleep (JPS) for a fixed AP layout and crowd.

Notation: G[a, c] is the power (mW) that cell c receives from AP a at full transmit power,
p[a] in [0, 1] is the power factor of AP a (0 = asleep).  Every awake AP interferes with
every cell (one shared channel, full buffer), as in the short paper.  Each cell is served by
its strongest AP; in this model that rule is optimal and unique
(TeraHertz-short/association_proof/), so association follows from the powers.
"""
import hashlib

import numpy as np

import chsr_sim.physics as lp
from chsr_sim.config import (AZIMUTH_COMPASS, BLOCKAGE_SATURATING, BREADTH, C, CELL_CENTRES, F_HZ,
                             G_RX, H_HUMAN, HUMAN_PENALTY_DB, K_F, LENGTH, NOISE_DBM, PTX_DBM,
                             RAY_FROM_USER, Z_U)
from chsr_sim.greedy_seed import walls_to_array
from teramove_eval.run import WALLS

from . import config as X

N0 = 10 ** (NOISE_DBM / 10)
GAMMA = 10 ** (X.SINR_TH_DB / 10)
_WA = walls_to_array(WALLS)
_STATIC = {}
_STATIC_MAX = 4000            # about 40 MB per process


def density_key(dens):
    return hashlib.blake2b(np.ascontiguousarray(dens, dtype=float).tobytes(), digest_size=12).digest()


def ap_row(r, dens, key, out=None):
    """Received power (mW) of every cell from AP r at full power (flattened, (x, y) order)."""
    k = (key, float(r['x']), float(r['y']), float(r['z']))
    if k not in _STATIC:
        if len(_STATIC) >= _STATIC_MAX:
            _STATIC.clear()
        _STATIC[k] = lp._compute_single_router_static_data(
            k[1], k[2], k[3], dens, _WA, LENGTH, BREADTH, float(Z_U), float(F_HZ), float(C),
            float(K_F), float(H_HUMAN), float(HUMAN_PENALTY_DB), float(PTX_DBM),
            bool(AZIMUTH_COMPASS), bool(BLOCKAGE_SATURATING), bool(CELL_CENTRES),
            bool(RAY_FROM_USER))
    bp, ang = _STATIC[k]
    g = np.empty((LENGTH, BREADTH)) if out is None else out
    lp._apply_router_gain_jit(g, bp, ang, float(r['phi']), float(r['alpha']), 1.0,
                              float(lp.main_lobe_gain(r['alpha']) + G_RX))
    return g.ravel()


def gain_matrix(routers, dens, key=None):
    """G[a, c] in mW at full power, cells flattened in (x, y) order (same as chsr_sim)."""
    key = density_key(dens) if key is None else key
    G = np.empty((len(routers), LENGTH, BREADTH))
    for i, r in enumerate(routers):
        ap_row(r, dens, key, G[i])
    return G.reshape(len(routers), -1)


def serve(G, p):
    """Strongest-AP association under powers p.  Returns (serving AP, SINR) per cell."""
    rx = G * p[:, None]
    a = np.argmax(rx, axis=0)
    sig = rx[a, np.arange(G.shape[1])]
    return a, sig / (N0 + rx.sum(0) - sig)


def coverage(G, p, w):
    """Density-weighted coverage (short-paper metric) and covered mask."""
    _, s = serve(G, p)
    ok = s >= GAMMA * (1 - 1e-9)
    return float(w[ok].sum() / w.sum()), ok


def yates(G, assign, cells, target, active, hold=None):
    """Minimum power factors that give every cell in `cells` (served by assign[c]) an SINR of
    at least target[c].  Standard interference function iteration (Yates 1995) started at
    full power: the iterates decrease monotonically to the minimal feasible vector.
    Returns None if the targets are infeasible within full power.
    hold (optional mask): APs kept at full power whatever their cells need (used only to
    measure power control without sleep)."""
    p = active.astype(float)
    if hold is not None:
        p[hold] = 1.0
    if len(cells) == 0:
        return np.zeros_like(p)
    a = assign[cells]
    own = G[a, cells]
    idx = np.arange(len(cells))
    for _ in range(X.YATES_MAX_ITERS):
        rx = G[:, cells] * p[:, None]
        need = target[cells] * (N0 + rx.sum(0) - rx[a, idx]) / own
        q = np.zeros_like(p)
        np.maximum.at(q, a, need)
        q[~active] = 0.0
        if hold is not None:
            q[hold] = 1.0
        if np.any(q > 1.0 + 1e-9):
            return None
        if np.max(np.abs(q - p)) < X.YATES_TOL:
            return np.minimum(q, 1.0)
        p = q
    return np.minimum(p, 1.0)


def jps(G, w, margin_db=X.MARGIN_DB, floor_keep=0.0, target=None, sleep=True):
    """Joint power control and sleep.

    1. At full power, find the crowd cells (w > 0) that are covered and their strongest AP.
    2. APs that cover no crowd cell sleep.
    3. The awake APs drop to the minimum powers (Yates) that keep every covered crowd cell at
       SINR >= min(gamma * margin, its full-power SINR) (and at least gamma).
    Every covered crowd cell stays covered, so the density-weighted coverage never drops; it
    can rise because the interference falls.

    floor_keep > 0 ("sentinel" APs): the covered empty cells of the awake APs are also kept
    (at SINR >= gamma), and idle APs are kept awake, those covering the most empty cells
    first, until the kept cells reach floor_keep times the full-power floor coverage.

    target (optional, per cell, linear SINR) replaces gamma * margin: it is how the
    throughput-aware variants of teramove_ext/throughput.py set their rate targets.
    sleep=False keeps the idle APs awake at full power (to separate the two effects).
    """
    n = G.shape[0]
    full = np.ones(n)
    a0, s0 = serve(G, full)
    crowd = w > 0
    ok0 = s0 >= GAMMA * (1 - 1e-9)
    active = np.zeros(n, bool)
    active[np.unique(a0[crowd & ok0])] = True
    # The target never exceeds the full-power SINR, so full power is always feasible.  The
    # floor GAMMA * (1 + 1e-4) (0.0004 dB) keeps cells strictly above the threshold: the
    # simulator adds 1e-12 mW to the denominator and would drop a cell exactly on it.
    want = GAMMA * 10 ** (margin_db / 10) if target is None else target
    target = np.minimum(np.maximum(GAMMA * (1 + 1e-4), np.minimum(want, s0)), s0)
    keep = crowd & ok0
    if floor_keep > 0:
        empty = ~crowd & ok0
        target[empty] = np.minimum(GAMMA * (1 + 1e-4), s0[empty])
        keep = keep | (empty & active[a0])
        need = floor_keep * ok0.sum()
        idle = sorted(np.flatnonzero(~active), key=lambda a: -np.sum(empty & (a0 == a)))
        for a in idle:
            if keep.sum() >= need:
                break
            active[a] = True
            keep = keep | (empty & (a0 == a))
    served = np.flatnonzero(keep)
    hold = None
    if not sleep:                                   # idle APs stay on at full power
        hold = ~active
        active = np.ones(n, bool)
    p = yates(G, a0, served, target, active, hold)
    if p is None:                                   # cannot happen: full power is feasible
        p = active.astype(float)
    cov0, _ = coverage(G, full, w)
    cov1, ok1 = coverage(G, p, w)
    return {"p": p, "awake": active, "cov_full": cov0, "cov": cov1, "ok": ok1,
            "floor_full": float(np.mean(ok0)), "floor": float(np.mean(ok1)),
            "ptx_w": float(p.sum() * X.P_MAX_W), "n_awake": int(active.sum())}


def network_power(n_awake, sum_p, n_total, eta_pa=X.ETA_PA, p_static=X.P_STATIC_W,
                  p_sleep=X.P_SLEEP_W):
    """Power draw (W) of the AP network: awake APs pay static + radiated / PA efficiency."""
    return n_awake * p_static + sum_p * X.P_MAX_W / eta_pa + (n_total - n_awake) * p_sleep


def with_powers(routers, p):
    """Copy of the layout with chsr_sim 'power' factors set (0 = asleep)."""
    return [dict(r, power=float(q)) for r, q in zip(routers, p)]
