"""Figures for the nine-idea study. Reads results/ideas and writes PNG files."""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "ideas"
FIG = OUT / "figures"
FIG.mkdir(parents=True, exist_ok=True)

NAVY = "#1B3A4B"
TEAL = "#1F6F8B"
CORAL = "#C65B4A"
GOLD = "#C4922A"
GREEN = "#2F6F4E"
PLUM = "#6B4C7A"
SLATE = "#8B97A0"
INK = "#243038"
PAPER = "#FFFdf8"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 11,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.edgecolor": NAVY,
    "axes.labelcolor": NAVY,
    "xtick.color": NAVY,
    "ytick.color": NAVY,
    "text.color": INK,
    "axes.titlesize": 14,
    "axes.titleweight": "medium",
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "axes.grid": False,
    "legend.frameon": False,
})

runs = pd.read_csv(OUT / "runs.csv")
curves = pd.read_csv(OUT / "curves.csv")
effects = pd.read_csv(OUT / "paired-effects.csv")
SEEDS = list(range(101, 111))


def mean_curve(arm):
    part = curves[curves.arm == arm]
    g = part.groupby("minute").secondary
    return g.mean(), g.quantile(0.1), g.quantile(0.9)


def save(fig, name):
    fig.savefig(FIG / name, dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(name)


# 1. Timing spaghetti + mean
fig, ax = plt.subplots(figsize=(10.6, 5.6))
series = [
    ("baseline", "No cap", SLATE, 1.6),
    ("cap_day3", "Cap from day 3", GOLD, 2.2),
    ("cap_day2", "Cap from day 2", TEAL, 2.2),
    ("cap_both", "Cap from the first hour", CORAL, 2.4),
]
for arm, label, color, lw in series:
    for seed in SEEDS:
        s = curves[(curves.arm == arm) & (curves.seed == seed)]
        ax.plot(s.minute / 1440, s.secondary, color=color, alpha=0.12, lw=1)
    m, lo, hi = mean_curve(arm)
    ax.plot(m.index / 1440, m.values, color=color, lw=lw, label=label)
ax.set_xlabel("Simulated day")
ax.set_ylabel("Secondary infections")
ax.set_title("Waiting two days gives the outbreak most of its size")
ax.legend(loc="upper left")
ax.set_xlim(0, 4)
ax.set_ylim(0, 60)
fig.text(0.01, -0.02, "Thin lines are the ten seeds. Bold lines are the mean. Simplified 24-hour disease clock.", color=SLATE, fontsize=9)
save(fig, "timing.png")

# 2. Destination slope
fig, ax = plt.subplots(figsize=(8.8, 5.8))
order = ["cap_home", "cap_switch", "cap_defer"]
labels = ["Stay home", "Switch to\nthe large hall", "Come back\nlater"]
colors = [TEAL, PLUM, CORAL]
for seed in SEEDS:
    ys = [runs[(runs.arm == a) & (runs.seed == seed)].secondary.iloc[0] for a in order]
    ax.plot([0, 1, 2], ys, color=SLATE, alpha=0.45, lw=1)
    ax.scatter([0, 1, 2], ys, s=22, color=SLATE, zorder=3)
for i, arm in enumerate(order):
    m = runs[runs.arm == arm].secondary.mean()
    ax.scatter([i], [m], s=90, color=colors[i], zorder=4)
    ax.annotate(f"{m:.1f}", (i, m), textcoords="offset points", xytext=(10, 6), color=colors[i], fontsize=12)
ax.set_xticks([0, 1, 2], labels)
ax.set_ylabel("Secondary infections")
ax.set_title("Where a turned-away person goes")
ax.set_ylim(0, 58)
fig.text(0.01, -0.02, "Each gray line is one seed. Dots are the ten-seed mean. The large hall is not capped.", color=SLATE, fontsize=9)
save(fig, "destination.png")

# 3. Home vs hall scatter
fig, ax = plt.subplots(figsize=(8.4, 6.0))
palette = {"cap_home": TEAL, "cap_switch": PLUM, "cap_defer": CORAL, "baseline": SLATE}
names = {"cap_home": "Stay home", "cap_switch": "Switch halls", "cap_defer": "Come back later", "baseline": "No cap"}
for arm, color in palette.items():
    p = runs[runs.arm == arm]
    ax.scatter(p.home, p.poi, s=46, color=color, label=names[arm], zorder=3)
    if len(p) > 2 and p.home.std() > 0:
        coef = np.polyfit(p.home, p.poi, 1)
        xs = np.linspace(p.home.min(), p.home.max(), 20)
        ax.plot(xs, np.polyval(coef, xs), color=color, lw=1, alpha=0.7)
ax.set_xlabel("Infections acquired at home")
ax.set_ylabel("Infections acquired in a hall")
ax.set_title("Coming back later stays in the no-cap cloud")
ax.legend(loc="upper left")
sub = runs[runs.arm.isin(palette)]
r = np.corrcoef(sub.home, sub.poi)[0, 1]
ax.text(0.98, 0.04, f"Pearson r = {r:.2f} across 40 pairs\nMost of that is the gap between the two clouds", transform=ax.transAxes, ha="right", va="bottom", color=SLATE, fontsize=10)
save(fig, "home_hall.png")

# 4. Efficiency scatter — hours removed vs infections avoided
# close: engine sends the small hall home, so venue hours left are the large hall's 704.
effective_removed = {
    "cap_both": 768, "uniform": 768, "curfew": 960, "close": 704,
    "cap_day2": 576, "cap_day3": 384, "cap_home": 384,
    "split": 0, "vent": 0, "vax": 0, "cap_switch": 0, "cap_defer": 0,
}
pretty = {
    "cap_both": "Cap both halls", "uniform": "Uniform cut", "curfew": "Peak curfew",
    "close": "Close small hall", "cap_day2": "Cap from day 2", "cap_day3": "Cap from day 3",
    "cap_home": "Cap small hall, stay home", "split": "Split the peak", "vent": "Ventilate small hall",
    "vax": "Vaccinate half", "cap_switch": "Switch halls", "cap_defer": "Come back later",
}
color_of = {
    "cap_both": CORAL, "uniform": GOLD, "curfew": TEAL, "close": NAVY,
    "cap_day2": "#7BA3B0", "cap_day3": "#C5D0D4", "cap_home": GREEN,
    "split": PLUM, "vent": "#3E8E7E", "vax": "#D4A017", "cap_switch": "#8E6C88", "cap_defer": "#E09A84",
}
fig, ax = plt.subplots(figsize=(11.4, 6.2))
xs, ys = [], []
base = runs[runs.arm == "baseline"].set_index("seed").secondary
for arm, removed in effective_removed.items():
    part = runs[runs.arm == arm].set_index("seed")
    avoided = base - part.secondary
    jitter = (hash(arm) % 17) - 8
    ax.scatter(np.full(len(avoided), removed) + jitter, avoided, s=36, color=color_of[arm], alpha=0.9, zorder=3, label=pretty[arm])
    xs.extend([removed] * len(avoided))
    ys.extend(avoided.tolist())
coef = np.polyfit(xs, ys, 1)
grid = np.linspace(0, 1000, 50)
ax.plot(grid, np.polyval(coef, grid), color=NAVY, lw=1, ls="--")
r = np.corrcoef(xs, ys)[0, 1]
ax.set_xlabel("Venue person-hours removed, relative to the full schedule")
ax.set_ylabel("Secondary infections avoided versus no policy")
ax.set_title("Removing hours is only part of the effect")
ax.text(0.02, 0.95, f"Pearson r = {r:.2f} across 120 seed-policy pairs", transform=ax.transAxes, va="top", color=SLATE, fontsize=10)
ax.legend(loc="center left", bbox_to_anchor=(1.01, 0.5), fontsize=8, frameon=False)
ax.axhline(0, color=SLATE, lw=0.6)
save(fig, "efficiency.png")

# 5. Spearman heatmap across seeds
heat_arms = ["baseline", "cap_defer", "cap_day3", "vax", "split", "uniform", "cap_day2", "cap_home", "vent", "cap_both", "curfew", "close"]
heat_labels = ["No cap", "Come back later", "Cap day 3", "Vaccinate half", "Split peak", "Uniform cut", "Cap day 2", "Stay home", "Ventilate", "Cap both", "Curfew", "Close hall"]
mat = pd.DataFrame({a: runs[runs.arm == a].set_index("seed").secondary for a in heat_arms})
corr = mat.corr(method="spearman")
fig, ax = plt.subplots(figsize=(8.6, 7.2))
im = ax.imshow(corr.values, cmap="RdBu_r", vmin=-1, vmax=1)
ax.set_xticks(range(len(heat_labels)), heat_labels, rotation=45, ha="right")
ax.set_yticks(range(len(heat_labels)), heat_labels)
for i in range(len(heat_arms)):
    for j in range(len(heat_arms)):
        ax.text(j, i, f"{corr.values[i, j]:.2f}", ha="center", va="center", fontsize=7.5, color=NAVY if abs(corr.values[i, j]) < 0.65 else "white")
ax.set_title("Do the same seeds stay dangerous?")
fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04).set_label("Spearman correlation across the ten seeds")
save(fig, "spearman.png")

