"""Service during AP movement: transition simulation, handovers, move schedules.

A move goes from layout L0 to layout L1 (AP i of L0 becomes AP i of L1, as matched by the
Hungarian step).  AP i starts at time start[i] and moves on a straight 3D line at SPEED.
An AP that does not move takes its new beam at its start time.  The crowd is frozen during
the move.  Coverage is the short-paper density-weighted coverage, cells are served by
their strongest AP, and a handover is a change of the serving AP of a crowd cell that is
covered at two consecutive time points.

Transit policies (what the APs do while the move is under way):
  plain   every AP transmits at full power; a moving AP keeps its old beam until arrival
  smart   (1) beam switch: a moving AP starts with its old beam and switches to its new beam
              at the first time point where that raises the coverage (greedy, AP index
              order); it switches at most once per move, which limits handovers;
          (2) power control and sleep (JPS) on the resulting gains at every time point,
              which never lowers the coverage of those gains.
"""
import numpy as np

from . import config as X
from .power import GAMMA, ap_row, coverage, density_key, gain_matrix, jps, serve

BIG = 1e18                     # start time of an AP that is not scheduled yet (stays at L0)


def durations(L0, L1):
    return np.array([np.sqrt((a['x'] - b['x']) ** 2 + (a['y'] - b['y']) ** 2 + (a['z'] - b['z']) ** 2)
                     / X.SPEED for a, b in zip(L0, L1)])


def _frac(s, d, t):
    if d <= 0:
        return 1.0 if t >= s else 0.0
    return min(1.0, max(0.0, (t - s) / d))


def layout_at(L0, L1, start, dur, t):
    """AP configurations at time t: positions interpolated, old beam until arrival."""
    out = []
    for a, b, s, d in zip(L0, L1, start, dur):
        f = _frac(s, d, t)
        r = dict(b) if f >= 1.0 else dict(a)
        for k in ('x', 'y', 'z'):
            r[k] = a[k] + f * (b[k] - a[k])
        out.append(r)
    return out


def moving(start, dur, t):
    return (dur > 0) & (start < t) & (t < start + dur)


def _grid(t0, t1, starts, arrivals, dt):
    """Time points in [t0, t1]: the global grid k*dt, the grid s + k*dt of every start time
    s <= t1, every arrival, and both ends.  The simulator and the schedulers use this same
    construction, so a scheduler checks exactly the points the simulator reports."""
    pts = {t0, t1}
    pts.update(np.arange(np.ceil(t0 / dt) * dt, t1, dt))
    for s in set(starts):
        if s <= t1:
            k0 = max(0.0, np.ceil((t0 - s) / dt))
            pts.update(s + np.arange(k0, (t1 - s) / dt, 1.0) * dt)
    pts.update(a for a in arrivals if t0 <= a <= t1)
    return np.array(sorted(p for p in pts if t0 - 1e-9 <= p <= t1 + 1e-9))


class Move:
    """One move L0 -> L1 on one crowd; evaluates the network at any time for any schedule."""

    def __init__(self, L0, L1, dens):
        self.L0, self.L1, self.dens = L0, L1, dens
        self.n = len(L0)
        self.w = np.ascontiguousarray(dens, float).ravel()
        self.key = density_key(dens)
        self.dur = durations(L0, L1)
        self.changed = np.array([d > 0 or a['phi'] != b['phi'] or a['alpha'] != b['alpha']
                                 for a, b, d in zip(L0, L1, self.dur)])
        self.floor = self.cov(gain_matrix(L0, dens, self.key))

    def cov(self, G, p=None):
        return coverage(G, np.ones(self.n) if p is None else p, self.w)[0]

    def gains(self, start, t, smart, switched=None):
        """Gain matrix at time t.  With smart, a moving AP that has not switched yet tries
        its new beam and switches (for the rest of its move) if that raises the coverage;
        APs in `switched` already use their new beam.  Returns (G, updated switched set)."""
        lay = layout_at(self.L0, self.L1, start, self.dur, t)
        sw = set() if switched is None else set(switched)
        if smart:
            for i in np.flatnonzero(moving(start, self.dur, t)):
                if i in sw:
                    lay[i] = dict(lay[i], phi=self.L1[i]['phi'], alpha=self.L1[i]['alpha'])
        G = gain_matrix(lay, self.dens, self.key)
        if smart:
            c = self.cov(G)
            for i in np.flatnonzero(moving(start, self.dur, t)):
                if i in sw:
                    continue
                r = dict(lay[i], phi=self.L1[i]['phi'], alpha=self.L1[i]['alpha'])
                old = G[i].copy()
                G[i] = ap_row(r, self.dens, self.key)
                c2 = self.cov(G)
                if c2 > c + 1e-12:
                    c = c2
                    sw.add(i)
                else:
                    G[i] = old
        return G, sw

    def grid(self, start, t0, t1, dt=X.DT_S):
        on = start < BIG / 2
        return _grid(t0, t1, list(start[on]), list((start + self.dur)[on]), dt)

    def end_time(self, start):
        on = start < BIG / 2
        return float(np.max((start + self.dur)[on])) if on.any() else 0.0

    def run(self, start, smart, dt=X.DT_S, t_from=0.0):
        """Yield (t, G) at every time point >= t_from, keeping the beam-switch state (with
        smart, the earlier points are replayed to carry that state)."""
        T = self.end_time(start)
        sw = set()
        for t in (self.grid(start, 0.0, T, dt) if T > 0 else np.array([0.0])):
            if t < t_from - 1e-9 and not smart:
                continue
            G, sw = self.gains(start, t, smart, sw)
            if t >= t_from - 1e-9:
                yield t, G

    def min_cov(self, start, t0, smart, stop_below=-1.0):
        """Lowest full-power coverage over the time points >= t0 (early stop below a value).
        The points before t0 are replayed only to carry the beam-switch state."""
        lo = 1.0
        for _, G in self.run(start, smart, t_from=t0):
            lo = min(lo, self.cov(G))
            if lo < stop_below:
                break
        return lo


