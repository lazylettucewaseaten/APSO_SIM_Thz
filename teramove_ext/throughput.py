"""Throughput of the TeraMove extension.

Rate model (the one of teramove_h.network.thz_capacity, on the SINR of power.serve):
  link rate of cell c      c_c = B * min(log2(1 + SINR_c), SE_MAX) if SINR_c >= 5 dB, else 0
  users                    n_c = N_USERS * w_c / sum(w): users are spread over the crowd cells
                           in proportion to the density weight (expected users, not integers)
  load of AP a             N_a = users in the covered cells served by a
  equal airtime (main)     a user of cell c gets r_c = c_c / max(N_a, 1)
  equal rate (check)       every user of AP a gets the same rate, min(N_a, 1) / sum_c n_c / c_c
  rate demand (check)      airtime R / c_c per user, at most 1 per AP (teramove_h.association)
max(N_a, 1): an AP with less than one expected user is idle part of the time, so a user
never gets more than its link rate.  Proportional fair scheduling of full-buffer users on
static links gives every user the same airtime, so it equals the equal-airtime split here.
All rates returned by this module are in Gb/s.
"""
import numpy as np

from . import config as X
from .power import GAMMA, N0, density_key, jps, network_power, serve

OK = GAMMA * (1 - 1e-9)                       # same covered test as power.coverage
HIST_EDGES = np.arange(0.0, 60.0 + 1e-9, 0.5)  # Gb/s, for the pooled CDF of user rates
THR_MARGINS_DB = X.MARGIN_SWEEP_DB + (9.0,)
RATE_SWEEP_GBPS = (1.0, 2.0, 5.0, 10.0, 20.0)  # per-user rate targets of the rate-floor JPS
RA = f"ra{X.KEEP_SE:g}"                       # name of the main rate-aware variant
HIST = ("full", f"m{X.MARGIN_DB:g}", "rp", RA)


def cap_sinr(se_max=X.SE_MAX):
    """SINR above which the spectral-efficiency cap binds (18 dB for 6 b/s/Hz)."""
    return 2.0 ** se_max - 1.0


def cap_margin_db(se_max=X.SE_MAX):
    """Margin at which JPS keeps every user at its full-power rate (13 dB for 6 b/s/Hz)."""
    return 10 * np.log10(cap_sinr(se_max)) - X.SINR_TH_DB


def link_rate(sinr, bw=X.BW_HZ, se_max=X.SE_MAX):
    """Link rate in Gb/s (teramove_h.network.thz_capacity with the covered test of power.py)."""
    return np.where(sinr >= OK, bw * np.minimum(np.log2(1.0 + sinr), se_max), 0.0) / 1e9


def scale_noise(G, bw):
    """Gains that give the SINR of bandwidth bw: the noise grows with bw, which is the same as
    dividing every gain by bw / BW_HZ."""
    return G * (X.BW_HZ / bw)


def state(G, p, w, n_users=X.N_USERS, bw=X.BW_HZ, se_max=X.SE_MAX):
    """Serving AP, SINR, link rate, users and user rate of every cell under powers p."""
    a, s = serve(G, p)
    c = link_rate(s, bw, se_max)
    n = n_users * w / w.sum()
    ok = c > 0
    m = G.shape[0]
    load = np.bincount(a[ok], weights=n[ok], minlength=m)
    r = c / np.maximum(load, 1.0)[a]                              # equal airtime
    inv = np.bincount(a[ok], weights=n[ok] / c[ok], minlength=m)
    er = np.divide(np.minimum(load, 1.0), inv, out=np.zeros(m), where=inv > 0)
    return {"a": a, "sinr": s, "c": c, "n": n, "ok": ok, "load": load, "r": r,
            "r_er": np.where(ok, er[a], 0.0), "bw": bw, "se_max": se_max, "n_users": n_users}


def wquant(x, wt, q):
    """Weighted quantile (lower): smallest x whose cumulative weight reaches q."""
    keep = wt > 0
    x, wt = x[keep], wt[keep]
    if len(x) == 0:
        return 0.0
    o = np.argsort(x, kind="stable")
    cum = np.cumsum(wt[o])
    return float(x[o][min(np.searchsorted(cum, q * cum[-1] * (1 - 1e-12)), len(x) - 1)])


def jain(x, wt):
    s2 = float((wt * x * x).sum())
    return float((wt * x).sum() ** 2 / (wt.sum() * s2)) if s2 > 0 else 0.0


