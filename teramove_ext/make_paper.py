"""Numbers (LaTeX macros) and figures of the extension paper, from teramove_ext/results only.

Writes TeraHertz-short/extension_paper/numbers.tex and extension_paper/figures/*.pdf.
Usage: PYTHONPATH=. .venv/bin/python -m teramove_ext.make_paper

Arms of the paper (schedule, power rule during the move, power rule after the move):
  TeraMove   parallel move, full power, full power             (short-paper assumption)
  SafeMove   earliest safe start + smart transit; RA-JPS with rho = 100% during the move (the
             rate-preserving rule, "rp") and rho = KEEP_SE after the move ("ra")
"""
from pathlib import Path

import numpy as np
from scipy import stats

from . import config as X
from . import make_assets as A
from .make_assets import EV, MOVING, ALL, AFTER, MV, RA, ci, plt, rel, thr_energy, tiers, density

OUT = A.HERE.parent / "TeraHertz-short" / "extension_paper"
FIG = OUT / "figures"
FIG.mkdir(parents=True, exist_ok=True)

ARMS = {"Tm": ("parallel", "act"), "Seq": ("sequential", "act"), "Wv": ("waves", "act"),
        "Ps": ("parallel_smart", "rp"), "Pr": (A.PROP, "rp"), "Pj": (A.PROP, "act"),
        "Pa": (A.PROP, "ra")}
SYS = {"Tm": ("parallel", "act", "full"), "Tj": ("parallel", "act", MV),
       "Pj": (A.PROP, "act", MV), "Pr": (A.PROP, "rp", RA), "Pa": (A.PROP, "ra", RA)}
RULES = {"Full": "full", "Sleep": "sleep", "Mzero": "m0", "Mthree": "m3", "Msix": "m6",
         "Rp": "rp", "Ra": RA}
TM_C, PR_C, PS_C = "#d1495b", "#00798c", "#edae49"
macros = {}


def put(name, val):
    assert name.isalpha(), name
    macros[name] = val


def f(x, d=1):
    return f"{x:.{d}f}"


def pm(x, d=1, scale=1.0):
    m, h = ci(np.asarray(x, float) * scale)
    return f"{m:.{d}f} $\\pm$ {h:.{d}f}"


def pval(a, b):
    p = A.wil(a, b)
    return "<0.001" if p == "< 0.001" else p


def th(e, arm, k):
    s, v = ARMS[arm]
    return e["sched"][s]["thr"][v][k]


# ---------------------------------------------------------------- moves (all experiments)
mv = MOVING
put("NMoves", str(len(mv)))
put("NTiers", str(len(EV["Tiers (30 crowds)"])))
put("NTemporal", str(len(EV["Temporal (30 x 3 shifts)"])))
put("NDensity", str(len(EV["Density (4 levels x 30)"])))
put("CovBefore", f(100 * np.mean([e["sched"]["parallel"]["cov_before"] for e in mv])))
for arm in ARMS:
    dip = [100 * max(0.0, e["sched"]["parallel"]["cov_before"] - th(e, arm, "cov_min")) for e in mv]
    put(arm + "CovMin", f(100 * np.mean([th(e, arm, "cov_min") for e in mv])))
    put(arm + "CovMinCi", pm([th(e, arm, "cov_min") for e in mv], 1, 100))
    put(arm + "Dip", f(np.mean(dip)))
    put(arm + "DipEv", f(100 * np.mean(np.array(dip) > 1e-6), 0))
    put(arm + "DipEvComplement", f(100 - float(f(100 * np.mean(np.array(dip) > 1e-6), 0)), 0))
    put(arm + "DipForced", str(int(sum(d > 1e-6 and e["ess_info"]["forced"] == 0
                                       for d, e in zip(dip, mv)))))
    put(arm + "CovMean", f(100 * np.mean([th(e, arm, "cov_mean") for e in mv])))
    put(arm + "CovMeanCi", pm([th(e, arm, "cov_mean") for e in mv], 1, 100))
    put(arm + "Out", f(np.mean([th(e, arm, "outage_s") for e in mv])))
    put(arm + "OutCi", pm([th(e, arm, "outage_s") for e in mv]))
    put(arm + "Lost", f(np.mean([th(e, arm, "lost") for e in mv]) / 1000, 2))
    put(arm + "LostCi", pm([th(e, arm, "lost") / 1000 for e in mv], 2))
    put(arm + "Dur", f(np.mean([e["sched"][ARMS[arm][0]]["T"] for e in mv])))
    put(arm + "DurCi", pm([e["sched"][ARMS[arm][0]]["T"] for e in mv]))
    put(arm + "Ho", f(np.mean([th(e, arm, "ho") for e in mv]), 2))
    put(arm + "SumMin", f(np.mean([th(e, arm, "sum_min") for e in mv]), 0))
    put(arm + "SumMinCi", pm([th(e, arm, "sum_min") for e in mv], 0))
    put(arm + "UserPfive", f(np.mean([th(e, arm, "user_p5") for e in mv]), 2))