def simulate(L0, L1, dens, start, smart=False, dt=X.DT_S, rate=None):
    """Step through the move and record coverage, handovers, outage and the energy terms.
    rate (optional): a callback with step(G, p, h) and result(T), called with the gains,
    powers and length of every time point (throughput.MoveRates); its result is returned
    under "thr".  It does not change any other output."""
    mv = Move(L0, L1, dens)
    w, n = mv.w, mv.n
    start = np.asarray(start, float)
    T = mv.end_time(start)
    _, ok_end = coverage(gain_matrix(L1, dens, mv.key), np.ones(n), w)
    ts = mv.grid(start, 0.0, T, dt) if T > 0 else np.array([0.0])
    covs, on_time, p_time, prev = [], 0.0, 0.0, None
    ho_w, ho_count, outage = 0.0, np.zeros_like(w), 0.0
    for k, (t, G) in enumerate(mv.run(start, smart, dt)):
        if smart:
            r = jps(G, w)
            p, cov, ok = r["p"], r["cov"], r["ok"]
        else:
            p = np.ones(n)
            cov, ok = coverage(G, p, w)
        serv, _ = serve(G, p)
        if prev is not None:
            pok, pserv = prev
            sw = ok & pok & (serv != pserv) & (w > 0)
            ho_w += float(w[sw].sum()); ho_count += sw
        h = (ts[k + 1] - t) if k + 1 < len(ts) else 0.0
        outage += h * float(w[ok_end & ~ok].sum())
        if rate is not None:
            rate.step(G, p, h)
        covs.append(cov)
        on_time += h * float((p > 0).sum())
        p_time += h * float(p.sum())
        prev = (ok, serv)
    covs = np.array(covs)
    W = w.sum()
    hs = np.diff(ts) if len(ts) > 1 else np.array([])
    out = {"T": T, "cov_before": float(mv.floor), "cov_start": float(covs[0]),
           "cov_end": float(covs[-1]), "cov_min": float(covs.min()),
           "cov_mean": float((covs[:-1] * hs).sum() / T) if T > 0 else float(covs[0]),
           "outage_s": outage / W, "ho": ho_w / W,
           "multi_ho": float(w[ho_count >= 2].sum() / W),
           "on_time_s": on_time,                     # integral of the number of awake APs
           "p_time_s": p_time,                       # integral of the sum of power factors
           "move_time_s": float(mv.dur.sum()),       # actuator running time (all APs)
           "trace": covs.tolist(), "times": ts.tolist()}
    if rate is not None:
        out["thr"] = rate.result(T)
    return out


# ---------------------------------------------------------------- schedules
def parallel(L0, L1, dens):
    """All APs start at t = 0 (the assumption of the short paper)."""
    return np.zeros(len(L0))


def _priority(L0, dens):
    """Idle APs first, then APs in increasing served crowd weight at the start layout."""
    w = np.ascontiguousarray(dens, float).ravel()
    G = gain_matrix(L0, dens)
    a, s = serve(G, np.ones(len(L0)))
    ok = (s >= GAMMA * (1 - 1e-9)) & (w > 0)
    load = np.bincount(a[ok], weights=w[ok], minlength=len(L0))
    return sorted(range(len(L0)), key=lambda i: (load[i], i))


def sequential(L0, L1, dens):
    """One AP at a time in priority order (reference: no simultaneous moves)."""
    dur = durations(L0, L1)
    start, t = np.zeros(len(L0)), 0.0
    for i in _priority(L0, dens):
        start[i] = t; t += dur[i]
    return start