def satisfied(st, r_min):
    """Share of the users that can get r_min when every AP gives airtime r_min / c to a user
    and has an airtime of 1 (teramove_h.association).  With strongest-AP association this
    is one knapsack per AP: users are admitted in increasing airtime order."""
    tot = 0.0
    for a in np.flatnonzero(st["load"] > 0):
        idx = np.flatnonzero((st["a"] == a) & (st["c"] >= r_min) & (st["n"] > 0))
        if len(idx) == 0:
            continue
        o = idx[np.argsort(-st["c"][idx], kind="stable")]
        tau = st["n"][o] * r_min / st["c"][o]
        cum = np.cumsum(tau)
        k = int(np.searchsorted(cum, 1.0 + 1e-12, side="right"))
        tot += st["n"][o][:k].sum()
        if k < len(o):                                 # part of the next cell still fits
            tot += st["n"][o][k] * (1.0 - (cum[k - 1] if k else 0.0)) / tau[k]
    return float(tot / st["n_users"])


def metrics(st, hist=False):
    """Throughput metrics of one snapshot (all users of the crowd, uncovered users at 0)."""
    n, r, ok, c = st["n"], st["r"], st["ok"], st["c"]
    N = st["n_users"]
    ns = n[ok]
    Ns = float(ns.sum())
    s = st["sinr"][ok]
    share = 1.0 / np.maximum(st["load"], 1.0)[st["a"]]
    unc = st["bw"] * np.log2(1.0 + s) / 1e9                      # link rate without the SE cap
    out = {
        "sum": float((n * r).sum()),                              # Gb/s
        "mean": float((n * r).sum() / N),                         # per user, all users
        "p5": wquant(r, n, 0.05), "p50": wquant(r, n, 0.5),       # all users
        "p5_srv": wquant(r[ok], ns, 0.05),                        # served users only
        "jain": jain(r, n), "jain_srv": jain(r[ok], ns),
        "served": Ns / N,
        "below": {f"{R:g}": float(n[r < R * (1 - 1e-9)].sum() / N) for R in X.R_MIN_SWEEP_GBPS},
        "sat": {f"{R:g}": satisfied(st, R) for R in X.R_MIN_SWEEP_GBPS},
        "sinr_db": float((ns * 10 * np.log10(s)).sum() / Ns) if Ns > 0 else 0.0,
        "se": float((ns * c[ok]).sum() / Ns / (st["bw"] / 1e9)) if Ns > 0 else 0.0,
        "at_cap": float(ns[s >= cap_sinr(st["se_max"])].sum() / Ns) if Ns > 0 else 0.0,
        "link": float((ns * c[ok]).sum() / Ns) if Ns > 0 else 0.0,  # mean link rate, served users
        "share": float((ns * share[ok]).sum() / Ns) if Ns > 0 else 0.0,  # mean airtime share
        "sum_nocap": float((ns * unc * share[ok]).sum()),
        "sum_er": float((n * st["r_er"]).sum()),
        "p5_er": wquant(st["r_er"], n, 0.05), "p5_er_srv": wquant(st["r_er"][ok], ns, 0.05),
        "busy_aps": int((st["load"] > 0).sum()),
    }
    if hist:
        out["hist"] = np.histogram(np.minimum(r, HIST_EDGES[-1]), HIST_EDGES, weights=n)[0].tolist()
    return out


# ---------------------------------------------------------------- power variants
def rate_target(G, w, r_gbps, n_users=X.N_USERS, bw=X.BW_HZ, se_max=X.SE_MAX):
    """SINR target per cell of the rate-target JPS: gamma_c = max(gamma, 2^(R_c / B) - 1) with
    R_c = r * max(N_a, 1), the link rate cell c needs so that its users get r under equal
    airtime (N_a: load of its AP at full power).  jps() caps the target at the full-power
    SINR; the SE cap is applied here (a higher SINR cannot raise the rate)."""
    st = state(G, np.ones(G.shape[0]), w, n_users, bw, se_max)
    need = r_gbps * 1e9 * np.maximum(st["load"], 1.0)[st["a"]] / bw
    return 2.0 ** np.minimum(need, se_max) - 1.0


def keep_target(G, rho, se_max=X.SE_MAX):
    """SINR target per cell that keeps the share rho of its full-power spectral efficiency."""
    _, s0 = serve(G, np.ones(G.shape[0]))
    return 2.0 ** (rho * np.minimum(np.log2(1.0 + s0), se_max)) - 1.0


def ra_target(G, w, rho, r_gbps=X.R_MIN_GBPS, n_users=X.N_USERS, bw=X.BW_HZ, se_max=X.SE_MAX):
    """Rate-aware JPS target: the larger of the keep target (share rho of the full-power
    spectral efficiency) and the rate-floor target (r_gbps per user)."""
    return np.maximum(keep_target(G, rho, se_max), rate_target(G, w, r_gbps, n_users, bw, se_max))


