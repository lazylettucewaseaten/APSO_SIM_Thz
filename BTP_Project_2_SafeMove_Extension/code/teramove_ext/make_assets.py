"""Figures and RESULTS.md of the TeraMove extension, from teramove_ext/results/*.json only.

Usage: PYTHONPATH=. .venv/bin/python -m teramove_ext.make_assets
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy import stats

from . import config as X
from .energy import N_AP, event_energy
from .power import network_power

HERE = Path(__file__).resolve().parent
RES, FIG = HERE / "results", HERE / "figures"
FIG.mkdir(exist_ok=True)
SHORT = HERE.parent / "teramove_eval" / "results_short"
M = str(X.MARGIN_DB)                      # main SINR margin key
SCHED = ("parallel", "parallel_smart", "sequential", "waves", "ess_smart")
PROP = "ess_smart"
LABEL = {"parallel": "Parallel (TeraMove)", "parallel_smart": "Parallel + smart transit",
         "sequential": "One at a time", "waves": "Waves",
         "ess_smart": "Earliest safe start + smart transit (proposed)"}
SHORT_LABEL = {"parallel": "Parallel\n(TeraMove)", "parallel_smart": "Parallel\n+ smart",
               "sequential": "One at\na time", "waves": "Waves", "ess_smart": "ESS + smart\n(proposed)"}
COLOR = {"parallel": "#d1495b", "parallel_smart": "#edae49", "sequential": "#8d96a3",
         "waves": "#66a182", "ess_smart": "#00798c"}
plt.rcParams.update({"font.family": "serif", "font.size": 8, "axes.labelsize": 8,
                     "legend.fontsize": 6.5, "xtick.labelsize": 7, "ytick.labelsize": 7,
                     "pdf.fonttype": 42, "savefig.bbox": "tight", "savefig.pad_inches": 0.02})


def load(name):
    return json.loads((RES / f"{name}.json").read_text())


def ci(x):
    x = np.asarray(x, float)
    if len(x) < 2:
        return float(x.mean()), 0.0
    return float(x.mean()), float(stats.t.ppf(0.975, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x)))


def fmt(x, d=1, scale=1.0):
    m, h = ci(np.asarray(x, float) * scale)
    return f"{m:.{d}f} ± {h:.{d}f}"


def wil(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    if np.allclose(a, b):
        return "n/a (identical)"
    p = stats.wilcoxon(a, b).pvalue
    return "< 0.001" if p < 0.001 else f"{p:.3f}"


def save(fig, name):
    fig.savefig(FIG / f"{name}.pdf")
    fig.savefig(FIG / f"{name}.png", dpi=200)
    plt.close(fig)


# ---------------------------------------------------------------- data
tiers = load("tiers")
temporal = load("temporal")
density = load("density")
EV = {"Tiers (30 crowds)": [r["event"] for r in tiers],
      "Temporal (30 x 3 shifts)": [s for r in temporal for s in r["steps"]],
      "Density (4 levels x 30)": density}
ALL = [e for v in EV.values() for e in v]
MOVING = [e for e in ALL if e["sched"]["parallel"]["T"] > 0]


def energies(e, eta=X.ETA_PA, ps=X.P_STATIC_W, pa=X.P_ACT_W, H0=X.T_DWELL_S, margin=M):
    H = max(H0, max(e["sched"][s]["T"] for s in SCHED))
    full = (N_AP, float(N_AP))
    j = e["jps1"][margin]
    pc = (j["n_awake"], j["sum_p"])
    kw = dict(eta_pa=eta, p_static=ps, p_sleep=0.1 * ps, p_act=pa)
    return {"TeraMove": event_energy(e["sched"]["parallel"], full, H, **kw),
            "TeraMove + JPS": event_energy(e["sched"]["parallel"], pc, H, **kw),
            "Proposed": event_energy(e["sched"][PROP], pc, H, **kw)}


# ---------------------------------------------------------------- figures
def fig_trace():
    e = tiers[0]["event"]
    fig, ax = plt.subplots(figsize=(3.5, 2.0))
    for s in ("parallel", "sequential", "waves", PROP):
        r = e["sched"][s]
        ax.step(r["times"], np.array(r["trace"]) * 100, where="post", color=COLOR[s],
                label=LABEL[s], lw=1.1)
    ax.axhline(e["sched"]["parallel"]["cov_before"] * 100, ls="--", color="k", lw=0.7,
               label="Coverage before the move")
    ax.set_xlabel("Time since the move started (s)")
    ax.set_ylabel("Coverage (%)")
    ax.set_ylim(0, 100)
    ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1.0), frameon=False)
    save(fig, "fig_transition_trace")


def fig_schedules():
    fig, axs = plt.subplots(1, 3, figsize=(7.0, 1.9))
    metrics = (("Dip below coverage before the move (pp)", lambda r: 100 * max(0.0, r["cov_before"] - r["cov_min"])),
               ("Outage per served user (s)", lambda r: r["outage_s"]),
               ("Move duration (s)", lambda r: r["T"]))
    for ax, (title, f) in zip(axs, metrics):
        for k, s in enumerate(SCHED):
            m, h = ci([f(e["sched"][s]) for e in MOVING])
            ax.bar(k, m, yerr=h, color=COLOR[s], capsize=2, width=0.75)
        ax.set_xticks(range(len(SCHED)))
        ax.set_xticklabels([SHORT_LABEL[s].replace("\n", " ") for s in SCHED], fontsize=6,
                           rotation=35, ha="right")
        ax.set_title(title, fontsize=7.5)
    save(fig, "fig_schedules")


def fig_power_tiers():
    fig, axs = plt.subplots(1, 2, figsize=(7.0, 1.9))
    keys = ("full",) + tuple(str(m) for m in X.MARGIN_SWEEP_DB)
    names = {"full": "Full power (TeraMove)", "0.0": "JPS, 0 dB margin", "3.0": "JPS, 3 dB margin",
             "6.0": "JPS, 6 dB margin"}
    cols = {"full": "#d1495b", "0.0": "#00798c", "3.0": "#66a182", "6.0": "#8d96a3"}
    wdt = 0.2
    for j, k in enumerate(keys):
        for t in range(1, 5):
            rows = [r["tiers"][str(t)]["jps"] for r in tiers]
            pw = [N_AP * X.P_MAX_W if k == "full" else q[k]["ptx_w"] for q in rows]
            aw = [N_AP if k == "full" else q[k]["n_awake"] for q in rows]
            for ax, v in zip(axs, (pw, aw)):
                m, h = ci(v)
                ax.bar(t + (j - 1.5) * wdt, m, wdt, yerr=h, color=cols[k], capsize=1.5,
                       label=names[k] if t == 1 else None)
    axs[0].set_ylabel("Radiated power (W)")
    axs[1].set_ylabel("Awake APs")
    for ax in axs:
        ax.set_xticks(range(1, 5))
        ax.set_xticklabels([f"Tier {t}" for t in range(1, 5)])
    axs[0].legend(frameon=False, ncol=4, loc="lower center", bbox_to_anchor=(1.1, 1.02))
    save(fig, "fig_power_tiers")


TM, PR = "#d1495b", "#00798c"          # TeraMove (current) and proposed colors
EXP_SHORT = {"Tiers (30 crowds)": "Tiers", "Temporal (30 x 3 shifts)": "Temporal",
             "Density (4 levels x 30)": "Density"}


def _bars2(ax, groups, a, b, fmt_s="{:.1f}", la="TeraMove (current)", lb="Proposed"):
    """Paired bars (mean ± 95% CI) for TeraMove and the proposed system, with value labels."""
    x = np.arange(len(groups))
    wdt = 0.36
    for off, vals, col, lab in ((-wdt / 2, a, TM, la), (wdt / 2, b, PR, lb)):
        m = [ci(v)[0] for v in vals]
        h = [ci(v)[1] for v in vals]
        bars = ax.bar(x + off, m, wdt, yerr=h, color=col, capsize=2, label=lab,
                      error_kw={"lw": 0.8})
        ax.bar_label(bars, labels=[fmt_s.format(v) for v in m], padding=2, fontsize=6)
    ax.set_xticks(x)
    ax.set_xticklabels(groups, fontsize=6.5)
    ax.margins(y=0.18)


def fig_improvement():
    """Service during the move: TeraMove (all APs at once) vs proposed, per experiment."""
    names = list(EV)
    mv = {k: [e for e in v if e["sched"]["parallel"]["T"] > 0] for k, v in EV.items()}
    panels = (("(a) Lowest coverage during the move", "Coverage (%)",
               lambda r: 100 * r["cov_min"]),
              ("(b) Mean coverage during the move", "Coverage (%)",
               lambda r: 100 * r["cov_mean"]),
              ("(c) Outage per served user", "Outage (s)", lambda r: r["outage_s"]),
              ("(d) Move duration", "Duration (s)", lambda r: r["T"]))
    fig, axs = plt.subplots(1, 4, figsize=(7.4, 2.1))
    for ax, (title, ylab, f) in zip(axs, panels):
        a = [[f(e["sched"]["parallel"]) for e in mv[k]] for k in names]
        b = [[f(e["sched"][PROP]) for e in mv[k]] for k in names]
        _bars2(ax, [EXP_SHORT[k] for k in names], a, b, "{:.0f}")
        ax.set_title(title, fontsize=7)
        ax.set_ylabel(ylab)
        ax.set_xlabel("Experiment", fontsize=7)
    for ax in axs[:2]:
        before = [ci([100 * e["sched"]["parallel"]["cov_before"] for e in mv[k]])[0] for k in names]
        for j, v in enumerate(before):
            ax.hlines(v, j - 0.4, j + 0.4, colors="k", linestyles="--", lw=0.7,
                      label="Coverage before the move" if j == 0 else None)
    h, l = axs[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=3, frameon=False)
    fig.tight_layout(w_pad=0.6)
    save(fig, "fig_improvement")


def _avg_trace(evs, sched, grid, rel):
    out = []
    for e in evs:
        r = e["sched"][sched]
        t, c = np.array(r["times"]), 100 * np.array(r["trace"])
        idx = np.clip(np.searchsorted(t, grid, side="right") - 1, 0, len(c) - 1)
        y = c[idx]
        out.append(y - 100 * r["cov_before"] if rel else y)
    out = np.array(out)
    m = out.mean(0)
    h = stats.t.ppf(0.975, len(out) - 1) * out.std(0, ddof=1) / np.sqrt(len(out))
    return m, h


def fig_avg_trace():
    """Coverage over time during the Tier-4 move, mean over the 30 tier crowds."""
    evs = [r["event"] for r in tiers]
    T = max(e["sched"][s]["T"] for e in evs for s in ("parallel", PROP))
    grid = np.arange(0.0, np.ceil(T) + 1, 1.0)
    fig, axs = plt.subplots(1, 2, figsize=(7.0, 2.2))
    for ax, rel in zip(axs, (False, True)):
        for sched, col, lab in (("parallel", TM, "TeraMove (all APs move at once)"),
                                (PROP, PR, "Proposed (earliest safe start + smart transit)")):
            m, h = _avg_trace(evs, sched, grid, rel)
            ax.plot(grid, m, color=col, lw=1.2, label=lab)
            ax.fill_between(grid, m - h, m + h, color=col, alpha=0.2, lw=0)
        ax.set_xlabel("Time since the move started (s)")
    before = np.mean([100 * e["sched"]["parallel"]["cov_before"] for e in evs])
    axs[0].axhline(before, ls="--", color="k", lw=0.7, label="Coverage before the move")
    axs[0].set_ylabel("Crowd coverage (%)")
    axs[0].set_title("(a) Coverage during the move", fontsize=7.5)
    axs[1].axhline(0, ls="--", color="k", lw=0.7)
    axs[1].set_ylabel("Change vs before the move (pp)")
    axs[1].set_title("(b) Coverage change (below 0 = users lose service)", fontsize=7.5)
    h, l = axs[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=3, frameon=False)
    fig.tight_layout()
    save(fig, "fig_avg_trace")


def fig_dip_cdf():
    """Distribution of the coverage dip over all moves."""
    fig, ax = plt.subplots(figsize=(3.5, 2.1))
    for s in ("parallel", "sequential", "waves", PROP):
        d = np.sort([100 * max(0.0, e["sched"][s]["cov_before"] - e["sched"][s]["cov_min"])
                     for e in MOVING])
        ax.step(d, np.arange(1, len(d) + 1) / len(d) * 100, where="post", color=COLOR[s],
                lw=1.2, label=LABEL[s])
    ax.set_xlabel("Coverage dip below the value before the move (pp)")
    ax.set_ylabel("Moves with at most this dip (%)")
    ax.set_title(f"All {len(MOVING)} moves", fontsize=7.5)
    ax.set_ylim(0, 102)
    ax.legend(frameon=False, loc="lower right", fontsize=6)
    save(fig, "fig_dip_cdf")


def fig_crowd_levels():
    """Effect of the crowd size (density experiment)."""
    levels = ("Low", "Medium", "High", "Ultra-dense")
    by = {lv: [e for e in density if e["level"] == lv] for lv in levels}
    mv = {lv: [e for e in by[lv] if e["sched"]["parallel"]["T"] > 0] for lv in levels}
    dip = lambda e, s: 100 * max(0.0, e["sched"][s]["cov_before"] - e["sched"][s]["cov_min"])
    fig, axs = plt.subplots(1, 3, figsize=(7.0, 2.1))
    names = [f"{lv}\n({c})" for lv, c in zip(levels, (3, 6, 9, 12))]
    _bars2(axs[0], names, [[dip(e, "parallel") for e in mv[lv]] for lv in levels],
           [[dip(e, PROP) for e in mv[lv]] for lv in levels], "{:.1f}")
    axs[0].set_ylabel("Dip (pp)")
    axs[0].set_title("(a) Coverage dip during the move", fontsize=7.5)
    _bars2(axs[1], names, [[e["sched"]["parallel"]["outage_s"] for e in mv[lv]] for lv in levels],
           [[e["sched"][PROP]["outage_s"] for e in mv[lv]] for lv in levels], "{:.0f}")
    axs[1].set_ylabel("Outage (s)")
    axs[1].set_title("(b) Outage per served user", fontsize=7.5)
    sv = [[100 * (1 - energies(e)["Proposed"]["total"] / energies(e)["TeraMove"]["total"])
           for e in by[lv]] for lv in levels]
    m = [ci(v)[0] for v in sv]
    bars = axs[2].bar(range(4), m, 0.55, yerr=[ci(v)[1] for v in sv], color=PR, capsize=2,
                      error_kw={"lw": 0.8})
    axs[2].bar_label(bars, labels=[f"{v:.0f}%" for v in m], padding=2, fontsize=6)
    axs[2].set_xticks(range(4))
    axs[2].set_xticklabels(names, fontsize=6.5)
    axs[2].set_ylabel("Energy saving (%)")
    axs[2].set_title("(c) Energy saved vs TeraMove", fontsize=7.5)
    axs[2].margins(y=0.18)
    for ax in axs:
        ax.set_xlabel("Crowd level (number of clusters)", fontsize=7)
    h, l = axs[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2, frameon=False)
    fig.tight_layout()
    save(fig, "fig_crowd_levels")


def _walls(ax):
    from teramove_eval.run import WALLS
    for w in WALLS:
        full = w["h"] >= 3.0
        col = {"solid": "#222222", "wood": "#8b5a2b", "glass": "#5aa9e6"}[w["m"]] if full else "#c9b28f"
        xs, ys = (([w["s"], w["e"]], [w["p"], w["p"]]) if w["o"] == "h"
                  else ([w["p"], w["p"]], [w["s"], w["e"]]))
        ax.plot(xs, ys, color=col, lw=1.0 if full else 0.6, solid_capstyle="butt", zorder=3)


def fig_crowd_map():
    """Human-density map of tiers crowd 0 with the APs before and after the Tier-4 move."""
    from matplotlib.patches import Wedge
    mp = tiers[0]["map"]
    e = tiers[0]["event"]
    dens = np.array(mp["density"])
    fig, axs = plt.subplots(1, 2, figsize=(7.0, 2.6))
    panels = ((mp["L0"], mp["p0"], f"(a) Before the move: crowd coverage {100 * e['cov0']:.0f}%"),
              (mp["L1"], mp["p1"], f"(b) After the move: crowd coverage {100 * e['cov1']:.0f}%"))
    for k, (ax, (L, p, title)) in enumerate(zip(axs, panels)):
        im = ax.imshow(dens.T, origin="lower", extent=(0, 32, 0, 20), cmap="Reds", vmin=0, vmax=1)
        _walls(ax)
        for r, q in zip(L, p):
            awake = q > 0
            th = 90.0 - r["phi"]                      # compass bearing -> math angle
            ax.add_patch(Wedge((r["x"], r["y"]), 2.5, th - r["alpha"] / 2, th + r["alpha"] / 2,
                               facecolor="#2a78d6" if awake else "none", alpha=0.35 if awake else 0.6,
                               edgecolor="#2a78d6" if awake else "#666666", lw=0.4,
                               ls="-" if awake else ":", zorder=2))
            ax.scatter([r["x"]], [r["y"]], marker="^", s=22, zorder=5,
                       color="#eb6834" if awake else "white", edgecolor="#eb6834" if awake else "#444444",
                       lw=0.6)
        if k == 1:
            for a, b in zip(mp["L0"], mp["L1"]):
                if np.hypot(a["x"] - b["x"], a["y"] - b["y"]) > 0.3:
                    ax.annotate("", (b["x"], b["y"]), (a["x"], a["y"]), zorder=4,
                                arrowprops={"arrowstyle": "->", "color": "#444444", "lw": 0.6,
                                            "alpha": 0.8})
        ax.set_xlim(0, 32); ax.set_ylim(0, 20); ax.set_aspect("equal")
        ax.set_xlabel("x (m)"); ax.set_ylabel("y (m)")
        ax.set_title(title, fontsize=7.5)
    cb = fig.colorbar(im, ax=axs, fraction=0.025, pad=0.02)
    cb.set_label("Human density $D_h$")
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    handles = [Line2D([], [], marker="^", ls="", color="#eb6834", label="Awake AP (power-controlled)"),
               Line2D([], [], marker="^", ls="", markerfacecolor="white", markeredgecolor="#444444",
                      color="#444444", label="Sleeping AP"),
               Patch(facecolor="#2a78d6", alpha=0.35, label="Beam (azimuth, beamwidth)"),
               Line2D([], [], color="#444444", lw=0.8, marker=">", ms=3, label="AP move")]
    fig.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.45, 0.9), ncol=4,
               frameon=False)
    save(fig, "fig_crowd_map")


def fig_energy():
    evs = [r["event"] for r in tiers]
    fig, axs = plt.subplots(1, 2, figsize=(7.0, 2.3))
    arms = ("TeraMove", "TeraMove + JPS", "Proposed")
    parts = (("move_radio", "Radio during the move", "#edae49"),
             ("after", "Radio after the move", "#66a182"), ("act", "AP motors", "#8d96a3"))
    bottom = np.zeros(len(arms))
    for key, lab, col in parts:
        vals = np.array([np.mean([energies(e)[a][key] for e in evs]) / 1000 for a in arms])
        axs[0].bar(range(len(arms)), vals, bottom=bottom, color=col, label=lab, width=0.6)
        bottom += vals
    base = np.mean([energies(e)["TeraMove"]["total"] for e in evs]) / 1000
    for j, tot in enumerate(bottom):
        txt = f"{tot:.1f} kJ" if j == 0 else f"{tot:.1f} kJ\n(-{100 * (1 - tot / base):.0f}%)"
        axs[0].text(j, tot + 1, txt, ha="center", va="bottom", fontsize=6.5)
    axs[0].set_xticks(range(len(arms)))
    axs[0].set_xticklabels(["TeraMove\n(current)", "TeraMove +\npower control", "Proposed"])
    axs[0].set_ylabel(f"Energy over {X.T_DWELL_S / 60:.0f} min (kJ)")
    axs[0].set_ylim(0, base * 1.3)
    axs[0].set_title("(a) Energy per crowd shift (tiers experiment)", fontsize=7.5)
    axs[0].legend(frameon=False, fontsize=6, ncol=3, loc="upper center",
                  bbox_to_anchor=(0.5, -0.32))
    for ps in X.P_STATIC_SWEEP_W:
        sav = []
        for eta in X.ETA_PA_SWEEP:
            v = [1 - energies(e, eta=eta, ps=ps)["Proposed"]["total"] /
                 energies(e, eta=eta, ps=ps)["TeraMove"]["total"] for e in evs]
            sav.append(100 * np.mean(v))
        ln, = axs[1].plot([100 * x for x in X.ETA_PA_SWEEP], sav, marker="o", ms=3)
        axs[1].annotate(f"{ps:g} W/AP", (100 * X.ETA_PA_SWEEP[-1], sav[-1]), xytext=(4, 0),
                        textcoords="offset points", va="center", fontsize=6, color=ln.get_color())
    axs[1].axvline(100 * X.ETA_PA, ls=":", color="k", lw=0.7)
    axs[1].text(100 * X.ETA_PA * 1.08, axs[1].get_ylim()[1] * 0.97, "main setting", fontsize=6,
                va="top")
    axs[1].set_xscale("log")
    axs[1].set_xticks([1, 2, 5, 20])
    axs[1].set_xticklabels(["1", "2", "5", "20"])
    axs[1].set_xlabel("Power-amplifier efficiency (%)")
    axs[1].set_ylabel("Energy saved vs TeraMove (%)")
    axs[1].set_title("(b) Sensitivity to the assumed AP power", fontsize=7.5)
    axs[1].set_xlim(0.8, 40)
    axs[1].text(0.98, 0.97, "lines: static power per AP", transform=axs[1].transAxes,
                ha="right", va="top", fontsize=6)
    fig.tight_layout()
    save(fig, "fig_energy")


# ---------------------------------------------------------------- tables
def table_reproduction():
    ref = json.loads((SHORT / "tiers.json").read_text())
    d = max(abs(r["tiers"][str(t)]["coverage"] - f["log"][t - 1]["coverage"])
            for r, f in zip(tiers, ref) for t in range(1, 5))
    seq = json.loads((SHORT / "temporal.json").read_text())
    seq = {r["seed"]: r for r in seq if r["arm"] == "teramove"}
    d2 = max(abs(s["cov_after"] - seq[r["seed"]]["steps"][s["t"]]["cov_after"])
             for r in temporal for s in r["steps"])
    den = json.loads((SHORT / "density.json").read_text())
    den = {(r["level"], r["seed"]): r for r in den if r["arm"] == "teramove"}
    d3 = max(abs(e["cov_after"] - den[(e["level"], e["seed"])]["coverage"]) for e in density)
    return ("| Experiment | Largest coverage difference to the short paper |\n|---|---|\n"
            f"| Tiers (all 4 tiers, 30 crowds) | {d:.1e} |\n"
            f"| Temporal (TeraMove arm, 90 steps) | {d2:.1e} |\n"
            f"| Density (TeraMove arm, 120 events) | {d3:.1e} |\n")


def table_jps():
    out = ["| Tier | Coverage, full power (%) | Coverage, JPS (%) | Awake APs | Radiated power (W) | "
           "Radiated power saved | Floor coverage, full / JPS (%) |", "|---|---|---|---|---|---|---|"]
    for t in range(1, 5):
        for m in X.MARGIN_SWEEP_DB:
            k = str(m)
            q = [r["tiers"][str(t)]["jps"][k] for r in tiers]
            out.append(f"| {t} ({m:g} dB margin) | {fmt([x['cov_full'] for x in q], 1, 100)} | "
                       f"{fmt([x['cov'] for x in q], 1, 100)} | {fmt([x['n_awake'] for x in q])} | "
                       f"{fmt([x['ptx_w'] for x in q], 3)} | "
                       f"{100 * (1 - np.mean([x['ptx_w'] for x in q]) / (N_AP * X.P_MAX_W)):.0f}% | "
                       f"{100 * np.mean([x['floor_full'] for x in q]):.1f} / "
                       f"{100 * np.mean([x['floor'] for x in q]):.1f} |")
    return "\n".join(out) + "\n"


def table_schedules(evs):
    evs = [e for e in evs if e["sched"]["parallel"]["T"] > 0]
    out = [f"Events with a move: {len(evs)}.\n",
           "| Schedule | Lowest coverage (%) | Dip below coverage before the move (pp) | Events with a dip | "
           "Mean coverage during move (%) | Outage per served user (s) | Duration (s) | "
           "Handovers per user | Users with >= 2 handovers (%) |",
           "|---|---|---|---|---|---|---|---|---|"]
    for s in SCHED:
        r = [e["sched"][s] for e in evs]
        dip = [100 * max(0.0, x["cov_before"] - x["cov_min"]) for x in r]
        out.append(f"| {LABEL[s]} | {fmt([x['cov_min'] for x in r], 1, 100)} | {fmt(dip)} | "
                   f"{100 * np.mean(np.array(dip) > 1e-6):.0f}% | "
                   f"{fmt([x['cov_mean'] for x in r], 1, 100)} | {fmt([x['outage_s'] for x in r])} | "
                   f"{fmt([x['T'] for x in r])} | {fmt([x['ho'] for x in r], 2)} | "
                   f"{fmt([x['multi_ho'] for x in r], 1, 100)} |")
    a, b = ([e["sched"][PROP] for e in evs], [e["sched"]["parallel"] for e in evs])
    out.append("")
    out.append("Wilcoxon, proposed vs parallel: lowest coverage p "
               f"{wil([x['cov_min'] for x in a], [x['cov_min'] for x in b])}, outage p "
               f"{wil([x['outage_s'] for x in a], [x['outage_s'] for x in b])}, duration p "
               f"{wil([x['T'] for x in a], [x['T'] for x in b])}, handovers p "
               f"{wil([x['ho'] for x in a], [x['ho'] for x in b])}.")
    wi = [e["waves_info"] for e in evs]
    out.append(f"Wave scheduler: {np.mean([x['n_waves'] for x in wi]):.1f} waves on average, "
               f"forced single moves in {100 * np.mean([x['forced'] > 0 for x in wi]):.0f}% of events, "
               f"planning time {np.mean([x['plan_s'] for x in wi]):.2f} s (one core).")
    ei = [e["ess_info"] for e in evs]
    out.append(f"Earliest-safe-start scheduler: forced placements in "
               f"{100 * np.mean([x['forced'] > 0 for x in ei]):.0f}% of events, planning time "
               f"{np.mean([x['plan_s'] for x in ei]):.2f} s (one core, three AP orders).")
    return "\n".join(out) + "\n"


def table_handover(evs):
    evs = [e for e in evs if e["sched"]["parallel"]["T"] > 0]
    k = [e["instant"]["kept"] for e in evs]
    s = [e["instant"]["switch"] for e in evs]
    return (f"Crowd weight served both before and after the move: {fmt(k, 1, 100)}%; "
            f"of the whole crowd weight, {fmt(s, 1, 100)}% must change AP "
            f"(the short paper treats this switch as instant and free).\n")


def table_energy(evs, label):
    out = [f"| Arm ({label}) | Total energy (kJ) | Radio during move (kJ) | Radio after (kJ) | "
           "Actuation (kJ) | Saving vs TeraMove |", "|---|---|---|---|---|---|"]
    E = [energies(e) for e in evs]
    base = np.array([x["TeraMove"]["total"] for x in E])
    for a in ("TeraMove", "TeraMove + JPS", "Proposed"):
        tot = np.array([x[a]["total"] for x in E])
        out.append(f"| {a} | {fmt(tot / 1000)} | {fmt([x[a]['move_radio'] / 1000 for x in E])} | "
                   f"{fmt([x[a]['after'] / 1000 for x in E])} | "
                   f"{fmt([x[a]['act'] / 1000 for x in E], 2)} | {fmt(1 - tot / base, 1, 100)}% |")
    return "\n".join(out) + "\n"


def table_energy_sweep(evs):
    out = ["| Swept parameter | Value | Saving of Proposed vs TeraMove (%) |", "|---|---|---|"]
    def sav(**kw):
        v = [1 - energies(e, **kw)["Proposed"]["total"] / energies(e, **kw)["TeraMove"]["total"]
             for e in evs]
        return fmt(v, 1, 100)
    for eta in X.ETA_PA_SWEEP:
        out.append(f"| PA efficiency | {100 * eta:g}% | {sav(eta=eta)} |")
    for ps in X.P_STATIC_SWEEP_W:
        out.append(f"| Static power per AP | {ps:g} W | {sav(ps=ps)} |")
    for pa in X.P_ACT_SWEEP_W:
        out.append(f"| Actuator power | {pa:g} W | {sav(pa=pa)} |")
    for h in X.T_DWELL_SWEEP_S:
        out.append(f"| Crowd dwell time | {h:g} s | {sav(H0=h)} |")
    for m in X.MARGIN_SWEEP_DB:
        out.append(f"| SINR margin | {m:g} dB | {sav(margin=str(m))} |")
    return "\n".join(out) + "\n"


def table_interruption(evs):
    evs = [e for e in evs if e["sched"]["parallel"]["T"] > 0]
    out = ["Outage per served user: parallel "
           f"{fmt([e['sched']['parallel']['outage_s'] for e in evs])} s, proposed "
           f"{fmt([e['sched'][PROP]['outage_s'] for e in evs])} s.", "",
           "| Handover interruption | Parallel: handover time per user (ms) | "
           "Proposed: handover time per user (ms) |", "|---|---|---|"]
    for th in X.T_HO_SWEEP_S:
        p = [1000 * th * e["sched"]["parallel"]["ho"] for e in evs]
        w = [1000 * th * e["sched"][PROP]["ho"] for e in evs]
        out.append(f"| {1000 * th:g} ms | {fmt(p, 2)} | {fmt(w, 2)} |")
    return "\n".join(out) + "\n"


def table_sentinel(evs):
    out = ["| Floor kept (share of full-power floor coverage) | Crowd coverage (%) | "
           "Floor coverage (%) | Awake APs | Radiated power (W) | Network power (W) |",
           "|---|---|---|---|---|---|"]
    full = [e["sentinel1"]["0.0"] for e in evs]
    out.append(f"| Full power, all awake (TeraMove) | {fmt([x['cov_full'] for x in full], 1, 100)} | "
               f"{fmt([x['floor_full'] for x in full], 1, 100)} | 14 | 1.400 | "
               f"{network_power(14, 14, 14):.1f} |")
    for f in ("0.0", "0.5", "0.8", "1.0"):
        q = [e["sentinel1"][f] for e in evs]
        out.append(f"| {float(f):.0%} (JPS{' only' if f == '0.0' else ' + sentinels'}) | "
                   f"{fmt([x['cov'] for x in q], 1, 100)} | {fmt([x['floor'] for x in q], 1, 100)} | "
                   f"{fmt([x['n_awake'] for x in q])} | {fmt([x['ptx_w'] for x in q], 3)} | "
                   f"{fmt([network_power(x['n_awake'], x['sum_p'], 14) for x in q])} |")
    return "\n".join(out) + "\n"


def table_density():
    out = ["| Crowd level | TeraMove coverage after (%) | Parallel: dip (pp) / outage (s) | "
           "Proposed: dip (pp) / outage (s) / duration ratio | Energy saving |",
           "|---|---|---|---|---|"]
    for lv in ("Low", "Medium", "High", "Ultra-dense"):
        evs = [e for e in density if e["level"] == lv]
        mv = [e for e in evs if e["sched"]["parallel"]["T"] > 0]
        dip = lambda s: [100 * max(0, e["sched"][s]["cov_before"] - e["sched"][s]["cov_min"]) for e in mv]
        ratio = [e["sched"][PROP]["T"] / e["sched"]["parallel"]["T"] for e in mv]
        E = [energies(e) for e in evs]
        sv = [1 - x["Proposed"]["total"] / x["TeraMove"]["total"] for x in E]
        out.append(f"| {lv} | {fmt([e['cov_after'] for e in evs], 1, 100)} | "
                   f"{fmt(dip('parallel'))} / {fmt([e['sched']['parallel']['outage_s'] for e in mv])} | "
                   f"{fmt(dip(PROP))} / "
                   f"{fmt([e['sched'][PROP]['outage_s'] for e in mv])} / "
                   f"{fmt(ratio, 2)} | {fmt(sv, 1, 100)}% |")
    return "\n".join(out) + "\n"



# ================================================================ throughput study
from . import throughput as TH                                     # noqa: E402

RA = TH.RA                                                          # main rate-aware variant
MV = f"m{X.MARGIN_DB:g}"                                            # JPS of the coverage study
RMAIN = f"{X.R_MIN_GBPS:g}"
CAP_M = TH.cap_margin_db()
VLAB = {"full": "Full power (TeraMove)", "sleep": "Sleep only (awake APs at full power)",
        "pc": f"Power control only ({X.MARGIN_DB:g} dB margin, no sleep)",
        "rp": f"Rate-preserving JPS ({CAP_M:.0f} dB margin)",
        RA: f"Rate-aware JPS (keep {100 * X.KEEP_SE:g}% + {X.R_MIN_GBPS:g} Gb/s floor)"}
VLAB.update({f"m{m:g}": f"JPS, {m:g} dB margin" for m in TH.THR_MARGINS_DB})
VLAB.update({f"keep{r:g}": f"Keep {100 * r:g}% of spectral efficiency" for r in X.KEEP_SE_SWEEP})
VLAB.update({f"ra{r:g}": f"Rate-aware JPS, keep {100 * r:g}%" for r in X.KEEP_SE_SWEEP if r != X.KEEP_SE})
VLAB.update({f"rate{r:g}": f"Rate-floor JPS, {r:g} Gb/s per user" for r in TH.RATE_SWEEP_GBPS})
VCOL = {"full": TM, MV: "#edae49", "rp": "#66a182", RA: PR}
FAMILY = (("SINR margin (0 to 13 dB)", [f"m{m:g}" for m in TH.THR_MARGINS_DB] + ["rp"], "#edae49", "o"),
          ("Keep a share of spectral efficiency", [f"keep{r:g}" for r in X.KEEP_SE_SWEEP], "#8d96a3", "s"),
          ("Rate floor per user", [f"rate{r:g}" for r in TH.RATE_SWEEP_GBPS], "#66a182", "^"),
          ("Rate-aware (share kept + rate floor)", [f"ra{r:g}" for r in X.KEEP_SE_SWEEP], PR, "D"))
# (schedule, power variant, label) rows of the move tables
MOVE_ROWS = (("parallel", "act", "Parallel (TeraMove), full power"),
             ("parallel_smart", "act", f"Parallel + smart transit, JPS {X.MARGIN_DB:g} dB"),
             ("parallel_smart", "ra", "Parallel + smart transit, rate-aware JPS"),
             ("sequential", "act", "One at a time, full power"),
             ("waves", "act", "Waves, full power"),
             ("ess_smart", "act", f"Earliest safe start + smart transit, JPS {X.MARGIN_DB:g} dB (coverage study)"),
             ("ess_smart", "full", "Earliest safe start + smart beams, full power"),
             ("ess_smart", "rp", "Earliest safe start + smart transit, rate-preserving JPS"),
             ("ess_smart", "ra", "Earliest safe start + smart transit, rate-aware JPS (proposed)"))
TIER_THR = {t: [r["tiers"][str(t)]["thr"] for r in tiers] for t in range(1, 5)}
AFTER = [e["thr1"] for e in ALL]                                    # layouts after the move


def rel(rows, v, k, base="full"):
    """Per-event change of metric k of variant v against the base variant (fraction).  Events
    where the base is 0 are left out (the 5th percentile over all users is 0 when coverage is
    below 95%)."""
    return [x[v][k] / x[base][k] - 1 for x in rows if x[base][k] > 0]


def pct(x, d=1):
    return fmt(x, d, 100)


def thr_energy(e, sched, var, final, eta=X.ETA_PA, ps=X.P_STATIC_W, pa=X.P_ACT_W, H0=X.T_DWELL_S):
    """Energy (J) and data (Gb) of one arm over the dwell horizon: the move under `sched` with
    the powers of `var`, then the layout after the move under the power variant `final`."""
    H = max(H0, max(e["sched"][s]["T"] for s in SCHED))
    r = e["sched"][sched]
    tr = dict(r, on_time_s=r["thr"][var]["on_time_s"], p_time_s=r["thr"][var]["p_time_s"])
    f = e["thr1"][final]
    en = event_energy(tr, (f["n_awake"], f["sum_p"]), H, eta_pa=eta, p_static=ps,
                      p_sleep=0.1 * ps, p_act=pa)["total"]
    return en, r["thr"][var]["deliv"] + (H - r["T"]) * f["sum"]


SYSTEM = (("TeraMove (parallel move, full power)", "parallel", "act", "full"),
          (f"TeraMove + JPS {X.MARGIN_DB:g} dB after the move", "parallel", "act", MV),
          (f"Proposed with JPS {X.MARGIN_DB:g} dB (coverage study)", PROP, "act", MV),
          ("Proposed with rate-preserving JPS", PROP, "rp", "rp"),
          ("Proposed with rate-aware JPS", PROP, "ra", RA),
          ("Proposed, throughput-aware (rate-preserving during the move, rate-aware after)",
           PROP, "rp", RA))


# ---------------------------------------------------------------- throughput figures
def fig_thr_pareto():
    """Q2: throughput against network power for every power-control family."""
    fig, axs = plt.subplots(1, 2, figsize=(7.2, 2.5))
    for ax, key, ylab, ttl in ((axs[0], "sum", "Sum throughput vs full power (%)",
                                "(a) Total throughput"),
                               (axs[1], "p5", "5th-percentile user rate vs full power (%)",
                                "(b) Cell-edge users")):
        for lab, names, col, mk in FAMILY:
            x = [100 * (1 - np.mean([a[v]["net_w"] for a in AFTER]) / np.mean([a["full"]["net_w"] for a in AFTER]))
                 for v in names]
            y = [ci(np.array(rel(AFTER, v, key)) * 100) for v in names]
            ax.errorbar(x, [m for m, _ in y], yerr=[h for _, h in y], color=col, marker=mk, ms=3.5,
                        lw=0.9, capsize=1.5, label=lab)
        ax.plot([0], [0], marker="*", color=TM, ms=8, ls="none", label="Full power (TeraMove)")
        ax.axhline(0, ls=":", color="k", lw=0.6)
        ax.set_xlabel("Network power saved (%)")
        ax.set_ylabel(ylab)
        ax.set_title(ttl, fontsize=7.5)
    for v, txt, off in ((MV, f"JPS {X.MARGIN_DB:g} dB\n(coverage study)", (-34, -24)),
                        (RA, "rate-aware JPS\n(main setting)", (62, 2))):
        x = 100 * (1 - np.mean([a[v]["net_w"] for a in AFTER]) / np.mean([a["full"]["net_w"] for a in AFTER]))
        y = 100 * np.mean(rel(AFTER, v, "sum"))
        axs[0].annotate(txt, (x, y), xytext=off, textcoords="offset points", ha="center",
                        fontsize=6, arrowprops={"arrowstyle": "->", "lw": 0.5})
    h, l = axs[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=3, frameon=False)
    fig.tight_layout()
    save(fig, "fig_thr_pareto")


def _thr_trace(evs, sched, var, grid):
    out = []
    for e in evs:
        r = e["sched"][sched]
        t, c = np.array(r["times"]), np.array(r["thr"][var]["trace"])
        out.append(c[np.clip(np.searchsorted(t, grid, side="right") - 1, 0, len(c) - 1)])
    out = np.array(out)
    return out.mean(0), stats.t.ppf(0.975, len(out) - 1) * out.std(0, ddof=1) / np.sqrt(len(out))


def fig_thr_trace():
    """Q4: sum throughput over time during the Tier-4 move, mean over the 30 tier crowds."""
    evs = [r["event"] for r in tiers]
    T = max(e["sched"][s]["T"] for e in evs for s in ("parallel", PROP))
    grid = np.arange(0.0, np.ceil(T) + 1, 1.0)
    ref = np.mean([e["sched"]["parallel"]["thr"]["ref_sum"] for e in evs])
    fig, axs = plt.subplots(1, 2, figsize=(7.2, 2.3))
    left = (("parallel", "act", TM, "Parallel (TeraMove), full power"),
            ("parallel_smart", "act", "#edae49", f"Parallel + smart transit, JPS {X.MARGIN_DB:g} dB"),
            ("waves", "act", "#66a182", "Waves, full power"),
            (PROP, "act", PR, f"Earliest safe start + smart transit, JPS {X.MARGIN_DB:g} dB"))
    right = (("parallel", "act", TM, "Parallel (TeraMove), full power"),
             (PROP, "act", "#edae49", f"Proposed schedule, JPS {X.MARGIN_DB:g} dB"),
             (PROP, "full", "#8d96a3", "Proposed schedule, full power"),
             (PROP, "ra", PR, "Proposed schedule, rate-aware JPS"))
    for ax, rows, ttl in ((axs[0], left, "(a) Schedules, each at its own powers"),
                          (axs[1], right, "(b) Proposed schedule under three power rules")):
        for sched, var, col, lab in rows:
            m, h = _thr_trace(evs, sched, var, grid)
            ax.plot(grid, m, color=col, lw=1.1, label=lab)
            ax.fill_between(grid, m - h, m + h, color=col, alpha=0.18, lw=0)
        ax.axhline(ref, ls="--", color="k", lw=0.7, label="Final layout at full power")
        ax.set_xlabel("Time since the move started (s)")
        ax.set_ylabel("Sum throughput (Gb/s)")
        ax.set_title(ttl, fontsize=7.5)
        ax.legend(frameon=False, fontsize=5.5, loc="lower right")
    fig.tight_layout()
    save(fig, "fig_thr_trace")


def fig_thr_cdf():
    """Q1: distribution of the user rate after the Tier-4 move (30 tier crowds)."""
    evs = [r["event"]["thr1"] for r in tiers]
    x = TH.HIST_EDGES[1:]
    fig, ax = plt.subplots(figsize=(3.6, 2.3))
    for v in ("full", MV, "rp", RA):
        cdf = np.array([np.cumsum(e[v]["hist"]) / np.sum(e[v]["hist"]) * 100 for e in evs])
        m = cdf.mean(0)
        h = stats.t.ppf(0.975, len(cdf) - 1) * cdf.std(0, ddof=1) / np.sqrt(len(cdf))
        ax.plot(x, m, color=VCOL[v], lw=1.1, label=VLAB[v], ls="--" if v == "rp" else "-")
        ax.fill_between(x, m - h, m + h, color=VCOL[v], alpha=0.15, lw=0)
    ax.axvline(X.R_MIN_GBPS, ls=":", color="k", lw=0.7)
    ax.text(X.R_MIN_GBPS + 0.4, 3, f"rate target\n{X.R_MIN_GBPS:g} Gb/s", fontsize=6, va="bottom")
    ax.set_xlim(0, 60)
    ax.set_ylim(0, 100)
    ax.set_xlabel("User throughput (Gb/s)")
    ax.set_ylabel("Users with at most this rate (%)")
    ax.legend(frameon=False, fontsize=5.5, loc="lower right")
    save(fig, "fig_thr_cdf")


def fig_thr_lost():
    """Q4 and Q5: data lost during the move, by cause."""
    evs = [r["event"] for r in tiers]
    rows = (("parallel", "act", "Parallel\n(TeraMove)"), ("parallel_smart", "act", "Parallel +\nsmart, JPS"),
            ("waves", "act", "Waves"), (PROP, "act", f"Proposed,\nJPS {X.MARGIN_DB:g} dB"),
            (PROP, "full", "Proposed,\nfull power"), (PROP, "ra", "Proposed,\nrate-aware"))
    fig, axs = plt.subplots(1, 2, figsize=(7.2, 2.4))
    for k, (s, v, lab) in enumerate(rows):
        t = [e["sched"][s]["thr"][v] for e in evs]
        out, ho = ci([x["lost_out"] / 1000 for x in t]), np.mean([X.T_HO_S * x["ho_rate"] / 1000 for x in t])
        rate = ci([(x["lost"] - x["lost_out"]) / 1000 for x in t])
        axs[0].bar(k - 0.2, out[0], 0.38, yerr=out[1], color="#d1495b", capsize=2,
                   label="Users with no link (outage)" if k == 0 else None, error_kw={"lw": 0.8})
        axs[0].bar(k + 0.2, rate[0], 0.38, yerr=rate[1], color="#8d96a3", capsize=2,
                   label="Rate change of connected users" if k == 0 else None, error_kw={"lw": 0.8})
        tot = ci([x["lost"] / 1000 for x in t])
        axs[0].errorbar(k, tot[0], yerr=tot[1], color="k", marker="_", ms=14, capsize=2, lw=0.8,
                        ls="none", label="Total data lost" if k == 0 else None)
    axs[0].axhline(0, color="k", lw=0.5)
    axs[0].set_xticks(range(len(rows)))
    axs[0].set_xticklabels([r[2] for r in rows], fontsize=5.5)
    axs[0].set_ylabel("Data lost during the move (1000 Gb)")
    axs[0].set_title("(a) Data lost vs the final layout from t = 0", fontsize=7.5)
    axs[0].legend(frameon=False, fontsize=5.5)
    wdt = 0.36
    for j, (s, v, lab, col) in enumerate((("parallel", "act", "Parallel (TeraMove)", TM),
                                          (PROP, "ra", "Proposed, rate-aware", PR))):
        t = [e["sched"][s]["thr"][v] for e in evs]
        vals = [ci([x["lost_out"] for x in t])] + [ci([th * x["ho_rate"] for x in t]) for th in X.T_HO_SWEEP_S]
        bars = axs[1].bar(np.arange(len(vals)) + (j - 0.5) * wdt, [m for m, _ in vals], wdt,
                          yerr=[h for _, h in vals], color=col, capsize=2, label=lab, error_kw={"lw": 0.8})
        axs[1].bar_label(bars, labels=[f"{m:.0f}" if m >= 10 else f"{m:.1f}" for m, _ in vals],
                         padding=2, fontsize=6)
    axs[1].set_yscale("log")
    axs[1].set_xticks(range(1 + len(X.T_HO_SWEEP_S)))
    axs[1].set_xticklabels(["Outage"] + [f"Handover\n{1000 * th:g} ms" for th in X.T_HO_SWEEP_S], fontsize=6.5)
    axs[1].set_ylabel("Data lost during the move (Gb, log)")
    axs[1].set_title("(b) Outage vs handover interruption", fontsize=7.5)
    axs[1].margins(y=0.25)
    axs[1].legend(frameon=False, fontsize=6)
    fig.tight_layout()
    save(fig, "fig_thr_lost")


def fig_thr_levels():
    """Q6: user throughput against the crowd level (density experiment)."""
    levels = ("Low", "Medium", "High", "Ultra-dense")
    by = {lv: [e for e in density if e["level"] == lv] for lv in levels}
    names = [f"{lv}\n({c})" for lv, c in zip(levels, (3, 6, 9, 12))]
    fig, axs = plt.subplots(1, 3, figsize=(7.2, 2.2))
    for ax, key, ttl, ylab in ((axs[0], "mean", "(a) Mean user throughput", "Gb/s per user"),
                               (axs[1], "p5", "(b) 5th-percentile user throughput", "Gb/s per user")):
        _bars2(ax, names, [[e["thr1"]["full"][key] for e in by[lv]] for lv in levels],
               [[e["thr1"][RA][key] for e in by[lv]] for lv in levels], "{:.1f}",
               "Full power (TeraMove)", "Rate-aware JPS")
        ax.set_title(ttl, fontsize=7.5)
        ax.set_ylabel(ylab)
    x, wdt = np.arange(len(levels)), 0.36
    for off, key, col, lab in ((-wdt / 2, "thr1", "#8d96a3", "Users grow with the crowd"),
                               (wdt / 2, "thr1_fixn", "#edae49", f"{X.N_USERS} users at every level")):
        v = [ci([e[key]["full"]["mean"] for e in by[lv]]) for lv in levels]
        bars = axs[2].bar(x + off, [m for m, _ in v], wdt, yerr=[h for _, h in v], color=col,
                          capsize=2, label=lab, error_kw={"lw": 0.8})
        axs[2].bar_label(bars, labels=[f"{m:.1f}" for m, _ in v], padding=2, fontsize=6)
    axs[2].set_xticks(x)
    axs[2].set_xticklabels(names, fontsize=6.5)
    axs[2].margins(y=0.18)
    axs[2].set_title("(c) Load vs blockage (full power)", fontsize=7.5)
    axs[2].set_ylabel("Gb/s per user")
    for ax in axs:
        ax.set_xlabel("Crowd level (number of clusters)", fontsize=7)
    h, l = axs[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", bbox_to_anchor=(0.36, 1.0), ncol=2, frameon=False)
    h, l = axs[2].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", bbox_to_anchor=(0.85, 1.0), ncol=1, frameon=False)
    fig.tight_layout()
    save(fig, "fig_thr_levels")


# ---------------------------------------------------------------- throughput tables
def table_thr_jps():
    """Q1: every tier layout, full power against the JPS variants."""
    out = ["| Tier | Power rule | Sum throughput (Gb/s) | Change vs full power | Mean per user (Gb/s) | "
           "5th percentile, all users (Gb/s) | 5th percentile, served users (Gb/s) | Users served (%) | "
           "Mean SINR (dB) | Served users at the SE cap (%) | Radiated power (W) | Network power (W) |",
           "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for t in range(1, 5):
        q = TIER_THR[t]
        for v in ("full", "sleep", "pc") + tuple(f"m{m:g}" for m in X.MARGIN_SWEEP_DB) + ("rp", RA):
            g = lambda k: [x[v][k] for x in q]
            ch = "0" if v == "full" else pct(rel(q, v, "sum")) + "%"
            out.append(f"| {t} | {VLAB[v]} | {fmt(g('sum'))} | {ch} | {fmt(g('mean'), 2)} | "
                       f"{fmt(g('p5'), 2)} | {fmt(g('p5_srv'), 2)} | {pct(g('served'))} | "
                       f"{fmt(g('sinr_db'))} | {pct(g('at_cap'))} | {fmt(g('ptx_w'), 3)} | "
                       f"{fmt(g('net_w'))} |")
    return "\n".join(out) + "\n"


def table_thr_split():
    """Q1: where the JPS loss comes from (sleep, power cut, SE cap)."""
    out = ["| Tier | Margin | Sleep only | Power control only | JPS (both) | JPS if there were no SE cap | "
           "Mean SINR, full to JPS (dB) | Users at the SE cap, full to JPS (%) | Awake APs |",
           "|---|---|---|---|---|---|---|---|---|"]
    for t in range(1, 5):
        q = TIER_THR[t]
        for m in X.MARGIN_SWEEP_DB:
            v = f"m{m:g}"
            pc = pct(rel(q, "pc", "sum")) + "%" if m == X.MARGIN_DB else "n/a"
            out.append(f"| {t} | {m:g} dB | {pct(rel(q, 'sleep', 'sum'))}% | {pc} | "
                       f"{pct(rel(q, v, 'sum'))}% | {pct(rel(q, v, 'sum_nocap'))}% | "
                       f"{np.mean([x['full']['sinr_db'] for x in q]):.1f} to "
                       f"{np.mean([x[v]['sinr_db'] for x in q]):.1f} | "
                       f"{100 * np.mean([x['full']['at_cap'] for x in q]):.0f} to "
                       f"{100 * np.mean([x[v]['at_cap'] for x in q]):.0f} | "
                       f"{np.mean([x[v]['n_awake'] for x in q]):.1f} |")
    return "\n".join(out) + "\n"


def table_thr_pareto(rows, label):
    """Q2: energy against throughput for every power rule."""
    names = [v for _, fam, _, _ in FAMILY for v in fam]
    names = ["sleep"] + list(dict.fromkeys(names))
    sav = {v: np.mean([1 - x[v]["net_w"] / x["full"]["net_w"] for x in rows]) for v in names}
    los = {v: np.mean(rel(rows, v, "sum")) for v in names}
    front = {v for v in names if not any((sav[u] >= sav[v] and los[u] >= los[v]) and
                                         (sav[u] > sav[v] + 1e-9 or los[u] > los[v] + 1e-9)
                                         for u in names)}
    out = [f"| Power rule ({label}) | Network power saved (%) | Radiated power saved (%) | "
           "Sum throughput change (%) | 5th-percentile user rate change (%) | "
           f"Users below {X.R_MIN_GBPS:g} Gb/s (%) | Jain fairness | On the front |",
           "|---|---|---|---|---|---|---|---|",
           f"| {VLAB['full']} | 0 | 0 | 0 | 0 | {pct([x['full']['below'][RMAIN] for x in rows])} | "
           f"{fmt([x['full']['jain'] for x in rows], 2)} | |"]
    for v in names:
        out.append(f"| {VLAB[v]} | {pct([1 - x[v]['net_w'] / x['full']['net_w'] for x in rows])} | "
                   f"{pct([1 - x[v]['ptx_w'] / x['full']['ptx_w'] for x in rows])} | "
                   f"{pct(rel(rows, v, 'sum'))} | {pct(rel(rows, v, 'p5'))} | "
                   f"{pct([x[v]['below'][RMAIN] for x in rows])} | {fmt([x[v]['jain'] for x in rows], 2)} | "
                   f"{'yes' if v in front else ''} |")
    out += ["", f"Wilcoxon, rate-aware JPS vs JPS {X.MARGIN_DB:g} dB: sum throughput p "
            f"{wil([x[RA]['sum'] for x in rows], [x[MV]['sum'] for x in rows])}, network power p "
            f"{wil([x[RA]['net_w'] for x in rows], [x[MV]['net_w'] for x in rows])}, "
            "5th-percentile user rate p "
            f"{wil([x[RA]['p5'] for x in rows], [x[MV]['p5'] for x in rows])}. "
            f"Rate-preserving JPS vs full power: sum throughput p "
            f"{wil([x['rp']['sum'] for x in rows], [x['full']['sum'] for x in rows])}."]
    return "\n".join(out) + "\n"


def table_thr_sentinel(evs):
    """Q3: sentinel APs."""
    out = ["| Floor kept | Awake APs | Sum throughput (Gb/s) | Change vs full power (%) | "
           "Mean per user (Gb/s) | 5th percentile (Gb/s) | Mean SINR (dB) | Network power (W) |",
           "|---|---|---|---|---|---|---|---|"]
    full = [e["thr1"]["full"] for e in evs]
    out.append(f"| Full power, all awake (TeraMove) | 14 | {fmt([x['sum'] for x in full])} | 0 | "
               f"{fmt([x['mean'] for x in full], 2)} | {fmt([x['p5'] for x in full], 2)} | "
               f"{fmt([x['sinr_db'] for x in full])} | {fmt([x['net_w'] for x in full])} |")
    for f in ("0.0", "0.5", "0.8", "1.0"):
        q = [e["thr_sentinel1"][f] for e in evs]
        ch = [a["sum"] / b["sum"] - 1 for a, b in zip(q, full)]
        out.append(f"| {float(f):.0%} (JPS{' only' if f == '0.0' else ' + sentinels'}) | "
                   f"{fmt([x['n_awake'] for x in q])} | {fmt([x['sum'] for x in q])} | {pct(ch)} | "
                   f"{fmt([x['mean'] for x in q], 2)} | {fmt([x['p5'] for x in q], 2)} | "
                   f"{fmt([x['sinr_db'] for x in q])} | {fmt([x['net_w'] for x in q])} |")
    return "\n".join(out) + "\n"


def table_thr_move(evs):
    """Q4: throughput during the move for every schedule and power rule."""
    evs = [e for e in evs if e["sched"]["parallel"]["T"] > 0]
    ref = [e["sched"]["parallel"]["thr"]["ref_sum"] for e in evs]
    out = [f"Events with a move: {len(evs)}. Final layout at full power: {fmt(ref)} Gb/s.\n",
           "| Schedule and power rule | Lowest sum throughput (Gb/s) | Mean sum throughput (Gb/s) | "
           "Data delivered (1000 Gb) | Data lost vs final layout (1000 Gb) | Lost, share of reference (%) | "
           "of which outage (1000 Gb) | 5th percentile of the user mean rate (Gb/s) | "
           f"Users below {X.R_MIN_GBPS:g} Gb/s, time average (%) | Duration (s) |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    for s, v, lab in MOVE_ROWS:
        t = [e["sched"][s]["thr"][v] for e in evs]
        T = [e["sched"][s]["T"] for e in evs]
        share = [x["lost"] / (r * d) for x, r, d in zip(t, ref, T)]
        out.append(f"| {lab} | {fmt([x['sum_min'] for x in t])} | {fmt([x['sum_mean'] for x in t])} | "
                   f"{fmt([x['deliv'] / 1000 for x in t])} | {fmt([x['lost'] / 1000 for x in t])} | "
                   f"{pct(share)} | {fmt([x['lost_out'] / 1000 for x in t])} | "
                   f"{fmt([x['user_p5'] for x in t], 2)} | {pct([x['below_mean'] for x in t])} | "
                   f"{fmt(T)} |")
    g = lambda s, v, k: [e["sched"][s]["thr"][v][k] for e in evs]
    out += ["", "Wilcoxon vs the parallel move: "
            f"proposed with JPS {X.MARGIN_DB:g} dB, data lost p {wil(g(PROP, 'act', 'lost'), g('parallel', 'act', 'lost'))}; "
            f"proposed with rate-aware JPS, data lost p {wil(g(PROP, 'ra', 'lost'), g('parallel', 'act', 'lost'))}, "
            f"lowest sum throughput p {wil(g(PROP, 'ra', 'sum_min'), g('parallel', 'act', 'sum_min'))}, "
            f"5th percentile of the user mean rate p {wil(g(PROP, 'ra', 'user_p5'), g('parallel', 'act', 'user_p5'))}; "
            f"proposed with rate-preserving JPS, data lost p {wil(g(PROP, 'rp', 'lost'), g('parallel', 'act', 'lost'))}, "
            f"lowest sum throughput p {wil(g(PROP, 'rp', 'sum_min'), g('parallel', 'act', 'sum_min'))}.", "",
            "Compare the schedules on the data lost, not on the data delivered: a longer move "
            "delivers more data only because it lasts longer. A row with JPS also ends below the "
            "reference, because its final layout runs at reduced power."]
    return "\n".join(out) + "\n"


def table_thr_handover(evs):
    """Q5: data lost to handover interruption next to data lost to outage."""
    evs = [e for e in evs if e["sched"]["parallel"]["T"] > 0]
    arms = (("parallel", "act", "Parallel"), (PROP, "ra", "Proposed"))
    out = ["| Handover interruption | " + " | ".join(
        f"{a}: lost to handover (Gb) | {a}: share of the outage loss (%) | {a}: share of the data delivered (%)"
        for _, _, a in arms) + " |", "|---|---|---|---|---|---|---|"]
    for th in X.T_HO_SWEEP_S:
        row = f"| {1000 * th:g} ms |"
        for s, v, _ in arms:
            t = [e["sched"][s]["thr"][v] for e in evs]
            row += (f" {fmt([th * x['ho_rate'] for x in t], 2)} | "
                    f"{fmt([100 * th * x['ho_rate'] / x['lost_out'] for x in t if x['lost_out'] > 0], 3)} | "
                    f"{fmt([100 * th * x['ho_rate'] / x['deliv'] for x in t], 4)} |")
        out.append(row)
    t = {a: [e["sched"][s]["thr"][v] for e in evs] for s, v, a in arms}
    out += ["", "Data lost to outage: parallel "
            f"{fmt([x['lost_out'] for x in t['Parallel']], 0)} Gb, proposed "
            f"{fmt([x['lost_out'] for x in t['Proposed']], 0)} Gb per move."]
    return "\n".join(out) + "\n"


def table_thr_levels():
    """Q6: throughput per user against the crowd size."""
    out = ["| Crowd level | Users | Users served (%) | Sum throughput, full / rate-aware (Gb/s) | "
           "Mean per user, full / rate-aware (Gb/s) | 5th percentile, full / rate-aware (Gb/s) | "
           "Mean link rate (Gb/s) | Users per busy AP | Mean airtime share (%) | "
           f"Mean per user with {X.N_USERS} users at every level (Gb/s) | Network power saved, rate-aware (%) |",
           "|---|---|---|---|---|---|---|---|---|---|---|"]
    for lv in ("Low", "Medium", "High", "Ultra-dense"):
        evs = [e for e in density if e["level"] == lv]
        f, r = [e["thr1"]["full"] for e in evs], [e["thr1"][RA] for e in evs]
        per_ap = [e["n_users"] * x["served"] / x["busy_aps"] for e, x in zip(evs, f)]
        out.append(f"| {lv} | {evs[0]['n_users']:.1f} | {pct([x['served'] for x in f])} | "
                   f"{fmt([x['sum'] for x in f])} / {fmt([x['sum'] for x in r])} | "
                   f"{fmt([x['mean'] for x in f], 2)} / {fmt([x['mean'] for x in r], 2)} | "
                   f"{fmt([x['p5'] for x in f], 2)} / {fmt([x['p5'] for x in r], 2)} | "
                   f"{fmt([x['link'] for x in f])} | {fmt(per_ap, 2)} | {pct([x['share'] for x in f])} | "
                   f"{fmt([e['thr1_fixn']['full']['mean'] for e in evs], 2)} | "
                   f"{pct([1 - a['net_w'] / b['net_w'] for a, b in zip(r, f)])} |")
    return "\n".join(out) + "\n"


def table_thr_assoc(evs):
    """Q7: association for throughput."""
    out = ["| Rate threshold | Crowd weight with two or more usable APs (%) | Users with a link (%) | "
           + " | ".join(f"Users that get {R:g} Gb/s: strongest AP / PACE / upper bound (%)"
                        for R in X.R_MIN_SWEEP_GBPS)
           + " | Users moved by the proportional-fair re-association (%) | "
           "Gain in geometric-mean user rate (%) | Gain in 5th-percentile user rate (%) |",
           "|---|---|---|" + "---|" * len(X.R_MIN_SWEEP_GBPS) + "---|---|---|"]
    for th in X.ASSOC_TH_DB:
        q = [e["assoc1"][f"{th:g}"] for e in evs]
        row = (f"| {th:g} dB{' (model of the paper)' if th == X.SINR_TH_DB else ' (assumed, outside the model)'} | "
               f"{pct([x['multi'] for x in q], 2)} | {pct([x['served'] for x in q])} |")
        for R in X.R_MIN_SWEEP_GBPS:
            k = f"{R:g}"
            row += (f" {100 * np.mean([x['sat'][k]['strongest'] for x in q]):.1f} / "
                    f"{100 * np.mean([x['sat'][k]['pace'] for x in q]):.1f} / "
                    f"{100 * np.mean([x['sat'][k]['ub'] for x in q]):.1f} |")
        gm = [x["pf"]["gm1"] / x["pf"]["gm0"] - 1 for x in q if x["pf"]["gm0"] > 0]
        p5 = [x["pf"]["p5_1"] / x["pf"]["p5_0"] - 1 for x in q if x["pf"]["p5_0"] > 0]
        row += f" {pct([x['pf']['moved'] for x in q], 2)} | {pct(gm, 2)} | {pct(p5, 2)} |"
        out.append(row)
    return "\n".join(out) + "\n"


def table_thr_sweep(evs):
    """Q8: one parameter at a time on the layouts after the move."""
    out = ["| Swept parameter | Value | Full power: sum (Gb/s) | Full power: mean per user (Gb/s) | "
           f"Full power: users below {X.R_MIN_GBPS:g} Gb/s (%) | "
           f"JPS {X.MARGIN_DB:g} dB: throughput change / power saved (%) | "
           "Rate-preserving JPS: throughput change / power saved (%) | "
           "Rate-aware JPS: throughput change / power saved (%) |", "|---|---|---|---|---|---|---|---|"]
    both = lambda q, v: (f"{pct(rel(q, v, 'sum'))} / "
                         f"{pct([1 - x[v]['net_w'] / x['full']['net_w'] for x in q])}")
    for key, lab, unit in (("n_users", "Users", ""), ("se_max", "SE cap", " b/s/Hz"), ("bw", "Bandwidth", " GHz")):
        for val in evs[0]["thr_sweep1"][key]:
            q = [e["thr_sweep1"][key][val] for e in evs]
            shown = f"{float(val) / X.N_USERS:g} x" if key == "n_users" else f"{val}{unit}"
            out.append(f"| {lab} | {shown} | {fmt([x['full']['sum'] for x in q])} | "
                       f"{fmt([x['full']['mean'] for x in q], 2)} | "
                       f"{pct([x['full']['below'][RMAIN] for x in q])} | {both(q, MV)} | "
                       f"{both(q, 'rp')} | {both(q, RA)} |")
    out += ["", "| Rate target R_MIN (Gb/s) | Users below R_MIN: full power (%) | "
            f"JPS {X.MARGIN_DB:g} dB (%) | Rate-preserving JPS (%) | Rate-aware JPS with this floor (%) | "
            "Rate-aware JPS: throughput change / power saved (%) | "
            "Users that can get R_MIN at once (rate demand, full power) (%) |", "|---|---|---|---|---|---|---|"]
    for R in X.R_MIN_SWEEP_GBPS:
        k = f"{R:g}"
        q = [e["thr_sweep1"]["r_min"][k] for e in evs]
        f = [e["thr1"]["full"] for e in evs]
        out.append(f"| {R:g} | {pct([x['below'][k] for x in f])} | "
                   f"{pct([e['thr1'][MV]['below'][k] for e in evs])} | "
                   f"{pct([e['thr1']['rp']['below'][k] for e in evs])} | {pct([x['below'][k] for x in q])} | "
                   f"{pct([a['sum'] / b['sum'] - 1 for a, b in zip(q, f)])} / "
                   f"{pct([1 - a['net_w'] / b['net_w'] for a, b in zip(q, f)])} | "
                   f"{pct([x['sat'][k] for x in f])} |")
    return "\n".join(out) + "\n"


def table_thr_split_rule(rows):
    """Airtime split rules on the layouts after the move (equal airtime is the main metric)."""
    out = ["| Power rule | Equal airtime: sum / 5th percentile (Gb/s) | Equal rate (max-min per AP): "
           "sum / 5th percentile (Gb/s) | "
           + " | ".join(f"Rate demand: users that can get {R:g} Gb/s (%)" for R in X.R_MIN_SWEEP_GBPS)
           + " |", "|---|---|---|" + "---|" * len(X.R_MIN_SWEEP_GBPS)]
    for v in ("full", MV, "rp", RA):
        out.append(f"| {VLAB[v]} | {fmt([x[v]['sum'] for x in rows])} / {fmt([x[v]['p5'] for x in rows], 2)} | "
                   f"{fmt([x[v]['sum_er'] for x in rows])} / {fmt([x[v]['p5_er'] for x in rows], 2)} | "
                   + " | ".join(pct([x[v]["sat"][f"{R:g}"] for x in rows]) for R in X.R_MIN_SWEEP_GBPS)
                   + " |")
    return "\n".join(out) + "\n"


def table_thr_system(evs, label):
    """Energy and data of the whole system over the crowd dwell time."""
    out = [f"| Arm ({label}) | Energy (kJ) | Energy saved (%) | Data delivered (1000 Gb) | "
           "Data change (%) | Energy per bit (nJ/bit) | Energy per bit change (%) |",
           "|---|---|---|---|---|---|---|"]
    base = [thr_energy(e, *SYSTEM[0][1:]) for e in evs]
    for lab, s, v, f in SYSTEM:
        q = [thr_energy(e, s, v, f) for e in evs]
        out.append(f"| {lab} | {fmt([a / 1000 for a, _ in q])} | "
                   f"{pct([1 - a / b for (a, _), (b, _) in zip(q, base)])} | "
                   f"{fmt([d / 1000 for _, d in q])} | "
                   f"{pct([d / d0 - 1 for (_, d), (_, d0) in zip(q, base)])} | "
                   f"{fmt([a / d for a, d in q], 3)} | "
                   f"{pct([(a / d) / (b / d0) - 1 for (a, d), (b, d0) in zip(q, base)])} |")
    return "\n".join(out) + "\n"



def _mv(evs=None):
    return [e for e in (MOVING if evs is None else evs) if e["sched"]["parallel"]["T"] > 0]


def thr_numbers():
    """Headline numbers of the throughput study (all events pooled)."""
    mv = _mv()
    sav = lambda v: 100 * np.mean([1 - x[v]["net_w"] / x["full"]["net_w"] for x in AFTER])
    ch = lambda v, k="sum": 100 * np.mean(rel(AFTER, v, k))
    g = lambda s, v, k: np.array([e["sched"][s]["thr"][v][k] for e in mv])
    par = g("parallel", "act", "lost")
    sysm = {lab: [thr_energy(e, s, v, f) for e in ALL] for lab, s, v, f in SYSTEM}
    base = sysm[SYSTEM[0][0]]
    epb = lambda lab: 100 * np.mean([(a / d) / (b / d0) - 1 for (a, d), (b, d0) in zip(sysm[lab], base)])
    esv = lambda lab: 100 * np.mean([1 - a / b for (a, _), (b, _) in zip(sysm[lab], base)])
    dch = lambda lab: 100 * np.mean([d / d0 - 1 for (_, d), (_, d0) in zip(sysm[lab], base)])
    return {"sav": sav, "ch": ch, "g": g, "mv": mv,
            "lost": lambda s, v: 100 * (np.mean(g(s, v, "lost")) / np.mean(par) - 1),
            "epb": epb, "esv": esv, "dch": dch,
            "multi": 100 * max(e["assoc1"][f"{X.SINR_TH_DB:g}"]["multi"] for e in ALL)}


def thr_summary():
    n = thr_numbers()
    sav, ch, g, lost = n["sav"], n["ch"], n["g"], n["lost"]
    jl, rp_l, ra_l, ta_l = SYSTEM[2][0], SYSTEM[3][0], SYSTEM[4][0], SYSTEM[5][0]
    return "\n".join([
        f"1. **Weakens the JPS claim.** JPS with the {X.MARGIN_DB:g} dB margin keeps the coverage but "
        f"cuts the sum throughput by {-ch(MV):.1f}% for {sav(MV):.1f}% less network power "
        f"({-ch('m0'):.1f}% for {sav('m0'):.1f}% at 0 dB). The loss is all power control on users with "
        f"a high SINR: sleep alone changes the throughput by {ch('sleep'):+.1f}% and the 5th-percentile "
        f"user rate changes by {ch(MV, 'p5'):+.1f}%.",
        f"2. **Adds a better power rule.** Rate-preserving JPS (margin up to the SE-cap SINR, "
        f"{CAP_M:.0f} dB) changes the throughput by {ch('rp'):+.1f}% and still saves {sav('rp'):.1f}% "
        f"power. Rate-aware JPS (keep {100 * X.KEEP_SE:g}% of each cell's spectral efficiency and a "
        f"{X.R_MIN_GBPS:g} Gb/s floor) loses {-ch(RA):.1f}% and saves {sav(RA):.1f}%, against "
        f"{-ch(MV):.1f}% and {sav(MV):.1f}% for the {X.MARGIN_DB:g} dB margin.",
        f"3. **Weakens the smart-transit claim, then repairs it.** Data lost during the move, "
        f"against the parallel move: {lost(PROP, 'act'):+.1f}% for the proposed schedule with JPS "
        f"{X.MARGIN_DB:g} dB (higher coverage, but less data), {lost(PROP, 'rp'):+.1f}% with "
        f"rate-preserving JPS and {lost(PROP, 'ra'):+.1f}% with rate-aware JPS. With "
        f"rate-preserving JPS the lowest sum throughput is {np.mean(g(PROP, 'rp', 'sum_min')):.0f} "
        f"Gb/s against {np.mean(g('parallel', 'act', 'sum_min')):.0f} Gb/s, and the 5th percentile "
        f"of the user mean rate is {np.mean(g(PROP, 'rp', 'user_p5')):.2f} against "
        f"{np.mean(g('parallel', 'act', 'user_p5')):.2f} Gb/s.",
        f"4. **Confirms two claims in bits.** A {1000 * X.T_HO_S:g} ms handover interruption costs "
        f"{np.mean(X.T_HO_S * g('parallel', 'act', 'ho_rate')):.1f} Gb per move against "
        f"{np.mean(g('parallel', 'act', 'lost_out')):.0f} Gb lost to outage. No cell has two usable "
        f"APs (largest crowd weight with two: {n['multi']:.2f}%), so a load-aware association cannot "
        "raise the throughput either.",
        f"5. **Changes the energy claim.** Over the crowd dwell time the coverage-study system "
        f"saves {n['esv'](jl):.1f}% energy but delivers {n['dch'](jl):+.1f}% data "
        f"({n['epb'](jl):+.1f}% energy per bit). The throughput-aware system (rate-preserving JPS "
        f"during the move, rate-aware JPS after) saves {n['esv'](ta_l):.1f}% for {n['dch'](ta_l):+.1f}% "
        f"data ({n['epb'](ta_l):+.1f}% energy per bit). Rate-preserving JPS everywhere saves "
        f"{n['esv'](rp_l):.1f}% for {n['dch'](rp_l):+.1f}% data.",
    ])


def _reading_sentinel():
    full = [e["thr1"]["full"]["sum"] for e in ALL]
    ch = lambda f: 100 * np.mean([e["thr_sentinel1"][f]["sum"] / b - 1 for e, b in zip(ALL, full)])
    pw = lambda f: np.mean([e["thr_sentinel1"][f]["net_w"] for e in ALL])
    return (f"Reading: sentinels help throughput as well as floor coverage. The loss against full "
            f"power falls from {-ch('0.0'):.1f}% to {-ch('0.5'):.1f}% at 50% floor kept, for "
            f"{pw('0.5') - pw('0.0'):.1f} W more network power. Hardly any extra AP wakes up; the gain "
            "comes from the awake APs, which must now also hold their empty cells at 5 dB and so "
            "stay at higher power. Above 50% nothing more changes.\n")


def _reading_levels():
    by = lambda lv, k: np.mean([e[k]["full"]["mean"] for e in density if e["level"] == lv])
    p5 = lambda lv: np.mean([e["thr1"]["full"]["p5"] for e in density if e["level"] == lv])
    return (f"Reading: the link rate hardly changes with the crowd (about 42 Gb/s at every level), "
            f"so blockage does not limit the rate of served users. The mean rate per user falls "
            f"from {by('Low', 'thr1'):.1f} to {by('Ultra-dense', 'thr1'):.1f} Gb/s because more users "
            f"share each AP (airtime). The 5th percentile drops to {p5('Ultra-dense'):.1f} Gb/s in the "
            f"ultra-dense crowd, where the busiest APs carry the most users. With {X.N_USERS} users at "
            f"every level the trend reverses ({by('Low', 'thr1_fixn'):.1f} to "
            f"{by('Ultra-dense', 'thr1_fixn'):.1f} Gb/s): a small crowd puts all users on a few APs, a "
            "large crowd spreads them over more APs. So the gap between crowd levels is load, not "
            "blockage. JPS saves more in small crowds because more APs can sleep.\n")


def _reading_sweep():
    return ("Reading: the ranking of the three power rules is the same for every value. A higher SE "
            "cap or a wider band makes the uniform margin cost more, because more users sit far "
            "above the threshold and lose rate when their SINR is pushed down. Rate-preserving JPS "
            "loses nothing for any value. More users per AP make the rate floor bind more often, so "
            "the rate-aware JPS saves less power and loses less throughput.\n")


def thr_section():
    """Section 6 of RESULTS.md."""
    n = thr_numbers()
    sav, ch = n["sav"], n["ch"]
    q4 = TIER_THR[4]
    md = ["## 6. Throughput", "",
          "Everything above measures coverage. This section measures data rate on the same "
          "layouts, crowds and moves (same seeds, common random numbers). The coverage numbers "
          "are unchanged (`tests/test_ext.py::test_coverage_results_unchanged`).", "",
          "### 6.1 Rate model", "",
          f"- Link rate of a cell: `B * min(log2(1 + SINR), SE_MAX)` if SINR >= {X.SINR_TH_DB:g} dB, "
          f"else 0, with B = {X.BW_HZ / 1e9:g} GHz and SE_MAX = {X.SE_MAX:g} b/s/Hz "
          "(the model of `teramove_h`). The SINR is the one of `power.serve`.",
          f"- Users: {X.N_USERS} users in the default crowd (ASSUMED), spread over the crowd cells in "
          "proportion to the density weight. The density experiment scales the user count with "
          "the number of clusters.",
          "- Sharing: every AP gives its users equal airtime, so a user gets its link rate divided "
          "by the number of users of its AP (main metric). Proportional-fair scheduling gives the "
          "same split here, because the links are static and the buffers are full. The equal-rate "
          "split and the rate-demand model of `teramove_h` are reported as checks.",
          f"- Rate target R_MIN = {X.R_MIN_GBPS:g} Gb/s per user (ASSUMED, swept).",
          "- All users of the crowd count: a user with no link has rate 0. So the 5th percentile "
          "over all users is 0 whenever coverage is below 95%; the table also gives it over "
          "served users only.", "",
          "### 6.2 Q1: what JPS costs in throughput (every tier layout)", "",
          "Tiers experiment, 30 crowds.", "", table_thr_jps(),
          "Where the loss comes from (change of the sum throughput against full power):", "",
          table_thr_split(),
          f"Reading: sleep never costs throughput, because a sleeping AP serves no user and only "
          "stops interfering. The loss comes from the power cut. It is smaller than the SINR drop "
          "suggests, because users above the SE cap lose nothing until their SINR falls below "
          f"{10 * np.log10(TH.cap_sinr()):.0f} dB: without the cap the {X.MARGIN_DB:g} dB loss at Tier 4 "
          f"would be {-100 * np.mean(rel(q4, MV, 'sum_nocap')):.1f}% instead of "
          f"{-100 * np.mean(rel(q4, MV, 'sum')):.1f}%.", "",
          "![user throughput CDF](figures/fig_thr_cdf.png)", "",
          "Sharing rules on the layouts after the move (all events). The ranking of the power "
          "rules is the same under every rule:", "", table_thr_split_rule(AFTER),
          "### 6.3 Q2: throughput-aware JPS and the energy-throughput front", "",
          "JPS only changes the SINR target of each covered crowd cell. Four families:", "",
          "- **SINR margin** (coverage study): target = threshold + margin, the same for every cell. "
          f"At {CAP_M:.0f} dB the target is the SE-cap SINR, so no user loses rate "
          "(rate-preserving JPS).",
          "- **Keep a share of spectral efficiency**: target = the SINR that keeps the share rho of "
          "the cell's full-power spectral efficiency.",
          "- **Rate floor**: `gamma_c = max(gamma, 2^(R_c / B) - 1)` with `R_c = R * N_a`, the link "
          "rate the cell needs so that its users get R under equal airtime.",
          "- **Rate-aware** (proposed): the larger of the last two.", "",
          "![energy-throughput front](figures/fig_thr_pareto.png)", "",
          table_thr_pareto(AFTER, f"all {len(AFTER)} layouts after a move"),
          table_thr_pareto(q4, "tiers experiment, Tier 4, 30 crowds"),
          "Reading: a uniform margin leaves the APs that have one weak cell at full power and "
          "cuts the others deeply. The power saved per dB shrinks as the cut gets deeper, but the "
          "rate lost per dB stays the same, so many shallow cuts beat a few deep ones. The share "
          "rule does that. The rate floor then protects the users near R_MIN.", "",
          "### 6.4 Q3: sentinel APs", "",
          f"All events, layout after the move, JPS with the {X.MARGIN_DB:g} dB margin.", "",
          table_thr_sentinel(ALL),
          _reading_sentinel(),
          "### 6.5 Q4: throughput during the move", "",
          "Reference: the final layout at full power from t = 0. Data lost = reference minus "
          "delivered, over the duration of the move. The outage part is the data of users that "
          "have no link at that time but are covered in the reference. The 5th percentile is "
          "taken over the mean rate of each user during the move.", "",
          "![throughput during the move](figures/fig_thr_trace.png)", ""]
    for name, evs in EV.items():
        md += [f"#### {name}", "", table_thr_move(evs)]
    md += ["### 6.6 Q5: handover interruption in bits", "",
           "A user that hands over loses t_HO of its rate at that time point.", "",
           "![data lost per cause](figures/fig_thr_lost.png)", "", table_thr_handover(MOVING),
           "### 6.7 Q6: crowd size", "",
           "Density experiment, layout after the move. The last-but-one column removes the load "
           f"effect by giving every level the same {X.N_USERS} users, so what is left is blockage "
           "and layout.", "",
           "![throughput vs crowd level](figures/fig_thr_levels.png)", "", table_thr_levels(),
           _reading_levels(),
           "### 6.8 Q7: association for throughput", "",
           "The strongest-AP proof is about coverage. For throughput the same lemma decides: a "
           "cell can use an AP only if its SINR reaches the rate threshold, and with a threshold "
           "of at least 0 dB at most one AP can. The table checks this with users drawn from the "
           "crowd, the PACE solver of `teramove_h` (airtime budgets) and a proportional-fair "
           "re-association (equal airtime). The rows below 5 dB are outside the model.", "",
           table_thr_assoc(ALL),
           "### 6.9 Q8: sensitivity", "",
           "All events, layout after the move, one parameter changed at a time. The layout is not "
           "re-optimised for the new value. For the bandwidth the noise scales with B.", "",
           table_thr_sweep(ALL),
           _reading_sweep(),
           "### 6.10 Energy and data together", "",
           "Whole system over the crowd dwell time (move, then the layout after the move). "
           "Energy per bit = energy / data delivered.", ""]
    for name, evs in EV.items():
        md += [table_thr_system(evs, name), ""]
    return md


def summary():
    P = lambda s, k: np.mean([e["sched"][s][k] for e in MOVING])
    dip = lambda s: np.mean([100 * max(0, e["sched"][s]["cov_before"] - e["sched"][s]["cov_min"])
                             for e in MOVING])
    ndip = lambda s: 100 * np.mean([e["sched"][s]["cov_before"] - e["sched"][s]["cov_min"] > 1e-8
                                    for e in MOVING])
    t1 = [r["tiers"]["1"]["jps"][M] for r in tiers]
    t4 = [r["tiers"]["4"]["jps"][M] for r in tiers]
    sv = [1 - energies(e)["Proposed"]["total"] / energies(e)["TeraMove"]["total"] for e in ALL]
    return "\n".join([
        f"All {len(MOVING)} adaptation events with a move, pooled over the three experiments:", "",
        f"- **Parallel move (short-paper assumption):** coverage falls {dip('parallel'):.1f} pp below "
        f"its value before the move on average, in {ndip('parallel'):.0f}% of events; outage "
        f"{P('parallel', 'outage_s'):.1f} s per served user; duration {P('parallel', 'T'):.0f} s.",
        f"- **One at a time:** dip {dip('sequential'):.1f} pp ({ndip('sequential'):.0f}% of events), "
        f"outage {P('sequential', 'outage_s'):.0f} s, duration {P('sequential', 'T'):.0f} s.",
        f"- **Wave scheduler (first version):** dip {dip('waves'):.2f} pp "
        f"({ndip('waves'):.0f}% of events), outage {P('waves', 'outage_s'):.1f} s, "
        f"duration {P('waves', 'T'):.0f} s.",
        f"- **Parallel + smart transit:** dip {dip('parallel_smart'):.1f} pp "
        f"({ndip('parallel_smart'):.0f}% of events), outage {P('parallel_smart', 'outage_s'):.1f} s, "
        f"mean coverage during the move {100 * P('parallel_smart', 'cov_mean'):.1f}% "
        f"(parallel {100 * P('parallel', 'cov_mean'):.1f}%).",
        f"- **Earliest safe start + smart transit (proposed):** dip {dip(PROP):.2f} pp "
        f"({ndip(PROP):.0f}% of events), outage {P(PROP, 'outage_s'):.1f} s, "
        f"duration {P(PROP, 'T'):.0f} s, mean coverage during the move "
        f"{100 * P(PROP, 'cov_mean'):.1f}%.",
        f"- **Handovers:** {np.mean([e['instant']['switch'] for e in MOVING]) * 100:.1f}% of the crowd "
        f"weight must change AP because of a move; each user has "
        f"{P(PROP, 'ho'):.2f} handovers on average with the proposed schedule "
        f"({P('parallel', 'ho'):.2f} with the parallel move). Their interruption time is small "
        "next to the outage.",
        f"- **Power control and sleep ({X.MARGIN_DB:g} dB margin, tiers experiment):** radiated power "
        f"{np.mean([x['ptx_w'] for x in t1]):.2f} W at Tier 1 and {np.mean([x['ptx_w'] for x in t4]):.2f} W "
        f"at Tier 4 instead of 1.40 W; {14 - np.mean([x['n_awake'] for x in t1]):.1f} APs sleep at Tier 1 "
        f"and {14 - np.mean([x['n_awake'] for x in t4]):.1f} at Tier 4; crowd coverage never drops.",
        f"- **Energy (main assumptions):** the proposed system uses {100 * np.mean(sv):.1f}% less energy "
        "than TeraMove over the crowd dwell time (all events). The saving depends on the assumed AP "
        "power numbers; see the sweep in Section 5.",
    ])


def write_results():
    md = ["# TeraMove extension: results", "",
          "Generated by `teramove_ext/make_assets.py` from `teramove_ext/results/*.json`. "
          "Values are mean ± 95% confidence interval. The approach is explained in `APPROACH.md`.",
          "", "Main settings: SINR margin "
          f"{X.MARGIN_DB:g} dB, PA efficiency {100 * X.ETA_PA:g}%, static power {X.P_STATIC_W:g} W "
          f"per AP, sleep power {X.P_SLEEP_W:g} W, actuator {X.P_ACT_W:g} W, crowd dwell time "
          f"{X.T_DWELL_S:g} s, handover interruption {1000 * X.T_HO_S:g} ms, AP speed {X.SPEED} m/s. "
          "The power, actuator and dwell values are assumptions; see the sweeps.", "",
          "## Throughput in five lines", "",
          "What the throughput study (Section 6) adds to the claims below and what it weakens. "
          f"All {len(ALL)} events pooled.", "", thr_summary(), "",
          "## Summary", "", summary(), "",
          "## Key figures", "",
          "**Figure 0. The crowd and the APs** (tiers experiment, crowd 0): human-density map with "
          "the AP positions and beams before and after the Tier-4 move. Hollow triangles are APs "
          "that power control puts to sleep; arrows show how far each AP moves.", "",
          "![crowd map](figures/fig_crowd_map.png)", "",
          "**Figure 1. Coverage while the APs move** (mean over the 30 tier crowds, shaded: 95% CI). "
          "With TeraMove all APs leave at once and coverage first falls below its value before the "
          "move; the proposed scheduler never lets it fall, and coverage rises faster.", "",
          "![average coverage during the move](figures/fig_avg_trace.png)", "",
          "**Figure 2. Service during the move, per experiment** (mean ± 95% CI; dashed: coverage "
          "before the move). Higher is better in (a) and (b), lower is better in (c).", "",
          "![improvement per experiment](figures/fig_improvement.png)", "",
          "**Figure 3. How large the dip is, over all moves.** A curve that reaches 100% at 0 pp "
          "means no move ever dips.", "",
          "![dip distribution](figures/fig_dip_cdf.png)", "",
          "**Figure 4. Effect of the crowd size** (density experiment, 30 crowds per level).", "",
          "![crowd levels](figures/fig_crowd_levels.png)", "",
          "**Figure 5. Energy** (a) per crowd shift, split into radio during the move, radio after "
          "the move and AP motors; (b) energy saved for other assumed AP power values.", "",
          "![energy](figures/fig_energy.png)", "",
          "**Figure 6. Power control and sleep on every tier's layout** (tiers experiment).", "",
          "![power per tier](figures/fig_power_tiers.png)", "",
          "## 1. Reproduction of the short paper", "",
          "The layouts are produced by the unchanged short-paper pipeline (same seeds and crowds).", "",
          table_reproduction(),
          "## 2. Power control and sleep (JPS) on the layout of every tier", "",
          "Tiers experiment, 30 crowds. Full power is 14 x 0.1 W = 1.4 W radiated. "
          "Floor coverage counts all 640 cells, including empty ones, so it shows what sleeping costs "
          "outside the crowd.", "", table_jps(),
          "![power per tier](figures/fig_power_tiers.png)", "",
          "### Sentinel APs: keeping empty floor areas covered (layout after each move, all events)", "",
          "JPS lets APs that serve no crowd cell sleep, which leaves empty floor areas uncovered. "
          "Sentinel APs stay awake until the kept floor coverage reaches the given share of the "
          "full-power floor coverage.", "", table_sentinel(ALL),
          "## 3. Handovers caused by a move", "", table_handover(MOVING), ""]
    md += ["## 4. Service during the move", "",
           "Coverage over time during one Tier-4 move (tiers experiment, crowd 0):", "",
           "![transition trace](figures/fig_transition_trace.png)", "",
           "All events with a move, pooled:", "", "![schedules](figures/fig_schedules.png)", ""]
    for name, evs in EV.items():
        md += [f"### {name}", "", table_schedules(evs)]
    md += ["### Handover interruption added to the outage (all moving events)", "",
           table_interruption(MOVING), "### By crowd level (density experiment)", "",
           table_density(),
           "## 5. Energy", "",
           "TeraMove = parallel move, full power. TeraMove + JPS = parallel move, JPS after the move. "
           "Proposed = earliest-safe-start scheduler with smart transit (beam choice and JPS during "
           "the move), JPS after the move. Horizon = crowd dwell "
           "time from the start of the move.", "", "![energy](figures/fig_energy.png)", ""]
    for name, evs in EV.items():
        md += [table_energy(evs, name), ""]
    md += ["### Sensitivity (tiers experiment, one parameter changed at a time)", "",
           table_energy_sweep([r["event"] for r in tiers])]
    md += thr_section()
    (HERE / "RESULTS.md").write_text("\n".join(md))


if __name__ == "__main__":
    fig_trace()
    fig_crowd_map()
    fig_avg_trace()
    fig_improvement()
    fig_dip_cdf()
    fig_crowd_levels()
    fig_schedules()
    fig_power_tiers()
    fig_energy()
    fig_thr_pareto()
    fig_thr_trace()
    fig_thr_cdf()
    fig_thr_lost()
    fig_thr_levels()
    write_results()
    print("written", HERE / "RESULTS.md")
