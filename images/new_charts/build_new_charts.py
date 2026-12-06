"""Build the supplementary article charts from the recorded modeling results.

Every plotted value is read from ``data/results/modeling/*.csv`` at run time;
nothing is transcribed by hand.  Run from the repository root:

    python images/new_charts/build_new_charts.py

Style follows ``code_library/build_article.py`` so the new charts sit beside
Figures 1-6 without a visible seam: DejaVu Sans at 7.5 pt, a 3.15 in single
column, hairline #D9E1E8 grids behind the marks, no top or right spine, and a
frameless legend above the axes.

Series colors are the article's own palette.  The four-model categorical set
(violet / orange / blue / green) and the two-step blue ramp were checked with
the data-viz skill's ``validate_palette.js``; the gradient-boosting green is a
darker step of the house teal #007F63, which sits only 14.3 OKLab units from
the house blue and fails the normal-vision separation floor.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter, MaxNLocator

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "data" / "results" / "modeling"
OUT = ROOT / "images" / "new_charts"
DPI = 350  # matches code_library/build_article.py; comfortably above 300

# --- house palette -------------------------------------------------------
BLUE = "#0072B2"      # random forest, and the selected / held-out condition
LIGHT_BLUE = "#7FB8DC"  # lighter step of the same hue: training / all-days
ORANGE = "#A9541E"    # ridge
VIOLET = "#72508C"    # weekly naive
GREEN = "#1B6B33"     # gradient boosting (darker step of house #007F63)
GRAY = "#8C8C8C"      # de-emphasis in the emphasis charts
INK = "#172B41"       # house navy, used for text only
GRID = "#D9E1E8"
RULE = "#40546A"

MODEL_COLOR = {
    "Weekly naive": VIOLET,
    "Ridge": ORANGE,
    "Random forest": BLUE,
    "Gradient boosting": GREEN,
}
# Short forms as the article's own tables and Figure 5 legend write them.
SHORT = {
    "Weekly naive": "Weekly naive",
    "Ridge": "Ridge",
    "Random forest": "Forest",
    "Gradient boosting": "Boosting",
}
ORDER = ["Weekly naive", "Ridge", "Random forest", "Gradient boosting"]

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 7.5, "axes.titlesize": 8.5,
    "axes.labelsize": 8, "xtick.labelsize": 7.25, "ytick.labelsize": 7.25,
    "legend.fontsize": 7, "axes.edgecolor": "#35506B",
    "text.color": INK, "axes.labelcolor": INK,
    "xtick.color": INK, "ytick.color": INK,
})

THOUSANDS = FuncFormatter(lambda x, _: f"{x:,.0f}")


def save(fig, name):
    """Write one chart at the article's physical size and resolution."""
    path = OUT / f"{name}.png"
    fig.savefig(path, dpi=DPI, facecolor="white")
    plt.close(fig)
    print(f"wrote {path.relative_to(ROOT)}")
    return path


def tidy(ax, axis="y"):
    """Apply the house chrome: recessive grid, no top or right spine."""
    ax.grid(axis=axis, color=GRID, lw=.55)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)


# --- Chart 1: Table 5, training vs 2025 assessment error -----------------
def chart_model_error_gap():
    """Dumbbells: the apparent training error and the 2025 error per model.

    MAE and RMSE are MWh and MAPE is a percentage, so the three metrics get
    three panels rather than one shared axis.
    """
    scores = pd.read_csv(RESULTS / "model_scores.csv")
    train = scores[scores.partition.eq("Train (apparent)")].set_index("model")
    test = scores[scores.partition.eq("Test 2025")].set_index("model")

    panels = [("mae", "A  Hourly MAE (MWh)", THOUSANDS),
              ("rmse", "B  Hourly RMSE (MWh)", THOUSANDS),
              ("mape", "C  Hourly MAPE (%)", FuncFormatter(lambda x, _: f"{x:g}"))]
    fig, axes = plt.subplots(3, 1, figsize=(3.15, 3.95), layout="constrained")
    y = range(len(ORDER))

    for ax, (metric, title, fmt) in zip(axes, panels):
        a = [train.loc[m, metric] for m in ORDER]
        b = [test.loc[m, metric] for m in ORDER]
        for i, (lo, hi) in enumerate(zip(a, b)):
            ax.plot([lo, hi], [i, i], color=GRAY, lw=1.0, zorder=1,
                    solid_capstyle="round")
        ax.scatter(a, y, s=26, color=LIGHT_BLUE, zorder=3,
                   edgecolor="white", linewidth=.9)
        ax.scatter(b, y, s=26, color=BLUE, zorder=4,
                   edgecolor="white", linewidth=.9)
        ax.set_yticks(list(y), [SHORT[m] for m in ORDER])
        ax.invert_yaxis()
        ax.set_title(title, loc="left", fontweight="bold", pad=3)
        ax.xaxis.set_major_formatter(fmt)
        ax.xaxis.set_major_locator(MaxNLocator(nbins=4, steps=[1, 2, 2.5, 5, 10]))
        ax.margins(x=.19, y=.22)
        tidy(ax, axis="x")

    # The one story worth a direct label: the forest's in-sample optimism.
    # Both labels sit beside their own dot so neither strays onto another row.
    ax = axes[0]
    i = ORDER.index("Random forest")
    ax.annotate(f"{train.loc['Random forest', 'mae']:,.0f}",
                (train.loc["Random forest", "mae"], i), textcoords="offset points",
                xytext=(-6, 0), ha="right", va="center", fontsize=6.8, color=INK)
    ax.annotate(f"{test.loc['Random forest', 'mae']:,.0f}",
                (test.loc["Random forest", "mae"], i), textcoords="offset points",
                xytext=(6, 0), ha="left", va="center", fontsize=6.8, color=INK)

    handles = [
        Line2D([], [], marker="o", linestyle="none", markersize=5.1,
               markerfacecolor=LIGHT_BLUE, markeredgecolor="white",
               label="Training (apparent)"),
        Line2D([], [], marker="o", linestyle="none", markersize=5.1,
               markerfacecolor=BLUE, markeredgecolor="white",
               label="2025 assessment"),
    ]
    axes[0].legend(handles=handles, frameon=False, ncol=2, loc="lower center",
                   bbox_to_anchor=(.5, 1.22), columnspacing=1.0,
                   handletextpad=.4, borderaxespad=.1)
    return save(fig, "model_error_train_vs_2025")