def variants(G, w, n_users=X.N_USERS, bw=X.BW_HZ, se_max=X.SE_MAX, small=False):
    """Power vectors compared in the throughput study (name -> jps-style dict with 'p').
      full    all APs awake at full power (TeraMove)
      sleep   idle APs asleep, the others at full power
      pc      power control with the main margin, idle APs awake at full power
      m<x>    JPS with an SINR margin of x dB (m3 is the JPS of the coverage study)
      rp      rate-preserving JPS: margin up to the SE-cap SINR, no user loses rate
      keep<r> JPS that keeps the share r of every cell's full-power spectral efficiency
      rate<R> JPS with a per-user rate floor of R Gb/s (gamma_c = max(gamma, 2^(R_c/B) - 1))
      ra<r>   rate-aware JPS: keep<r> and the rate floor R_MIN together
    """
    n = G.shape[0]
    base = jps(G, w)
    ra = lambda rho: jps(G, w, target=ra_target(G, w, rho, X.R_MIN_GBPS, n_users, bw, se_max))
    out = {"full": {"p": np.ones(n), "n_awake": n},
           f"m{X.MARGIN_DB:g}": base,
           "rp": jps(G, w, cap_margin_db(se_max)),
           RA: ra(X.KEEP_SE)}
    if small:
        return out
    out["sleep"] = {"p": base["awake"].astype(float), "n_awake": base["n_awake"]}
    out["pc"] = dict(jps(G, w, sleep=False), n_awake=n)
    for m in THR_MARGINS_DB:
        if m != X.MARGIN_DB:
            out[f"m{m:g}"] = jps(G, w, m)
    for rho in X.KEEP_SE_SWEEP:
        out[f"keep{rho:g}"] = jps(G, w, target=keep_target(G, rho, se_max))
        if rho != X.KEEP_SE:
            out[f"ra{rho:g}"] = ra(rho)
    for R in RATE_SWEEP_GBPS:
        out[f"rate{R:g}"] = jps(G, w, target=rate_target(G, w, R, n_users, bw, se_max))
    return out


def _power_info(m, v, n):
    m["sum_p"] = float(v["p"].sum())
    m["ptx_w"] = float(v["p"].sum() * X.P_MAX_W)
    m["n_awake"] = int(v["n_awake"])
    m["net_w"] = float(network_power(m["n_awake"], m["sum_p"], n))
    return m


def snapshot(G, w, n_users=X.N_USERS, bw=X.BW_HZ, se_max=X.SE_MAX, hist=(), small=False):
    """Throughput metrics and power of every power variant on one layout and crowd."""
    return {name: _power_info(metrics(state(G, v["p"], w, n_users, bw, se_max), name in hist),
                              v, G.shape[0])
            for name, v in variants(G, w, n_users, bw, se_max, small).items()}


def sentinel(G, w, floor_keep, n_users=X.N_USERS):
    """Throughput with sentinel APs (JPS, main margin, floor_keep share of the floor kept)."""
    out = {}
    for f in floor_keep:
        v = jps(G, w, X.MARGIN_DB, floor_keep=f)
        out[str(f)] = _power_info(metrics(state(G, v["p"], w, n_users)), v, G.shape[0])
    return out


def sweeps(G, w, n_users=X.N_USERS):
    """One parameter at a time (main setting otherwise): N_USERS, SE_MAX, B and R_MIN."""
    out = {"n_users": {}, "se_max": {}, "bw": {}, "r_min": {}}
    for k in X.N_USERS_SWEEP:
        out["n_users"][f"{k:g}"] = snapshot(G, w, n_users * k / X.N_USERS, small=True)
    for se in X.SE_MAX_SWEEP:
        out["se_max"][f"{se:g}"] = snapshot(G, w, n_users, se_max=se, small=True)
    for bw in X.BW_SWEEP_HZ:
        out["bw"][f"{bw / 1e9:g}"] = snapshot(scale_noise(G, bw), w, n_users, bw=bw, small=True)
    for R in X.R_MIN_SWEEP_GBPS:                       # rate floor of the rate-aware JPS
        v = jps(G, w, target=ra_target(G, w, X.KEEP_SE, R, n_users))
        out["r_min"][f"{R:g}"] = _power_info(metrics(state(G, v["p"], w, n_users)), v, G.shape[0])
    return out


