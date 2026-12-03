"""Grey, book-style figures for the Project 1 report and slides.

Reads the raw simulation results in code/teramove_eval/ and writes PDF + PNG figures to
report_src/figures/ (and a copy of the PNGs to results/figures_grey/).

Run from the project root:
    python report_src/make_figures.py
"""
import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
from scipy import stats

import bookplot as bp

ROOT = Path(__file__).resolve().parents[1]
RS = ROOT / "code" / "teramove_eval" / "results_short"
RF = ROOT / "code" / "teramove_eval" / "results"
OUT = ROOT / "report_src" / "figures"
GREY = ROOT / "results" / "figures_grey"
OUT.mkdir(parents=True, exist_ok=True)
GREY.mkdir(parents=True, exist_ok=True)

LEVELS = ["Low", "Medium", "High", "Ultra-dense"]
CLUSTERS = {"Low": 3, "Medium": 6, "High": 9, "Ultra-dense": 12}
ARM_NAME = {"fixed": "Static layout", "handover": "Static + re-association",
            "ho_t2": "Re-association + Tier 2", "teramove": "TeraMove (4-tier HPSO)",
            "pso": "Standard PSO", "ga": "Genetic algorithm"}


def load(p):
    return json.loads(Path(p).read_text())


def ci(x):
    x = np.asarray(x, float)
    if len(x) < 2:
        return float(np.mean(x)), 0.0
    h = stats.t.ppf(0.975, len(x) - 1) * np.std(x, ddof=1) / np.sqrt(len(x))
    return float(np.mean(x)), float(h)


def labels_above(ax, bars, errs, fmt, pad):
    for b, e in zip(bars, errs):
        h = b.get_height()
        ax.text(b.get_x() + b.get_width() / 2, h + e + pad, fmt.format(h), ha="center", va="bottom", fontsize=9)


def save(fig, name):
    bp.save(fig, OUT / name)
    shutil.copy(OUT / f"{name}.png", GREY / f"{name}.png")


# ---------------------------------------------------------------- tiers
def fig_tiers():
    t = load(RS / "tiers.json")
    cov = {k: [] for k in (1, 2, 3, 4)}
    disp = {k: [] for k in (1, 2, 3, 4)}
    wall = {k: [] for k in (1, 2, 3, 4)}
    for run in t:
        for lg in run["log"]:
            cov[lg["tier"]].append(100 * lg["coverage"])
            disp[lg["tier"]].append(lg["disp"])
            wall[lg["tier"]].append(lg["wall_s"])
    names = ["Baseline\n(no action)", "Tier 2\n(beams)", "Tier 3\n(height)", "Tier 4\n(3D move)"]
    fig, (a1, a2) = bp.plt.subplots(1, 2, figsize=(8.6, 3.4), gridspec_kw={"wspace": 0.32})
    m = [ci(cov[k]) for k in (1, 2, 3, 4)]
    bars = a1.bar(range(4), [v[0] for v in m], yerr=[v[1] for v in m], capsize=3,
                  color=[bp.GREYS[3], bp.GREYS[2], bp.GREYS[1], bp.GREYS[0]], edgecolor=bp.INK, linewidth=0.6,
                  error_kw={"elinewidth": 0.8, "ecolor": bp.INK})
    labels_above(a1, bars, [v[1] for v in m], "{:.1f}", 1.5)
    a1.axhline(90, color=bp.DGREY, ls="--", lw=0.9)
    a1.text(-0.35, 92, "90% target", ha="left", fontsize=9, color=bp.DGREY)
    a1.set_xticks(range(4), names, fontsize=9)
    a1.set_ylabel("Density-weighted coverage (%)")
    a1.set_ylim(0, 112)
    a1.set_title("(a) Coverage after each tier", loc="left")
    md = [ci(disp[k]) for k in (1, 2, 3, 4)]
    bars = a2.bar(range(4), [v[0] for v in md], yerr=[v[1] for v in md], capsize=3,
                  color=[bp.GREYS[3], bp.GREYS[2], bp.GREYS[1], bp.GREYS[0]], edgecolor=bp.INK, linewidth=0.6,
                  error_kw={"elinewidth": 0.8, "ecolor": bp.INK})
    labels_above(a2, bars, [v[1] for v in md], "{:.1f}", 1.5)
    a2.set_xticks(range(4), names, fontsize=9)
    a2.set_ylabel("Total AP movement (m)")
    a2.set_ylim(0, 110)
    a2.set_title("(b) Physical movement", loc="left")
    save(fig, "fig_tiers")

    # runtime per tier
    fig, ax = bp.figure(4.6, 3.0)
    mw = [ci(wall[k]) for k in (2, 3, 4)]
    bars = ax.bar(range(3), [v[0] for v in mw], yerr=[v[1] for v in mw], capsize=3, color=bp.GREYS[1],
                  edgecolor=bp.INK, linewidth=0.6, error_kw={"elinewidth": 0.8})
    labels_above(ax, bars, [v[1] for v in mw], "{:.1f} s", 1.5)
    ax.set_xticks(range(3), ["Tier 2", "Tier 3", "Tier 4"])
    ax.set_ylabel("Optimizer time on one CPU core (s)")
    ax.set_ylim(0, 85)
    save(fig, "fig_runtime")

    # distribution of coverage per tier
    fig, ax = bp.figure(5.2, 3.2)
    bpl = ax.boxplot([cov[k] for k in (1, 2, 3, 4)], widths=0.5, patch_artist=True,
                     medianprops={"color": bp.INK, "lw": 1.2}, flierprops={"marker": "o", "ms": 3, "mfc": bp.MGREY,
                                                                           "mec": bp.MGREY})
    for patch, c in zip(bpl["boxes"], [bp.GREYS[3], bp.GREYS[2], bp.GREYS[2], bp.GREYS[1]]):
        patch.set_facecolor(c)
        patch.set_edgecolor(bp.INK)
    ax.axhline(90, color=bp.DGREY, ls="--", lw=0.9)
    ax.set_xticks([1, 2, 3, 4], ["Baseline", "Tier 2", "Tier 3", "Tier 4"])
    ax.set_ylabel("Coverage over 30 crowds (%)")
    save(fig, "fig_tiers_box")


