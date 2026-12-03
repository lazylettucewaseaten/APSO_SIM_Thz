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


# ---------------------------------------------------------------- throughput study
SCHED_KEYS = ("T", "cov_before", "cov_min", "cov_mean", "cov_end", "outage_s", "ho", "multi_ho",
              "on_time_s", "p_time_s")


def digest(ev):
    """Coverage-study numbers of one event (everything RESULTS.md sections 1 to 5 use)."""
    d = [ev["cov0"], ev["cov1"], ev["instant"]["kept"], ev["instant"]["switch"]]
    for blk in ("jps0", "jps1", "sentinel1"):
        for k in sorted(ev[blk]):
            d += [ev[blk][k][q] for q in ("cov", "floor", "ptx_w", "n_awake")]
    for s in sorted(ev["sched"]):
        d += [ev["sched"][s][q] for q in SCHED_KEYS]
    return d


def results_digest():
    res = Path(__file__).resolve().parents[1] / "results"
    load = lambda n: json.loads((res / f"{n}.json").read_text())
    tiers = load("tiers")
    return {"tiers": [digest(r["event"]) + [r["tiers"][str(t)]["coverage"] for t in range(1, 5)]
                      for r in tiers],
            "temporal": [digest(s) for r in load("temporal") for s in r["steps"]],
            "density": [digest(e) for e in load("density")]}


def test_coverage_results_unchanged():
    """The throughput study adds keys only: every coverage, handover, outage and energy term
    in results/*.json equals the value stored before it was added (tests/reference_v1.json)."""
    ref = json.loads((Path(__file__).resolve().parent / "reference_v1.json").read_text())
    new = results_digest()
    for name in ref:
        assert np.array_equal(np.array(new[name]), np.array(ref[name])), name


def test_rate_callback_keeps_simulate(event0):
    from teramove_ext import throughput as T
    L0, L1, dens, _ = event0
    w, G1 = _w(dens), gain_matrix(L1, dens)
    for smart in (False, True):
        st = parallel(L0, L1, dens)
        a = simulate(L0, L1, dens, st, smart=smart)
        b = simulate(L0, L1, dens, st, smart=smart, rate=T.MoveRates(G1, w, smart=smart))
        thr = b.pop("thr")
        assert a == b
        ref = thr["ref_sum"]
        for k in ("cov_min", "cov_end", "outage_s", "ho"):
            assert thr["act"][k] == pytest.approx(a[k], abs=1e-9), k
        if a["T"] > 0:
            assert thr["act"]["cov_mean"] == pytest.approx(a["cov_mean"], abs=1e-9)
        for v in thr.values():
            if isinstance(v, dict):
                assert v["deliv"] + v["lost"] == pytest.approx(ref * a["T"])
                assert v["sum_min"] <= v["sum_mean"] + 1e-9 and v["ho_rate"] >= 0
        if smart:      # full power on the same beams ends in the reference state
            assert thr["full"]["sum_end"] == pytest.approx(ref)


def test_throughput_model(event0):
    """Zero rate for uncovered cells, at most B * SE_MAX per AP, and full power with no sleep
    gives the rates of the plain SINR map of the simulator (teramove_h rate model)."""
    from teramove_ext import config as X
    from teramove_ext import throughput as T
    from teramove_h.config import DEFAULT
    from teramove_h.network import thz_capacity
    L0, L1, dens, _ = event0
    w = _w(dens)
    top = X.BW_HZ * X.SE_MAX / 1e9
    for L in (L0, L1):
        G = gain_matrix(L, dens)
        n = len(L)
        for name, v in T.variants(G, w).items():
            st = T.state(G, v["p"], w)
            _, ok = coverage(G, v["p"], w)
            assert np.all(st["r"][~ok] == 0) and np.all(st["r"][ok] > 0), name
            assert np.all(st["r"] <= st["c"] + 1e-12) and np.all(st["r_er"] <= top + 1e-9)
            per_ap = np.bincount(st["a"], weights=st["n"] * st["r"], minlength=n)
            assert per_ap.max() <= top + 1e-9, name
            per_ap = np.bincount(st["a"], weights=st["n"] * st["r_er"], minlength=n)
            assert per_ap.max() <= top + 1e-9, name
            m = T.metrics(st)
            assert m["sum"] == pytest.approx(per_ap_sum(st, n)) and m["sum_er"] <= m["sum"] + 1e-9
            assert 0 <= m["p5"] <= m["p50"] and 0 < m["jain"] <= 1 + 1e-12
        full = T.state(G, np.ones(n), w)
        s_db = calculate_sinr(L, dens, WALLS)[0].ravel()
        far = np.abs(s_db - X.SINR_TH_DB) > 1e-4              # not exactly on the threshold
        ref = thz_capacity(DEFAULT, 10 ** (s_db / 10)) / 1e9
        # the simulator adds 1e-12 mW to the noise (4e-7 mW): a relative shift of about 1e-6
        assert np.allclose(full["c"][far], ref[far], rtol=1e-5, atol=1e-9)


def per_ap_sum(st, n):
    return float(np.bincount(st["a"], weights=st["n"] * st["r"], minlength=n).sum())


def test_rate_aware_jps(event0):
    """Rate-preserving JPS never lowers the link rate of a covered crowd cell; the rate-aware
    JPS keeps the chosen share of it; both use no more power than full power."""
    from teramove_ext import config as X
    from teramove_ext import throughput as T
    L0, L1, dens, _ = event0
    w = _w(dens)
    for L in (L0, L1):
        G = gain_matrix(L, dens)
        full = T.state(G, np.ones(len(L)), w)
        cells = full["ok"] & (w > 0)
        v = T.variants(G, w)
        rp, ra = T.state(G, v["rp"]["p"], w), T.state(G, v[T.RA]["p"], w)
        assert np.all(rp["c"][cells] >= full["c"][cells] * (1 - 1e-6))
        assert np.all(ra["c"][cells] >= X.KEEP_SE * full["c"][cells] * (1 - 1e-6))
        assert np.all(rp["a"][cells] == full["a"][cells])
        assert v["rp"]["p"].sum() <= len(L) and v[T.RA]["p"].sum() <= v["rp"]["p"].sum() + 1e-9
        low = T.state(G, v["m0"]["p"], w)
        assert low["c"][cells].sum() <= ra["c"][cells].sum() + 1e-9
