"""Colour IEEE-style figures for the project paper (paper/project_paper/main.tex).

Every value is read from the stored simulation results; nothing is simulated:
  code/teramove_ext/results/*.json   SafeMove (240 moves), through teramove_ext.make_assets
  code/results/*.json                TeraMove-H (30 seeds)

Run from anywhere:  python3 paper/project_paper/make_figures.py
Writes paper/project_paper/figures/<name>.pdf only.
"""
import json
import sys
from pathlib import Path

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = HERE / "figures"
OUT.mkdir(exist_ok=True)
sys.path.insert(0, str(ROOT / "code"))

from teramove_ext import make_assets as A  # noqa: E402  (read-only)
from teramove_ext import config as X  # noqa: E402

# ------------------------------------------------------------------ style
# Liberation Serif: Times-metric TrueType, embeds cleanly as Type 42 (the OTF Termes/Nimbus files
# give CFF-in-Type42 warnings in some PDF readers).
for f in Path("/usr/share/fonts/truetype/liberation2").glob("LiberationSerif-*.ttf"):
    font_manager.fontManager.addfont(str(f))
BLUE, ORANGE, GREEN, RED = "#00629B", "#E87722", "#78BE20", "#BA0C2F"
GREY, LGREY, INK = "#8C8C8C", "#C8C8C8", "#222222"
plt.rcParams.update({
    "font.family": "Liberation Serif", "font.size": 8, "axes.titlesize": 8, "axes.labelsize": 8,
    "xtick.labelsize": 7, "ytick.labelsize": 7, "legend.fontsize": 7,
    "axes.linewidth": 0.6, "axes.edgecolor": "#555555", "axes.spines.top": False,
    "axes.spines.right": False, "axes.grid": True, "grid.color": "#E3E3E3", "grid.linewidth": 0.5,
    "axes.axisbelow": True, "legend.frameon": False, "lines.linewidth": 1.3, "lines.markersize": 4,
    "mathtext.fontset": "stix", "pdf.fonttype": 42, "savefig.bbox": "tight", "savefig.pad_inches": 0.02,
    "errorbar.capsize": 1.8,
})
EK = {"lw": 0.6, "ecolor": "#444444"}
W1, W2 = 3.5, 7.16

ci = A.ci


def save(fig, name):
    fig.savefig(OUT / f"{name}.pdf")
    plt.close(fig)


def vlabel(ax, bars, vals, fs, size=6.5):
    top = ax.get_ylim()[1]
    for b, (m, h) in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, m + h + 0.02 * top, fs.format(m), ha="center",
                va="bottom", fontsize=size, color=INK)


ARMS = {"Tm": ("parallel", "act"), "Seq": ("sequential", "act"), "Wv": ("waves", "act"),
        "Ps": ("parallel_smart", "rp"), "Pr": (A.PROP, "rp")}
SYS = {"Tm": ("parallel", "act", "full"), "Tj": ("parallel", "act", A.MV),
       "Pj": (A.PROP, "act", A.MV), "Pr": (A.PROP, "rp", A.RA)}
ARM_COL = {"Tm": ORANGE, "Seq": GREY, "Wv": LGREY, "Ps": "#7FB0CD", "Pr": BLUE}


def th(e, arm, k):
    s, v = ARMS[arm]
    return e["sched"][s]["thr"][v][k]


def load_h(n):
    return json.loads((ROOT / "code" / "results" / f"{n}.json").read_text())["rows"]


def mean_trace(evs, s, v, key, grid, scale=1.0):
    out = []
    for e in evs:
        r = e["sched"][s]
        t, c = np.array(r["times"]), scale * np.array(r["thr"][v][key])
        out.append(c[np.clip(np.searchsorted(t, grid, side="right") - 1, 0, len(c) - 1)])
    out = np.array(out)
    h = A.stats.t.ppf(0.975, len(out) - 1) * out.std(0, ddof=1) / np.sqrt(len(out))
    return out.mean(0), h