# ---------------------------------------------------------------- association check
def pf_reassign(cap, pref):
    """Equal-airtime re-association by local search on sum(log rate) (proportional fairness).
    cap[u, a]: link rate of user u at AP a (0 = no link); pref: the strongest-AP choice.
    A user moves to another AP whenever that raises the objective; stops when no move does.
    Returns the user rates before and after."""
    k, m = cap.shape
    a = pref.copy()
    load = np.bincount(a[a >= 0], minlength=m).astype(float)
    rate = lambda a, load: np.where(a >= 0, cap[np.arange(k), np.maximum(a, 0)]
                                    / np.maximum(load[np.maximum(a, 0)], 1.0), 0.0)
    r0 = rate(a, load)
    xlogx = lambda v: v * np.log(v) if v > 0 else 0.0
    many = [u for u in np.flatnonzero(a >= 0) if (cap[u] > 0).sum() >= 2]
    moved, again = 0, True
    while again and many:
        again = False
        for u in many:
            i = a[u]
            best, bj = 1e-12, -1
            for j in np.flatnonzero(cap[u] > 0):
                if j == i:
                    continue
                # sum(log(c / N)) over an AP with N users has the load term -N log N
                g = (np.log(cap[u, j]) - np.log(cap[u, i])
                     - xlogx(load[i] - 1) + xlogx(load[i]) - xlogx(load[j] + 1) + xlogx(load[j]))
                if g > best:
                    best, bj = g, j
            if bj >= 0:
                load[i] -= 1; load[bj] += 1; a[u] = bj
                moved += 1; again = True
    return r0, rate(a, load), moved


def assoc_check(G, w, n_users=X.N_USERS):
    """Is there anything to gain from an association other than the strongest AP?

    N users are drawn from the crowd (cells in proportion to the density weight, seeded by
    the crowd).  For each rate threshold: the crowd weight with two or more usable APs, the
    users that get R under the airtime-budget model of teramove_h (strongest AP with
    admission vs the PACE solver), and the equal-airtime rates before and after a
    proportional-fair re-association.  5 dB is the model of the paper; by the lemma of the
    association proof no cell has two usable APs there.  The lower thresholds are outside
    the model and only show what the result depends on."""
    from teramove_h.association import admit, gap_pace
    k = max(1, int(round(n_users)))
    rng = np.random.default_rng(int.from_bytes(density_key(w), "little") % 2 ** 32)
    cells = rng.choice(len(w), size=k, p=w / w.sum())
    s = G / (N0 + G.sum(0)[None, :] - G)              # SINR of every AP at every cell, full power
    rate = np.minimum(np.log2(1.0 + s), X.SE_MAX) * X.BW_HZ / 1e9
    out = {}
    for th_db in X.ASSOC_TH_DB:
        usable = s >= 10 ** (th_db / 10) * (1 - 1e-9)
        cap = np.ascontiguousarray(np.where(usable, rate, 0.0)[:, cells].T)
        best = np.argmax(s[:, cells], axis=0)
        pref = np.where(cap[np.arange(k), best] > 0, best, -1)
        o = {"multi": float(w[usable.sum(0) >= 2].sum() / w.sum()),
             "served": float(np.mean(pref >= 0)), "sat": {}}
        for R in X.R_MIN_SWEEP_GBPS:
            a_s, _ = admit(pref, cap, R)
            a_p, _, info = gap_pace(cap, R, info=True)
            o["sat"][f"{R:g}"] = {"strongest": float(np.mean(a_s >= 0)),
                                  "pace": float(np.mean(a_p >= 0)), "ub": float(info["ub"] / k)}
        r0, r1, moved = pf_reassign(cap, pref)
        ok = pref >= 0
        gm = lambda r: float(np.exp(np.mean(np.log(r[ok])))) if ok.any() else 0.0
        o["pf"] = {"moved": moved / k, "sum0": float(r0.sum()), "sum1": float(r1.sum()),
                   "gm0": gm(r0), "gm1": gm(r1),
                   "p5_0": float(np.percentile(r0[ok], 5)) if ok.any() else 0.0,
                   "p5_1": float(np.percentile(r1[ok], 5)) if ok.any() else 0.0}
        out[f"{th_db:g}"] = o
    return out


