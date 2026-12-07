"""Colour charts (IEEE palette) for the report and results/figures.

Every value is read from the stored simulation results (no new simulation):
  code/teramove_ext/results/*.json   SafeMove (240 moves)
  code/results/*.json                TeraMove-H (30 seeds)

Run from the project folder:
  <python> report_src/make_figures.py
Writes report_src/figures/<name>.pdf/.png and results/figures/<name>.png (the slide
presentation_src/charts/<name>.png.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

# make_assets only reads the results (it does not write anything at import time).
from teramove_ext import make_assets as A  # noqa: E402
from teramove_ext import config as X  # noqa: E402
import bookplot as bp  # noqa: E402  (imported after make_assets so its style wins)

OUT = ROOT / "report_src_v3" / "figures"
GREY = OUT   # v2 keeps its figures next to the report source only
SLIDES = ROOT / "presentation_src" / "charts"
for d in (OUT, GREY):
    d.mkdir(parents=True, exist_ok=True)

ci, th_energy = A.ci, A.thr_energy
ARMS = {"Tm": ("parallel", "act"), "Seq": ("sequential", "act"), "Wv": ("waves", "act"),
        "Ps": ("parallel_smart", "rp"), "Pr": (A.PROP, "rp")}
SYS = {"Tm": ("parallel", "act", "full"), "Tj": ("parallel", "act", A.MV),
       "Pj": (A.PROP, "act", A.MV), "Pr": (A.PROP, "rp", A.RA)}


def th(e, arm, k):
    s, v = ARMS[arm]
    return e["sched"][s]["thr"][v][k]


def save(fig, name):
    bp.save(fig, OUT / name)
    if GREY != OUT:
        shutil.copy(OUT / f"{name}.png", GREY / f"{name}.png")


def vlabel(ax, bars, vals, fs, size=8.5, suffix=""):
    """Value label just above the error bar of each bar."""
    top = ax.get_ylim()[1]
    for b, (m, h) in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, m + h + 0.015 * top, fs.format(m) + suffix,
                ha="center", va="bottom", fontsize=size, color=bp.INK)


def mean_trace(evs, s, v, key, grid, scale=1.0):
    out = []
    for e in evs:
        r = e["sched"][s]
        t, c = np.array(r["times"]), scale * np.array(r["thr"][v][key])
        out.append(c[np.clip(np.searchsorted(t, grid, side="right") - 1, 0, len(c) - 1)])
    out = np.array(out)
    h = A.stats.t.ppf(0.975, len(out) - 1) * out.std(0, ddof=1) / np.sqrt(len(out))
    return out.mean(0), h


# ------------------------------------------------------------------ SafeMove
TV = [r["event"] for r in A.tiers]          # Tier-4 move of the 30 tier crowds
MV_EV = A.MOVING                            # the 240 moves
TRACE_ROWS = (("parallel", "act", "TeraMove: all APs move at once", 0),
              ("parallel_smart", "rp", "All at once + smart transit + RA-JPS", 1),
              (A.PROP, "rp", "SafeMove: ESS + smart transit + RA-JPS", 2))
TRACE_STYLE = ((bp.ORANGE, "--", 1.6), (bp.RED, "-.", 1.4), (bp.BLUE, "-", 2.0))


def fig_move_trace():
    T = max(e["sched"][s]["T"] for e in TV for s in ("parallel", A.PROP))
    grid = np.arange(0.0, np.ceil(T) + 1, 1.0)
    for key, scale, ylab, name, ref in (
            ("cov_trace", 100, "Crowd coverage (%)", "move_coverage",
             np.mean([100 * e["sched"]["parallel"]["cov_before"] for e in TV])),
            ("trace", 1, "Sum throughput (Gb/s)", "move_throughput",
             np.mean([e["sched"]["parallel"]["thr"]["ref_sum"] for e in TV]))):
        fig, ax = bp.figure(6.0, 3.3)
        for s, v, lab, i in TRACE_ROWS:
            m, h = mean_trace(TV, s, v, key, grid, scale)
            col, ls, lw = TRACE_STYLE[i]
            ax.plot(grid, m, color=col, ls=ls, lw=lw, label=lab)
            ax.fill_between(grid, m - h, m + h, color=col, alpha=0.15, lw=0)
        rl = "Coverage before the move" if key == "cov_trace" else "Final layout at full power"
        ax.axhline(ref, color=bp.INK, lw=0.8, ls=":", label=rl)
        ax.set_xlabel("Time since the move started (s)")
        ax.set_ylabel(ylab)
        ax.legend(loc="center right")
        save(fig, name)


def fig_schedules():
    rows = (("Tm", "TeraMove\n(all at once)"), ("Seq", "One at\na time"), ("Wv", "Waves"),
            ("Ps", "All at\nonce+smart"), ("Pr", "SafeMove"))
    panels = (("Lowest coverage (%)", lambda e, a: 100 * th(e, a, "cov_min"), "{:.0f}", "schedules_lowest"),
              ("Outage per served user (s)", lambda e, a: th(e, a, "outage_s"), "{:.0f}", "schedules_outage"),
              ("Data lost in the move (Tb)", lambda e, a: th(e, a, "lost") / 1000, "{:.1f}", "schedules_lost"),
              ("Move duration (s)", lambda e, a: e["sched"][ARMS[a][0]]["T"], "{:.0f}", "schedules_duration"))
    fig, axs = bp.plt.subplots(2, 2, figsize=(9.0, 6.0))
    axs = axs.ravel()
    for ax, (ttl, fn, fs, _) in zip(axs, panels):
        ms = [ci([fn(e, a) for e in MV_EV]) for a, _ in rows]
        x = np.arange(len(rows))
        bars = ax.bar(x, [m for m, _ in ms], 0.68, yerr=[h for _, h in ms],
                      color=[bp.GREYS[2]] * 4 + [bp.GREYS[0]], edgecolor=bp.INK, lw=0.6,
                      hatch=None, capsize=2.5, error_kw={"lw": 0.8, "ecolor": bp.DGREY})
        bars[0].set_hatch("///")
        vlabel(ax, bars, ms, fs, 9)
        ax.set_xticks(x)
        ax.set_xticklabels([l for _, l in rows], fontsize=8.5)
        ax.set_title(ttl, fontsize=11)
        ax.margins(y=0.15)
    axs[0].axhline(np.mean([100 * e["sched"]["parallel"]["cov_before"] for e in MV_EV]),
                   color=bp.INK, ls=":", lw=0.9)
    axs[0].set_ylim(0, 52)
    axs[0].text(-0.4, np.mean([100 * e["sched"]["parallel"]["cov_before"] for e in MV_EV]) + 4.5,
                "before the move", ha="left", fontsize=8.5, color=bp.DGREY)
    fig.tight_layout(w_pad=1.2, h_pad=1.2)
    save(fig, "schedules")


def fig_power_front():
    AF = A.AFTER
    fams = (("Uniform SINR margin", [f"m{m:g}" for m in A.TH.THR_MARGINS_DB] + ["rp"], bp.ORANGE, "--", "o"),
            ("Rate floor only", [f"rate{r:g}" for r in A.TH.RATE_SWEEP_GBPS], bp.RED, ":", "^"),
            ("RA-JPS (share kept + rate floor)", [f"ra{r:g}" for r in X.KEEP_SE_SWEEP] + ["rp"], bp.BLUE, "-", "D"))
    fig, ax = bp.figure(6.0, 3.6)
    for lab, names, col, ls, mk in fams:
        x = [100 * np.mean([1 - a[v]["net_w"] / a["full"]["net_w"] for a in AF]) for v in names]
        y = [ci(np.array(A.rel(AF, v, "sum")) * 100) for v in names]
        ax.errorbar(x, [m for m, _ in y], yerr=[h for _, h in y], color=col, ls=ls, marker=mk,
                    ms=5, lw=1.4, capsize=2, mfc="white" if col != bp.BLUE else bp.BLUE, label=lab)
    ax.plot([0], [0], marker="*", color=bp.INK, ms=12, ls="none", label="Full power (TeraMove)")
    for v, txt, off in ((A.MV, "3 dB margin", (-40, -22)), (A.RA, "RA-JPS, $\\rho$ = 90%", (40, 14)),
                        ("rp", "$\\rho$ = 100%", (-10, -30))):
        x = 100 * np.mean([1 - a[v]["net_w"] / a["full"]["net_w"] for a in AF])
        y = 100 * np.mean(A.rel(AF, v, "sum"))
        ax.annotate(txt, (x, y), xytext=off, textcoords="offset points", ha="center", fontsize=9.5,
                    arrowprops={"arrowstyle": "->", "lw": 0.6, "color": bp.DGREY})
    ax.axhline(0, ls=":", color=bp.DGREY, lw=0.7)
    ax.set_xlabel("Network power saved against full power (%)")
    ax.set_ylabel("Sum throughput change (%)")
    ax.legend(loc="lower left")
    save(fig, "power_front")


# office-style palette for the three power and energy charts
C_BLUE, C_ORANGE, C_GREY, C_GREEN = "#4472C4", "#ED7D31", "#A5A5A5", "#70AD47"


def fig_power_rules():
    AF = A.AFTER
    rules = (("sleep", "Sleep\nonly"), ("m0", "0 dB\nmargin"), ("m3", "3 dB\nmargin"), ("m6", "6 dB\nmargin"),
             ("rp", "RA-JPS\n$\\rho$ = 100%"), (A.RA, "RA-JPS\n$\\rho$ = 90%"))
    save_ = [100 * np.mean([1 - a[v]["net_w"] / a["full"]["net_w"] for a in AF]) for v, _ in rules]
    loss = [-100 * np.mean(A.rel(AF, v, "sum")) for v, _ in rules]
    x, w = np.arange(len(rules)), 0.38
    fig, ax = bp.figure(7.0, 3.4)
    b1 = ax.bar(x - w / 2, save_, w, color=C_BLUE, edgecolor=bp.INK, lw=0.6, label="Network power saved (%)")
    b2 = ax.bar(x + w / 2, loss, w, color=C_ORANGE, edgecolor=bp.INK, lw=0.6, label="Sum throughput lost (%)")
    for bars in (b1, b2):
        for b in bars:
            h = b.get_height()
            ax.text(b.get_x() + b.get_width() / 2, max(h, 0) + 0.6, f"{h:.1f}", ha="center",
                    va="bottom", fontsize=8.5)
    ax.axhline(0, color=bp.DGREY, lw=0.7)
    ax.set_xticks(x)
    ax.set_xticklabels([l for _, l in rules], fontsize=9.5)
    ax.set_ylabel("Percent of full power / throughput")
    ax.legend(loc="upper right")
    ax.margins(y=0.12)
    save(fig, "power_rules")


def fig_energy():
    rows = (("Tm", "TeraMove\n(full power)"), ("Tj", "TeraMove\n+ 3 dB rule after"),
            ("Pj", "ESS + smart,\n3 dB rule"), ("Pr", "SafeMove"))
    E = {k: [th_energy(e, *SYS[k]) for e in A.ALL] for k, _ in rows}
    kj = [ci([a / 1000 for a, _ in E[k]]) for k, _ in rows]
    nj = [ci([a / d for a, d in E[k]]) for k, _ in rows]
    fig, axs = bp.plt.subplots(1, 2, figsize=(9.0, 3.2))
    for ax, vals, ttl, fs in ((axs[0], kj, "Energy per adaptation (kJ)", "{:.1f}"),
                              (axs[1], nj, "Energy per delivered bit (nJ/bit)", "{:.3f}")):
        x = np.arange(len(rows))
        bars = ax.bar(x, [m for m, _ in vals], 0.62, yerr=[h for _, h in vals], capsize=2.5,
                      color=[C_ORANGE, C_GREY, C_GREY, C_BLUE], edgecolor=bp.INK, lw=0.6,
                      error_kw={"lw": 0.8, "ecolor": bp.DGREY})
        vlabel(ax, bars, vals, fs, 9)
        ax.set_xticks(x)
        ax.set_xticklabels([l for _, l in rows], fontsize=9)
        ax.set_title(ttl, fontsize=11)
        ax.margins(y=0.15)
    fig.tight_layout(w_pad=2)
    save(fig, "energy")


def fig_crowd_levels():
    lv = ("Low", "Medium", "High", "Ultra-dense")
    lab = ("3 clusters", "6 clusters", "9 clusters", "12 clusters")
    ev = {k: [e for e in A.density if e["level"] == k] for k in lv}
    mean = [ci([e["thr1"]["full"]["mean"] for e in ev[k]]) for k in lv]
    p5 = [ci([e["thr1"]["full"]["p5"] for e in ev[k]]) for k in lv]
    sv = [ci([100 * (1 - e["thr1"][A.RA]["net_w"] / e["thr1"]["full"]["net_w"]) for e in ev[k]]) for k in lv]
    fig, axs = bp.plt.subplots(1, 2, figsize=(9.0, 3.2))
    x, w = np.arange(4), 0.38
    for off, vals, col, l in ((-w / 2, mean, C_BLUE, "Mean user rate"),
                              (w / 2, p5, C_ORANGE, "5th-percentile user rate")):
        b = axs[0].bar(x + off, [m for m, _ in vals], w, yerr=[h for _, h in vals], color=col,
                       edgecolor=bp.INK, lw=0.6, capsize=2, label=l, error_kw={"lw": 0.8})
        vlabel(axs[0], b, vals, "{:.1f}")
    axs[0].set_ylabel("User rate (Gb/s)")
    axs[0].legend(loc="upper right")
    axs[0].set_title("(a) User rate after the move", fontsize=11)
    b = axs[1].bar(x, [m for m, _ in sv], 0.6, yerr=[h for _, h in sv], color=C_GREEN,
                   edgecolor=bp.INK, lw=0.6, capsize=2, error_kw={"lw": 0.8})
    vlabel(axs[1], b, sv, "{:.0f}", 9, "%")
    axs[1].set_ylabel("Network power saved (%)")
    axs[1].set_title("(b) Power saved by RA-JPS", fontsize=11)
    for ax in axs:
        ax.set_xticks(x)
        ax.set_xticklabels(lab)
        ax.margins(y=0.15)
    fig.tight_layout(w_pad=2)
    save(fig, "crowd_levels")


def fig_per_experiment():
    names = list(A.EV)
    short = ("Tiers", "Temporal", "Density")
    evs = {k: [e for e in v if e["sched"]["parallel"]["T"] > 0] for k, v in A.EV.items()}
    panels = (("(a) Lowest coverage (%)", lambda e, a: 100 * th(e, a, "cov_min")),
              ("(b) Outage per served user (s)", lambda e, a: th(e, a, "outage_s")),
              ("(c) Data lost in the move (Tb)", lambda e, a: th(e, a, "lost") / 1000))
    fig, axs = bp.plt.subplots(1, 3, figsize=(9.5, 3.3))
    x, w = np.arange(3), 0.38
    for ax, (ttl, fn) in zip(axs, panels):
        for off, arm, col, hatch, l in ((-w / 2, "Tm", bp.GREYS[3], "///", "TeraMove"),
                                        (w / 2, "Pr", bp.GREYS[0], "", "SafeMove")):
            vals = [ci([fn(e, arm) for e in evs[k]]) for k in names]
            b = ax.bar(x + off, [m for m, _ in vals], w, yerr=[h for _, h in vals], color=col,
                       hatch=hatch, edgecolor=bp.INK, lw=0.6, capsize=2, label=l, error_kw={"lw": 0.8})
            vlabel(ax, b, vals, "{:.1f}")
        ax.set_xticks(x)
        ax.set_xticklabels(short)
        ax.set_title(ttl, fontsize=11)
        ax.margins(y=0.18)
    fig.tight_layout(w_pad=1.5)
    h, l = axs[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", bbox_to_anchor=(0.5, 0.99), ncol=2)
    save(fig, "per_experiment")


def fig_dip_cdf():
    rows = (("Tm", "TeraMove (all at once)", bp.ORANGE, "--"), ("Seq", "One at a time", bp.RED, ":"),
            ("Ps", "All at once + smart + RA-JPS", bp.GREEN, "-."), ("Pr", "SafeMove", bp.BLUE, "-"))
    fig, ax = bp.figure(6.0, 3.3)
    for a, lab, col, ls in rows:
        d = np.sort([100 * max(0.0, e["sched"]["parallel"]["cov_before"] - th(e, a, "cov_min")) for e in MV_EV])
        y = np.arange(1, len(d) + 1) / len(d) * 100
        ax.step(np.r_[0, d], np.r_[0, y], where="post", color=col, ls=ls, lw=1.8 if a == "Pr" else 1.4, label=lab)
    ax.set_xlabel("Dip below the coverage before the move (pp)")
    ax.set_ylabel("Share of the 240 moves (%)")
    ax.legend(loc="lower right")
    save(fig, "dip_cdf")


# ------------------------------------------------------------------ TeraMove-H
def load_h(n):
    return json.loads((ROOT / "code" / "results" / f"{n}.json").read_text())["rows"]


def fig_h_main():
    rows = load_h("main")
    order = (("static", "Static"), ("wifi_only", "Wi-Fi\nonly"), ("teramove", "TeraMove"),
             ("thz_only", "THz-only\ncascade"), ("naive", "Threshold\noffload"), ("flat_pso", "Flat\nPSO"),
             ("ga", "Flat\nGA"), ("proposed", "TeraMove-H"))
    S = [ci([100 * r["satisfaction"] for r in rows if r["method"] == m]) for m, _ in order]
    D = [ci([r["displacement_m"] for r in rows if r["method"] == m]) for m, _ in order]
    fig, axs = bp.plt.subplots(1, 2, figsize=(9.5, 3.6))
    x = np.arange(len(order))
    for ax, vals, ttl, fs in ((axs[0], S, "(a) Satisfied users (%)", "{:.1f}"),
                              (axs[1], D, "(b) Total AP displacement (m)", "{:.1f}")):
        cols = [bp.GREYS[2]] * (len(order) - 1) + [bp.GREYS[0]]
        b = ax.bar(x, [m for m, _ in vals], 0.68, yerr=[h for _, h in vals], color=cols,
                   edgecolor=bp.INK, lw=0.6, capsize=2, error_kw={"lw": 0.8})
        vlabel(ax, b, vals, fs)
        ax.set_xticks(x)
        ax.set_xticklabels([l for _, l in order], fontsize=8.5)
        ax.set_title(ttl, fontsize=11)
        ax.margins(y=0.15)
    fig.tight_layout(w_pad=1.5)
    save(fig, "h_main")


def fig_h_power():
    rows = load_h("main")
    order = (("teramove", "TeraMove"), ("proposed_nopc", "TeraMove-H\nwithout power ctrl"),
             ("thz_only", "THz-only\ncascade"), ("ga", "Flat GA"), ("proposed", "TeraMove-H"))
    P = [ci([r["p_sum_w"] for r in rows if r["method"] == m]) for m, _ in order]
    off = [np.mean([r["n_asleep"] for r in rows if r["method"] == m]) for m, _ in order]
    fig, ax = bp.figure(6.5, 3.3)
    x = np.arange(len(order))
    b = ax.bar(x, [m for m, _ in P], 0.6, yerr=[h for _, h in P], capsize=2,
               color=[bp.GREYS[2]] * (len(order) - 1) + [bp.GREYS[0]], edgecolor=bp.INK, lw=0.6,
               error_kw={"lw": 0.8})
    for bb, (m, hh), o in zip(b, P, off):
        ax.text(bb.get_x() + bb.get_width() / 2, m + hh + 0.03, f"{m:.2f} W\n{o:.1f} APs off", ha="center",
                va="bottom", fontsize=8.5)
    ax.set_xticks(x)
    ax.set_xticklabels([l for _, l in order], fontsize=9)
    ax.set_ylabel("Total THz transmit power (W)")
    ax.set_ylim(0, 1.85)
    save(fig, "h_power")


def fig_h_assoc():
    rows = load_h("assoc")
    rmins = sorted({r["r_min"] for r in rows})
    lab = [f"{r / 1e9:g}" for r in rmins]
    g = [100 * np.mean([r["greedy"] == r["exact"] for r in rows if r["r_min"] == rm]) for rm in rmins]
    p = [100 * np.mean([r["pace"] == r["exact"] for r in rows if r["r_min"] == rm]) for rm in rmins]
    c = [100 * np.mean([bool(r["certified"]) for r in rows if r["r_min"] == rm]) for rm in rmins]
    x, w = np.arange(len(rmins)), 0.27
    fig, ax = bp.figure(6.5, 3.3)
    for off, vals, col, hatch, l in ((-w, g, C_ORANGE, "", "Greedy optimal"),
                                     (0, p, C_BLUE, "", "PACE optimal"),
                                     (w, c, C_GREEN, "", "PACE certified")):
        b = ax.bar(x + off, vals, w, color=col, hatch=hatch, edgecolor=bp.INK, lw=0.6, label=l)
        for bb, v in zip(b, vals):
            ax.text(bb.get_x() + bb.get_width() / 2, v + 1, f"{v:.0f}", ha="center", va="bottom", fontsize=8)
    ax.set_xticks(x)
    ax.set_xticklabels(lab)
    ax.set_xlabel("Demand per user $R_{\\min}$ (Gb/s)")
    ax.set_ylabel("Instances (%)")
    ax.set_ylim(0, 118)
    ax.legend(loc="upper center", ncol=3, bbox_to_anchor=(0.5, 1.13))
    save(fig, "h_assoc")


def fig_h_regime():
    rows = load_h("regime")
    rmins = sorted({r["r_min"] for r in rows})
    meth = (("thz_only", "THz-only cascade", bp.SLATE, ":", "s"), ("naive", "Threshold offload", bp.ORANGE, "--", "^"),
            ("proposed", "TeraMove-H", bp.BLUE, "-", "o"), ("ga", "Flat GA", bp.RED, "-.", "D"))
    fig, ax = bp.figure(6.0, 3.3)
    for m, lab, col, ls, mk in meth:
        y = [100 * np.mean([r["satisfaction"] for r in rows if r["method"] == m and r["r_min"] == rm])
             for rm in rmins]
        ax.plot(range(len(rmins)), y, color=col, ls=ls, marker=mk, ms=5, lw=1.6, label=lab,
                mfc="white" if col != bp.BLUE else bp.BLUE)
    ax.set_xticks(range(len(rmins)))
    ax.set_xticklabels([f"{r / 1e9:g}" for r in rmins])
    ax.set_xlabel("Demand per user $R_{\\min}$ (Gb/s)")
    ax.set_ylabel("Satisfied users (%)")
    ax.legend(loc="upper right")
    save(fig, "h_regime")


# ------------------------------------------------------------------ colour maps from the existing PDFs
def colour_maps():
    for src, name in ((ROOT / "code" / "teramove_ext" / "figures" / "fig_crowd_map.pdf", "crowd_map"),
                      (ROOT / "paper" / "teramove_h" / "figures" / "layout.pdf", "h_layout"),
                      (ROOT / "paper" / "teramove_h" / "figures" / "regime.pdf", "h_regime_map")):
        subprocess.run(["pdftoppm", "-r", "300", "-png", "-singlefile", str(src), str(OUT / name)],
                       check=True)
        shutil.copy(OUT / f"{name}.png", GREY / f"{name}.png")


# ------------------------------------------------------------------ larger single charts for the slides
def slide_bars(ax, labels, vals, fs, first_hatch=True):
    x = np.arange(len(labels))
    b = ax.bar(x, [m for m, _ in vals], 0.66, yerr=[h for _, h in vals], capsize=3,
               color=[bp.GREYS[2]] * (len(labels) - 1) + [bp.GREYS[0]], edgecolor=bp.INK, lw=0.7,
               error_kw={"lw": 1.0, "ecolor": bp.DGREY})
    if first_hatch:
        b[0].set_hatch("///")
    ax.margins(y=0.18)
    vlabel(ax, b, vals, fs, 13)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=13)
    ax.tick_params(axis="y", labelsize=13)


def slide_charts():
    big = {"axes.titlesize": 16, "axes.labelsize": 15}
    with bp.plt.rc_context(big):
        rows = (("Tm", "All at\nonce"), ("Seq", "One at\na time"), ("Wv", "Waves"), ("Pr", "SafeMove"))
        fig, axs = bp.plt.subplots(1, 2, figsize=(9.0, 4.6))
        for ax, (ttl, fn, fs) in zip(axs, (
                ("Lowest coverage in the move (%)", lambda e, a: 100 * th(e, a, "cov_min"), "{:.0f}"),
                ("Move duration (s)", lambda e, a: e["sched"][ARMS[a][0]]["T"], "{:.0f}"))):
            slide_bars(ax, [l for _, l in rows], [ci([fn(e, a) for e in MV_EV]) for a, _ in rows], fs)
            ax.set_title(ttl)
        fig.tight_layout(w_pad=2)
        fig.savefig(SLIDES / "slide_schedules.png", dpi=300)
        bp.plt.close(fig)
        sysr = (("Tm", "TeraMove\nfull power"), ("Tj", "+ 3 dB\nafter"), ("Pj", "ESS +\n3 dB rule"), ("Pr", "SafeMove"))
        fig, ax = bp.figure(7.5, 4.6)
        E = {k: [th_energy(e, *SYS[k]) for e in A.ALL] for k, _ in sysr}
        slide_bars(ax, [l for _, l in sysr], [ci([a / d for a, d in E[k]]) for k, _ in sysr], "{:.3f}")
        ax.set_title("Energy per delivered bit (nJ/bit)")
        fig.savefig(SLIDES / "slide_energy.png", dpi=300)
        bp.plt.close(fig)
        rows_h = load_h("main")
        order = (("static", "Static"), ("teramove", "TeraMove"), ("thz_only", "THz-only"), ("naive", "Offload"),
                 ("ga", "Flat GA"), ("proposed", "TeraMove-H"))
        fig, ax = bp.figure(8.0, 4.6)
        slide_bars(ax, [l for _, l in order],
                   [ci([100 * r["satisfaction"] for r in rows_h if r["method"] == m]) for m, _ in order], "{:.1f}",
                   first_hatch=False)
        ax.set_title("Satisfied users at 1 Gb/s (%)")
        fig.savefig(SLIDES / "slide_h_main.png", dpi=300)
        bp.plt.close(fig)


if __name__ == "__main__":
    fig_move_trace()
    fig_schedules()
    fig_power_front()
    fig_power_rules()
    fig_energy()
    fig_crowd_levels()
    fig_per_experiment()
    fig_dip_cdf()
    fig_h_main()
    fig_h_power()
    fig_h_assoc()
    fig_h_regime()
    colour_maps()
    # slide_charts() renders the grey slide charts into presentation_src/charts; the slides are kept as they are
    print("figures written to", OUT)