# ------------------------------------------------------------------ Stage A (TeraMove-H)
def fig_stage_a():
    rows = load_h("main")
    order = (("static", "Static"), ("wifi_only", "Wi-Fi only"), ("teramove", "TeraMove"),
             ("thz_only", "THz-only cascade"), ("naive", "Threshold offload"), ("flat_pso", "Flat PSO"),
             ("ga", "Flat GA"), ("proposed", "TeraMove-H"))
    S = [ci([100 * r["satisfaction"] for r in rows if r["method"] == m]) for m, _ in order]
    cols = [GREY] * len(order)
    cols[2], cols[-1] = ORANGE, BLUE

    fig, axs = plt.subplots(1, 3, figsize=(W2, 1.85), gridspec_kw={"width_ratios": [1.15, 1, 1]})
    ax = axs[0]
    y = np.arange(len(order))[::-1]
    ax.barh(y, [m for m, _ in S], 0.68, xerr=[h for _, h in S], color=cols, error_kw=EK)
    for yy, (m, h) in zip(y, S):
        ax.text(m + h + 2, yy, f"{m:.1f}", va="center", fontsize=6.5)
    ax.set_yticks(y)
    ax.set_yticklabels([l for _, l in order])
    ax.set_xlim(0, 100)
    ax.set_xlabel("Satisfied users at 1 Gb/s (%)")
    ax.grid(axis="y", visible=False)
    ax.tick_params(axis="y", length=0)
    ax.set_title("(a) Main comparison")

    rows = load_h("assoc")
    rmins = sorted({r["r_min"] for r in rows})
    g = [100 * np.mean([r["greedy"] == r["exact"] for r in rows if r["r_min"] == rm]) for rm in rmins]
    p = [100 * np.mean([r["pace"] == r["exact"] for r in rows if r["r_min"] == rm]) for rm in rmins]
    c = [100 * np.mean([bool(r["certified"]) for r in rows if r["r_min"] == rm]) for rm in rmins]
    ax = axs[1]
    x, w = np.arange(len(rmins)), 0.27
    for off, vals, col, l in ((-w, g, GREY, "Greedy optimal"), (0, p, BLUE, "PACE optimal"),
                              (w, c, "#7FB0CD", "PACE certified")):
        ax.bar(x + off, vals, w * 0.92, color=col, label=l)
    ax.set_xticks(x)
    ax.set_xticklabels([f"{r / 1e9:g}" for r in rmins])
    ax.set_xlabel("Demand per user $R_{\\min}$ (Gb/s)")
    ax.set_ylabel("Instances (%)")
    ax.set_ylim(0, 142)
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.legend(loc="upper center", ncol=3, bbox_to_anchor=(0.5, 1.02), handlelength=1, columnspacing=0.8)
    ax.set_title("(b) Association against the exact optimum")

    rows = load_h("regime")
    rmins = sorted({r["r_min"] for r in rows})
    meth = (("thz_only", "THz-only cascade", GREY, ":", "s"), ("naive", "Threshold offload", RED, "--", "^"),
            ("ga", "Flat GA", GREEN, "-.", "D"), ("proposed", "TeraMove-H", BLUE, "-", "o"))
    ax = axs[2]
    for m, lab, col, ls, mk in meth:
        yy = [100 * np.mean([r["satisfaction"] for r in rows if r["method"] == m and r["r_min"] == rm])
              for rm in rmins]
        ax.plot(range(len(rmins)), yy, color=col, ls=ls, marker=mk, label=lab, ms=3.5)
    ax.set_xticks(range(len(rmins)))
    ax.set_xticklabels([f"{r / 1e9:g}" for r in rmins])
    ax.set_xlabel("Demand per user $R_{\\min}$ (Gb/s)")
    ax.set_ylabel("Satisfied users (%)")
    ax.set_ylim(52, 101)
    ax.legend(loc="lower left", ncol=2, handlelength=2.2, columnspacing=0.8)
    ax.set_title("(c) Satisfied users against demand")
    fig.tight_layout(w_pad=1.0)
    save(fig, "stage_a")


# ------------------------------------------------------------------ Stage B (SafeMove)
TV = [r["event"] for r in A.tiers]
MV_EV = A.MOVING