lost_tm = np.mean([th(e, "Tm", "lost") for e in mv])
for arm in ("Pr", "Pj", "Ps", "Wv", "Pa"):
    put(arm + "LostCh", f(100 * (np.mean([th(e, arm, "lost") for e in mv]) / lost_tm - 1)))
for arm in ("Pr", "Pj", "Ps", "Pa"):
    put(arm + "LostCut", f(-100 * (np.mean([th(e, arm, "lost") for e in mv]) / lost_tm - 1)))
put("PrOutCut", f(100 * (1 - np.mean([th(e, "Pr", "outage_s") for e in mv]) /
                         np.mean([th(e, "Tm", "outage_s") for e in mv]))))
put("PrDurRatio", f(np.mean([e["sched"][A.PROP]["T"] / e["sched"]["parallel"]["T"] for e in mv]), 2))
put("SeqDurRatio", f(np.mean([e["sched"]["sequential"]["T"] / e["sched"]["parallel"]["T"] for e in mv]), 1))
for k, name in (("cov_min", "CovMin"), ("lost", "Lost"), ("outage_s", "Out"), ("sum_min", "SumMin")):
    put("P" + name, pval([th(e, "Pr", k) for e in mv], [th(e, "Tm", k) for e in mv]))
put("PDur", pval([e["sched"][A.PROP]["T"] for e in mv], [e["sched"]["parallel"]["T"] for e in mv]))
ei = [e["ess_info"] for e in mv]
put("EssForced", f(100 * np.mean([x["forced"] > 0 for x in ei])))
put("EssPlan", f(np.mean([x["plan_s"] for x in ei])))
put("InstSwitch", f(100 * np.mean([e["instant"]["switch"] for e in mv])))

# tier-4 move (tiers experiment)
tv = [r["event"] for r in tiers]
put("TfBefore", f(100 * np.mean([e["sched"]["parallel"]["cov_before"] for e in tv])))
put("TfTmMin", f(100 * np.mean([th(e, "Tm", "cov_min") for e in tv])))
put("TfPrMin", f(100 * np.mean([th(e, "Pr", "cov_min") for e in tv])))
put("TfDur", f(np.mean([e["sched"]["parallel"]["T"] for e in tv])))
put("TfRef", f(np.mean([e["sched"]["parallel"]["thr"]["ref_sum"] for e in tv]), 0))

# handovers in bits
put("HoLoss", f(np.mean([X.T_HO_S * th(e, "Tm", "ho_rate") for e in mv])))
put("HoLossHi", f(np.mean([0.1 * th(e, "Tm", "ho_rate") for e in mv])))
put("OutLoss", f(np.mean([th(e, "Tm", "lost_out") for e in mv]) / 1000, 1))
put("HoShare", f(100 * np.mean([0.1 * th(e, "Tm", "ho_rate") / th(e, "Tm", "lost_out") for e in mv]), 2))

# ---------------------------------------------------------------- power rules after the move
full_net = np.mean([a["full"]["net_w"] for a in AFTER])
for key, v in RULES.items():
    put("R" + key + "Awake", f(np.mean([a[v]["n_awake"] for a in AFTER])))
    put("R" + key + "Ptx", f(np.mean([a[v]["ptx_w"] for a in AFTER]), 2))
    put("R" + key + "Net", f(np.mean([a[v]["net_w"] for a in AFTER])))
    put("R" + key + "Save", f(100 * np.mean([1 - a[v]["net_w"] / a["full"]["net_w"] for a in AFTER])))
    put("R" + key + "Thr", f(np.mean([a[v]["sum"] for a in AFTER]), 0))
    put("R" + key + "ThrCh", f(100 * np.mean(rel(AFTER, v, "sum")) if v != "full" else 0.0))
    put("R" + key + "PfCh", f(100 * np.mean(rel(AFTER, v, "p5")) if v != "full" else 0.0))
    put("R" + key + "Pf", f(np.mean([a[v]["p5"] for a in AFTER]), 2))
    put("R" + key + "Below", f(100 * np.mean([a[v]["below"][A.RMAIN] for a in AFTER])))
    put("R" + key + "Served", f(100 * np.mean([a[v]["served"] for a in AFTER])))
    put("R" + key + "Sinr", f(np.mean([a[v]["sinr_db"] for a in AFTER])))