# ---------------------------------------------------------------- density sweep
def fig_density():
    d = load(RS / "density.json")
    arms = ["fixed", "ho_t2", "pso", "ga", "teramove"]
    fig, (a1, a2) = bp.plt.subplots(1, 2, figsize=(8.8, 3.5), gridspec_kw={"wspace": 0.28})
    x = [CLUSTERS[l] for l in LEVELS]
    for i, arm in enumerate(arms):
        m = [ci([100 * r["coverage"] for r in d if r["arm"] == arm and r["level"] == lv]) for lv in LEVELS]
        a1.errorbar(x, [v[0] for v in m], yerr=[v[1] for v in m], label=ARM_NAME[arm], color=bp.GREYS[min(i, 3)]
                    if arm != "teramove" else bp.INK, ls=bp.LINESTYLES[i], marker=bp.MARKERS[i], capsize=2.5,
                    lw=1.8 if arm == "teramove" else 1.3, mfc="white" if arm != "teramove" else bp.INK)
        md = [ci([r["disp"] for r in d if r["arm"] == arm and r["level"] == lv]) for lv in LEVELS]
        a2.errorbar(x, [v[0] for v in md], yerr=[v[1] for v in md], color=bp.GREYS[min(i, 3)]
                    if arm != "teramove" else bp.INK, ls=bp.LINESTYLES[i], marker=bp.MARKERS[i], capsize=2.5,
                    lw=1.8 if arm == "teramove" else 1.3, mfc="white" if arm != "teramove" else bp.INK)
    a1.axhline(90, color=bp.DGREY, ls="--", lw=0.8)
    a1.set_xticks(x, [f"{l}\n({CLUSTERS[l]} clusters)" for l in LEVELS], fontsize=8.5)
    a1.set_ylabel("Coverage after one adaptation (%)")
    a1.set_ylim(30, 104)
    a1.set_title("(a) Coverage", loc="left")
    a2.set_xticks(x, [f"{l}\n({CLUSTERS[l]} clusters)" for l in LEVELS], fontsize=8.5)
    a2.set_ylabel("Total AP movement (m)")
    a2.set_title("(b) Movement", loc="left")
    h, lab = a1.get_legend_handles_labels()
    fig.legend(h, lab, loc="lower center", ncol=5, bbox_to_anchor=(0.5, -0.07), fontsize=9)
    save(fig, "fig_density")