def fig_move_trace():
    T = max(e["sched"][s]["T"] for e in TV for s in ("parallel", A.PROP))
    grid = np.arange(0.0, np.ceil(T) + 1, 1.0)
    rows = (("parallel", "act", "TeraMove (all at once)", ORANGE, "--"),
            ("parallel_smart", "rp", "All at once + smart + RA-JPS", GREY, "-."),
            (A.PROP, "rp", "SafeMove", BLUE, "-"))
    fig, axs = plt.subplots(2, 1, figsize=(W1, 2.9), sharex=True)
    for ax, key, scale, ylab, ref, rl in (
            (axs[0], "cov_trace", 100, "Crowd coverage (%)",
             np.mean([100 * e["sched"]["parallel"]["cov_before"] for e in TV]), "before the move"),
            (axs[1], "trace", 1, "Sum throughput (Gb/s)",
             np.mean([e["sched"]["parallel"]["thr"]["ref_sum"] for e in TV]), "final layout, full power")):
        for s, v, lab, col, ls in rows:
            m, h = mean_trace(TV, s, v, key, grid, scale)
            ax.plot(grid, m, color=col, ls=ls, lw=1.6 if col == BLUE else 1.2, label=lab)
            ax.fill_between(grid, m - h, m + h, color=col, alpha=0.15, lw=0)
        ax.axhline(ref, color=INK, lw=0.7, ls=":")
        if key == "cov_trace":
            ax.text(grid[-1], ref - 1.5, rl, ha="right", va="top", fontsize=6.5, color="#444444")
        else:
            ax.text(grid[0] + 2, ref + 8, rl, ha="left", va="bottom", fontsize=6.5, color="#444444")
            ax.set_ylim(top=ref + 60)
        ax.set_ylabel(ylab)
    axs[0].legend(loc="center right", bbox_to_anchor=(1.0, 0.45), fontsize=6.5)
    axs[1].set_xlabel("Time since the move started (s)")
    fig.tight_layout(h_pad=0.4)
    save(fig, "move_trace")


def fig_schedules():
    rows = (("Tm", "TeraMove (all at once)"), ("Seq", "One at a time"), ("Wv", "Waves"),
            ("Ps", "All at once + smart transit + RA-JPS"), ("Pr", "SafeMove (ESS + smart transit + RA-JPS)"))
    panels = (("(a) Lowest coverage (%)", lambda e, a: 100 * th(e, a, "cov_min"), "{:.1f}"),
              ("(b) Outage per served user (s)", lambda e, a: th(e, a, "outage_s"), "{:.0f}"),
              ("(c) Data lost in the move (Tb)", lambda e, a: th(e, a, "lost") / 1000, "{:.1f}"),
              ("(d) Move duration (s)", lambda e, a: e["sched"][ARMS[a][0]]["T"], "{:.0f}"))
    fig, axs = plt.subplots(1, 4, figsize=(W2, 1.8))
    before = np.mean([100 * e["sched"]["parallel"]["cov_before"] for e in MV_EV])
    for ax, (ttl, fn, fs) in zip(axs, panels):
        ms = [ci([fn(e, a) for e in MV_EV]) for a, _ in rows]
        x = np.arange(len(rows))
        bars = ax.bar(x, [m for m, _ in ms], 0.7, yerr=[h for _, h in ms],
                      color=[ARM_COL[a] for a, _ in rows], error_kw=EK)
        ax.margins(y=0.17)
        vlabel(ax, bars, ms, fs)
        ax.set_xticks([])
        ax.grid(axis="x", visible=False)
        ax.set_title(ttl)
    axs[0].axhline(before, color=INK, ls=":", lw=0.8)
    axs[0].set_ylim(0, 52)
    fig.tight_layout(w_pad=0.6, rect=(0, 0, 1, 0.88))
    fig.legend(bars, [l for _, l in rows], loc="upper center", ncol=5, bbox_to_anchor=(0.5, 1.0),
               handlelength=1.2, columnspacing=1.2)
    save(fig, "schedules")