for key, v in RULES.items():
    if v != "full":
        put("R" + key + "Loss", f(-100 * np.mean(rel(AFTER, v, "sum"))))
put("RMzeroPfChNeg", f(-100 * np.mean(rel(AFTER, "m0", "p5"))))
put("PThrRaJ", pval([a[RA]["sum"] for a in AFTER], [a[MV]["sum"] for a in AFTER]))
put("AtCapFull", f(100 * np.mean([a["full"]["at_cap"] for a in AFTER])))
put("CapDb", f(10 * np.log10(A.TH.cap_sinr()), 0))
put("CapMargin", f(A.CAP_M, 0))
put("KeepSe", f(100 * X.KEEP_SE, 0))
put("RMin", f(X.R_MIN_GBPS, 0))
put("NUsers", str(X.N_USERS))
put("NoCapLoss", f(-100 * np.mean(rel(AFTER, MV, "sum_nocap"))))
put("SentGainCh", f(100 * np.mean([e["thr_sentinel1"]["0.5"]["sum"] / e["thr1"]["full"]["sum"] - 1
                                   for e in ALL])))
put("AssocMulti", f(100 * max(e["assoc1"][f"{X.SINR_TH_DB:g}"]["multi"] for e in ALL), 2))
put("AssocMultiLow", f(100 * np.mean([e["assoc1"]["-5"]["multi"] for e in ALL]), 2))
put("RaSaveTfour", f(100 * np.mean([1 - r["tiers"]["4"]["thr"][RA]["net_w"] / r["tiers"]["4"]["thr"]["full"]["net_w"]
                                    for r in tiers])))
put("RaSaveTone", f(100 * np.mean([1 - r["tiers"]["1"]["thr"][RA]["net_w"] / r["tiers"]["1"]["thr"]["full"]["net_w"]
                                   for r in tiers])))
put("SleepTone", f(np.mean([14 - r["tiers"]["1"]["thr"][RA]["n_awake"] for r in tiers])))
put("SleepTfour", f(np.mean([14 - r["tiers"]["4"]["thr"][RA]["n_awake"] for r in tiers])))

# sensitivity of the power rules (layouts after the move)
for key, val, name in (("se_max", "8", "SeEight"), ("bw", "20", "BwTwenty"), ("n_users", "100", "UHundred")):
    q = [e["thr_sweep1"][key][val] for e in ALL]
    put(name + "Mthree", f(100 * np.mean(rel(q, MV, "sum"))))
    put(name + "Ra", f(100 * np.mean(rel(q, RA, "sum"))))
    put(name + "RaSave", f(100 * np.mean([1 - x[RA]["net_w"] / x["full"]["net_w"] for x in q])))

# crowd levels
lv = {k: [e for e in density if e["level"] == k] for k in ("Low", "Medium", "High", "Ultra-dense")}
put("LvLowMean", f(np.mean([e["thr1"]["full"]["mean"] for e in lv["Low"]])))
put("LvUltraMean", f(np.mean([e["thr1"]["full"]["mean"] for e in lv["Ultra-dense"]])))
put("LvUltraPf", f(np.mean([e["thr1"]["full"]["p5"] for e in lv["Ultra-dense"]])))
put("LvLink", f(np.mean([e["thr1"]["full"]["link"] for e in density]), 0))
put("LvLowSave", f(100 * np.mean([1 - e["thr1"][RA]["net_w"] / e["thr1"]["full"]["net_w"] for e in lv["Low"]]), 0))
put("LvUltraSave", f(100 * np.mean([1 - e["thr1"][RA]["net_w"] / e["thr1"]["full"]["net_w"]
                                    for e in lv["Ultra-dense"]]), 0))

# ---------------------------------------------------------------- energy over the dwell time
E = {k: [thr_energy(e, *v) for e in ALL] for k, v in SYS.items()}
for k in SYS:
    put("E" + k + "Kj", f(np.mean([a for a, _ in E[k]]) / 1000))
    put("E" + k + "Save", f(100 * np.mean([1 - a / b for (a, _), (b, _) in zip(E[k], E["Tm"])])))
    put("E" + k + "Data", f(100 * np.mean([d / d0 - 1 for (_, d), (_, d0) in zip(E[k], E["Tm"])])))
    put("E" + k + "Epb", f(100 * np.mean([(a / d) / (b / d0) - 1 for (a, d), (b, d0) in zip(E[k], E["Tm"])])))
    put("E" + k + "EpbCut", f(-100 * np.mean([(a / d) / (b / d0) - 1 for (a, d), (b, d0) in zip(E[k], E["Tm"])])))
    put("E" + k + "DataLoss", f(-100 * np.mean([d / d0 - 1 for (_, d), (_, d0) in zip(E[k], E["Tm"])])))
    put("E" + k + "Nj", f(np.mean([a / d for a, d in E[k]]), 3))