# ---------------------------------------------------------------- temporal
def fig_temporal():
    t = load(RS / "temporal.json")
    arms = ["fixed", "pso", "ga", "teramove"]
    fig, (a1, a2) = bp.plt.subplots(1, 2, figsize=(8.6, 3.3), gridspec_kw={"wspace": 0.3, "width_ratios": [1.5, 1]})
    wbar = 0.2
    for i, arm in enumerate(arms):
        runs = [r for r in t if r["arm"] == arm]
        a = [ci([100 * r["steps"][st]["cov_after"] for r in runs]) for st in range(3)]
        xs = np.arange(3) + (i - 1.5) * wbar
        a1.bar(xs, [v[0] for v in a], wbar, yerr=[v[1] for v in a], capsize=2, label=ARM_NAME[arm],
               color=[bp.GREYS[3], bp.GREYS[2], bp.GREYS[1], bp.GREYS[0]][i], edgecolor=bp.INK, linewidth=0.5,
               hatch=["", "///", "", ""][i], error_kw={"elinewidth": 0.7})
    before = [ci([100 * r["steps"][st]["cov_before"] for r in t if r["arm"] == "teramove"]) for st in range(3)]
    for st in range(3):
        a1.plot([st - 0.42, st + 0.42], [before[st][0]] * 2, color=bp.INK, ls=":", lw=1.2)
    a1.plot([], [], color=bp.INK, ls=":", lw=1.2, label="Coverage before adapting")
    a1.set_xticks(range(3), ["Crowd shift t0", "Crowd shift t1", "Crowd shift t2"])
    a1.axhline(90, color=bp.DGREY, ls="--", lw=0.8)
    a1.set_ylabel("Coverage after adapting (%)")
    a1.set_ylim(0, 118)
    a1.set_title("(a) Coverage over three crowd shifts", loc="left")
    a1.legend(fontsize=8, ncol=3, loc="upper center", bbox_to_anchor=(0.5, 1.0), columnspacing=0.8, handlelength=1.6)
    tot = [ci([sum(st["disp"] for st in r["steps"]) for r in t if r["arm"] == arm]) for arm in arms[1:]]
    bars = a2.bar(range(3), [v[0] for v in tot], yerr=[v[1] for v in tot], capsize=3,
                  color=[bp.GREYS[2], bp.GREYS[3], bp.GREYS[0]], edgecolor=bp.INK, linewidth=0.6,
                  error_kw={"elinewidth": 0.8})
    labels_above(a2, bars, [v[1] for v in tot], "{:.0f} m", 4)
    a2.set_xticks(range(3), ["Std. PSO", "GA", "TeraMove"])
    a2.set_ylabel("Total movement, 3 shifts (m)")
    a2.set_ylim(0, 320)
    a2.set_title("(b) Cost of the coverage", loc="left")
    save(fig, "fig_temporal")


# ---------------------------------------------------------------- hungarian
def fig_hungarian():
    fig, ax = bp.figure(4.2, 2.6)
    vals = [105.0, 83.5]
    bars = ax.barh([1, 0], vals, color=[bp.GREYS[2], bp.GREYS[0]], edgecolor=bp.INK, height=0.55, linewidth=0.6)
    for b, v in zip(bars, vals):
        ax.text(v + 2, b.get_y() + b.get_height() / 2, f"{v:.1f} m", va="center", fontsize=10)
    ax.set_yticks([1, 0], ["Nearest-neighbour\nmatching", "Hungarian\nmatching"])
    ax.set_xlabel("Tier-4 total AP movement (m)")
    ax.set_xlim(0, 125)
    ax.grid(axis="y", visible=False)
    save(fig, "fig_hungarian")