# 6. Cleveland dots — infections avoided vs baseline
wanted = [
    ("close", "Close the small hall"),
    ("cap_both", "Cap both halls from hour 0"),
    ("curfew", "Empty the peak hours"),
    ("vent", "Give the small hall the large hall's air"),
    ("cap_home", "Cap the small hall, stay home"),
    ("cap_switch", "Cap the small hall, switch halls"),
    ("uniform", "Uniform cut, matched hours"),
    ("cap_day2", "Wait until day 2 to cap"),
    ("split", "Split the peak, keep every visit"),
    ("vax", "Vaccinate 41 of 80 people"),
    ("cap_day3", "Wait until day 3 to cap"),
    ("cap_defer", "Come back later the same day"),
]
fig, ax = plt.subplots(figsize=(10.2, 6.4))
for i, (arm, label) in enumerate(wanted):
    row = effects[(effects.comparison == f"baseline_minus_{arm}") & (effects.metric == "secondary")].iloc[0]
    ax.plot([row.ci_low, row.ci_high], [i, i], color=TEAL, lw=2)
    ax.scatter([row.mean_avoided], [i], s=42, color=CORAL, zorder=3)
ax.axvline(0, color=SLATE, lw=0.7)
ax.set_yticks(range(len(wanted)), [w[1] for w in wanted])
ax.set_xlabel("Secondary infections avoided versus no policy")
ax.set_title("Ten policies, one comparison")
ax.invert_yaxis()
fig.text(0.01, -0.02, "Dot is the ten-seed mean. Line is the 95% bootstrap interval of that mean.", color=SLATE, fontsize=9)
save(fig, "levers.png")

