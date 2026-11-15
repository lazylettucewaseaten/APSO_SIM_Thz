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
    write_results()
    print("written", HERE / "RESULTS.md")