# --- Chart 2: Table C1, 2025 hourly MAE by season ------------------------
def chart_seasonal_mae():
    """Grouped columns: four seasons by four models, 2025 hourly MAE."""
    seasonal = pd.read_csv(RESULTS / "seasonal_scores.csv")
    seasons = ["Winter", "Spring", "Summer", "Fall"]
    table = seasonal.pivot(index="season", columns="model", values="mae").loc[seasons]

    fig, ax = plt.subplots(figsize=(3.15, 2.35), layout="constrained")
    width, x = .205, range(len(seasons))
    for k, model in enumerate(ORDER):
        offset = (k - 1.5) * width
        ax.bar([i + offset for i in x], table[model], width * .92,
               color=MODEL_COLOR[model], label=SHORT[model], zorder=2)

    worst = table.loc["Summer", "Weekly naive"]
    ax.annotate(f"{worst:,.0f}", (2 - 1.5 * width, worst), textcoords="offset points",
                xytext=(0, 2.5), ha="center", fontsize=6.8, color=INK)

    ax.set_xticks(list(x), seasons)
    ax.set_ylim(0, 2500)
    ax.set_ylabel("2025 hourly MAE (MWh)")
    ax.yaxis.set_major_formatter(THOUSANDS)
    tidy(ax)
    ax.legend(frameon=False, ncol=2, loc="lower center", bbox_to_anchor=(.5, 1.0),
              columnspacing=1.0, handlelength=1.1, handletextpad=.45,
              borderaxespad=.15)
    return save(fig, "seasonal_mae_by_model")