# 7. Skip slopes + dwell swarm
fig, axes = plt.subplots(1, 2, figsize=(11.2, 5.6))
ax = axes[0]
for seed in SEEDS:
    a = runs[(runs.arm == "both_full") & (runs.seed == seed)].iloc[0]
    b = runs[(runs.arm == "one_skips") & (runs.seed == seed)].iloc[0]
    ax.plot([0, 1], [a.sparse_secondary, b.sparse_secondary], color=TEAL, alpha=0.55, lw=1.2)
    ax.plot([0, 1], [a.dense_secondary, b.dense_secondary], color=CORAL, alpha=0.35, lw=1)
ax.scatter([0, 1], [runs[runs.arm == "both_full"].sparse_secondary.mean(), runs[runs.arm == "one_skips"].sparse_secondary.mean()], s=70, color=TEAL, zorder=3)
ax.scatter([0, 1], [runs[runs.arm == "both_full"].dense_secondary.mean(), runs[runs.arm == "one_skips"].dense_secondary.mean()], s=70, color=CORAL, zorder=3)
ax.set_xticks([0, 1], ["Both groups\nmust attend", "One group\nmay skip peaks"])
ax.set_ylabel("Secondary infections in the group")
ax.set_title("The group that can skip is the one that drops")
ax.set_ylim(0, 42)
ax.legend(handles=[
    Line2D([0], [0], color=CORAL, lw=2, label="Must-attend group"),
    Line2D([0], [0], color=TEAL, lw=2, label="Can-skip group"),
], loc="center right")

ax = axes[1]
rng = np.random.default_rng(3)
for i, (arm, color, label) in enumerate([("long", CORAL, "Eight-hour stay"), ("short", TEAL, "One-hour visit")]):
    y = runs[runs.arm == arm].attack.to_numpy()
    x = i + rng.uniform(-0.08, 0.08, size=len(y))
    ax.scatter(x, y, s=42, color=color, label=label, zorder=3)
    ax.hlines(y.mean(), i - 0.18, i + 0.18, color=NAVY, lw=2)
ax.set_xticks([0, 1], ["Same 16 people\nfor 8 hours", "A new 16 people\neach hour"])
ax.set_ylabel("Attack rate")
ax.set_title("Same room, same crowd, different dwell")
ax.set_ylim(-0.05, 1.05)
ax.legend(loc="upper right")
fig.tight_layout()
save(fig, "skip_dwell.png")

# 8. External paired
fig, ax = plt.subplots(figsize=(8.2, 5.6))
pairs = [(0, "baseline", "ext_base", "No cap"), (1, "cap_both", "ext_cap", "20% cap")]
for x, closed, opened, name in pairs:
    for seed in SEEDS:
        a = runs[(runs.arm == closed) & (runs.seed == seed)].secondary.iloc[0]
        b = runs[(runs.arm == opened) & (runs.seed == seed)].secondary.iloc[0]
        ax.plot([x, x + 0.35], [a, b], color=SLATE, alpha=0.4, lw=1)
    ax.scatter([x], [runs[runs.arm == closed].secondary.mean()], s=80, color=TEAL, zorder=3)
    ax.scatter([x + 0.35], [runs[runs.arm == opened].secondary.mean()], s=80, color=CORAL, zorder=3)
    ax.text(x + 0.17, -4, name, ha="center", color=NAVY)
ax.set_xlim(-0.25, 1.7)
ax.set_xticks([])
ax.set_ylabel("Secondary infections")
ax.set_title("Outside visitors raise the total. They do not erase the cap.")
ax.legend(handles=[
    Line2D([0], [0], marker="o", color="none", markerfacecolor=TEAL, markersize=8, label="Closed world"),
    Line2D([0], [0], marker="o", color="none", markerfacecolor=CORAL, markersize=8, label="5% of outside visitors infectious"),
], loc="upper right")
ax.set_ylim(-8, 62)
fig.text(0.01, -0.02, "Catchment f_j = 0.5, so one outside visitor is assumed per inside visitor. Prevalence 0.05 is an assumption, not a fit.", color=SLATE, fontsize=9)
save(fig, "external.png")

print("figures in", FIG)