# ---------------------------------------------------------------- during a move
class MoveRates:
    """Rate callback of transition.simulate: throughput at every time point of a move.

    Variants: 'act' uses the powers of the arm (full power for a plain transit, JPS with the
    main margin for a smart transit).  A smart transit is also evaluated at 'full' (same
    beams, full power), 'rp' (rate-preserving JPS) and 'ra' (rate-aware JPS), which separates
    the effect of the schedule and beam choice from the effect of power control.
    Reference: the end layout at full power from t = 0 (what the short paper assumes).
      deliv      data delivered during the move (Gb), integral of the sum rate
      lost       data not delivered versus the reference, integral of (ref - sum rate)
      lost_out   the part lost by users with no link that are covered in the reference
      ho_rate    sum of the user rates that hand over, so t_HO * ho_rate is the data lost to
                 handover interruption (a user loses t_HO of its rate at that time point)
      user_*     per-user mean rate over the move (handover interruption subtracted)
      on_time_s, p_time_s   energy terms of the variant (as in transition.simulate)
      cov_*, outage_s, ho   coverage, outage per served user and handovers per user of the
                 variant, defined as in transition.simulate
    """

    def __init__(self, G_end, w, n_users=X.N_USERS, smart=False, keep_trace=False):
        self.w, self.nu, self.smart, self.keep = w, n_users, smart, keep_trace
        self.ref = state(G_end, np.ones(G_end.shape[0]), w, n_users)
        self.names = ("act", "full", "rp", "ra") if smart else ("act",)
        self.acc = {k: {"deliv": 0.0, "lost_out": 0.0, "ho_rate": 0.0, "on": 0.0, "pt": 0.0,
                        "out": 0.0, "ho_w": 0.0, "cov": [],
                        "sum": [], "p5s": [], "below": [], "h": [],
                        "cell": np.zeros_like(w), "prev": None} for k in self.names}

    def step(self, G, p, h):
        ps = {"act": p}
        if self.smart:
            ps["full"] = np.ones(len(p))
            ps["rp"] = jps(G, self.w, cap_margin_db())["p"]
            ps["ra"] = jps(G, self.w, target=ra_target(G, self.w, X.KEEP_SE, X.R_MIN_GBPS,
                                                       self.nu))["p"]
        ref = self.ref
        for k, q in ps.items():
            st, A = state(G, q, self.w, self.nu), self.acc[k]
            n, r, ok = st["n"], st["r"], st["ok"]
            if A["prev"] is not None:
                pok, pa = A["prev"]
                sw = ok & pok & (st["a"] != pa) & (n > 0)
                A["ho_rate"] += float((n[sw] * r[sw]).sum())
                A["ho_w"] += float(self.w[sw].sum())
                A["cell"][sw] -= X.T_HO_S * r[sw]
            A["prev"] = (ok, st["a"])
            A["deliv"] += h * float((n * r).sum())
            A["lost_out"] += h * float((n * ref["r"])[ref["ok"] & ~ok].sum())
            A["out"] += h * float(self.w[ref["ok"] & ~ok].sum())
            A["cov"].append(float(self.w[ok].sum() / self.w.sum()))
            A["on"] += h * float((q > 0).sum())
            A["pt"] += h * float(q.sum())
            A["cell"] += h * r
            A["sum"].append(float((n * r).sum()))
            A["p5s"].append(wquant(r[ok], n[ok], 0.05))
            A["below"].append(float(n[r < X.R_MIN_GBPS * (1 - 1e-9)].sum() / self.nu))
            A["h"].append(h)

    def result(self, T):
        n = self.ref["n"]
        out = {"ref_sum": float((n * self.ref["r"]).sum()),
               "ref_p5": wquant(self.ref["r"], n, 0.05)}
        for k, A in self.acc.items():
            s, h = np.array(A["sum"]), np.array(A["h"])
            avg = (lambda v: float((np.array(v) * h).sum() / T)) if T > 0 else (lambda v: float(v[0]))
            user = A["cell"] / T if T > 0 else np.zeros_like(n)
            W = float(self.w.sum())
            c = np.array(A["cov"])
            o = {"cov_min": float(c.min()), "cov_mean": avg(c), "cov_end": float(c[-1]),
                 "outage_s": A["out"] / W, "ho": A["ho_w"] / W,
                 "deliv": A["deliv"], "lost": out["ref_sum"] * T - A["deliv"],
                 "lost_out": A["lost_out"], "ho_rate": A["ho_rate"],
                 "on_time_s": A["on"], "p_time_s": A["pt"],
                 "sum_min": float(s.min()), "sum_mean": avg(s), "sum_start": float(s[0]),
                 "sum_end": float(s[-1]), "p5_srv_min": float(np.min(A["p5s"])),
                 "p5_srv_mean": avg(A["p5s"]), "below_mean": avg(A["below"]),
                 "user_p5": wquant(user, n, 0.05), "user_p50": wquant(user, n, 0.5),
                 "user_below": float(n[user < X.R_MIN_GBPS * (1 - 1e-9)].sum() / self.nu)}
            if self.keep:
                o["trace"] = np.round(s, 3).tolist()
                o["cov_trace"] = np.round(c, 5).tolist()
            out[k] = o
        return out