# --- Chart 3: Tables 4 and B2, annual validation MAE by configuration ----
def chart_validation_configs():
    """Annual spread and mean validation MAE for each learned configuration."""
    scores = pd.read_csv(RESULTS / "validation_scores.csv")
    learned = scores[scores.model.ne("Weekly naive")]
    naive_mean = scores[scores.model.eq("Weekly naive")].mae.mean()

    # "*" marks the configuration chosen within each model family, the same
    # convention Table B2 already uses.
    setting = {
        ("Ridge", 0): "Ridge, alpha 1",
        ("Ridge", 1): "Ridge, alpha 100*",
        ("Random forest", 0): "Forest, leaf 5*",
        ("Random forest", 1): "Forest, leaf 20",
        ("Gradient boosting", 0): "Boosting, leaves 15",
        ("Gradient boosting", 1): "Boosting, leaves 31*",
    }
    rows = []
    for (model, config), block in learned.groupby(["model", "config"]):
        rows.append({
            "label": setting[(model, config)], "model": model, "config": config,
            "mean": block.mae.mean(), "lo": block.mae.min(), "hi": block.mae.max(),
            "years": sorted(block.mae),
        })
    # Lowest mean annual MAE at the top: the stated selection rule.
    rows = sorted(rows, key=lambda r: r["mean"], reverse=True)
    selected = ("Random forest", 0)

    fig, ax = plt.subplots(figsize=(3.15, 2.3), layout="constrained")
    for i, r in enumerate(rows):
        chosen = (r["model"], r["config"]) == selected
        color = BLUE if chosen else GRAY
        ax.plot([r["lo"], r["hi"]], [i, i], color=color, lw=.9, alpha=.5,
                zorder=1, solid_capstyle="round")
        ax.scatter(r["years"], [i] * len(r["years"]), s=8, facecolor="white",
                   edgecolor=color, linewidth=.75, zorder=3)
        ax.scatter([r["mean"]], [i], s=17, marker="D", color=color, zorder=4,
                   edgecolor="white", linewidth=.6)

    ax.set_yticks(range(len(rows)), [r["label"] for r in rows])
    for tick, r in zip(ax.get_yticklabels(), rows):
        if (r["model"], r["config"]) == selected:
            tick.set_fontweight("bold")

    best = rows[-1]
    ax.annotate(f"{best['mean']:,.1f}", (best["mean"], len(rows) - 1),
                textcoords="offset points", xytext=(0, 6.5), ha="center",
                fontsize=6.8, color=INK, fontweight="bold")

    ax.set_xlabel("Validation hourly MAE (MWh)")
    ax.xaxis.set_major_formatter(THOUSANDS)
    ax.xaxis.set_major_locator(MaxNLocator(nbins=4, steps=[1, 2.5, 5, 10]))
    ax.margins(x=.09, y=.15)
    tidy(ax, axis="x")

    handles = [
        Line2D([], [], marker="o", linestyle="none", markersize=3.3,
               markerfacecolor="white", markeredgecolor=GRAY,
               label="Single year"),
        Line2D([], [], marker="D", linestyle="none", markersize=3.9,
               markerfacecolor=GRAY, markeredgecolor="white", label="Three-year mean"),
    ]
    ax.legend(handles=handles, frameon=False, ncol=2, loc="lower center",
              bbox_to_anchor=(.5, 1.0), columnspacing=.9, handletextpad=.3,
              borderaxespad=.12)
    print(f"  [context] weekly naive mean validation MAE = {naive_mean:,.1f} MWh "
          f"(excluded from the plotted range)")
    return save(fig, "validation_mae_by_configuration")


# --- Chart 4: Tables 6 and C2, peak error on high-demand days ------------
def chart_peak_high_demand():
    """Peak magnitude error on all assessment days versus the 20 highest."""
    scores = pd.read_csv(RESULTS / "model_scores.csv")
    all_days = scores[scores.partition.eq("Test 2025")].set_index("model")
    high = pd.read_csv(RESULTS / "high_demand_scores.csv").set_index("model")

    fig, axes = plt.subplots(2, 1, figsize=(3.15, 3.4), sharex=True,
                             layout="constrained",
                             gridspec_kw={"height_ratios": [1.22, 1]})
    x, width = range(len(ORDER)), .30

    top = axes[0]
    top.bar([i - width / 2 for i in x], [all_days.loc[m, "peak_mae"] for m in ORDER],
            width * .92, color=LIGHT_BLUE, label="All 362 days", zorder=2)
    top.bar([i + width / 2 for i in x], [high.loc[m, "peak_mae"] for m in ORDER],
            width * .92, color=BLUE, label="20 high-demand days", zorder=2)
    top.set_ylabel("Peak MAE (MWh)")
    top.set_ylim(0, 5200)
    top.yaxis.set_major_formatter(THOUSANDS)
    tidy(top)
    top.legend(frameon=False, ncol=2, loc="lower center", bbox_to_anchor=(.5, 1.0),
               columnspacing=.9, handlelength=1.0, handletextpad=.4,
               borderaxespad=.12)
    top.set_title("A  Peak magnitude error", loc="left", fontweight="bold",
                  pad=15.5)

    bottom = axes[1]
    bottom.bar(list(x), [high.loc[m, "peak_bias"] for m in ORDER], width * 1.25,
               color=BLUE, zorder=2)
    bottom.axhline(0, color=RULE, lw=.7, zorder=3)
    forest_bias = high.loc["Random forest", "peak_bias"]
    # U+2212, matching the axis ticks and the article's own tables.
    bottom.annotate(f"{forest_bias:,.0f}".replace("-", "−"), (2, forest_bias),
                    textcoords="offset points", xytext=(0, -8.5), ha="center",
                    fontsize=6.8, color=INK)
    bottom.set_ylabel("High-demand\npeak bias (MWh)")
    bottom.set_ylim(-5200, 0)
    bottom.yaxis.set_major_formatter(THOUSANDS)
    tidy(bottom)
    bottom.set_title("B  Signed peak bias", loc="left", fontweight="bold", pad=3)
    bottom.set_xticks(list(x), [SHORT[m] for m in ORDER])

    return save(fig, "peak_error_high_demand_days")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    chart_model_error_gap()
    chart_seasonal_mae()
    chart_validation_configs()
    chart_peak_high_demand()


if __name__ == "__main__":
    main()