def _wave_min(mv, done, wave, t0, prev_starts, dt):
    """Lowest coverage (plain policy) while the APs of `wave` move together from t0 (APs in
    `done` are at their end configuration, the others at their start configuration)."""
    start = np.full(mv.n, BIG)
    start[done] = -1e9                       # already arrived
    start[wave] = t0
    T = t0 + max(mv.dur[i] for i in wave)
    lo = 1.0
    for t in _grid(t0, T, list(prev_starts) + [t0], [t0 + mv.dur[i] for i in wave], dt):
        lo = min(lo, mv.cov(mv.gains(start, t, False)[0]))
    return lo


def waves(L0, L1, dens, dt=X.DT_S):
    """Wave scheduler (plain transit policy).  APs are taken in priority order; an AP joins
    the current wave if the coverage during the wave stays at or above the coverage before
    the move (the floor).  APs that only change beam switch at the start if that keeps the
    floor, else at the end.  If no pending AP can move without breaking the floor, the one
    with the smallest dip moves alone (a forced wave).  Each wave starts when the previous
    one has arrived.  Returns (start times, number of waves, forced waves)."""
    mv = Move(L0, L1, dens)
    n, dur, floor = mv.n, mv.dur, mv.floor
    pending = list(_priority(L0, dens))
    start, done, t0, n_waves, forced = np.zeros(n), [], 0.0, 0, 0
    stay = [i for i in pending if dur[i] <= 0]
    pending = [i for i in pending if dur[i] > 0]
    late = False
    if stay:
        st = np.full(n, BIG)
        st[stay] = 0.0
        late = mv.cov(mv.gains(st, 0.0, False)[0]) < floor - 1e-9
        if not late:
            done += stay
    starts_used = [0.0]
    while pending:
        wave = []
        for i in pending:
            if _wave_min(mv, done, wave + [i], t0, starts_used, dt) >= floor - 1e-9:
                wave.append(i)
        if not wave:
            dips = [_wave_min(mv, done, [i], t0, starts_used, dt) for i in pending]
            wave = [pending[int(np.argmax(dips))]]
            forced += 1
        for i in wave:
            start[i] = t0
        starts_used.append(t0)
        t0 += max(dur[i] for i in wave)
        done += wave
        pending = [i for i in pending if i not in wave]
        n_waves += 1
    if late:
        for i in stay:
            start[i] = t0
    return start, n_waves, forced


def _ess(mv, order, smart):
    """Earliest-safe-start schedule for one AP order (see earliest_safe)."""
    start = np.where(mv.changed, BIG, 0.0)
    forced, placed, level = 0, [], mv.floor     # level: lowest coverage the schedule allows

    def try_place(i):
        for t in sorted({0.0} | {start[j] + mv.dur[j] for j in placed}):
            start[i] = t
            if mv.min_cov(start, t, smart, stop_below=level - 1e-9) >= level - 1e-9:
                return True
        start[i] = BIG
        return False

    pending = [j for j in order if mv.changed[j]]
    while pending:
        rest = []
        for i in pending:                         # one pass; APs that fail wait for the next
            if try_place(i):
                placed.append(i)
            else:
                rest.append(i)
        if len(rest) == len(pending):             # nobody fits: force the smallest dip
            best = None
            for i in rest:
                for t in sorted({0.0} | {start[j] + mv.dur[j] for j in placed}):
                    start[i] = t
                    lo = mv.min_cov(start, t, smart)
                    if best is None or lo > best[0]:
                        best = (lo, i, t)
                start[i] = BIG
            lo, i, t = best
            start[i] = t
            level = min(level, lo)
            forced += 1
            placed.append(i)
            rest.remove(i)
        pending = rest
    return start, forced


def earliest_safe(L0, L1, dens, smart=True):
    """Earliest-safe-start scheduler.

    APs that change (move or beam) are taken one by one in a given order.  Each gets the earliest
    start time, among t = 0 and the arrival times of the APs already scheduled, at which the
    whole schedule keeps the coverage at or above the coverage before the move at every
    time point.  Adding an AP at time t cannot change anything before t, so only the points
    from t on are checked.  An AP for which no start time keeps the floor waits, and is
    tried again after the other APs have been placed (their arrivals add later start
    times).  Only if no waiting AP fits does the one with the smallest dip get placed
    (forced); later APs must then not go below that dip either.  The
    check uses full power; power control during the move can only raise the coverage.
    Three AP orders are tried (priority order, longest move first, shortest move first);
    the schedule with the fewest forced placements, then the earliest end, is kept.
    Returns (start times, forced count)."""
    mv = Move(L0, L1, dens)
    prio = _priority(L0, dens)
    orders = (prio, sorted(prio, key=lambda i: -mv.dur[i]), sorted(prio, key=lambda i: mv.dur[i]))
    best = None
    for order in orders:
        start, forced = _ess(mv, order, smart)
        score = (forced, mv.end_time(start))
        if best is None or score < best[0]:
            best = (score, start, forced)
    return best[1], best[2]