def fig_power_front():
    AF = A.AFTER
    fams = (("Uniform SINR margin (0 to 13 dB)", [f"m{m:g}" for m in A.TH.THR_MARGINS_DB] + ["rp"], ORANGE, "--", "o"),
            ("Rate floor only (1 to 20 Gb/s)", [f"rate{r:g}" for r in A.TH.RATE_SWEEP_GBPS], GREY, ":", "^"),
            ("RA-JPS (share kept 50 to 100%)", [f"ra{r:g}" for r in X.KEEP_SE_SWEEP] + ["rp"], BLUE, "-", "D"))
    fig, ax = plt.subplots(figsize=(W1, 2.15))
    for lab, names, col, ls, mk in fams:
        xs = [100 * np.mean([1 - a[v]["net_w"] / a["full"]["net_w"] for a in AF]) for v in names]
        ys = [ci(np.array(A.rel(AF, v, "sum")) * 100) for v in names]
        ax.errorbar(xs, [m for m, _ in ys], yerr=[h for _, h in ys], color=col, ls=ls, marker=mk,
                    ms=3.5, lw=1.2, mfc="white" if col != BLUE else BLUE, label=lab, elinewidth=0.6)
    ax.plot([0], [0], marker="*", color=INK, ms=8, ls="none", label="Full power (TeraMove)")
    for v, txt, off in ((A.MV, "3 dB margin", (-28, -18)), (A.RA, r"RA-JPS, $\rho$ = 90%", (30, 12)),
                        ("rp", r"$\rho$ = 100%", (8, -22))):
        x = 100 * np.mean([1 - a[v]["net_w"] / a["full"]["net_w"] for a in AF])
        y = 100 * np.mean(A.rel(AF, v, "sum"))
        ax.annotate(txt, (x, y), xytext=off, textcoords="offset points", ha="center", fontsize=6.8,
                    arrowprops={"arrowstyle": "->", "lw": 0.5, "color": "#444444"})
    ax.axhline(0, ls=":", color="#666666", lw=0.6)
    ax.set_xlabel("Network power saved against full power (%)")
    ax.set_ylabel("Sum throughput change (%)")
    ax.legend(loc="lower left", fontsize=6.5)
    fig.tight_layout()
    save(fig, "power_front")


def fig_energy():
    rows = (("Tm", "TeraMove, full power"), ("Tj", "TeraMove + 3 dB rule after the move"),
            ("Pj", "ESS + smart transit, 3 dB rule"), ("Pr", "SafeMove"))
    cols = [ORANGE, "#F3B98A", GREY, BLUE]
    E = {k: [A.thr_energy(e, *SYS[k]) for e in A.ALL] for k, _ in rows}
    kj = [ci([a / 1000 for a, _ in E[k]]) for k, _ in rows]
    nj = [ci([a / d for a, d in E[k]]) for k, _ in rows]
    fig, axs = plt.subplots(1, 2, figsize=(W1, 1.95))
    for ax, vals, ttl, fs in ((axs[0], kj, "(a) Energy per adaptation (kJ)", "{:.1f}"),
                              (axs[1], nj, "(b) Energy per bit (nJ/bit)", "{:.3f}")):
        x = np.arange(len(rows))
        bars = ax.bar(x, [m for m, _ in vals], 0.7, yerr=[h for _, h in vals], color=cols, error_kw=EK)
        ax.margins(y=0.17)
        vlabel(ax, bars, vals, fs, 6)
        ax.set_xticks([])
        ax.grid(axis="x", visible=False)
        ax.set_title(ttl)
    fig.tight_layout(w_pad=0.8, rect=(0, 0, 1, 0.78))
    fig.legend(bars, [l for _, l in rows], loc="upper center", ncol=2, bbox_to_anchor=(0.5, 1.0),
               handlelength=1.2, columnspacing=1.0)
    save(fig, "energy")


if __name__ == "__main__":
    fig_stage_a()
    fig_move_trace()
    fig_schedules()
    # fig_power_front()  # not used in main.tex (Table IV carries the numbers)
    fig_energy()
    print("figures written to", OUT)
