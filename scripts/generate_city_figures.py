"""Generate 14 publication-grade figures for the City-Scale Upscaling Study.

Follows the exact visual language of the Delineo deep-dive series:
  - White canvas, subtle warm gridlines (#E6E1D8), no top/right spines
  - Navy (#1B3A4B), Cap Teal (#1F6F8B), Uniform Terracotta (#C65B4A),
    Sage (#8FB8B0), Gold (#D9A82E), Slate (#5C6B73), Sand (#D8CFC0)
  - High-DPI (220 dpi), crisp typography, zero overlapping labels.
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results" / "city-scale"
FIG = RES / "figures"
FIG.mkdir(parents=True, exist_ok=True)

NAVY = "#1B3A4B"
INK = "#243038"
SLATE = "#6E7B85"
GRID = "#E6E1D8"
BASE = "#5C6B73"
CAP = "#1F6F8B"
CAP_L = "#7FB3C4"
UNI = "#C65B4A"
UNI_L = "#E3A196"
LOCK = "#A33B2E"
GOLD = "#D9A82E"
SAGE = "#6FA39A"
HOME_C = "#D6CEC0"
PURPLE = "#5B5F97"
TEAL_D = "#145369"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 11.5,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.edgecolor": NAVY,
    "axes.labelcolor": NAVY,
    "axes.linewidth": 0.85,
    "xtick.color": NAVY,
    "ytick.color": NAVY,
    "text.color": INK,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "legend.frameon": False,
})


def save(fig, name: str) -> None:
    fig.savefig(FIG / name, dpi=220, facecolor="white", bbox_inches="tight", pad_inches=0.18)
    plt.close(fig)
    print(f"  saved {name}", flush=True)


def grid_y(ax):
    ax.yaxis.grid(True, color=GRID, lw=0.8)
    ax.set_axisbelow(True)


def grid_x(ax):
    ax.xaxis.grid(True, color=GRID, lw=0.8)
    ax.set_axisbelow(True)


def load_all():
    return {
        "runs": pd.read_csv(RES / "runs.csv"),
        "daily": pd.read_csv(RES / "daily.csv"),
        "arm": pd.read_csv(RES / "arm_summary.csv"),
        "paired": pd.read_csv(RES / "paired_comparisons.csv"),
        "mob": pd.read_csv(RES / "mobility_diagnostics_z74.csv"),
        "cat": pd.read_csv(RES / "category_summary_z74.csv"),
        "demo": pd.read_csv(RES / "demographics_summary_z74.csv"),
        "cbg": pd.read_csv(RES / "cbg_rates_z74.csv"),
        "eq": pd.read_csv(RES / "cbg_equity_z74.csv"),
        "poi74": pd.read_csv(RES / "poi_incidence_z74.csv"),
        "poi71": pd.read_csv(RES / "poi_incidence_z71.csv"),
        "poi68": pd.read_csv(RES / "poi_incidence_z68.csv"),
        "summary": json.loads((RES / "analysis_summary.json").read_text(encoding="utf-8")),
    }


def get_pair(d, label):
    r = d["paired"][d["paired"]["label"] == label]
    assert len(r) == 1, f"Missing pair {label}"
    return r.iloc[0]


def get_arm(d, zid, arm):
    r = d["arm"][(d["arm"]["zone_id"] == zid) & (d["arm"]["arm"] == arm)]
    assert len(r) == 1, f"Missing arm Z{zid} {arm}"
    return r.iloc[0]


# ------------------------------------------------------------ Fig 1: Scale & Anatomy
def fig01_scale_anatomy(d):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.9), gridspec_kw={"width_ratios": [1.05, 1.15]})

    # Left: log-scale upscaling bar chart (People & POIs)
    geos = ["Last Week\n(Two-Hall Toy)", "Barnsdall Core\n(Zone 71, OK)", "Barnsdall–Tulsa\n(Zone 74, OK)", "Brooklyn / Balt.\n(Zone 68, MD)"]
    pops = [80, 8773, 42899, 111993]
    pois = [2, 692, 3374, 13765]
    x = np.arange(len(geos))
    w = 0.36
    b1 = ax1.bar(x - w / 2, pops, w, color=NAVY, label="Residents")
    b2 = ax1.bar(x + w / 2, pois, w, color=CAP, label="Points of Interest (POIs)")
    ax1.set_yscale("log")
    ax1.set_ylim(1, 450000)
    ax1.set_xticks(x)
    ax1.set_xticklabels(geos, fontsize=9.8)
    ax1.set_ylabel("Count (log scale)")
    ax1.set_title("A. 1,400× scale-up from synthetic halls to real cities", loc="left", fontsize=12, fontweight="bold", color=NAVY, pad=10)
    grid_y(ax1)
    for bar, v in zip(b1, pops):
        ax1.text(bar.get_x() + bar.get_width() / 2, v * 1.22, f"{v:,}", ha="center", va="bottom", fontsize=8.8, fontweight="bold", color=NAVY)
    for bar, v in zip(b2, pois):
        ax1.text(bar.get_x() + bar.get_width() / 2, v * 1.22, f"{v:,}", ha="center", va="bottom", fontsize=8.8, fontweight="bold", color=CAP)
    ax1.legend(loc="upper left", fontsize=10)

    # Right: Zone 74 real dwell minutes across top 8 high-volume categories
    cat = d["cat"].copy()
    top_vol = cat.sort_values("dwell_poi_hours", ascending=False).head(8).sort_values("mean_dwell_min", ascending=True)
    short_names = {
        "Elementary and Secondary Schools": "K–12 Schools (24)",
        "Offices of Other Health Practitioners": "Other Health Offices (127)",
        "General Medical and Surgical Hospitals": "Hospitals (36)",
        "Offices of Physicians": "Physician Offices (534)",
        "Support Activities for Air Transportation": "Air Transport / Airport (10)",
        "Restaurants and Other Eating Places": "Restaurants & Eating (302)",
        "Health and Personal Care Stores": "Pharmacies / Care Stores (79)",
        "Lessors of Real Estate": "Retail Plazas / Malls (17)",
        "General Merchandise Stores, including Warehouse Clubs and Supercenters": "Supercenters / Walmart (29)",
    }
    labels = [short_names.get(c, c[:28]) for c in top_vol["top_category"]]
    mins_vals = top_vol["mean_dwell_min"].values
    colors = [UNI if "Schools" in l else (CAP if m >= 47 else SAGE) for l, m in zip(labels, mins_vals)]
    y = np.arange(len(labels))
    ax2.barh(y, mins_vals, color=colors, height=0.62)
    ax2.axvline(60.0, color=SLATE, ls="--", lw=1.1, label="Legacy full-hour assumption (60 min)")
    ax2.axvline(48.0, color=GOLD, ls=":", lw=1.5, label="Zone 74 overall mean (48.0 min)")
    ax2.set_yticks(y)
    ax2.set_yticklabels(labels, fontsize=9.8)
    ax2.set_xlim(0, 68)
    ax2.set_xlabel("Mean realized minutes per listed POI-hour (MINS section)")
    ax2.set_title("B. Fractional dwell heterogeneity in Zone 74 (new simulator)", loc="left", fontsize=12, fontweight="bold", color=NAVY, pad=10)
    grid_x(ax2)
    for yi, m in zip(y, mins_vals):
        ax2.text(m + 0.9, yi, f"{m:.1f} min", va="center", fontsize=9.2, color=INK, fontweight="bold" if m > 55 else "normal")
    ax2.legend(loc="upper center", bbox_to_anchor=(0.48, -0.16), ncol=2, fontsize=8.8, frameon=False)

    fig.tight_layout(w_pad=2.2)
    save(fig, "fig01_scale_anatomy.png")


# ------------------------------------------------------------ Fig 2: Full Pareto Frontier
def fig02_pareto_frontier(d):
    fig, ax = plt.subplots(figsize=(11.4, 5.8))

    # Build frontier curves (x = % dwell-hours retained, y = day30 mean secondary)
    cap_levels = [100, 80, 60, 50, 40, 30, 20, 10]
    cap_x, cap_y, cap_sd = [], [], []
    lock_x, lock_y, lock_sd = [], [], []
    for lv in cap_levels:
        if lv == 100:
            r = get_arm(d, 74, "baseline")
            cap_x.append(100.0); cap_y.append(r["day30_mean"]); cap_sd.append(r["day30_sd"])
            lock_x.append(100.0); lock_y.append(r["day30_mean"]); lock_sd.append(r["day30_sd"])
        else:
            rc = get_arm(d, 74, f"cap{lv}_native")
            rl = get_arm(d, 74, f"lock{lv}")
            cap_x.append(100.0 - rc["dwell_pct_removed"]); cap_y.append(rc["day30_mean"]); cap_sd.append(rc["day30_sd"])
            lock_x.append(100.0 - rl["dwell_pct_removed"]); lock_y.append(rl["day30_mean"]); lock_sd.append(rl["day30_sd"])

    # Hourly uniform points (60, 40, 20)
    uh_x, uh_y = [], []
    for lv in [60, 40, 20]:
        ru = get_arm(d, 74, f"uniform{lv}_hourly")
        uh_x.append(100.0 - ru["dwell_pct_removed"]); uh_y.append(ru["day30_mean"])

    # Plot curves
    ax.plot(lock_x, lock_y, "-s", color=UNI, lw=2.3, ms=6.5, label="Uniform trip lockdown (engine native)", zorder=3)
    ax.fill_between(lock_x, np.array(lock_y) - np.array(lock_sd), np.array(lock_y) + np.array(lock_sd), color=UNI_L, alpha=0.18, zorder=1)

    ax.plot(uh_x, uh_y, "--^", color="#D97B59", lw=1.8, ms=7, label="Uniform hourly thinning (frame-matched)", zorder=3)

    ax.plot(cap_x, cap_y, "-o", color=CAP, lw=2.6, ms=7, label="Citywide occupancy cap (engine incumbent-first)", zorder=4)
    ax.fill_between(cap_x, np.array(cap_y) - np.array(cap_sd), np.array(cap_y) + np.array(cap_sd), color=CAP_L, alpha=0.22, zorder=2)

    # Annotate cap levels cleanly along cap curve (above/left so targeted region below is spotless)
    offsets = {80: (-3.2, 22), 60: (-3.6, 22), 50: (-2.8, 22), 40: (-3.0, 22), 30: (-2.5, 22), 20: (-1.2, 26), 10: (0.2, 32)}
    for lv, cx, cy in zip(cap_levels[1:], cap_x[1:], cap_y[1:]):
        dx, dy = offsets[lv]
        ax.annotate(f"{lv}%", (cx, cy), xytext=(cx + dx, cy + dy), fontsize=8.6, color=TEAL_D, fontweight="bold", ha="center")

    # Household residual floor band
    ax.axhspan(105, 130, color=HOME_C, alpha=0.45, zorder=0)
    ax.text(23.0, 113, "Household residual floor (~114 home cases)", fontsize=9.0, color="#6B5E4F", style="italic")

    # Overlay Creative Targeted & Non-Mobility Policies with zero overlap!
    targeted_pts = [
        ("selfiso50", "50% Self-Iso\n(0.1% loss · 577)", "#8C6BB1", "*", (108.5, 625)),
        ("mask50", "50% Masking\n(0% loss · 386)", PURPLE, "*", (108.5, 455)),
        ("close_schools", "Close Schools\n(24 POIs · 370)", GOLD, "D", (108.5, 310)),
        ("cap20_top1pct", "Cap Top-1%\n(33 POIs · 318)", "#2E8B57", "P", (108.5, 190)),
        ("top1_cap20_selfiso50", "Top-1% + Self-Iso\n(10.8% loss · 218)", "#0B5345", "D", (94.0, 56)),
        ("cap20_top5pct", "Cap Top-5%\n(168 POIs · 243)", "#1E7145", "P", (70.5, 172)),
        ("top5_cap20_selfiso50", "Top-5% + Self-Iso\n(21.3% loss · 187)", "#0E6251", "D", (68.5, 56)),
    ]
    for arm, lbl, col, mk, (tx_lbl, ty_lbl) in targeted_pts:
        rt = get_arm(d, 74, arm)
        tx = 100.0 - rt["dwell_pct_removed"]
        ty = rt["day30_mean"]
        ms = 12 if mk == "*" else 9
        ax.scatter([tx], [ty], color=col, marker=mk, s=ms**2, edgecolor="white", linewidth=0.9, zorder=6)
        ax.annotate(
            lbl, (tx, ty), xytext=(tx_lbl, ty_lbl),
            fontsize=8.4, color=col, fontweight="bold", ha="center", va="center",
            arrowprops=dict(arrowstyle="-", color=col, lw=0.85, alpha=0.75),
            bbox=dict(boxstyle="round,pad=0.22", facecolor="white", edgecolor="none", alpha=0.88),
            zorder=7,
        )

    # Baseline label
    r0 = get_arm(d, 74, "baseline")
    ax.annotate(f"Baseline\n({r0['day30_mean']:.0f})", (100.0, r0["day30_mean"]), xytext=(95.5, r0["day30_mean"] + 58),
                fontsize=9.5, fontweight="bold", color=NAVY, ha="center",
                arrowprops=dict(arrowstyle="-", color=NAVY, lw=0.8))

    ax.set_xlim(21, 117.5)
    ax.set_ylim(0, 1260)
    ax.set_xlabel("Citywide POI dwell-hours retained (% of baseline)", fontsize=11.5)
    ax.set_ylabel("Mean secondary infections by day 30 (Zone 74)")
    ax.set_title("City-scale Pareto frontier: occupancy caps beat uniform cuts, and targeted/hybrid policies dominate both",
                 loc="left", fontsize=12.2, fontweight="bold", color=NAVY, pad=12)
    grid_y(ax)
    grid_x(ax)
    ax.legend(loc="upper left", fontsize=9.8, facecolor="white", framealpha=0.95, frameon=True, edgecolor=GRID)
    save(fig, "fig02_pareto_frontier.png")


# ------------------------------------------------------------ Fig 3: Mechanism Decomposition
def fig03_mechanism_decomposition(d):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.9), gridspec_kw={"width_ratios": [1.05, 1.15]})

    # Left: Paired seed slope plot for PRIMARY 40% Cap vs Lockdown 40% (n=30)
    runs = d["runs"]
    z74 = runs[runs["zone_id"] == 74]
    l40 = z74[z74["arm"] == "lock40"].set_index("seed")["day30_sec"]
    u40 = z74[z74["arm"] == "uniform40_hourly"].set_index("seed")["day30_sec"]
    c40 = z74[z74["arm"] == "cap40_native"].set_index("seed")["day30_sec"]
    seeds = sorted(set(l40.index) & set(u40.index) & set(c40.index))

    rng = np.random.default_rng(7)
    j0 = rng.uniform(-0.07, 0.07, len(seeds))
    j1 = rng.uniform(-0.07, 0.07, len(seeds))
    j2 = rng.uniform(-0.07, 0.07, len(seeds))
    for i, s in enumerate(seeds):
        ax1.plot([0 + j0[i], 1 + j1[i], 2 + j2[i]], [l40[s], u40[s], c40[s]], color=SLATE, alpha=0.25, lw=0.8)
    ax1.scatter(0 + j0, [l40[s] for s in seeds], color=UNI, s=26, zorder=4)
    ax1.scatter(1 + j1, [u40[s] for s in seeds], color="#D97B59", s=26, zorder=4)
    ax1.scatter(2 + j2, [c40[s] for s in seeds], color=CAP, s=26, zorder=4)
    for xi, vals, col in [(0, l40.values, UNI), (1, u40.values, "#D97B59"), (2, c40.values, CAP)]:
        m = vals.mean()
        ax1.plot([xi - 0.18, xi + 0.18], [m, m], color=NAVY, lw=2.5, zorder=5)
        ax1.text(xi + 0.22, m, f"{m:.1f}", ha="left", va="center", fontsize=9.8, fontweight="bold", color=col,
                 bbox=dict(boxstyle="round,pad=0.18", facecolor="white", edgecolor=GRID, alpha=0.95), zorder=6)

    ax1.set_xticks([0, 1, 2])
    ax1.set_xlim(-0.35, 2.58)
    ax1.set_xticklabels(["Trip Lockdown\n(34.9% cut)", "Hourly Uniform\n(34.9% cut)", "40% Peak Cap\n(34.9% cut)"], fontsize=10)
    ax1.set_ylabel("Secondary infections by day 30")
    ax1.set_ylim(160, 560)
    ax1.set_title("A. Paired-seed trajectories at 34.9% mobility cut (n=30)", loc="left", fontsize=11.5, fontweight="bold", color=NAVY, pad=10)
    grid_y(ax1)
    ax1.text(0.03, 0.94, "Cap beats Lockdown: 29/30 seeds (−30.6%)\nCap beats Hourly Uniform: 23/30 seeds (−14.4%)",
             transform=ax1.transAxes, va="top", fontsize=9.2, color=NAVY,
             bbox=dict(boxstyle="round,pad=0.35", facecolor="#F7F5F0", edgecolor=GRID))

    # Right: Stacked decomposition of (Lockdown - Cap) into Temporal Peak vs Spatial Crowding
    levels = [60, 40, 20]
    temp_vals, spat_vals, ci_lo, ci_hi, totals = [], [], [], [], []
    for lv in levels:
        p_tot = get_pair(d, f"z74_lock{lv}_minus_cap{lv}")
        p_tmp = get_pair(d, f"z74_lock{lv}_minus_unif{lv}")
        p_spt = get_pair(d, f"z74_unif{lv}_minus_cap{lv}")
        temp_vals.append(p_tmp["mean_diff"])
        spat_vals.append(p_spt["mean_diff"])
        totals.append(p_tot["mean_diff"])
        ci_lo.append(p_tot["mean_diff"] - p_tot["ci95_low"])
        ci_hi.append(p_tot["ci95_high"] - p_tot["mean_diff"])

    x = np.arange(len(levels))
    ax2.bar(x, temp_vals, 0.52, color="#E09F7D", label="Temporal peak-clipping (Lockdown − Hourly Uniform)")
    ax2.bar(x, spat_vals, 0.52, bottom=temp_vals, color=CAP, label="Spatial crowding-clipping (Hourly Uniform − Cap)")
    ax2.errorbar(x, totals, yerr=[ci_lo, ci_hi], fmt="none", ecolor=NAVY, elinewidth=1.6, capsize=5, zorder=5)
    for i, (tv, sv, tot) in enumerate(zip(temp_vals, spat_vals, totals)):
        ax2.text(i, tot + ci_hi[i] + 6, f"+{tot:.1f}\n({sv/tot*100:.0f}% spatial)", ha="center", va="bottom", fontsize=9.5, fontweight="bold", color=NAVY)
        if tv > 20:
            ax2.text(i, tv / 2, f"+{tv:.1f}", ha="center", va="center", fontsize=9, color=INK, fontweight="bold")
        if sv > 18:
            ax2.text(i, tv + sv / 2, f"+{sv:.1f}", ha="center", va="center", fontsize=9, color="white", fontweight="bold")

    ax2.set_xticks(x)
    ax2.set_xticklabels(["60% Cap\n(16.3% cut)", "40% Cap\n(34.9% cut)", "20% Cap\n(60.5% cut)"], fontsize=10)
    ax2.set_ylabel("Extra infections prevented vs matched lockdown")
    ax2.set_ylim(0, 275)
    ax2.set_title("B. Mechanism split: temporal peaking vs venue crowding", loc="left", fontsize=11.5, fontweight="bold", color=NAVY, pad=10)
    grid_y(ax2)
    ax2.legend(loc="upper right", fontsize=9.2)

    fig.tight_layout(w_pad=2.0)
    save(fig, "fig03_mechanism_decomposition.png")


# ------------------------------------------------------------ Fig 4: 30-Day Epidemic Curves
def fig04_epidemic_curves(d):
    daily = d["daily"]
    z74 = daily[daily["zone_id"] == 74]

    curves = [
        ("baseline", "Baseline (no cap)", BASE, "-"),
        ("lock40", "Lockdown 40% (34.9% cut)", UNI, "--"),
        ("uniform40_hourly", "Hourly Uniform 40% (34.9% cut)", "#D97B59", ":"),
        ("cap40_native", "Native 40% Cap (34.9% cut)", CAP, "-"),
        ("top5_cap20_selfiso50", "Top-5% Cap + 50% Self-Iso (22.9% cut)", "#0E6251", "-."),
        ("cap20_native", "Native 20% Cap (60.5% cut)", TEAL_D, "-"),
    ]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.9))
    for arm, lbl, col, ls in curves:
        g = z74[z74["arm"] == arm].groupby("day")
        days = g["secondary"].mean().index.values
        m_sec = g["secondary"].mean().values
        q025 = g["secondary"].quantile(0.025).values
        q975 = g["secondary"].quantile(0.975).values
        ax1.plot(days, m_sec, ls=ls, color=col, lw=2.2, label=lbl)
        if arm in ("baseline", "lock40", "cap40_native", "cap20_native"):
            ax1.fill_between(days, q025, q975, color=col, alpha=0.12)

        m_inf = g["infectious"].mean().values
        ax2.plot(days, m_inf, ls=ls, color=col, lw=2.2, label=lbl)

    ax1.set_xlabel("Simulation day")
    ax1.set_ylabel("Cumulative secondary infections")
    ax1.set_title("A. Cumulative secondary infections (mean & 95% run band)", loc="left", fontsize=11.3, fontweight="bold", color=NAVY, pad=10)
    ax1.set_xlim(1, 30)
    grid_y(ax1)
    ax1.legend(loc="upper left", fontsize=8.8, facecolor="white", framealpha=0.92, frameon=True, edgecolor=GRID)

    ax2.set_xlabel("Simulation day")
    ax2.set_ylabel("Currently infectious residents")
    ax2.set_title("B. Active shedding prevalence over 30 days", loc="left", fontsize=11.3, fontweight="bold", color=NAVY, pad=10)
    ax2.set_xlim(1, 30)
    grid_y(ax2)
    ax2.annotate("Baseline still accelerating\n(878 active at day 30)", (30, 398), xytext=(15.5, 340),
                 fontsize=9, color=BASE, fontweight="bold",
                 arrowprops=dict(arrowstyle="->", color=BASE, lw=1.0))
    ax2.annotate("Initial 50 seeds peak\naround days 8–12", (10, 138), xytext=(12, 185),
                 fontsize=8.8, color=NAVY,
                 arrowprops=dict(arrowstyle="->", color=NAVY, lw=0.9))

    fig.tight_layout(w_pad=2.0)
    save(fig, "fig04_epidemic_curves.png")


# ------------------------------------------------------------ Fig 5: Admission Rule Reversal!
def fig05_admission_reversal(d):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.4, 5.1), gridspec_kw={"width_ratios": [0.85, 1.35]})

    # Left: Last week's 2-hall toy world (from cap-deep-dive-methods.md)
    toy_labels = ["Fixed lowest-IDs\n(n=100)", "Daily lottery\n(n=100)", "Equal rotation\n(n=20)"]
    toy_d21 = [14.1, 9.5, 3.8]
    toy_lo21 = [13.3, 8.2, 1.4]
    toy_hi21 = [15.0, 10.8, 6.1]
    y1 = np.arange(len(toy_labels))[::-1]
    ax1.axvline(0, color=NAVY, lw=1.0)
    for yi, m, lo, hi, col in zip(y1, toy_d21, toy_lo21, toy_hi21, [CAP, "#4F8FA6", "#8FB0BC"]):
        ax1.errorbar(m, yi, xerr=[[m - lo], [hi - m]], fmt="o", color=col, ms=8.5, elinewidth=2.2, capsize=4)
        ax1.text(hi + 0.6, yi, f"+{m:.1f} ({lo:.1f}–{hi:.1f})", va="center", fontsize=9.2, color=INK, fontweight="bold")
    ax1.set_yticks(y1)
    ax1.set_yticklabels(toy_labels, fontsize=10)
    ax1.set_xlim(-2, 23.5)
    ax1.set_xlabel("Uniform − 20% Cap infections (day 21)")
    ax1.set_title("A. Last week: 2-hall toy world (N=80)\nFixed-ID inflated lead by sealing 80% of homes", loc="left", fontsize=10.8, fontweight="bold", color=NAVY, pad=10)
    grid_x(ax1)

    # Right: Real Zone 74 (N=42,899, 3,374 POIs) — 40% cap across ALL 5 admission rules!
    rules = [
        ("cap40_hourly_random", "Hourly random\n(max rotation)", CAP),
        ("cap40_daily_lottery", "Daily lottery\n(random priority)", "#2F86A6"),
        ("cap40_native", "Engine native\n(incumbent-first)", "#4E9BB5"),
        ("cap40_regulars_freq", "Habitual regulars\n(visit frequency)", "#70A8BC"),
        ("cap40_fixed_id", "Fixed lowest-IDs\n(CBG-ordered)", UNI),
    ]
    y2 = np.arange(len(rules))[::-1]
    ax2.axvline(0, color=NAVY, lw=1.0)
    for yi, (arm, lbl, col) in zip(y2, rules):
        pu = get_pair(d, f"z74_unif40_minus_{arm}")
        pl = get_pair(d, f"z74_lock40_minus_{arm}")
        # Plot vs Hourly Uniform (solid circle) and vs Trip Lockdown (open square)
        ax2.errorbar(pu["mean_diff"], yi + 0.13, xerr=[[pu["mean_diff"] - pu["ci95_low"]], [pu["ci95_high"] - pu["mean_diff"]]],
                     fmt="o", color=col, ms=8, elinewidth=2.0, capsize=3.5, label="vs Hourly Uniform" if yi == 4 else "")
        ax2.errorbar(pl["mean_diff"], yi - 0.13, xerr=[[pl["mean_diff"] - pl["ci95_low"]], [pl["ci95_high"] - pl["mean_diff"]]],
                     fmt="s", color=col, mfc="white", mew=1.8, ms=7.2, elinewidth=1.6, capsize=3.5, label="vs Trip Lockdown" if yi == 4 else "")
        ax2.text(pu["ci95_high"] + 3, yi + 0.13, f"+{pu['mean_diff']:.1f}", va="center", fontsize=8.8, color=col, fontweight="bold")
        ax2.text(pl["ci95_high"] + 3, yi - 0.13, f"+{pl['mean_diff']:.1f}", va="center", fontsize=8.8, color=SLATE)

    ax2.set_yticks(y2)
    ax2.set_yticklabels([r[1] for r in rules], fontsize=9.8)
    ax2.set_xlim(-18, 172)
    ax2.set_xlabel("Uniform − 40% Cap secondary infections (day 30, n=30 paired seeds)")
    ax2.set_title("B. Real city (Zone 74, N=42,899, 3,374 POIs): REVERSAL!\nFair rotation & incumbent-first beat Fixed-ID (+40.1 vs fixed)", loc="left", fontsize=10.8, fontweight="bold", color=NAVY, pad=10)
    grid_x(ax2)
    ax2.legend(loc="upper center", bbox_to_anchor=(0.50, -0.17), ncol=2, fontsize=9.2, frameon=False)

    fig.tight_layout(w_pad=2.0)
    save(fig, "fig05_admission_reversal.png")


# ------------------------------------------------------------ Fig 6: Why Fixed-ID Fails
def fig06_admission_diagnostics(d):
    mob = d["mob"].set_index("arm")
    cbg = d["cbg"]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.8))

    # Left: Per-resident dwell Gini across rules (40% and 20% caps)
    arms_order = [
        ("baseline", "Baseline"),
        ("uniform40_hourly", "Hourly Uniform 40%"),
        ("cap40_hourly_random", "Cap 40% Hourly Rand"),
        ("cap40_daily_lottery", "Cap 40% Daily Lottery"),
        ("cap40_native", "Cap 40% Native Incumb."),
        ("cap40_regulars_freq", "Cap 40% Regulars"),
        ("cap40_fixed_id", "Cap 40% Fixed-ID"),
        ("cap20_fixed_id", "Cap 20% Fixed-ID"),
    ]
    y = np.arange(len(arms_order))[::-1]
    ginis = [mob.loc[a, "gini_person_dwell"] for a, _ in arms_order]
    cols = [UNI if "fixed" in a else (BASE if a == "baseline" else ("#D97B59" if "uniform" in a else CAP)) for a, _ in arms_order]
    ax1.barh(y, ginis, color=cols, height=0.62)
    for yi, g in zip(y, ginis):
        ax1.text(g + 0.012, yi, f"{g:.3f}", va="center", fontsize=9.3, fontweight="bold" if g > 0.3 else "normal", color=INK)
    ax1.set_yticks(y)
    ax1.set_yticklabels([l for _, l in arms_order], fontsize=9.5)
    ax1.set_xlim(0, 0.59)
    ax1.set_xlabel("Gini coefficient of admitted POI dwell-hours across 42,899 residents")
    ax1.set_title("A. Visit-access inequality (100% of homes remain connected)", loc="left", fontsize=11.0, fontweight="bold", color=NAVY, pad=10)
    grid_x(ax1)
    ax1.text(0.35, 6.2, "All 42,899 residents &\n100% of households\nvisit POIs in every arm", fontsize=9, color=NAVY,
             bbox=dict(boxstyle="round,pad=0.35", facecolor="#F7F5F0", edgecolor=GRID))

    # Right: County-level attack rates under Cap40 Native vs Cap40 Fixed-ID (showing geographic distortion!)
    major = cbg[cbg["county_name"].isin(["Osage (Barnsdall)", "Rogers", "Tulsa (N. Metro)", "Washington (Bartlesville)"])]
    cty_order = ["Osage (Barnsdall)", "Rogers", "Tulsa (N. Metro)", "Washington (Bartlesville)"]
    r_nat, r_fix, r_hr = [], [], []
    for c in cty_order:
        g = major[major["county_name"] == c]
        pop = g["population"].sum()
        r_nat.append(g["mean_inf_cap40_native"].sum() / pop * 1000)
        r_fix.append(g["mean_inf_cap40_fixed_id"].sum() / pop * 1000)
        r_hr.append(g["mean_inf_cap40_hourly_random"].sum() / pop * 1000)
    xc = np.arange(len(cty_order))
    w = 0.26
    ax2.bar(xc - w, r_hr, w, color=SAGE, label="Cap 40% Hourly Random")
    ax2.bar(xc, r_nat, w, color=CAP, label="Cap 40% Native Incumbent")
    ax2.bar(xc + w, r_fix, w, color=UNI, label="Cap 40% Fixed Lowest-ID")
    for i in range(len(cty_order)):
        ax2.text(xc[i] + w, r_fix[i] + 0.35, f"{r_fix[i]:.1f}", ha="center", fontsize=8.8, fontweight="bold", color=UNI)
        ax2.text(xc[i], r_nat[i] + 0.35, f"{r_nat[i]:.1f}", ha="center", fontsize=8.5, color=CAP)
    ax2.set_xticks(xc)
    ax2.set_xticklabels(["Osage\n(low IDs)", "Rogers\n(mid-low)", "Tulsa\n(mid-high)", "Washington\n(high IDs)"], fontsize=9.8)
    ax2.set_ylabel("30-day infection rate per 1,000 residents")
    ax2.set_ylim(0, 16.0)
    ax2.set_title("B. Fixed-ID concentrates burden in low-ID counties (+58% in Osage)", loc="left", fontsize=11.0, fontweight="bold", color=NAVY, pad=10)
    grid_y(ax2)
    ax2.legend(loc="upper right", fontsize=9.0)

    fig.tight_layout(w_pad=2.0)
    save(fig, "fig06_admission_diagnostics.png")


# ------------------------------------------------------------ Fig 7: Superspreader Lorenz Curves
def fig07_lorenz_superspreaders(d):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.9), gridspec_kw={"width_ratios": [1.15, 1.0]})

    specs = [
        ("poi71", "Barnsdall Core (Z71, 692 POIs · Gini 0.987)", SAGE, "-.", 94.4),
        ("poi68", "Brooklyn / Baltimore (Z68, 13,765 POIs · Gini 0.985)", UNI, "--", 83.4),
        ("poi74", "Barnsdall–Tulsa (Z74, 3,374 POIs · Gini 0.960)", CAP, "-", 75.8),
    ]
    for key, lbl, col, ls, top1 in specs:
        df = d[key]
        v = np.sort(df["mean_inf_baseline"].values)[::-1]
        x = np.linspace(0, 100, len(v) + 1)
        y = np.r_[0.0, np.cumsum(v) / v.sum() * 100.0]
        ax1.plot(x, y, ls=ls, color=col, lw=2.4, label=lbl)

    ax1.plot([0, 100], [0, 100], ":", color=SLATE, lw=1.0, label="Uniform across POIs")
    # Chang et al. 2021 Chicago reference point (10% POIs -> 85% POI infections)
    ax1.scatter([10.0], [85.0], color=GOLD, marker="*", s=190, edgecolor=NAVY, linewidth=0.9, zorder=6, label="Chang et al. 2021 Chicago (10% → 85%)")
    ax1.set_xlim(0, 25)
    ax1.set_ylim(0, 104)
    ax1.set_xlabel("Top % of POIs ranked by mean baseline infections (zoomed 0–25%)")
    ax1.set_ylabel("Cumulative % of all POI-attributed infections")
    ax1.set_title("A. Superspreader concentration across 3 real Delineo cities", loc="left", fontsize=11.3, fontweight="bold", color=NAVY, pad=10)
    grid_y(ax1); grid_x(ax1)
    ax1.legend(loc="lower right", fontsize=8.8, facecolor="white", framealpha=0.95, frameon=True, edgecolor=GRID)
    ax1.axvline(1.0, color=NAVY, ls=":", lw=1.0, alpha=0.6)
    ax1.text(1.4, 52, "Top 1% of POIs:\n76%–94% of all\nPOI infections!", fontsize=9.2, fontweight="bold", color=NAVY,
             bbox=dict(boxstyle="round,pad=0.35", facecolor="#F7F5F0", edgecolor=GRID))

    # Right: Top 8 individual superspreader venues in Zone 74 (Baseline vs Cap 40% vs Cap 20%)
    top8 = d["poi74"].sort_values("mean_inf_baseline", ascending=False).head(8).iloc[::-1]
    y = np.arange(len(top8))
    h = 0.28
    ax2.barh(y + h, top8["mean_inf_baseline"], h, color=BASE, label="Baseline")
    ax2.barh(y, top8["mean_inf_cap40_native"], h, color=CAP, label="Cap 40%")
    ax2.barh(y - h, top8["mean_inf_cap20_native"], h, color=SAGE, label="Cap 20%")
    short_l = [r["label"].replace("Joy Kindergarten & Preschool", "Joy Kindergarten") for _, r in top8.iterrows()]
    ax2.set_yticks(y)
    ax2.set_yticklabels(short_l, fontsize=9.3)
    ax2.set_xlabel("Mean attributed infections per venue (30 seeds)")
    ax2.set_title("B. Top 8 venues in Zone 74: caps collapse every hotspot", loc="left", fontsize=11.3, fontweight="bold", color=NAVY, pad=10)
    grid_x(ax2)
    ax2.legend(loc="lower right", fontsize=9.2)
    for yi, (_, r) in zip(y, top8.iterrows()):
        ax2.text(r["mean_inf_baseline"] + 1.0, yi + h, f"{r['mean_inf_baseline']:.1f}", va="center", fontsize=8.5, color=BASE, fontweight="bold")

    fig.tight_layout(w_pad=2.0)
    save(fig, "fig07_lorenz_superspreaders.png")


# ------------------------------------------------------------ Fig 8: NAICS Category Anatomy
def fig08_category_hotspots(d):
    cat = d["cat"].copy()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.4, 5.0), gridspec_kw={"width_ratios": [1.15, 1.0]})

    # Left: Top 8 NAICS categories by baseline infections (fd=True vs fd=False)
    top8 = cat.head(8).iloc[::-1]
    name_map = {
        "Elementary and Secondary Schools": "K–12 Schools (24)",
        "Offices of Physicians": "Physician Offices (534)",
        "Management of Companies and Enterprises": "Corporate Offices (8)",
        "Restaurants and Other Eating Places": "Restaurants (302)",
        "Personal and Household Goods Repair and Maintenance": "Goods Repair/Maint. (14)",
        "Support Activities for Air Transportation": "Air Transport (10)",
        "Offices of Real Estate Agents and Brokers": "Real Estate Offices (69)",
        "General Medical and Surgical Hospitals": "Hospitals (36)",
    }
    labels = [name_map.get(c, c[:26]) for c in top8["top_category"]]
    y = np.arange(len(top8))
    ax1.barh(y - 0.18, top8["inf_baseline_nofd"], 0.34, color=HOME_C, edgecolor=SLATE, lw=0.6, label="Legacy full-hour dwell (fd=False)")
    ax1.barh(y + 0.18, top8["inf_baseline"], 0.34, color=CAP, label="Fractional dwell (fd=True, new default)")
    for yi, (_, r) in zip(y, top8.iterrows()):
        ax1.text(max(r["inf_baseline"], r["inf_baseline_nofd"]) + 4, yi,
                 f"{r['inf_baseline']:.1f} ({r['inf_share_fd_pct']:.1f}%)", va="center", fontsize=8.8, color=INK, fontweight="bold" if r["inf_share_fd_pct"] > 10 else "normal")
    ax1.set_yticks(y)
    ax1.set_yticklabels(labels, fontsize=9.5)
    ax1.set_xlim(0, 430)
    ax1.set_xlabel("Mean POI-attributed infections over 30 days (Zone 74)")
    ax1.set_title("A. Top NAICS categories: Schools drive 65.6% of POI spread", loc="left", fontsize=11.0, fontweight="bold", color=NAVY, pad=10)
    grid_x(ax1)
    ax1.legend(loc="lower right", fontsize=8.8)

    # Right: Risk density (inf per 100k dwell-hrs) vs Mean dwell minutes (bubble = dwell-hours)
    sub = cat[(cat["dwell_poi_hours"] >= 50000) & (cat["inf_baseline"] >= 1.5)].copy()
    sizes = np.sqrt(sub["dwell_poi_hours"].values) * 0.42
    cols = [UNI if "Schools" in c else (GOLD if r > 10 else CAP) for c, r in zip(sub["top_category"], sub["inf_per_100k_dwell_hrs"])]
    ax2.scatter(sub["mean_dwell_min"], sub["inf_per_100k_dwell_hrs"], s=sizes, c=cols, alpha=0.82, edgecolor=NAVY, lw=0.8)
    ax2.set_yscale("log")
    ax2.set_ylim(0.3, 120)
    ax2.set_xlim(33, 60.5)
    ann_map = {
        "Elementary and Secondary Schools": ("K–12 Schools\n(45.8 / 100k hrs)", (48.0, 56.0)),
        "Personal and Household Goods Repair and Maintenance": ("Repair/Maint.\n(19.7)", (41.0, 25.0)),
        "Management of Companies and Enterprises": ("Corp. Offices\n(11.9)", (55.2, 16.0)),
        "Offices of Real Estate Agents and Brokers": ("Real Estate (6.2)", (39.5, 6.8)),
        "Restaurants and Other Eating Places": ("Restaurants (2.3)", (38.0, 3.2)),
        "Offices of Physicians": ("Physicians (1.7)", (55.5, 0.72)),
        "General Medical and Surgical Hospitals": ("Hospitals (0.9)", (54.5, 0.44)),
    }
    for _, r in sub.iterrows():
        c = r["top_category"]
        if c in ann_map:
            txt, (tx, ty) = ann_map[c]
            ax2.annotate(txt, (r["mean_dwell_min"], r["inf_per_100k_dwell_hrs"]),
                         xytext=(tx, ty), ha="center", va="center",
                         fontsize=8.3, color=INK, fontweight="bold" if "Schools" in c else "normal",
                         arrowprops=dict(arrowstyle="-", color=SLATE, lw=0.65))
    ax2.set_xlabel("Mean dwell duration per listed hour (minutes)")
    ax2.set_ylabel("Infections per 100,000 dwell-hours (log scale)")
    ax2.set_title("B. Longer dwell + tight area = 27× higher risk density", loc="left", fontsize=11.0, fontweight="bold", color=NAVY, pad=10)
    grid_y(ax2); grid_x(ax2)

    fig.tight_layout(w_pad=2.0)
    save(fig, "fig08_category_hotspots.png")


# ------------------------------------------------------------ Fig 9: Policy Efficiency Leaderboard
def fig09_targeted_efficiency(d):
    specs = [
        ("mask50", "50% Masking (non-mobility)", PURPLE),
        ("selfiso50", "50% Symptomatic Self-Isolation", "#8C6BB1"),
        ("close_schools", "Close Schools Only (24 POIs)", GOLD),
        ("top1_cap20_selfiso50", "Top-1% Cap @20% + 50% Self-Iso", "#0B5345"),
        ("cap20_top1pct", "Cap Top-1% Risk POIs @20% (33 POIs)", "#2E8B57"),
        ("close_top1pct", "Close Top-1% Risk POIs (33 POIs)", "#45A06D"),
        ("top5_cap20_selfiso50", "Top-5% Cap @20% + 50% Self-Iso", "#0E6251"),
        ("cap20_top5pct", "Cap Top-5% Risk POIs @20% (168 POIs)", "#1E7145"),
        ("cap60_native", "Citywide 60% Cap (all 3,374 POIs)", CAP),
        ("cap40_native", "Citywide 40% Cap (all 3,374 POIs)", CAP),
        ("lock40", "Citywide Lockdown 35% (uniform)", UNI),
        ("cap20_native", "Citywide 20% Cap (all 3,374 POIs)", TEAL_D),
        ("lock20", "Citywide Lockdown 61% (uniform)", LOCK),
    ]
    base_m = get_arm(d, 74, "baseline")["day30_mean"]
    rows = []
    for arm, lbl, col in specs:
        r = get_arm(d, 74, arm)
        pct_inf = (1.0 - r["day30_mean"] / base_m) * 100.0
        rows.append((lbl, pct_inf, r["dwell_pct_removed"], r["day30_mean"], col))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.4, 5.6), sharey=True, gridspec_kw={"width_ratios": [1.15, 0.85]})
    y = np.arange(len(rows))[::-1]
    for yi, (lbl, pinf, pmob, mval, col) in zip(y, rows):
        ax1.barh(yi, pinf, color=col, height=0.64)
        ax1.text(pinf + 1.0, yi, f"−{pinf:.1f}% ({mval:.0f})", va="center", fontsize=8.8, fontweight="bold", color=INK)
        ax2.barh(yi, pmob, color=HOME_C if pmob < 25 else UNI_L, edgecolor=SLATE, lw=0.5, height=0.64)
        ax2.text(pmob + 1.0, yi, f"{pmob:.1f}%", va="center", fontsize=8.8, color=INK)

    ax1.set_yticks(y)
    ax1.set_yticklabels([r[0] for r in rows], fontsize=9.5)
    ax1.set_xlim(0, 108)
    ax1.set_xlabel("Secondary infections prevented vs baseline (%)")
    ax1.set_title("A. Epidemic reduction (Zone 74, day 30, n=30)", loc="left", fontsize=11.2, fontweight="bold", color=NAVY, pad=10)
    grid_x(ax1)

    ax2.set_xlim(0, 72)
    ax2.set_xlabel("Citywide POI dwell-hours removed (%)")
    ax2.set_title("B. Mobility cost (lower is better)", loc="left", fontsize=11.2, fontweight="bold", color=NAVY, pad=10)
    grid_x(ax2)

    fig.tight_layout(w_pad=1.2)
    save(fig, "fig09_targeted_efficiency.png")


# ------------------------------------------------------------ Fig 10: Fractional Dwell Update Impact
def fig10_fractional_dwell_impact(d):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.8), gridspec_kw={"width_ratios": [1.05, 1.15]})

    # Left: Paired comparison fd=False vs fd=True across Baseline, Lock40, Cap40, Lock20, Cap20 (n=20)
    runs = d["runs"]
    z74_20 = runs[(runs["zone_id"] == 74) & (runs["seed"].between(201, 220))]
    pairs_fd = [
        ("Baseline", "baseline_nofd", "baseline"),
        ("Lock 40%", "lock40_nofd", "lock40"),
        ("Cap 40%", "cap40_nofd", "cap40_native"),
        ("Lock 20%", "lock20_nofd", "lock20"),
        ("Cap 20%", "cap20_nofd", "cap20_native"),
    ]
    x = np.arange(len(pairs_fd))
    w = 0.35
    v_off = [z74_20[z74_20["arm"] == a]["day30_sec"].mean() for _, a, _ in pairs_fd]
    v_on = [z74_20[z74_20["arm"] == b]["day30_sec"].mean() for _, _, b in pairs_fd]
    ax1.bar(x - w / 2, v_off, w, color=HOME_C, edgecolor=SLATE, lw=0.7, label="Legacy full-hour (fd=False)")
    ax1.bar(x + w / 2, v_on, w, color=CAP, label="Fractional dwell (fd=True, PR #30)")
    for i, (vo, vn) in enumerate(zip(v_off, v_on)):
        pct = (1.0 - vn / vo) * 100.0
        ax1.text(i, max(vo, vn) + 35, f"−{pct:.0f}%", ha="center", fontsize=9.2, fontweight="bold", color=NAVY)
    ax1.set_xticks(x)
    ax1.set_xticklabels([p[0] for p in pairs_fd], fontsize=9.8)
    ax1.set_ylim(0, 1720)
    ax1.set_ylabel("Mean secondary infections (seeds 201–220)")
    ax1.set_title("A. Fractional dwell cuts transmission 12–27%, keeps ranking", loc="left", fontsize=10.8, fontweight="bold", color=NAVY, pad=10)
    grid_y(ax1)
    ax1.legend(loc="upper right", fontsize=9.0)

    # Right: Category % drop when enabling fractional dwell (top 8 categories)
    cat = d["cat"].head(8).sort_values("fd_drop_pct", ascending=True)
    short = {
        "Elementary and Secondary Schools": "K–12 Schools (56.7m)",
        "Personal and Household Goods Repair and Maintenance": "Goods Repair (50.9m)",
        "Management of Companies and Enterprises": "Corp. Offices (50.3m)",
        "Offices of Physicians": "Physician Offices (47.6m)",
        "Offices of Real Estate Agents and Brokers": "Real Estate (49.6m)",
        "General Medical and Surgical Hospitals": "Hospitals (47.7m)",
        "Support Activities for Air Transportation": "Air Transport (46.2m)",
        "Restaurants and Other Eating Places": "Restaurants (44.0m)",
    }
    y = np.arange(len(cat))
    cols = [UNI if "Schools" in c else CAP for c in cat["top_category"]]
    ax2.barh(y, cat["fd_drop_pct"], color=cols, height=0.62)
    for yi, (_, r) in zip(y, cat.iterrows()):
        ax2.text(r["fd_drop_pct"] + 1.0, yi, f"−{r['fd_drop_pct']:.1f}%", va="center", fontsize=9.2, fontweight="bold", color=INK)
    ax2.set_yticks(y)
    ax2.set_yticklabels([short.get(c, c[:24]) for c in cat["top_category"]], fontsize=9.5)
    ax2.set_xlim(0, 72)
    ax2.set_xlabel("% reduction in category POI infections when fractional_dwell=True")
    ax2.set_title("B. Short-dwell venues plunge (−59%); schools stay dominant", loc="left", fontsize=10.8, fontweight="bold", color=NAVY, pad=10)
    grid_x(ax2)

    fig.tight_layout(w_pad=2.0)
    save(fig, "fig10_fractional_dwell_impact.png")


# ------------------------------------------------------------ Fig 11: Ventilation & External FOI
def fig11_robustness_vent_extfoi(d):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.9))

    # Left: 4x Ventilation Sweep (vc = 4.5, 9.0, 18.0)
    regimes = [("Half air\n(vc = 4.5)", "q4.5"), ("Default air\n(vc = 9.0)", "def"), ("Double air\n(vc = 18.0)", "q18")]
    x = np.arange(len(regimes))
    w = 0.24
    b_vals, l40_vals, c40_vals = [], [], []
    pct_leads = []
    for _, tag in regimes:
        if tag == "def":
            b_vals.append(get_arm(d, 74, "baseline")["day30_mean"])
            l40_vals.append(get_arm(d, 74, "lock40")["day30_mean"])
            c40_vals.append(get_arm(d, 74, "cap40_native")["day30_mean"])
            pct_leads.append(get_pair(d, "z74_lock40_minus_cap40")["pct_reduction"])
        else:
            b_vals.append(get_arm(d, 74, f"baseline_{tag}")["day30_mean"])
            l40_vals.append(get_arm(d, 74, f"lock40_{tag}")["day30_mean"])
            c40_vals.append(get_arm(d, 74, f"cap40_{tag}")["day30_mean"])
            pct_leads.append(get_pair(d, f"z74_{tag}_lock40_minus_cap40")["pct_reduction"])

    ax1.bar(x - w, b_vals, w, color=BASE, label="Baseline")
    ax1.bar(x, l40_vals, w, color=UNI, label="Lockdown 40% (34.9% cut)")
    ax1.bar(x + w, c40_vals, w, color=CAP, label="Cap 40% (34.9% cut)")
    for i in range(len(regimes)):
        ax1.text(x[i] + w / 2, max(l40_vals[i], c40_vals[i]) + 85, f"Cap −{pct_leads[i]:.1f}%\nvs Lock", ha="center", fontsize=8.8, fontweight="bold", color=CAP)
    ax1.set_xticks(x)
    ax1.set_xticklabels([r[0] for r in regimes], fontsize=10)
    ax1.set_ylim(0, 3850)
    ax1.set_ylabel("Mean secondary infections (day 30)")
    ax1.set_title("A. 4× ventilation sweep: worse air amplifies cap's edge", loc="left", fontsize=11.0, fontweight="bold", color=NAVY, pad=10)
    grid_y(ax1)
    ax1.legend(loc="upper right", fontsize=8.8)

    # Right: Open-system External FOI (P_ext = 0.005, real catchment_fj)
    ext_arms = [
        ("Baseline\n(open)", "baseline_extfoi", BASE),
        ("Lock 40%\n(34.9% cut)", "lock40_extfoi", UNI),
        ("Cap 40%\n(34.9% cut)", "cap40_extfoi", CAP),
        ("Lock 20%\n(60.5% cut)", "lock20_extfoi", LOCK),
        ("Cap 20%\n(60.5% cut)", "cap20_extfoi", TEAL_D),
    ]
    xe = np.arange(len(ext_arms))
    vals = [get_arm(d, 74, a)["day30_mean"] for _, a, _ in ext_arms]
    sds = [get_arm(d, 74, a)["day30_sd"] for _, a, _ in ext_arms]
    ax2.bar(xe, vals, 0.58, color=[c for _, _, c in ext_arms], yerr=sds, capsize=4, ecolor=NAVY)
    for i, v in enumerate(vals):
        ax2.text(i, v + sds[i] + 220, f"{v:,.0f}", ha="center", fontsize=9.2, fontweight="bold", color=INK)
    # Annotate paired leads
    p40 = get_pair(d, "z74_extfoi_lock40_minus_cap40")
    p20 = get_pair(d, "z74_extfoi_lock20_minus_cap20")
    ax2.annotate(f"−{p40['mean_diff']:,.0f} (−{p40['pct_reduction']:.1f}%)\n15/15 seeds", (2, vals[2] + 500), xytext=(2.2, 7200),
                 ha="center", fontsize=9.0, fontweight="bold", color=CAP,
                 arrowprops=dict(arrowstyle="->", color=CAP, lw=1.1))
    ax2.annotate(f"−{p20['mean_diff']:,.0f} (−{p20['pct_reduction']:.1f}%)\n15/15 seeds", (4, vals[4] + 350), xytext=(3.65, 4200),
                 ha="center", fontsize=9.0, fontweight="bold", color=TEAL_D,
                 arrowprops=dict(arrowstyle="->", color=TEAL_D, lw=1.1))
    ax2.set_xticks(xe)
    ax2.set_xticklabels([l for l, _, _ in ext_arms], fontsize=9.5)
    ax2.set_ylim(0, 13600)
    ax2.set_ylabel("Mean secondary infections (day 30, n=15)")
    ax2.set_title("B. Open-system External FOI (P_ext=0.5%): cap still wins 15/15", loc="left", fontsize=11.0, fontweight="bold", color=NAVY, pad=10)
    grid_y(ax2)

    fig.tight_layout(w_pad=2.0)
    save(fig, "fig11_robustness_vent_extfoi.png")


# ------------------------------------------------------------ Fig 12: Home Floor & Age Spillover
def fig12_home_floor_and_demographics(d):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.4, 5.0), gridspec_kw={"width_ratios": [1.05, 1.15]})

    # Left: Stacked Home vs POI across key policies
    arms = [
        ("baseline", "Baseline"),
        ("lock60", "Lock 60%"),
        ("cap60_native", "Cap 60%"),
        ("lock40", "Lock 40%"),
        ("close_schools", "Close Schools"),
        ("cap40_native", "Cap 40%"),
        ("cap20_top5pct", "Top-5% Cap @20%"),
        ("top5_cap20_selfiso50", "Top-5% + Self-Iso"),
        ("cap20_native", "Cap 20%"),
        ("cap10_native", "Cap 10%"),
    ]
    y = np.arange(len(arms))[::-1]
    homes = [get_arm(d, 74, a)["home_mean"] for a, _ in arms]
    pois = [get_arm(d, 74, a)["poi_mean"] for a, _ in arms]
    hsh = [get_arm(d, 74, a)["home_share_pct"] for a, _ in arms]
    ax1.barh(y, homes, color=HOME_C, height=0.64, label="Home-attributed (Q=150 m³/h)")
    ax1.barh(y, pois, left=homes, color=NAVY, height=0.64, label="POI-attributed (3,374 venues)")
    for yi, hm, pm, hs in zip(y, homes, pois, hsh):
        ax1.text(hm + pm + 18, yi, f"{hm+pm:.0f} ({hs:.0f}% home)", va="center", fontsize=8.8, color=INK, fontweight="bold" if hs > 90 else "normal")
    ax1.set_yticks(y)
    ax1.set_yticklabels([l for _, l in arms], fontsize=9.3)
    ax1.set_xlim(0, 1420)
    ax1.set_xlabel("Mean secondary infections by day 30")
    ax1.set_title("A. Tight caps erase POI spread, revealing a ~114-case home floor", loc="left", fontsize=10.8, fontweight="bold", color=NAVY, pad=10)
    grid_x(ax1)
    ax1.legend(loc="lower right", fontsize=8.8)

    # Right: Age-stratified attack rates per 1,000 residents across policies
    demo = d["demo"].set_index("arm")
    sel_arms = [
        ("baseline", "Baseline", BASE),
        ("lock40", "Lock 40% (35% cut)", UNI),
        ("close_schools", "Close Schools (7% cut)", GOLD),
        ("cap40_native", "Cap 40% (35% cut)", CAP),
        ("top5_cap20_selfiso50", "Top-5% + Self-Iso (23%)", "#0E6251"),
    ]
    age_cols = [("age_0_17_rate_per_1k", "Youth\n0–17"), ("age_18_44_rate_per_1k", "Adults\n18–44"),
                ("age_45_64_rate_per_1k", "Middle\n45–64"), ("age_65p_rate_per_1k", "Seniors\n65+")]
    xa = np.arange(len(age_cols))
    w = 0.155
    for k, (a, lbl, col) in enumerate(sel_arms):
        vals = [demo.loc[a, c] for c, _ in age_cols]
        ax2.bar(xa + (k - 2) * w, vals, w, color=col, label=lbl)
    # Annotate senior 65+ indirect protection!
    s_base = demo.loc["baseline", "age_65p_rate_per_1k"]
    s_sch = demo.loc["close_schools", "age_65p_rate_per_1k"]
    s_hyb = demo.loc["top5_cap20_selfiso50", "age_65p_rate_per_1k"]
    ax2.annotate(f"Seniors 65+:\nClose Schools −{(1-s_sch/s_base)*100:.0f}%\nTop-5%+SelfIso −{(1-s_hyb/s_base)*100:.0f}%",
                 (3.0, s_base + 1.5), xytext=(2.15, 52), fontsize=8.8, fontweight="bold", color=NAVY,
                 bbox=dict(boxstyle="round,pad=0.35", facecolor="#F7F5F0", edgecolor=GRID),
                 arrowprops=dict(arrowstyle="->", color=NAVY, lw=0.9))
    ax2.set_xticks(xa)
    ax2.set_xticklabels([l for _, l in age_cols], fontsize=10)
    ax2.set_ylim(0, 100)
    ax2.set_ylabel("30-day infection rate per 1,000 residents")
    ax2.set_title("B. Cross-generational spillover: school/hotspot control shields 65+", loc="left", fontsize=10.8, fontweight="bold", color=NAVY, pad=10)
    grid_y(ax2)
    ax2.legend(loc="upper right", fontsize=8.5)

    fig.tight_layout(w_pad=2.0)
    save(fig, "fig12_home_floor_and_demographics.png")


# ------------------------------------------------------------ Fig 13: Cross-City Replication
def fig13_cross_city_replication(d):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.4, 5.0), gridspec_kw={"width_ratios": [1.15, 1.0]})

    # Left: % reduction of Cap vs Matched Lockdown across all 3 cities at 60%, 40%, 20%
    cities = [
        (71, "Barnsdall Core, OK\n(Z71 · 8.8k · 692 POIs · MINS)", SAGE),
        (74, "Barnsdall–Tulsa, OK\n(Z74 · 42.9k · 3.4k POIs · MINS)", CAP),
        (68, "Brooklyn / Baltimore, MD\n(Z68 · 112k · 13.8k POIs)", UNI),
    ]
    levels = [60, 40, 20]
    x = np.arange(len(levels))
    w = 0.25
    for k, (zid, lbl, col) in enumerate(cities):
        pcts, lo_e, hi_e = [], [], []
        for lv in levels:
            p = get_pair(d, f"z{zid}_lock{lv}_minus_cap{lv}")
            pcts.append(p["pct_reduction"])
            lo_e.append(p["pct_reduction"] - p["pct_ci95_low"])
            hi_e.append(p["pct_ci95_high"] - p["pct_reduction"])
        bars = ax1.bar(x + (k - 1) * w, pcts, w, color=col, yerr=[lo_e, hi_e], capsize=3.5, ecolor=NAVY, label=lbl)
        for bx, pv, he in zip(x + (k - 1) * w, pcts, hi_e):
            ax1.text(bx, pv + he + 1.5, f"−{pv:.0f}%", ha="center", fontsize=8.8, fontweight="bold", color=INK)

    ax1.set_xticks(x)
    ax1.set_xticklabels(["60% Cap\n(11–17% cut)", "40% Cap\n(27–37% cut)", "20% Cap\n(55–61% cut)"], fontsize=10)
    ax1.set_ylim(0, 82)
    ax1.set_ylabel("% fewer infections than matched lockdown (95% CI)")
    ax1.set_title("A. Cap advantage over uniform lockdown replicates in all 3 cities", loc="left", fontsize=11.0, fontweight="bold", color=NAVY, pad=10)
    grid_y(ax1)
    ax1.legend(loc="upper right", fontsize=8.6, facecolor="white", framealpha=0.95, frameon=True, edgecolor=GRID)

    # Right: Urban Brooklyn / Baltimore MD (Zone 68, N=111,993) policy comparison
    z68_arms = [
        ("baseline", "Baseline\n(0%)", BASE),
        ("lock60", "Lock 60%\n(11% cut)", UNI_L),
        ("cap60_native", "Cap 60%\n(11% cut)", CAP_L),
        ("selfiso50", "50% Self-Iso\n(0.1% cut)", PURPLE),
        ("lock40", "Lock 40%\n(27% cut)", UNI),
        ("cap40_native", "Cap 40%\n(27% cut)", CAP),
        ("cap20_top5pct", "Top-5% Cap\n(32% cut)", "#1E7145"),
        ("lock20", "Lock 20%\n(55% cut)", LOCK),
        ("cap20_native", "Cap 20%\n(55% cut)", TEAL_D),
    ]
    y2 = np.arange(len(z68_arms))[::-1]
    for yi, (arm, lbl, col) in zip(y2, z68_arms):
        r = get_arm(d, 68, arm)
        ax2.barh(yi, r["day30_mean"], xerr=r["day30_sd"], color=col, height=0.64, ecolor=NAVY, capsize=2.5)
        ax2.text(r["day30_mean"] + r["day30_sd"] + 45, yi, f"{r['day30_mean']:,.0f}", va="center", fontsize=8.8, fontweight="bold", color=INK)
    ax2.set_yticks(y2)
    ax2.set_yticklabels([l.replace("\n", " ") for _, l, _ in z68_arms], fontsize=9.0)
    ax2.set_xlim(0, 3550)
    ax2.set_xlabel("Mean secondary infections (day 30, n=12)")
    ax2.set_title("B. Brooklyn / Baltimore, MD (112k residents, 13,765 POIs)", loc="left", fontsize=11.0, fontweight="bold", color=NAVY, pad=10)
    grid_x(ax2)

    fig.tight_layout(w_pad=2.0)
    save(fig, "fig13_cross_city_replication.png")


# ------------------------------------------------------------ Fig 14: Spatial CBG Footprint
def fig14_cbg_spatial_map(d):
    cbg = d["cbg"].copy().sort_values("rate1k_baseline", ascending=True)
    fig, ax = plt.subplots(figsize=(11.6, 5.4))

    y = np.arange(len(cbg))
    cty_colors = {
        "Osage (Barnsdall)": UNI,
        "Tulsa (N. Metro)": CAP,
        "Washington (Bartlesville)": SAGE,
        "Rogers": GOLD,
        "Craig": SLATE,
        "Oklahoma": PURPLE,
    }
    # Horizontal lollipop from Cap40 Native to Baseline, plus markers for Fixed-ID and Top5+SelfIso
    for yi, (_, r) in zip(y, cbg.iterrows()):
        ax.plot([r["rate1k_cap40_native"], r["rate1k_baseline"]], [yi, yi], color=GRID, lw=2.0, zorder=1)
    ax.scatter(cbg["rate1k_baseline"], y, c=[cty_colors[c] for c in cbg["county_name"]], s=48, zorder=4, edgecolor=NAVY, lw=0.6)
    ax.scatter(cbg["rate1k_cap40_native"], y, color=CAP, marker="s", s=34, zorder=5, label="Cap 40% Native (CBG p90:p10 = 4.2×)")
    ax.scatter(cbg["rate1k_cap40_fixed_id"], y, color=UNI, marker="x", s=44, lw=1.6, zorder=6, label="Cap 40% Fixed-ID (CBG p90:p10 = 12.7×)")
    ax.scatter(cbg["rate1k_top5_cap20_selfiso50"], y, color="#0E6251", marker="D", s=26, zorder=5, label="Top-5% Cap + 50% Self-Iso")

    # Legend for counties (Baseline dots)
    for cname in ["Osage (Barnsdall)", "Tulsa (N. Metro)", "Washington (Bartlesville)", "Rogers"]:
        ax.scatter([], [], color=cty_colors[cname], s=48, edgecolor=NAVY, lw=0.6, label=f"Baseline · {cname}")

    ax.set_yticks(y[::2])
    ax.set_yticklabels([f"{str(r['cbg'])[-6:]} ({r['county_name'].split(' ')[0]})" for _, r in cbg.iloc[::2].iterrows()], fontsize=8.4)
    ax.set_xlabel("30-day infection rate per 1,000 residents across all 30 Census Block Groups (Zone 74)")
    ax.set_ylabel("Census Block Group (ranked by baseline rate)")
    ax.set_title("Spatial equity across 30 CBGs: native & targeted caps lower risk uniformly; Fixed-ID creates 12.7× disparity",
                 loc="left", fontsize=11.3, fontweight="bold", color=NAVY, pad=10)
    ax.set_xlim(-0.8, 41)
    grid_x(ax)
    ax.legend(loc="lower right", ncol=2, fontsize=8.5, facecolor="white", framealpha=0.96, frameon=True, edgecolor=GRID)
    save(fig, "fig14_cbg_spatial_map.png")


def main():
    d = load_all()
    print("Generating 14 publication-grade figures...", flush=True)
    fig01_scale_anatomy(d)
    fig02_pareto_frontier(d)
    fig03_mechanism_decomposition(d)
    fig04_epidemic_curves(d)
    fig05_admission_reversal(d)
    fig06_admission_diagnostics(d)
    fig07_lorenz_superspreaders(d)
    fig08_category_hotspots(d)
    fig09_targeted_efficiency(d)
    fig10_fractional_dwell_impact(d)
    fig11_robustness_vent_extfoi(d)
    fig12_home_floor_and_demographics(d)
    fig13_cross_city_replication(d)
    fig14_cbg_spatial_map(d)
    print(f"All 14 figures saved to {FIG}", flush=True)


if __name__ == "__main__":
    main()
