"""IEEE-style colour chart style for the report figures (Times-like font, IEEE palette).

Usage:
    import bookplot as bp
    fig, ax = bp.figure(w=6.0, h=3.4)
    ax.bar(x, y, color=bp.GREYS[0], hatch=bp.HATCHES[0], edgecolor=bp.INK)
    bp.save(fig, "out/fig_name")       # writes fig_name.pdf and fig_name.png (300 dpi)
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402

for f in ("/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf",
          "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
          "/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf"):
    if Path(f).exists():
        font_manager.fontManager.addfont(f)

INK = "#1C2B39"
DGREY = "#4d4d4d"
MGREY = "#8c8c8c"
LGREY = "#d9d9d9"
PGREY = "#efefef"
TARGET = "#0b0b0b"            # black dash-dot target line, as in the paper figures
BLUE, ORANGE, GREEN, RED, SLATE = "#00798c", "#edae49", "#66a182", "#d1495b", "#8d96a3"   # palette of the SafeMove paper figures
RAMP = ["#8a8984", "#1baf7a", "#eb6834", "#eda100"]   # baseline, Tier 2, Tier 3, Tier 4
GREYS = [BLUE, ORANGE, SLATE, "#b8c4cc", PGREY]   # proposed, accent, baseline, light
HATCHES = ["", "///", "...", "xx", "\\\\\\"]
LINESTYLES = ["-", "--", "-.", ":", (0, (5, 1, 1, 1, 1, 1))]
MARKERS = ["o", "s", "^", "D", "v", "P"]

plt.rcParams.update({
    "font.family": "Liberation Serif",
    "font.size": 11,
    "axes.titlesize": 12,
    "axes.labelsize": 11,
    "xtick.labelsize": 10,
    "ytick.labelsize": 10,
    "legend.fontsize": 9.5,
    "axes.edgecolor": "#333333",
    "axes.labelcolor": INK,
    "axes.linewidth": 0.7,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.color": "#e4e3df",
    "grid.linewidth": 0.5,
    "grid.linestyle": "-",
    "axes.axisbelow": True,
    "xtick.color": "#333333",
    "ytick.color": "#333333",
    "text.color": INK,
    "legend.frameon": False,
    "lines.linewidth": 1.6,
    "lines.markersize": 5,
    "hatch.color": INK,
    "hatch.linewidth": 0.6,
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
    "savefig.pad_inches": 0.04,
    "pdf.fonttype": 42,
    "mathtext.fontset": "custom",
    "mathtext.rm": "Liberation Serif",
    "mathtext.it": "Liberation Serif:italic",
    "mathtext.bf": "Liberation Serif:bold",
})


def figure(w=6.0, h=3.4, **kw):
    fig, ax = plt.subplots(figsize=(w, h), **kw)
    return fig, ax


def save(fig, stem):
    stem = Path(stem)
    stem.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(stem.with_suffix(".pdf"))
    fig.savefig(stem.with_suffix(".png"), dpi=300)
    plt.close(fig)


def bar_labels(ax, bars, fmt="{:.1f}", dy=1.0, size=9):
    for b in bars:
        h = b.get_height()
        ax.text(b.get_x() + b.get_width() / 2, h + dy, fmt.format(h), ha="center", va="bottom",
                fontsize=size, color=INK)