# ---------------------------------------------------------------- convergence (extended evaluation)
def fig_convergence():
    c = load(RF / "convergence.json")
    fig, ax = bp.figure(5.0, 3.1)
    for i, m in enumerate(["pso", "ga"]):
        H = np.array([r["history"] for r in c if r["method"] == m])
        mu = H.mean(0)
        h = stats.t.ppf(0.975, len(H) - 1) * H.std(0, ddof=1) / np.sqrt(len(H))
        it = np.arange(1, len(mu) + 1)
        ax.plot(it, mu, color=bp.INK if i == 0 else bp.MGREY, ls=bp.LINESTYLES[i],
                label="Standard PSO" if m == "pso" else "Genetic algorithm")
        ax.fill_between(it, mu - h, mu + h, color=bp.LGREY, alpha=0.6, lw=0)
    ax.set_xlabel("Iteration")
    ax.set_ylabel("Best fitness F")
    ax.legend()
    save(fig, "fig_convergence")


# ---------------------------------------------------------------- MILP (from the baseline study)
def fig_milp():
    fig, (a1, a2) = bp.plt.subplots(1, 2, figsize=(7.6, 2.8), gridspec_kw={"wspace": 0.35})
    b = a1.bar([0, 1], [9, 10], color=[bp.GREYS[2], bp.GREYS[0]], edgecolor=bp.INK, width=0.55, linewidth=0.6)
    bp.bar_labels(a1, b, "{:.0f} APs", dy=0.2)
    a1.set_xticks([0, 1], ["SINR threshold\n1 dB", "SINR threshold\n5 dB"])
    a1.set_ylim(0, 13)
    a1.set_ylabel("APs for 90% coverage")
    a1.set_title("(a) Stricter SINR needs more APs", loc="left", fontsize=10.5)
    b = a2.bar([0, 1], [15, 10], color=[bp.GREYS[2], bp.GREYS[0]], edgecolor=bp.INK, width=0.55, linewidth=0.6)
    bp.bar_labels(a2, b, "{:.0f} APs", dy=0.2)
    a2.set_xticks([0, 1], ["Narrow beams\n60°–75°", "Wide beams\n90°–120°"])
    a2.set_ylim(0, 19)
    a2.set_ylabel("APs for 90% coverage")
    a2.set_title("(b) Wider beams need fewer APs", loc="left", fontsize=10.5)
    save(fig, "fig_milp")


# ---------------------------------------------------------------- tradeoff scatter
def fig_tradeoff():
    d = load(RS / "density.json")
    fig, ax = bp.figure(5.2, 3.4)
    arms = ["fixed", "ho_t2", "pso", "ga", "teramove"]
    for i, arm in enumerate(arms):
        c = ci([100 * r["coverage"] for r in d if r["arm"] == arm])
        m = ci([r["disp"] for r in d if r["arm"] == arm])
        ax.errorbar(m[0], c[0], xerr=m[1], yerr=c[1], marker=bp.MARKERS[i], ms=8, capsize=2,
                    color=bp.INK, mfc=bp.INK if arm == "teramove" else "white", ls="none")
        off = {"fixed": (9, -4), "ho_t2": (9, -4), "pso": (-8, -14), "ga": (9, 2), "teramove": (-12, -12)}[arm]
        ax.annotate(ARM_NAME[arm], (m[0], c[0]), xytext=off, textcoords="offset points", fontsize=9,
                    ha="right" if arm in ("teramove", "pso") else "left")
    ax.axhline(90, color=bp.DGREY, ls="--", lw=0.8)
    ax.set_xlabel("Mean total AP movement per adaptation (m)")
    ax.set_ylabel("Mean coverage (%)")
    ax.set_xlim(-8, 120)
    ax.set_ylim(35, 105)
    save(fig, "fig_tradeoff")


# ---------------------------------------------------------------- grey versions of the paper maps
def grey_maps():
    src = ROOT / "paper" / "figures"
    for name in ["thz_sinr_heatmap", "fig2a_aps_before", "fig2b_sinr_prev", "fig2c_density", "fig2d_sinr_before",
                 "fig2e_aps_after", "fig2f_sinr_after"]:
        subprocess.run(["pdftoppm", "-gray", "-r", "300", "-png", "-singlefile", str(src / f"{name}.pdf"),
                        str(OUT / f"grey_{name}")], check=True)
        shutil.copy(OUT / f"grey_{name}.png", GREY / f"grey_{name}.png")


if __name__ == "__main__":
    fig_tiers()
    fig_density()
    fig_temporal()
    fig_hungarian()
    fig_convergence()
    fig_milp()
    fig_tradeoff()
    grey_maps()
    print("figures written to", OUT)