put("PEnergy", pval([a for a, _ in E["Pr"]], [a for a, _ in E["Tm"]]))
for nm, kw in (("EtaLow", {"eta": 0.01}), ("EtaHigh", {"eta": 0.2}), ("PsLow", {"ps": 0.5}),
               ("PsHigh", {"ps": 5.0})):
    a = [thr_energy(e, *SYS["Pr"], **kw)[0] / thr_energy(e, *SYS["Tm"], **kw)[0] for e in ALL]
    put("Sv" + nm, f(100 * (1 - np.mean(a))))
put("PEta", f(100 * X.ETA_PA, 0))
put("PStatic", f(X.P_STATIC_W, 0))
put("PSleep", f(X.P_SLEEP_W, 1))
put("PAct", f(X.P_ACT_W, 0))
put("TDwell", f(X.T_DWELL_S / 60, 0))
put("THo", f(1000 * X.T_HO_S, 0))

(OUT / "numbers.tex").write_text("% Auto-generated by teramove_ext/make_paper.py -- do not edit.\n" +
                                 "".join(f"\\newcommand{{\\{k}}}{{{v}}}\n" for k, v in sorted(macros.items())))


# ---------------------------------------------------------------- figures
def save(fig, name):
    fig.savefig(FIG / f"{name}.pdf")
    fig.savefig(FIG / f"{name}.png", dpi=200)
    plt.close(fig)


def mean_trace(evs, s, v, key, grid, scale=1.0):
    out = []
    for e in evs:
        r = e["sched"][s]
        t, c = np.array(r["times"]), scale * np.array(r["thr"][v][key])
        out.append(c[np.clip(np.searchsorted(t, grid, side="right") - 1, 0, len(c) - 1)])
    out = np.array(out)
    return out.mean(0), stats.t.ppf(0.975, len(out) - 1) * out.std(0, ddof=1) / np.sqrt(len(out))


