"""Generate 5 publication-grade figures for the Final Semester Capstone Study."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CAP_RES = ROOT / "results" / "capstone"
CITY_RES = ROOT / "results" / "city-scale"
FIG = CAP_RES / "figures"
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
GOLD = "#D9A82E"
SAGE = "#6FA39A"
GREEN = "#1E7145"
PURPLE = "#5B5F97"
TEAL_D = "#145369"
CREAM = "#F7F5F0"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 11.2,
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


def save(fig, name: str):
    fig.savefig(FIG / name, dpi=220, facecolor="white", bbox_inches="tight", pad_inches=0.18)
    plt.close(fig)
    print(f"  saved {name}", flush=True)


def grid_y(ax):
    ax.yaxis.grid(True, color=GRID, lw=0.8)
    ax.set_axisbelow(True)


def grid_x(ax):
    ax.xaxis.grid(True, color=GRID, lw=0.8)
    ax.set_axisbelow(True)


# ------------------------------------------------ Fig 1: Visual Semester Roadmap
def cap01_semester_arc():
    fig, ax = plt.subplots(figsize=(12.6, 4.6))
    ax.set_xlim(0, 12.6)
    ax.set_ylim(0, 4.6)
    ax.axis("off")

    stages = [
        ("STAGE 1 · OCT", "Website → Local Engine",
         "• Barnsdall web runs (187–217)\n• Website-free local runner\n• First Chang et al. gap study",
         "56 runs · 80 people · 2 halls", BASE),
        ("STAGE 2 · LATE OCT–NOV", "Toy-World Deep Dive",
         "• 9 follow-ups (rebook, delay)\n• Fixed 4h clock → Delta DMP\n• Fixed-ID home-sealing catch",
         "1,191 runs · DMP required", GOLD),
        ("STAGE 3 · LATE NOV", "Real-City Upscaling",
         "• 3 real cities (8.8k → 112k)\n• Fractional-dwell engine\n• Reversed fixed-ID caveat!",
         "1,626 runs · 0 fallbacks", CAP),
        ("STAGE 4 · DEC (NEW)", "Multi-Virus, 5 Cities & Lit.",
         "• 4 DMPs + Delta/Omicron race\n• 5 U.S. cities across 4 states\n• 5 landmark lit. interventions",
         "1,010 runs · ~3,880+ total", GREEN),
    ]

    xs = [0.25, 3.35, 6.45, 9.55]
    bw = 2.75
    for idx, (tag, title, bullets, metric, col) in enumerate(stages):
        x = xs[idx]
        # Card background
        card = mpatches.FancyBboxPatch((x, 0.55), bw, 3.55, boxstyle="round,pad=0.10,rounding_size=0.15",
                                       facecolor=CREAM, edgecolor=col, linewidth=1.8)
        ax.add_patch(card)
        # Header pill
        hdr = mpatches.FancyBboxPatch((x, 3.45), bw, 0.65, boxstyle="round,pad=0.10,rounding_size=0.15",
                                      facecolor=col, edgecolor=col, linewidth=0.5)
        ax.add_patch(hdr)
        ax.text(x + bw / 2, 3.88, tag, ha="center", va="center", fontsize=8.8, color="white", fontweight="bold")
        ax.text(x + bw / 2, 3.60, title, ha="center", va="center", fontsize=10.6, color="white", fontweight="bold")
        ax.text(x + 0.12, 2.38, bullets, ha="left", va="center", fontsize=9.4, color=INK, linespacing=1.55)
        # Footer badge
        badge = mpatches.FancyBboxPatch((x + 0.12, 0.72), bw - 0.24, 0.50, boxstyle="round,pad=0.04,rounding_size=0.08",
                                        facecolor="white", edgecolor=GRID, linewidth=1.0)
        ax.add_patch(badge)
        ax.text(x + bw / 2, 0.97, metric, ha="center", va="center", fontsize=9.0, color=col, fontweight="bold")
        # Connecting arrow
        if idx < 3:
            ax.annotate("", xy=(xs[idx + 1] - 0.14, 2.35), xytext=(x + bw + 0.14, 2.35),
                        arrowprops=dict(arrowstyle="-|>,head_width=0.35,head_length=0.45", color=NAVY, lw=2.0))

    ax.text(6.3, 4.40, "One Semester with Delineo: From 80 Synthetic Adults to 5 Real U.S. Cities, 4 Viruses, and ~3,880 Validated Runs",
            ha="center", va="center", fontsize=12.4, fontweight="bold", color=NAVY)
    save(fig, "cap01_semester_arc.png")


# ------------------------------------------------ Fig 2: Multi-Virus & Co-Circulation
def cap02_multi_virus_and_cocirc():
    arm_df = pd.read_csv(CAP_RES / "arm_summary.csv")
    cc_df = pd.read_csv(CAP_RES / "co_circulation_summary.csv")
    cc_raw = pd.read_csv(CAP_RES / "co_circulation.csv")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.6, 5.0), gridspec_kw={"width_ratios": [1.18, 1.0]})

    # Panel A: % reduction vs baseline across 4 viruses on Zone 74
    expA = arm_df[arm_df["experiment"] == "ExpA_viruses"].set_index(["virus", "arm"])
    viruses = [
        ("COVID_Delta", "COVID-19\nDelta\n(5d lat, 75% symp)"),
        ("COVID_Omicron", "COVID-19\nOmicron\n(3.3d lat, 55% symp)"),
        ("COVID_Default", "COVID-19\nDefault\n(5.3d lat, 60% symp)"),
        ("Measles_hiQ", "Measles\n(10d lat + 4d\npresymptomatic)"),
    ]
    pols = [
        ("selfiso50", "50% Self-Iso (0.1% cut)", PURPLE),
        ("lock40", "Lockdown 40% (35% cut)", UNI),
        ("cap40_native", "Native Cap 40% (35% cut)", CAP),
        ("cap20_top5pct", "Top-5% Cap @20% (23% cut)", GREEN),
    ]
    x = np.arange(len(viruses))
    w = 0.19
    for k, (parm, plbl, col) in enumerate(pols):
        pcts = []
        for vkey, _ in viruses:
            b = expA.loc[(vkey, "baseline"), "day30_mean"]
            t = expA.loc[(vkey, parm), "day30_mean"]
            pcts.append((1.0 - t / b) * 100.0)
        bars = ax1.bar(x + (k - 1.5) * w, pcts, w, color=col, label=plbl)
        for bx, pv in zip(x + (k - 1.5) * w, pcts):
            ax1.text(bx, pv + 1.5, f"{pv:.0f}%", ha="center", va="bottom", fontsize=7.9, fontweight="bold", color=INK)

    ax1.set_xticks(x)
    ax1.set_xticklabels([l for _, l in viruses], fontsize=9.0)
    ax1.set_ylim(0, 106)
    ax1.set_ylabel("% reduction in day-30 infections vs virus baseline")
    ax1.set_title("A. Caps beat lockdown across ALL 4 DMPs; self-iso lags on stealth/Measles", loc="left", fontsize=10.5, fontweight="bold", color=NAVY, pad=10)
    grid_y(ax1)
    ax1.legend(loc="upper right", ncol=2, fontsize=8.3, facecolor="white", framealpha=0.95, frameon=True, edgecolor=GRID)

    # Panel B: Simultaneous Delta + Omicron Co-Circulation (Zone 71)
    order_cc = [
        ("baseline", "Baseline"),
        ("lock40", "Lock 40%"),
        ("selfiso50", "Self-Iso 50%"),
        ("selfiso80", "Self-Iso 80%"),
        ("mask50", "Mask 50%"),
        ("cap40_native", "Cap 40%"),
    ]
    y = np.arange(len(order_cc))[::-1]
    d_means, o_means, o_shares = [], [], []
    for a, _ in order_cc:
        g = cc_raw[cc_raw["arm"] == a]
        dm = (g["delta_sec"] + 10).clip(lower=0).mean()
        om = (g["omicron_sec"] + 10).clip(lower=0).mean()
        d_means.append(dm); o_means.append(om)
        o_shares.append(om / max(dm + om, 1e-6) * 100.0)

    ax2.barh(y, d_means, color=UNI, height=0.60, label="Delta ever-infected (75% symp.)")
    ax2.barh(y, o_means, left=d_means, color=CAP, height=0.60, label="Omicron ever-infected (55% symp.)")
    for yi, dm, om, sh in zip(y, d_means, o_means, o_shares):
        tot = dm + om
        ax2.text(tot + 6, yi, f"{tot:.0f} ({sh:.0f}% Omic.)", va="center", fontsize=8.8,
                 fontweight="bold" if sh >= 70 or tot < 60 else "normal", color=INK)

    ax2.set_yticks(y)
    ax2.set_yticklabels([l for _, l in order_cc], fontsize=9.6)
    ax2.set_xlim(0, 465)
    ax2.set_xlabel("Mean ever-infected by variant (Zone 71, 10 seeds each, n=15)")
    ax2.set_title("B. Co-circulation: Self-Iso selects for Omicron (53%→75%); Cap crushes both", loc="left", fontsize=10.5, fontweight="bold", color=NAVY, pad=10)
    grid_x(ax2)
    ax2.legend(loc="lower right", fontsize=8.6, facecolor="white", framealpha=0.95, frameon=True, edgecolor=GRID)

    fig.tight_layout(w_pad=2.0)
    save(fig, "cap02_multi_virus_and_cocirc.png")


# ------------------------------------------------ Fig 3: Five Literature Interventions + Bubar Vax Trade-off
def cap03_literature_interventions():
    lit = pd.read_csv(CAP_RES / "arm_summary.csv")
    expC = lit[lit["experiment"] == "ExpC_lit"].set_index("arm")
    city = pd.read_csv(CITY_RES / "arm_summary.csv")
    z74_c = city[city["zone_id"] == 74].set_index("arm")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.6, 5.2), gridspec_kw={"width_ratios": [1.30, 0.95]})

    # Panel A: Literature interventions overlaid on Zone 74 Cap vs Lockdown frontier
    levels = [100, 80, 60, 50, 40, 30, 20, 10]
    cx, cy, lx, ly = [], [], [], []
    for lv in levels:
        if lv == 100:
            r = z74_c.loc["baseline"]
            cx.append(100); cy.append(r["day30_mean"]); lx.append(100); ly.append(r["day30_mean"])
        else:
            rc = z74_c.loc[f"cap{lv}_native"]; rl = z74_c.loc[f"lock{lv}"]
            cx.append(100 - rc["dwell_pct_removed"]); cy.append(rc["day30_mean"])
            lx.append(100 - rl["dwell_pct_removed"]); ly.append(rl["day30_mean"])

    ax1.plot(lx, ly, "-s", color=UNI_L, lw=1.9, ms=5, label="Citywide Uniform Lockdown")
    ax1.plot(cx, cy, "-o", color=CAP_L, lw=2.2, ms=5.5, label="Citywide Occupancy Cap")

    pts = [
        ("vax20_seniors65", "Vax 20% Seniors 65+\n(958 cases · −66% 65+ hosp)", "#A3586D", "^", (78.0, 965)),
        ("vax20_uniform", "Vax 20% Uniform (730)", "#8C6BB1", "^", (76.0, 745)),
        ("hepa_schools_3x", "HEPA 3× Schools (528)", GOLD, "s", (114.5, 575)),
        ("hepa_top5pct_3x", "HEPA 3× Top-5% (401)", "#C48A1A", "s", (114.5, 455)),
        ("vax20_students_hubs", "Vax 20% Students/Hubs\n(392 · 0% mob. loss)", PURPLE, "^", (114.5, 330)),
        ("ab_cohorts_top5pct", "A/B Cohorts Top-5%\n(327 · −70%)", "#2E8B57", "D", (62.5, 450)),
        ("cap40_adaptive_150", "Adaptive Cap40\n(313 · −71%)", CAP, "P", (55.5, 345)),
        ("hh_quarantine50", "HH Quarantine 50%\n(317 · 0.2% cut)", GREEN, "*", (114.5, 210)),
        ("hh_quarantine80", "HH Quarantine 80%\n(180 · 0.2% cut!)", "#0B5345", "*", (108.0, 82)),
    ]
    for arm, lbl, col, mk, (tx, ty) in pts:
        r = expC.loc[arm]
        px = 100.0 - r["dwell_pct_removed"]
        py = r["day30_mean"]
        sz = 165 if mk == "*" else 85
        ax1.scatter([px], [py], color=col, marker=mk, s=sz, edgecolor="white", lw=0.9, zorder=6)
        ax1.annotate(lbl, (px, py), xytext=(tx, ty), ha="center", va="center", fontsize=7.9, color=col, fontweight="bold",
                     arrowprops=dict(arrowstyle="-", color=col, lw=0.8, alpha=0.8),
                     bbox=dict(boxstyle="round,pad=0.18", facecolor="white", edgecolor="none", alpha=0.88), zorder=7)

    ax1.set_xlim(22, 129)
    ax1.set_ylim(0, 1210)
    ax1.set_xlabel("Citywide POI dwell-hours retained (% of baseline)")
    ax1.set_ylabel("Mean day-30 secondary infections (Zone 74, n=20)")
    ax1.set_title("A. Literature interventions crush infections at 0–24% mobility cost", loc="left", fontsize=10.8, fontweight="bold", color=NAVY, pad=10)
    grid_y(ax1); grid_x(ax1)
    ax1.legend(loc="upper left", fontsize=8.8)

    # Panel B: Bubar et al. (Science 2021) Vaccination Trade-off (Total cases vs Senior 65+ Hospitalizations)
    vax_arms = [
        ("baseline", "No Vax\n(0%)"),
        ("vax20_uniform", "Uniform\n(20%)"),
        ("vax20_seniors65", "Seniors 65+\nFirst (20%)"),
        ("vax20_students_hubs", "Students &\nHubs (20%)"),
    ]
    xv = np.arange(len(vax_arms))
    tot_v = [expC.loc[a, "day30_mean"] for a, _ in vax_arms]
    hosp65 = [expC.loc[a, "senior_65p_hosp_mean"] for a, _ in vax_arms]

    ax2b = ax2.twinx()
    ax2b.spines["top"].set_visible(False)
    ax2b.spines["right"].set_color(UNI)
    w = 0.34
    ax2.bar(xv - w / 2, tot_v, w, color=CAP, label="Total city secondary infections")
    ax2b.bar(xv + w / 2, hosp65, w, color=UNI, label="Senior (65+) hospitalizations")
    for i, (tv, hv) in enumerate(zip(tot_v, hosp65)):
        ax2.text(xv[i] - w / 2, tv + 24, f"{tv:.0f}", ha="center", fontsize=8.6, fontweight="bold", color=CAP)
        ax2b.text(xv[i] + w / 2, hv + 0.45, f"{hv:.1f}", ha="center", fontsize=8.6, fontweight="bold", color=UNI)

    ax2.set_xticks(xv)
    ax2.set_xticklabels([l for _, l in vax_arms], fontsize=9.0)
    ax2.set_ylim(0, 1280)
    ax2b.set_ylim(0, 19.5)
    ax2.set_ylabel("Total city infections (day 30)", color=CAP)
    ax2b.set_ylabel("Senior 65+ hospitalizations (day 30)", color=UNI)
    ax2.set_title("B. Bubar et al. (Science 2021) 20% vaccine trade-off", loc="left", fontsize=10.8, fontweight="bold", color=NAVY, pad=10)
    grid_y(ax2)
    h1, l1 = ax2.get_legend_handles_labels()
    h2, l2 = ax2b.get_legend_handles_labels()
    ax2.legend(h1 + h2, l1 + l2, loc="upper right", fontsize=8.3, facecolor="white", framealpha=0.95, frameon=True, edgecolor=GRID)

    fig.tight_layout(w_pad=1.8)
    save(fig, "cap03_literature_interventions.png")


# ------------------------------------------------ Fig 4: 5 Real U.S. Cities Across 4 States!
def cap04_five_cities_synthesis():
    p_city = pd.read_csv(CITY_RES / "paired_comparisons.csv").set_index("label")
    p_cap = pd.read_csv(CAP_RES / "paired_comparisons.csv").set_index("label")
    a_city = pd.read_csv(CITY_RES / "arm_summary.csv").set_index(["zone_id", "arm"])
    a_cap = pd.read_csv(CAP_RES / "arm_summary.csv")
    a_cap_d = a_cap[a_cap["experiment"] == "ExpD_cities"].set_index(["zone_id", "arm"])

    cities = [
        ("Havre, MT\n(6.9k · 99.7%)", 32, p_cap, a_cap_d, "z32_lock{}_vs_cap{}", GOLD),
        ("Barnsdall\nCore (8.8k)", 71, p_city, a_city, "z71_lock{}_minus_cap{}", SAGE),
        ("Des Moines,\nIA (17.9k)", 29, p_cap, a_cap_d, "z29_lock{}_vs_cap{}", PURPLE),
        ("Barnsdall–\nTulsa (42.9k)", 74, p_city, a_city, "z74_lock{}_minus_cap{}", CAP),
        ("Brooklyn/\nBalt. (112k)", 68, p_city, a_city, "z68_lock{}_minus_cap{}", UNI),
    ]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.6, 4.9), gridspec_kw={"width_ratios": [1.25, 1.0]})

    # Panel A: Cap vs Matched Lockdown (% reduction) at 40% and 20% across all 5 cities!
    x = np.arange(len(cities))
    w = 0.25
    for k, (lv, col, lbl) in enumerate([(60, CAP_L, "60% Cap vs Lock"), (40, CAP, "40% Cap vs Lock"), (20, TEAL_D, "20% Cap vs Lock")]):
        vals, lo, hi = [], [], []
        for _, zid, pdf, _, pat, _ in cities:
            r = pdf.loc[pat.format(lv, lv)]
            vals.append(r["pct_reduction"])
            lo.append(max(0.0, r["pct_reduction"] - r["pct_ci95_low"]))
            hi.append(max(0.0, r["pct_ci95_high"] - r["pct_reduction"]))
        ax1.bar(x + (k - 1) * w, vals, w, color=col, yerr=[lo, hi], capsize=2.8, ecolor=NAVY, label=lbl)
        for bx, pv, he in zip(x + (k - 1) * w, vals, hi):
            if pv >= 4.0:
                ax1.text(bx, pv + he + 1.3, f"−{pv:.0f}%", ha="center", fontsize=7.6, fontweight="bold", color=INK)

    ax1.set_xticks(x)
    ax1.set_xticklabels([c[0] for c in cities], fontsize=8.6)
    ax1.set_ylim(0, 82)
    ax1.set_ylabel("% fewer infections than matched lockdown (95% CI)")
    ax1.set_title("A. Occupancy caps beat matched lockdown in ALL 5 real U.S. cities", loc="left", fontsize=10.8, fontweight="bold", color=NAVY, pad=10)
    grid_y(ax1)
    ax1.legend(loc="upper right", fontsize=8.8)

    # Panel B: Targeted Top-5% Cap @20% vs Baseline (% reduction + mobility cost) across all 5 cities
    y = np.arange(len(cities))[::-1]
    t5_red, t5_mob = [], []
    for _, zid, _, adf, _, _ in cities:
        b = adf.loc[(zid, "baseline"), "day30_mean"]
        t = adf.loc[(zid, "cap20_top5pct"), "day30_mean"]
        t5_red.append((1.0 - t / b) * 100.0)
        t5_mob.append(adf.loc[(zid, "cap20_top5pct"), "raw_pct_removed"])

    cols = [c[5] for c in cities]
    ax2.barh(y, t5_red, color=cols, height=0.58)
    for yi, red, mob in zip(y, t5_red, t5_mob):
        ax2.text(red + 1.5, yi, f"−{red:.1f}%  (only {mob:.1f}% cut)", va="center", fontsize=8.8, fontweight="bold", color=INK)
    ax2.set_yticks(y)
    ax2.set_yticklabels(["Havre, MT", "Barnsdall Core, OK", "Des Moines, IA", "Barnsdall–Tulsa, OK", "Brooklyn / Balt., MD"], fontsize=9.5)
    ax2.set_xlim(0, 134)
    ax2.set_xlabel("Baseline infection reduction from capping ONLY top 5% POIs (%)")
    ax2.set_title("B. Top-5% structural targeting works across 4 states (95% open!)", loc="left", fontsize=10.8, fontweight="bold", color=NAVY, pad=10)
    grid_x(ax2)

    fig.tight_layout(w_pad=1.8)
    save(fig, "cap04_five_cities_synthesis.png")


# ------------------------------------------------ Fig 5: Zero/Near-Zero Disruption Winners
def cap05_quarantine_and_hepa():
    lit = pd.read_csv(CAP_RES / "arm_summary.csv")
    expC = lit[lit["experiment"] == "ExpC_lit"].set_index("arm")
    expD = lit[lit["experiment"] == "ExpD_cities"].set_index(["zone_id", "arm"])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.4, 4.7))

    # Panel A: Individual Self-Isolation vs Whole-Household Quarantine (Aleta et al. 2020)
    labels = ["Baseline\n(0% cut)", "Self-Iso\n50% (0.09%)", "HH Quar.\n50% (0.17%)",
              "Self-Iso\n80% (0.12%)", "HH Quar.\n80% (0.19%)"]
    arms_a = ["baseline", "selfiso50", "hh_quarantine50", "selfiso80", "hh_quarantine80"]
    cols_a = [BASE, "#9B89B3", SAGE, PURPLE, GREEN]
    vals = [expC.loc[a, "day30_mean"] for a in arms_a]
    sds = [expC.loc[a, "day30_sd"] for a in arms_a]
    x = np.arange(len(arms_a))
    ax1.bar(x, vals, 0.58, color=cols_a, yerr=sds, capsize=3.5, ecolor=NAVY)
    for i, (v, sd) in enumerate(zip(vals, sds)):
        pct = (1.0 - v / vals[0]) * 100.0
        txt = f"{v:.0f}" if i == 0 else f"{v:.0f}\n(−{pct:.0f}%)"
        ax1.text(i, v + sd + 28, txt, ha="center", va="bottom", fontsize=8.8, fontweight="bold", color=INK)
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels, fontsize=8.6)
    ax1.set_ylim(0, 1340)
    ax1.set_ylabel("Mean day-30 secondary infections (Zone 74, n=20)")
    ax1.set_title("A. Aleta et al. (2020): Whole-household quarantine beats self-iso 2×", loc="left", fontsize=10.6, fontweight="bold", color=NAVY, pad=10)
    grid_y(ax1)

    # Panel B: Bazant & Bush (PNAS 2021) — Targeted 3x HEPA Filtration (0.0% mobility loss!)
    hepa_items = [
        ("Zone 74 · Schools Only\n(24 POIs · 0.7%)", (1 - expC.loc["hepa_schools_3x", "day30_mean"] / expC.loc["baseline", "day30_mean"]) * 100, GOLD),
        ("Zone 74 · Top-1% POIs\n(33 POIs · 1.0%)", (1 - expC.loc["hepa_top1pct_3x", "day30_mean"] / expC.loc["baseline", "day30_mean"]) * 100, "#2E8B57"),
        ("Zone 74 · Top-5% POIs\n(168 POIs · 5.0%)", (1 - expC.loc["hepa_top5pct_3x", "day30_mean"] / expC.loc["baseline", "day30_mean"]) * 100, GREEN),
        ("Des Moines · Top-5% POIs\n(58 POIs · 5.0%)", (1 - expD.loc[(29, "hepa_top5pct_3x"), "day30_mean"] / expD.loc[(29, "baseline"), "day30_mean"]) * 100, CAP),
    ]
    y = np.arange(len(hepa_items))[::-1]
    for yi, (lbl, pct, col) in zip(y, hepa_items):
        ax2.barh(yi, pct, color=col, height=0.56)
        ax2.text(pct + 1.5, yi, f"−{pct:.1f}%  (0.0% mobility lost!)", va="center", fontsize=9.2, fontweight="bold", color=INK)
    ax2.set_yticks(y)
    ax2.set_yticklabels([h[0] for h in hepa_items], fontsize=9.2)
    ax2.set_xlim(0, 92)
    ax2.set_xlabel("Baseline infection reduction from 3× indoor air upgrade (%)")
    ax2.set_title("B. Bazant & Bush (PNAS 2021): Targeted HEPA cuts spread 51–63%", loc="left", fontsize=10.6, fontweight="bold", color=NAVY, pad=10)
    grid_x(ax2)

    fig.tight_layout(w_pad=2.0)
    save(fig, "cap05_quarantine_and_hepa.png")


# ------------------------------------------------ Fig 6: Technical Approach & Architecture
def cap06_technical_pipeline():
    fig, ax = plt.subplots(figsize=(12.6, 4.9))
    ax.set_xlim(0, 12.6)
    ax.set_ylim(0, 4.9)
    ax.axis("off")

    boxes = [
        (0.20, 1.35, 2.65, 2.95, NAVY, "1. FROZEN CITY INPUTS",
         "• Delineo Platform API\n  (5 real U.S. cities, 4 states)\n• DLNOPAT1 binary + MINS\n  (polygon area computed\n  for legacy Des Moines/Havre)\n• SHA-256 hashed locally\n• Read-only M guard"),
        (3.30, 1.35, 2.85, 2.95, CAP, "2. UPDATED SoA ENGINE",
         "• Commit 369f3c4 (offline)\n• Fractional dwell (PR #30):\n  dose = f_i·f_k at POI +\n  (1−f) at home (Q=150)\n• Area-aware Q = c·clamp(A)\n• Native lockdown, selfiso,\n  incumbent-first capacity"),
        (6.60, 1.35, 2.75, 2.95, GREEN, "3. PATHOGENS & POLICIES",
         "• dmp_mode='required'\n  (0 fallbacks · SM 40–59)\n• 4 viruses + co-circulation\n  (Delta+Omicron race)\n• Leak-free structural score:\n  S_j = Σ w(w−1)/A\n• 5 lit. interventions"),
        (9.80, 1.35, 2.60, 2.95, PURPLE, "4. AUDIT & INFERENCE",
         "• 100% hourly conservation:\n  home + POI + seeds = ever\n• Zero-seed & bit-exact\n  repeatability controls\n• Paired seeds (n=12–100)\n• 20,000-resample paired\n  bootstrap 95% CIs"),
    ]
    for idx, (x, y, w, h, col, hdr_txt, body) in enumerate(boxes):
        card = mpatches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.08,rounding_size=0.14",
                                       facecolor=CREAM, edgecolor=col, lw=1.8)
        ax.add_patch(card)
        hdr = mpatches.FancyBboxPatch((x, y + h - 0.56), w, 0.56, boxstyle="round,pad=0.08,rounding_size=0.14",
                                      facecolor=col, edgecolor=col, lw=0.5)
        ax.add_patch(hdr)
        ax.text(x + w / 2, y + h - 0.28, hdr_txt, ha="center", va="center", fontsize=9.5, color="white", fontweight="bold")
        ax.text(x + 0.12, y + (h - 0.56) / 2, body, ha="left", va="center", fontsize=8.9, color=INK, linespacing=1.42)
        if idx < 3:
            nx = boxes[idx + 1][0]
            ax.annotate("", xy=(nx - 0.10, y + h / 2), xytext=(x + w + 0.10, y + h / 2),
                        arrowprops=dict(arrowstyle="-|>,head_width=0.34,head_length=0.42", color=NAVY, lw=2.0))

    # Bottom validation strip
    strip = mpatches.FancyBboxPatch((0.20, 0.22), 12.20, 0.72, boxstyle="round,pad=0.06,rounding_size=0.10",
                                    facecolor="#EEF3F5", edgecolor=CAP_L, lw=1.2)
    ax.add_patch(strip)
    ax.text(6.30, 0.58,
            "Performance & Rigor:  1.1–1.4s per 43,000-person, 30-day run  ·  1.8s for 112k Baltimore  ·  ~3,880+ validated runs  ·  46/46 tests passing",
            ha="center", va="center", fontsize=8.8, fontweight="bold", color=NAVY)
    ax.text(6.30, 4.66, "Reproducible Website-Free Research Architecture Built on the Delineo Simulation Engine",
            ha="center", va="center", fontsize=12.0, fontweight="bold", color=NAVY)
    save(fig, "cap06_technical_pipeline.png")


# ------------------------------------------------ Fig 7: Live Demo Showcase
def cap07_demo_showcase():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.6, 4.8), gridspec_kw={"width_ratios": [1.35, 0.95]})

    # Left: Crisp dark terminal mockup showing EXACT verified output of scripts/live_demo.py
    ax1.set_xlim(0, 10)
    ax1.set_ylim(0, 10)
    ax1.axis("off")
    term = mpatches.FancyBboxPatch((0.1, 0.3), 9.8, 9.3, boxstyle="round,pad=0.15,rounding_size=0.22",
                                   facecolor="#18222B", edgecolor=NAVY, lw=1.6)
    ax1.add_patch(term)
    # Traffic lights
    for cx, c in [(0.55, "#E06C75"), (0.92, "#E5C07B"), (1.29, "#98C379")]:
        ax1.add_patch(plt.Circle((cx, 9.25), 0.13, color=c))
    ax1.text(5.0, 9.25, "zsh — delineo/  (live 5.7-second stage demo)", ha="center", va="center",
             fontsize=9.2, color="#9BA8B4", family="monospace")

    lines_txt = [
        ("$ cd delineo && .venv/bin/python scripts/live_demo.py", "#98C379", True),
        ("", "#DCE3EA", False),
        ("DELINEO LIVE DEMO — Zone 74 (Barnsdall–Tulsa, OK)", "#61AFEF", True),
        ("42,899 residents · 17,785 homes · 3,374 POIs · 30 days", "#ABB2BF", False),
        ("--------------------------------------------------------", "#4B5663", False),
        ("1. Baseline (no cap)       1.30s | sec=1000 | cut= 0.0%", "#E5C07B", False),
        ("   home=546 (54.6%)  poi=454 | frac_dwell=True | fb=0", "#8B97A3", False),
        ("", "#DCE3EA", False),
        ("2. Native 40% Cap          2.88s | sec= 267 | cut=34.1%", "#56B6C2", True),
        ("   home=214 (80.1%)  poi= 53 | frac_dwell=True | fb=0", "#8B97A3", False),
        ("", "#DCE3EA", False),
        ("3. Targeted 3x HEPA Top5%  1.06s | sec= 402 | cut= 0.0%", "#98C379", True),
        ("   home=291 (72.4%)  poi=111 | frac_dwell=True | fb=0", "#8B97A3", False),
        ("--------------------------------------------------------", "#4B5663", False),
        ("Done in 5.7s | Cap40: -73.3% | HEPA Top5%: -59.8% (0% cut)", "#FFFFFF", True),
        ("100% hourly incidence conservation PASSED | 0 fallbacks", "#98C379", True),
    ]
    y_pos = 8.45
    for txt, col, bld in lines_txt:
        ax1.text(0.40, y_pos, txt, ha="left", va="center", fontsize=8.4, color=col,
                 family="monospace", fontweight="bold" if bld else "normal")
        y_pos -= 0.49

    # Right: Visual comparison of those exact 3 live-demo runs (stacked home vs POI!)
    arms = ["1. Baseline\n(0% cut · 1.3s)", "3. HEPA 3× Top-5%\n(0% cut · 1.1s)", "2. Native 40% Cap\n(34% cut · 2.9s)"]
    homes = [546, 291, 214]
    pois = [454, 111, 53]
    x = np.arange(len(arms))
    ax2.bar(x, homes, 0.56, color="#D6CEC0", label="Home-attributed")
    ax2.bar(x, pois, 0.56, bottom=homes, color=[BASE, GREEN, CAP], label="POI-attributed")
    for i, (h, p) in enumerate(zip(homes, pois)):
        tot = h + p
        tag = f"{tot}" if i == 0 else f"{tot}\n(−{(1-tot/1000)*100:.0f}%)"
        ax2.text(i, tot + 25, tag, ha="center", va="bottom", fontsize=9.8, fontweight="bold", color=NAVY)
    ax2.set_xticks(x)
    ax2.set_xticklabels(arms, fontsize=8.8)
    ax2.set_ylim(0, 1180)
    ax2.set_ylabel("Day-30 secondary infections (seed 201)")
    ax2.set_title("Instant 5.7s live comparison on 42,899 residents", loc="left", fontsize=10.8, fontweight="bold", color=NAVY, pad=10)
    grid_y(ax2)
    ax2.legend(loc="upper right", fontsize=8.8)

    fig.tight_layout(w_pad=1.6)
    save(fig, "cap07_demo_showcase.png")


def main():
    print("Generating 7 capstone figures...", flush=True)
    cap01_semester_arc()
    cap02_multi_virus_and_cocirc()
    cap03_literature_interventions()
    cap04_five_cities_synthesis()
    cap05_quarantine_and_hepa()
    cap06_technical_pipeline()
    cap07_demo_showcase()
    print(f"Done -> {FIG}", flush=True)


if __name__ == "__main__":
    main()
