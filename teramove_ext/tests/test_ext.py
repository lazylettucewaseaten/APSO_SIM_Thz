"""Tests of the TeraMove extension.  Run: .venv/bin/python -m pytest -q teramove_ext/tests"""
import json
from pathlib import Path

import numpy as np
import pytest

from chsr_sim.physics import calculate_sinr
from teramove_eval.run import WALLS, density, set_weights
from teramove_eval.run_short import TIER_CROWD, cascade, commissioned
from teramove_ext.power import GAMMA, N0, coverage, gain_matrix, jps, serve, with_powers, yates
from teramove_ext.transition import (durations, earliest_safe, parallel, sequential, simulate,
                                     waves)

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def event0():
    set_weights("D")
    np.random.seed(0)
    L0, _ = commissioned()
    dens = density(TIER_CROWD + 0)
    L1, log = cascade(L0, dens)
    return L0, L1, dens, log


def _w(dens):
    return np.ascontiguousarray(dens, float).ravel()


def test_gain_matrix_matches_simulator(event0):
    L0, L1, dens, _ = event0
    rng = np.random.default_rng(1)
    for L in (L0, L1):
        p = rng.uniform(0, 1, len(L))
        p[rng.integers(len(L))] = 0.0
        cov, _ = coverage(gain_matrix(L, dens), p, _w(dens))
        ref = calculate_sinr(with_powers(L, p), dens, WALLS)[1]
        assert cov == pytest.approx(ref, abs=1e-12)


def test_reproduces_short_paper_tiers(event0):
    """Cascade of run_short on crowd seed 0 gives the coverages stored by the short paper."""
    _, _, _, log = event0
    ref = json.loads((ROOT / "teramove_eval/results_short/tiers.json").read_text())[0]["log"]
    assert log[0]["coverage"] == pytest.approx(ref[0]["coverage"], abs=1e-12)
    assert log[-1]["coverage"] == pytest.approx(ref[-1]["coverage"], abs=1e-12)


def test_at_most_one_ap_reaches_threshold(event0):
    """Lemma of the association proof, checked numerically for random power vectors."""
    L0, L1, dens, _ = event0
    rng = np.random.default_rng(2)
    for L in (L0, L1):
        G = gain_matrix(L, dens)
        for _ in range(20):
            rx = G * rng.uniform(0, 1, len(L))[:, None]
            s = rx / (N0 + rx.sum(0)[None, :] - rx)
            assert (s >= GAMMA).sum(0).max() <= 1


def test_yates_feasible_and_minimal(event0):
    L0, _, dens, _ = event0
    w = _w(dens)
    G = gain_matrix(L0, dens)
    a, s = serve(G, np.ones(len(L0)))
    cells = np.flatnonzero((s >= GAMMA) & (w > 0))
    active = np.zeros(len(L0), bool)
    active[np.unique(a[cells])] = True
    target = np.full(G.shape[1], GAMMA)
    p = yates(G, a, cells, target, active)
    assert p is not None and np.all(p <= 1 + 1e-12)
    a2, s2 = serve(G, p)
    assert np.all(s2[cells] >= GAMMA * (1 - 1e-6))
    assert np.all(a2[cells] == a[cells])
    # minimal: lowering any awake AP by 1 % breaks one of its cells
    for i in np.flatnonzero(active):
        q = p.copy(); q[i] *= 0.99
        _, s3 = serve(G, q)
        assert np.any(s3[cells] < GAMMA * (1 - 1e-9))


def test_jps_never_lowers_coverage(event0):
    L0, L1, dens, _ = event0
    w = _w(dens)
    for L in (L0, L1):
        for m in (0.0, 3.0, 6.0):
            r = jps(gain_matrix(L, dens), w, m)
            assert r["cov"] >= r["cov_full"] - 1e-12
            assert r["ptx_w"] <= r["n_awake"] * 0.1 + 1e-12
            ref = calculate_sinr(with_powers(L, r["p"]), dens, WALLS)[1]
            assert r["cov"] == pytest.approx(ref, abs=1e-12)


def test_transition_end_points(event0):
    L0, L1, dens, _ = event0
    m = simulate(L0, L1, dens, parallel(L0, L1, dens))
    assert m["cov_before"] == pytest.approx(calculate_sinr(L0, dens, WALLS)[1], abs=1e-12)
    assert m["cov_end"] == pytest.approx(calculate_sinr(L1, dens, WALLS)[1], abs=1e-12)
    assert m["T"] == pytest.approx(durations(L0, L1).max())
    still = simulate(L0, L0, dens, parallel(L0, L0, dens))
    assert still["T"] == 0 and still["outage_s"] == 0 and still["ho"] == 0


def test_schedules(event0):
    L0, L1, dens, _ = event0
    dur = durations(L0, L1)
    st, n_waves, forced = waves(L0, L1, dens)
    m_w = simulate(L0, L1, dens, st)
    m_p = simulate(L0, L1, dens, parallel(L0, L1, dens))
    m_s = simulate(L0, L1, dens, sequential(L0, L1, dens))
    assert m_s["T"] == pytest.approx(dur.sum())
    assert m_p["T"] <= m_w["T"] <= m_s["T"] + 1e-9
    if forced == 0:
        assert m_w["cov_min"] >= m_w["cov_before"] - 1e-9
    assert m_w["cov_end"] == pytest.approx(m_p["cov_end"], abs=1e-12)


def test_smart_transit(event0):
    """Smart transit ends in the same layout, uses less radiated energy, and each moving AP
    switches beam at most once (so it cannot add more beam flips than moving APs)."""
    L0, L1, dens, _ = event0
    st = parallel(L0, L1, dens)
    a = simulate(L0, L1, dens, st)
    b = simulate(L0, L1, dens, st, smart=True)
    assert b["cov_end"] >= a["cov_end"] - 1e-12
    assert b["p_time_s"] <= a["p_time_s"] + 1e-9
    from teramove_ext.transition import Move
    mv = Move(L0, L1, dens)
    switched = []
    for t in mv.grid(st, 0.0, mv.end_time(st)):
        _, sw = mv.gains(st, t, True, set(switched))
        switched = sorted(sw)
        assert len(switched) == len(set(switched))


def test_earliest_safe(event0):
    L0, L1, dens, _ = event0
    st, forced = earliest_safe(L0, L1, dens, smart=True)
    m = simulate(L0, L1, dens, st, smart=True)
    assert m["T"] <= durations(L0, L1).sum() + 1e-9
    assert m["cov_end"] >= simulate(L0, L1, dens, parallel(L0, L1, dens))["cov_end"] - 1e-12
    if forced == 0:
        assert m["cov_min"] >= m["cov_before"] - 1e-9


def test_sentinel_keeps_floor(event0):
    L0, _, dens, _ = event0
    w = _w(dens)
    G = gain_matrix(L0, dens)
    base = jps(G, w)
    for f in (0.5, 0.8, 1.0):
        r = jps(G, w, floor_keep=f)
        assert r["cov"] >= r["cov_full"] - 1e-12
        assert r["floor"] >= f * r["floor_full"] - 1e-9
        assert r["n_awake"] >= base["n_awake"]