def fig_move():
    """Coverage and sum throughput during the Tier-4 move (30 tier crowds)."""
    T = max(e["sched"][s]["T"] for e in tv for s in ("parallel", A.PROP))
    grid = np.arange(0.0, np.ceil(T) + 1, 1.0)
    rows = (("parallel", "act", TM_C, "TeraMove (all APs move at once, full power)"),
            ("parallel_smart", "rp", PS_C, "All at once + smart transit + RA-JPS"),
            (A.PROP, "rp", PR_C, "SafeMove (ESS + smart transit + RA-JPS)"))
    fig, axs = plt.subplots(1, 2, figsize=(7.1, 2.0))
    for ax, key, scale, ylab in ((axs[0], "cov_trace", 100, "Crowd coverage (%)"),
                                 (axs[1], "trace", 1, "Sum throughput (Gb/s)")):
        for s, v, col, lab in rows:
            m, h = mean_trace(tv, s, v, key, grid, scale)
            ax.plot(grid, m, color=col, lw=1.1, label=lab)
            ax.fill_between(grid, m - h, m + h, color=col, alpha=0.2, lw=0)
        ax.set_xlabel("Time since the move started (s)")
        ax.set_ylabel(ylab)
    axs[0].axhline(np.mean([100 * e["sched"]["parallel"]["cov_before"] for e in tv]), ls="--",
                   color="k", lw=0.7, label="Before the move / final layout at full power")
    axs[1].axhline(np.mean([e["sched"]["parallel"]["thr"]["ref_sum"] for e in tv]), ls="--",
                   color="k", lw=0.7)
    axs[0].set_title("(a) Coverage", fontsize=7.5)
    axs[1].set_title("(b) Sum throughput", fontsize=7.5)
    h, l = axs[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", bbox_to_anchor=(0.5, 0.98), ncol=2, frameon=False)
    fig.tight_layout()
    save(fig, "fig_move")


def fig_front():
    """Throughput against network power saved for the power rules (layouts after the move)."""
    fig, ax = plt.subplots(figsize=(3.45, 2.2))
    fams = (("Uniform SINR margin (JPS)", [f"m{m:g}" for m in A.TH.THR_MARGINS_DB] + ["rp"], PS_C, "o"),
            ("Rate floor only", [f"rate{r:g}" for r in A.TH.RATE_SWEEP_GBPS], "#66a182", "^"),
            ("RA-JPS (share kept + rate floor)", [f"ra{r:g}" for r in X.KEEP_SE_SWEEP] + ["rp"], PR_C, "D"))
    for lab, names, col, mk in fams:
        x = [100 * np.mean([1 - a[v]["net_w"] / a["full"]["net_w"] for a in AFTER]) for v in names]
        y = [ci(np.array(rel(AFTER, v, "sum")) * 100) for v in names]
        ax.errorbar(x, [m for m, _ in y], yerr=[h for _, h in y], color=col, marker=mk, ms=3.2,
                    lw=0.9, capsize=1.5, label=lab)
    ax.plot([0], [0], marker="*", color=TM_C, ms=8, ls="none", label="Full power (TeraMove)")
    for v, txt, off in ((MV, "3 dB margin", (-30, -16)), (RA, r"$\rho$ = 90%", (24, 10)),
                        ("rp", r"$\rho$ = 100%", (-6, -24))):
        x = 100 * np.mean([1 - a[v]["net_w"] / a["full"]["net_w"] for a in AFTER])
        y = 100 * np.mean(rel(AFTER, v, "sum"))
        ax.annotate(txt, (x, y), xytext=off, textcoords="offset points", ha="center", fontsize=6,
                    arrowprops={"arrowstyle": "->", "lw": 0.5})
    ax.axhline(0, ls=":", color="k", lw=0.6)
    ax.set_xlabel("Network power saved vs full power (%)")
    ax.set_ylabel("Sum throughput change (%)")
    ax.legend(frameon=False, fontsize=5.6, loc="lower left")
    save(fig, "fig_front")


def bars2(ax, groups, a, b, fs):
    x, wdt = np.arange(len(groups)), 0.38
    for off, vals, col, lab in ((-wdt / 2, a, TM_C, "TeraMove"), (wdt / 2, b, PR_C, "SafeMove")):
        m, h = [ci(v)[0] for v in vals], [ci(v)[1] for v in vals]
        br = ax.bar(x + off, m, wdt, yerr=h, color=col, capsize=1.8, label=lab, error_kw={"lw": 0.7})
        ax.bar_label(br, labels=[fs.format(v) for v in m], padding=1.5, fontsize=5.2)
    ax.set_xticks(x)
    ax.set_xticklabels(groups, fontsize=6.5)
    ax.margins(y=0.2)


def fig_bars():
    """TeraMove vs proposed, per experiment."""
    names = list(EV)
    evs = {k: [e for e in v if e["sched"]["parallel"]["T"] > 0] for k, v in EV.items()}
    panels = (("(a) Lowest coverage in the move", "Coverage (%)", lambda e, a: 100 * th(e, a, "cov_min"), "{:.0f}"),
              ("(b) Outage per served user", "Outage (s)", lambda e, a: th(e, a, "outage_s"), "{:.0f}"),
              ("(c) Data lost in the move", "Data lost (Tb)", lambda e, a: th(e, a, "lost") / 1000, "{:.1f}"),
              ("(d) Energy per bit", "Energy per bit (nJ/bit)", None, "{:.2f}"))
    fig, axs = plt.subplots(1, 4, figsize=(7.2, 1.95))
    for ax, (ttl, ylab, fn, fs) in zip(axs, panels):
        if fn is None:
            a = [[np.divide(*thr_energy(e, *SYS["Tm"])) for e in evs[k]] for k in names]
            b = [[np.divide(*thr_energy(e, *SYS["Pr"])) for e in evs[k]] for k in names]
        else:
            a = [[fn(e, "Tm") for e in evs[k]] for k in names]
            b = [[fn(e, "Pr") for e in evs[k]] for k in names]
        bars2(ax, ["Tiers", "Temp.", "Density"], a, b, fs)
        ax.set_title(ttl, fontsize=7)
        ax.set_ylabel(ylab, fontsize=7)
    before = [ci([100 * e["sched"]["parallel"]["cov_before"] for e in evs[k]])[0] for k in names]
    for j, v in enumerate(before):
        axs[0].hlines(v, j - 0.4, j + 0.4, colors="k", linestyles="--", lw=0.7,
                      label="Coverage before the move" if j == 0 else None)
    h, l = axs[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", bbox_to_anchor=(0.5, 0.97), ncol=3, frameon=False)
    fig.tight_layout(w_pad=0.5)
    save(fig, "fig_bars")


if __name__ == "__main__":
    fig_move()
    fig_front()
    fig_bars()
    print(len(macros), "macros ->", OUT / "numbers.tex")
