"""Deep-dive deck for the occupancy-cap use case.

Reads validated tables in results/cap-deep (written by analyze_cap_deep.py and the
equal-rotation validation), plus movement inputs and emitted snapshots for seed 201.
Does not rerun the engine.

Writes:
  results/cap-deep/figures/*.png
  docs/Delineo-cap-dmp-deep-dive.pptx
  docs/Delineo-cap-dmp-deep-dive-notes.md
"""
from __future__ import annotations

import gzip
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import ListedColormap
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import cap_dmp_study as study  # noqa: E402

RES = ROOT / "results" / "cap-deep"
FIG = RES / "figures"
OUT = ROOT / "docs" / "Delineo-cap-dmp-deep-dive.pptx"
NOTES_MD = ROOT / "docs" / "Delineo-cap-dmp-deep-dive-notes.md"
FIG.mkdir(parents=True, exist_ok=True)

NAVY = "#1B3A4B"
INK = "#243038"
SLATE = "#8B97A0"
GRID = "#E6E1D8"
BASE = "#5C6B73"
CAP = "#1F6F8B"
UNI = "#C65B4A"
CAP_L = "#7FB3C4"
UNI_L = "#E3A196"
LATENT = "#D9A82E"
SHED = "#B5412F"
DONE = "#8B97A0"
HOME_C = "#E9E4DA"
SAGE = "#8FB8B0"
TITLE_C = "#5C656C"
BODY = "#3A4248"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 13,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.edgecolor": NAVY,
    "axes.labelcolor": NAVY,
    "axes.linewidth": 0.8,
    "xtick.color": NAVY,
    "ytick.color": NAVY,
    "text.color": INK,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "legend.frameon": False,
})


def save(fig, name):
    fig.savefig(FIG / name, dpi=200, facecolor="white")
    plt.close(fig)


def grid_y(ax):
    ax.yaxis.grid(True, color=GRID, lw=0.8)
    ax.set_axisbelow(True)


def grid_x(ax):
    ax.xaxis.grid(True, color=GRID, lw=0.8)
    ax.set_axisbelow(True)


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


# ---------------------------------------------------------------- data loading

def load():
    t = {
        "runs": pd.read_csv(RES / "runs.csv"),
        "daily": pd.read_csv(RES / "daily.csv"),
        "arm": pd.read_csv(RES / "arm-summary.csv"),
        "paired": pd.read_csv(RES / "paired-comparisons.csv"),
        "reach": pd.read_csv(RES / "reachability.csv"),
        "sched": pd.read_csv(RES / "schedule-sensitivity-summary.csv"),
        "traj": pd.read_csv(RES / "sampled-run-trajectories.csv"),
        "dmp": pd.read_csv(RES / "dmp-standalone-samples.csv"),
        "dmp_json": read_json(RES / "dmp-progression-summary.json"),
        "valid": read_json(RES / "validation.json"),
        "eq_runs": pd.read_csv(RES / "equal-rotation-runs.csv"),
        "eq_daily": pd.read_csv(RES / "equal-rotation-daily.csv"),
        "eq_paired": pd.read_csv(RES / "equal-rotation-paired.csv"),
        "eq_reach": pd.read_csv(RES / "equal-rotation-reachability.csv"),
        "eq_audit": pd.read_csv(RES / "equal-rotation-audit.csv"),
        "audit": pd.read_csv(RES / "audit.csv"),
        "prior": pd.read_csv(ROOT / "results" / "cap-dmp" / "runs.csv"),
    }
    assert int(t["eq_audit"].fallback_timelines.sum()) == 0
    assert int(t["audit"].fallback_timelines.sum()) == 0
    return t


def pc(t, label, metric="secondary"):
    p = t["paired"]
    row = p[(p.label == label) & (p.metric == metric)]
    assert len(row) == 1, label
    return row.iloc[0]


def eqpc(t, day, ref, trt):
    p = t["eq_paired"]
    row = p[(p.day == day) & (p.reference_arm == ref) & (p.treatment_arm == trt)]
    assert len(row) == 1
    return row.iloc[0]


def boot_mean_ci(vals, n_boot=20000, seed=20261117):
    v = np.asarray(vals, float)
    rng = np.random.default_rng(seed)
    m = v[rng.integers(0, v.size, (n_boot, v.size))].mean(1)
    return float(v.mean()), float(np.quantile(m, 0.025)), float(np.quantile(m, 0.975))


def patterns(arm):
    for base in (ROOT / "data/local/cap-deep", ROOT / "data/local/cap-deep-equal"):
        p = base / arm / "patterns.json"
        if p.exists():
            return read_json(p)
    raise FileNotFoundError(arm)


def decode_run(folder):
    """Per-hour location kind and biologically corrected state for every person."""
    with gzip.open(folder / "patterns.json.gz", "rt") as h:
        pat = json.load(h)
    with gzip.open(folder / "simdata.json.gz", "rt") as h:
        sim = json.load(h)
    meta = pat["meta"]
    pids = meta["pids"]
    n_homes = int(meta["n_homes"])
    loc_ids = meta["loc_ids"]
    minutes = sorted(int(k) for k in sim)
    n = len(pids)
    T = len(minutes)
    place = np.zeros((n, T), dtype=np.int8)  # 0 home, 1 small hall, 2 large hall
    state = np.zeros((n, T), dtype=np.int8)  # 0 S, 1 latent, 2 shedding, 3 hosp/recovered/removed
    first = {}
    for j, m in enumerate(minutes):
        loc = pat[str(m)]["loc"]
        for i, li in enumerate(loc):
            if li >= n_homes:
                place[i, j] = 1 if loc_ids[li] == "2001" else 2
        for pid, raw in sim[str(m)]["Delta"].items():
            v = int(raw)
            if pid not in first:
                first[pid] = m
            if pid not in ("0", "40") and m == first[pid] and v == 3:
                v = 1
            i = int(pid)
            if v & (8 | 16 | 32):
                state[i, j] = 3
            elif v & 2:
                state[i, j] = 2
            elif v & 1:
                state[i, j] = 1
    infect_place = {}
    for pid, m in first.items():
        if pid in ("0", "40"):
            continue
        j = minutes.index(m)
        infect_place[int(pid)] = (j, int(place[int(pid), j]))
    return minutes, place, state, infect_place


# ---------------------------------------------------------------- figures

def fig_occupancy():
    hours = list(range(24))
    def full(prof):
        out = [0] * 24
        for k, v in enumerate(prof):
            out[8 + k] = v
        return out
    fig, ax = plt.subplots(figsize=(12.4, 5.2))
    fig.subplots_adjust(left=0.08, right=0.98, top=0.90, bottom=0.14)
    series = [
        (study.BASE_ATTEND, "No cap · 4,872 person-hours", BASE, 3.2),
        (study.UNIFORM_ATTEND, "Uniform cut · 2,856 person-hours", UNI, 3.2),
        (study.CAP_ATTEND, "20% cap · 2,856 person-hours", CAP, 3.2),
    ]
    for prof, label, color, lw in series:
        y = full(prof)
        ax.step(hours + [24], y + [y[-1]], where="post", color=color, lw=lw, label=label)
    ax.axhline(8, color=CAP, lw=1, ls=(0, (3, 3)))
    ax.text(6.15, 8.7, "cap = 8 people (20% of peak 40)", color=CAP, fontsize=12)
    ax.set_xlim(6, 20)
    ax.set_ylim(0, 44)
    ax.set_xticks(range(6, 21, 2))
    ax.set_xticklabels([f"{h:02d}:00" for h in range(6, 21, 2)])
    ax.set_xlabel("Hour of day (same every day)")
    ax.set_ylabel("People in each hall")
    ax.set_title("Hourly occupancy per hall · both halls identical · person-hours are both halls over 21 days",
                 loc="left", fontsize=12.5, color=NAVY)
    ax.legend(loc="upper left", fontsize=13)
    grid_y(ax)
    save(fig, "occupancy.png")


def fig_heatmaps(t):
    arms = [
        ("cap20", "Fixed admission · 20% cap", CAP),
        ("uniform20", "Fixed admission · uniform cut", UNI),
        ("lottery_cap20", "Daily lottery · 20% cap", CAP),
        ("equal_cap20", "Equal rotation · 20% cap", CAP),
    ]
    days = 7
    fig, axes = plt.subplots(2, 2, figsize=(12.4, 5.7), sharex=True, sharey=True)
    fig.subplots_adjust(left=0.07, right=0.99, top=0.89, bottom=0.14, hspace=0.45, wspace=0.05)
    for ax, (arm, label, color) in zip(axes.flat, arms):
        pat = patterns(arm)
        M = np.zeros((40, days * 24))
        for h in range(days * 24):
            fr = pat[str((h + 1) * 60)]
            for pid in fr["places"].get("2001", []):
                M[int(pid), h] = 1
        cmap = ListedColormap(["#F4F1EB", color])
        ax.imshow(M, aspect="auto", cmap=cmap, interpolation="nearest", vmin=0, vmax=1)
        for k in range(1, 10):
            ax.axhline(4 * k - 0.5, color="white", lw=0.8)
        unique = int((M.sum(1) > 0).sum())
        hh = len({i // 4 for i in range(40) if M[i].sum() > 0})
        ax.set_title(f"{label}\n{unique} of 40 people · {hh} of 10 households enter in week 1",
                     loc="left", fontsize=11.5, color=NAVY)
        ax.set_xticks([d * 24 + 12 for d in range(days)])
        ax.set_xticklabels([f"Day {d+1}" for d in range(days)], fontsize=10.5)
        ax.set_yticks([0, 39])
        ax.set_yticklabels(["0", "39"], fontsize=10.5)
    for ax in axes[:, 0]:
        ax.set_ylabel("Person (small-hall group)", fontsize=11)
    fig.text(0.07, 0.015, "Colored cell = person inside the small hall that hour, days 1–7 · rows grouped by household · large-hall group is the same",
             fontsize=11, color=INK)
    save(fig, "attendance_heatmaps.png")


def fig_day_flows():
    base_pat = patterns("baseline")
    arms = [("baseline", "No cap", BASE), ("uniform20", "Uniform cut", UNI), ("cap20", "20% cap", CAP)]
    day = 7  # day index 7 = Day 8
    hours = np.arange(7, 20)
    fig, axes = plt.subplots(1, 3, figsize=(12.4, 5.0), sharey=True)
    fig.subplots_adjust(left=0.07, right=0.99, top=0.80, bottom=0.15, wspace=0.08)
    move_totals = {}
    loc_colors = [HOME_C, "#F0B98E", NAVY, "#8FB8B0"]
    loc_labels = ["Home (scheduled)", "Home (sent home by policy)", "Small hall (100 m²)", "Large hall (1,000 m²)"]
    for ax, (arm, label, color) in zip(axes, arms):
        pat = patterns(arm)
        home_always, displaced, small, large = [], [], [], []
        for h in hours:
            key = str((day * 24 + h + 1) * 60)
            fr = pat[key]
            bfr = base_pat[key]
            in_hall = set(fr["places"].get("2001", [])) | set(fr["places"].get("2002", []))
            b_hall = set(bfr["places"].get("2001", [])) | set(bfr["places"].get("2002", []))
            disp = len(b_hall - in_hall)
            s = len(fr["places"].get("2001", []))
            l = len(fr["places"].get("2002", []))
            displaced.append(disp)
            small.append(s)
            large.append(l)
            home_always.append(80 - disp - s - l)
        bottom = np.zeros(len(hours))
        for vals, c, lab in zip((home_always, displaced, small, large), loc_colors, loc_labels):
            ax.bar(hours, vals, bottom=bottom, width=0.9, color=c, label=lab)
            bottom += np.array(vals)
        # count moves over 21 days
        prev = None
        moves = 0
        for h in range(21 * 24):
            fr = pat[str((h + 1) * 60)]
            cur = {}
            for k, ids in fr["places"].items():
                for p in ids:
                    cur[p] = k
            if prev is not None:
                for p in map(str, range(80)):
                    if cur.get(p, "home") != prev.get(p, "home"):
                        moves += 1
            prev = cur
        move_totals[arm] = moves
        ax.set_title(f"{label}\n{moves:,} location changes in 21 days", loc="left", fontsize=12.5, color=color)
        ax.set_xlim(6.4, 19.6)
        ax.set_ylim(0, 80)
        ax.set_xticks([8, 10, 12, 14, 16, 18])
        ax.set_xticklabels(["08", "10", "12", "14", "16", "18"])
    axes[1].set_xlabel("Hour of day 8 · outside 08:00–18:00 everyone is home")
    axes[0].set_ylabel("People (all 80)")
    h, l = axes[2].get_legend_handles_labels()
    fig.legend(h, l, loc="upper left", bbox_to_anchor=(0.07, 0.995), ncol=4, fontsize=11.5)
    save(fig, "day_flows.png")
    return move_totals


def household_hours(arm, days=21):
    pat = patterns(arm)
    hh = np.zeros(10)
    for h in range(days * 24):
        for pid in pat[str((h + 1) * 60)]["places"].get("2001", []):
            hh[int(pid) // 4] += 1
    return hh


def fig_connectivity():
    arms = [
        ("cap20", "Fixed · 20% cap", CAP),
        ("uniform20", "Fixed · uniform cut", UNI),
        ("lottery_cap20", "Daily lottery · 20% cap", CAP),
        ("equal_cap20", "Equal rotation · 20% cap", CAP),
    ]
    fig, axes = plt.subplots(1, 4, figsize=(12.4, 4.6))
    fig.subplots_adjust(left=0.01, right=0.99, top=0.82, bottom=0.15, wspace=0.05)
    for ax, (arm, label, color) in zip(axes, arms):
        hh = household_hours(arm)
        ax.set_xlim(-1.45, 1.45)
        ax.set_ylim(-1.45, 1.45)
        ax.set_aspect("equal")
        ax.axis("off")
        ax.add_patch(Rectangle((-0.32, -0.22), 0.64, 0.44, color=color, zorder=3))
        ax.text(0, 0, "Small\nhall", ha="center", va="center", color="white", fontsize=11, zorder=4, weight="bold")
        maxh = hh.max()
        for k in range(10):
            ang = np.pi / 2 - 2 * np.pi * k / 10
            x, y = 1.08 * np.cos(ang), 1.08 * np.sin(ang)
            on = hh[k] > 0
            if on:
                ax.plot([0, x * 0.82], [0, y * 0.82], color=color, lw=0.6 + 6 * hh[k] / maxh, alpha=0.8, zorder=1,
                        solid_capstyle="round")
            fc = "white" if on else "#EEEAE3"
            ec = color if on else "#C9C3B8"
            ax.add_patch(FancyBboxPatch((x - 0.17, y - 0.12), 0.34, 0.24, boxstyle="round,pad=0.02",
                                        fc=fc, ec=ec, lw=1.6, zorder=2))
            ax.text(x, y, f"H{k}", ha="center", va="center", fontsize=9.5,
                    color=NAVY if on else "#A9A296", zorder=3)
            if k == 0:
                ax.text(x, y + 0.2, "index case", ha="center", va="bottom", fontsize=8.5, color=SHED)
        n_on = int((hh > 0).sum())
        ax.set_title(f"{label}\n{n_on} of 10 households connected", fontsize=11.5, color=NAVY)
    fig.text(0.01, 0.015, "Line width = household's hall person-hours, days 1–21. Grey box = no member ever enters the hall.\n"
             "Small-hall group shown; the large-hall group is identical.", fontsize=11, color=INK)
    save(fig, "connectivity.png")


def fig_dmp_diagram():
    fig, ax = plt.subplots(figsize=(12.4, 5.0))
    fig.subplots_adjust(left=0.005, right=0.995, top=0.995, bottom=0.005)
    ax.set_xlim(0, 13.4)
    ax.set_ylim(0, 5.25)
    ax.set_aspect("auto")
    ax.axis("off")
    W, H = 1.85, 0.9
    nodes = {
        "Infected": (1.1, 2.75, LATENT, "Infected\n(latent)"),
        "IA": (4.2, 4.4, SHED, "Infectious\nasymptomatic"),
        "IS": (4.2, 1.1, SHED, "Infectious\nsymptomatic"),
        "Hosp": (7.4, 1.1, DONE, "Hospitalized"),
        "ICU": (10.0, 1.1, DONE, "ICU"),
        "Rec": (10.0, 4.4, "#6F9D7E", "Recovered"),
        "Dead": (12.3, 2.75, "#5C4A4A", "Deceased"),
    }
    for k, (x, y, c, lab) in nodes.items():
        ax.add_patch(FancyBboxPatch((x - W / 2, y - H / 2), W, H, boxstyle="round,pad=0.04",
                                    fc=c, ec="none", zorder=2))
        ax.text(x, y, lab, ha="center", va="center", color="white", fontsize=12.5, weight="bold", zorder=3)

    def edge_point(x, y, dx, dy):
        hw, hh = W / 2 + 0.06, H / 2 + 0.06
        s = min(hw / abs(dx) if dx else np.inf, hh / abs(dy) if dy else np.inf)
        return x + dx * s, y + dy * s

    def arrow(a, b, text, pos, ha="center"):
        xa, ya = nodes[a][:2]
        xb, yb = nodes[b][:2]
        dx, dy = xb - xa, yb - ya
        p0 = edge_point(xa, ya, dx, dy)
        p1 = edge_point(xb, yb, -dx, -dy)
        ax.add_patch(FancyArrowPatch(p0, p1, arrowstyle="-|>", mutation_scale=18, lw=1.6, color=NAVY,
                                     shrinkA=0, shrinkB=1, zorder=1))
        ax.text(pos[0], pos[1], text, ha=ha, va="center", fontsize=11, color=NAVY,
                bbox=dict(fc="white", ec="none", pad=1.2), zorder=4)

    arrow("Infected", "IA", "25%\nT(3, 5, 7)", (2.1, 3.95))
    arrow("Infected", "IS", "75%\nT(3, 5, 7)", (2.1, 1.55))
    arrow("IA", "Rec", "100% · T(7, 10, 14)", (7.1, 4.72))
    arrow("IS", "Hosp", "18% · T(6, 9, 12)", (5.8, 0.38))
    arrow("IS", "Rec", "82% · T(6, 9, 12)", (6.15, 2.95))
    arrow("Hosp", "ICU", "35% · T(4, 7, 10)", (8.7, 0.38))
    arrow("Hosp", "Rec", "65% · T(4, 7, 10)", (8.15, 2.35))
    arrow("ICU", "Rec", "65%\nT(10, 14, 21)", (10.15, 2.75), ha="left")
    arrow("ICU", "Dead", "35%\nT(10, 14, 21)", (12.2, 1.4))
    save(fig, "dmp_machine.png")


def tri_pdf(x, a, c, b):
    y = np.where((x >= a) & (x < c), 2 * (x - a) / ((b - a) * (c - a)), 0.0)
    y = np.where((x >= c) & (x <= b), 2 * (b - x) / ((b - a) * (b - c)), y)
    return y


def fig_dmp_durations(t):
    d = t["dmp"]
    tr = t["traj"]
    tr = tr[tr.latent_duration_days.notna()]
    fig, axes = plt.subplots(1, 2, figsize=(12.4, 4.9))
    fig.subplots_adjust(left=0.07, right=0.99, top=0.84, bottom=0.15, wspace=0.18)
    ax = axes[0]
    bins = np.arange(3, 7.01, 0.125)
    ax.hist(d.latent_days, bins=bins, density=True, color=LATENT, alpha=0.55, label="Standalone draws, n = 50,000")
    ax.hist(tr.latent_duration_days, bins=bins, density=True, histtype="step", color=NAVY, lw=1.6,
            label=f"Simulated agents, n = {len(tr):,}")
    xs = np.linspace(3, 7, 300)
    ax.plot(xs, tri_pdf(xs, 3, 5, 7), color=INK, lw=1.2, ls="--", label="Triangular(3, 5, 7)")
    ax.set_xlabel("Days from infection to first shedding")
    ax.set_ylabel("Density")
    ax.set_title("Latent period · mode 5, mean 5.0", loc="left", fontsize=12.5, color=NAVY)
    ax.set_ylim(0, 0.68)
    ax.legend(fontsize=10.5, loc="upper left", ncol=1)
    ax = axes[1]
    sym = d[d.pathway.str.contains("Symptomatic")].infectious_days
    asym = d[d.pathway.str.contains("Asymptomatic")].infectious_days
    bins = np.arange(6, 14.01, 0.25)
    ax.hist(sym, bins=bins, density=True, color=SHED, alpha=0.45, label=f"Symptomatic (75%), mean {sym.mean():.2f}")
    ax.hist(asym, bins=bins, density=True, color=CAP, alpha=0.45, label=f"Asymptomatic (25%), mean {asym.mean():.2f}")
    xs = np.linspace(6, 14, 300)
    ax.plot(xs, tri_pdf(xs, 6, 9, 12), color=SHED, lw=1.2, ls="--")
    ax.plot(xs, tri_pdf(xs, 7, 10, 14), color=CAP, lw=1.2, ls="--")
    ax.set_xlabel("Days shedding")
    ax.set_title("Infectious period · DB 'mean' is the triangle's mode", loc="left", fontsize=12.5, color=NAVY)
    ax.set_ylim(0, 0.44)
    ax.legend(fontsize=10.5, loc="upper right")
    fig.suptitle("Standalone draws = single-person samples from machine 59, not epidemic runs · agents = infected people in seeds 201–210",
                 x=0.07, ha="left", fontsize=11, color=INK, y=0.985)
    save(fig, "dmp_durations.png")


def fig_trajectories(dec):
    cmap = ListedColormap([HOME_C, "#BFC5C9", "#F1DFA0", LATENT, "#EDB3A8", SHED, "#D5DADD", DONE])
    fig, axes = plt.subplots(1, 2, figsize=(12.4, 5.5), sharey=True)
    fig.subplots_adjust(left=0.07, right=0.99, top=0.83, bottom=0.16, wspace=0.06)
    for ax, (arm, label) in zip(axes, [("uniform20", "Fixed admission · uniform cut"), ("cap20", "Fixed admission · 20% cap")]):
        minutes, place, state, inf = dec[arm]
        T = 21 * 24
        code = state[:40, :T] * 2 + (place[:40, :T] > 0)
        ax.imshow(code, aspect="auto", cmap=cmap, vmin=0, vmax=7, interpolation="nearest")
        for k in range(1, 10):
            ax.axhline(4 * k - 0.5, color="white", lw=0.7)
        n_home = n_hall = 0
        for pid, (j, pl) in inf.items():
            if pid < 40 and j < T:
                mk = "^" if pl else "o"
                ax.scatter(j, pid, marker=mk, s=26, facecolor="black" if pl else "white", edgecolor="black", lw=0.8, zorder=3)
                n_hall += pl > 0
                n_home += pl == 0
        ax.set_title(f"{label} · seed 201\n{n_home + n_hall} new infections: {n_hall} charged to the hall, {n_home} to a home",
                     loc="left", fontsize=11.5, color=NAVY)
        ax.set_xticks([d * 24 for d in (0, 7, 14, 21)])
        ax.set_xticklabels(["0", "7", "14", "21"])
        ax.set_xlabel("Day")
        ax.set_yticks([0, 39])
    axes[0].set_ylabel("Person (small-hall group, by household)")
    from matplotlib.patches import Patch
    from matplotlib.lines import Line2D
    handles = [Patch(color=HOME_C, label="Susceptible"), Patch(color=LATENT, label="Latent"),
               Patch(color=SHED, label="Shedding"), Patch(color=DONE, label="Hospital / recovered"),
               Line2D([], [], marker="^", ls="", mfc="black", mec="black", label="Infected in hall"),
               Line2D([], [], marker="o", ls="", mfc="white", mec="black", label="Infected at home")]
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.07, 0.995), ncol=6, fontsize=10.5)
    fig.text(0.07, 0.012, "Darker shade = in the hall that hour; lighter = at home. Marker = hour and room where the infection was charged.\n"
             "The engine does not record who infected whom, so no person-to-person links are drawn.", fontsize=10.5, color=INK)
    save(fig, "trajectories.png")


def fig_primary(t):
    r = t["runs"]
    u = r[(r.arm == "uniform20") & (r.day == 21)].set_index("seed").secondary
    c = r[(r.arm == "cap20") & (r.day == 21)].set_index("seed").secondary
    d = u - c
    p = pc(t, "PRIMARY_day21_fixed_uniform20_minus_cap20")
    fig, axes = plt.subplots(1, 2, figsize=(12.4, 5.2), gridspec_kw=dict(width_ratios=[1, 1.25]))
    fig.subplots_adjust(left=0.07, right=0.98, top=0.86, bottom=0.14, wspace=0.25)
    ax = axes[0]
    rng = np.random.default_rng(1)
    jit = rng.uniform(-0.06, 0.06, len(u))
    for k, s in enumerate(u.index):
        ax.plot([0 + jit[k], 1 + jit[k]], [u[s], c[s]], color="#9AA4AA", lw=0.6, alpha=0.5)
    ax.scatter(0 + jit, u.values, color=UNI, s=16, zorder=3)
    ax.scatter(1 + jit, c.values, color=CAP, s=16, zorder=3)
    ax.axhline(14, color=CAP, ls=(0, (3, 3)), lw=1)
    ax.text(1.17, 14.6, "cap's ceiling: 14", color=CAP, fontsize=10.5)
    ax.set_xticks([0, 1])
    ax.set_xticklabels(["Uniform cut", "20% cap"])
    ax.set_xlim(-0.35, 1.6)
    ax.set_ylabel("Secondary infections by day 21")
    ax.set_title("Each line = one seed, both policies", loc="left", fontsize=12.5, color=NAVY)
    grid_y(ax)
    ax = axes[1]
    bins = np.arange(d.min() - 0.5, d.max() + 1.5, 1)
    ax.hist(d, bins=bins, color="#7E8C94", alpha=0.85)
    ax.axvline(0, color=INK, lw=1)
    ax.axvline(p.mean_diff_ref_minus_trt, color=NAVY, lw=2)
    ax.axvspan(p.ci95_diff_low, p.ci95_diff_high, color=NAVY, alpha=0.15)
    ax.text(p.mean_diff_ref_minus_trt + 0.6, ax.get_ylim()[1] * 0.92,
            f"mean {p.mean_diff_ref_minus_trt:.1f}\n95% CI {p.ci95_diff_low:.1f}–{p.ci95_diff_high:.1f}",
            color=NAVY, fontsize=12, va="top")
    ax.set_xlabel("Uniform − cap, secondary infections (positive = cap lower)")
    ax.set_ylabel("Seeds")
    ax.set_title(f"Paired difference · cap lower on {int(p.trt_strictly_lower_seeds)}/100, ties {int(p.ties)}",
                 loc="left", fontsize=12.5, color=NAVY)
    fig.suptitle("Primary comparison · fixed admission · day 21 · n = 100 independent seeds (201–300) · CI = bootstrap over seed pairs",
                 x=0.07, ha="left", fontsize=11.5, color=INK, y=0.985)
    save(fig, "primary.png")


def fig_curves(t):
    dl = t["daily"]
    arms = [("baseline", "No cap", BASE), ("uniform20", "Uniform cut", UNI), ("cap20", "20% cap", CAP)]
    fig, axes = plt.subplots(1, 2, figsize=(12.4, 5.2), gridspec_kw=dict(width_ratios=[1.45, 1]))
    fig.subplots_adjust(left=0.07, right=0.97, top=0.86, bottom=0.14, wspace=0.22)
    for arm, label, color in arms:
        g = dl[dl.arm == arm].groupby("day")
        m = g.secondary.mean()
        lo = g.secondary.quantile(0.025)
        hi = g.secondary.quantile(0.975)
        axes[0].fill_between(m.index, lo, hi, color=color, alpha=0.15, lw=0, step="post")
        axes[0].plot(m.index, m.values, color=color, lw=2.8, label=label)
        axes[0].text(42.6, m.loc[42], f"{m.loc[42]:.1f}", color=color, va="center", fontsize=12)
        a = g.bio_active.mean()
        axes[1].plot(a.index, a.values, color=color, lw=2.6, label=label)
    for ax in axes:
        ax.axvline(21, color=SLATE, lw=1, ls=(0, (3, 3)))
        ax.set_xlim(0, 45)
        ax.set_xticks([0, 7, 14, 21, 28, 35, 42])
        ax.set_xlabel("Day")
        grid_y(ax)
    axes[0].set_ylabel("Cumulative secondary infections")
    axes[0].set_title("Line = mean · band = 2.5–97.5% of runs", loc="left", fontsize=12.5, color=NAVY)
    axes[0].legend(loc="upper left", fontsize=12)
    axes[0].text(21.4, 2, "primary endpoint", color=SLATE, fontsize=10.5)
    axes[1].set_ylabel("Latent + shedding now (mean)")
    axes[1].set_title("Still active", loc="left", fontsize=12.5, color=NAVY)
    fig.suptitle("Fixed admission · n = 100 seeds per arm · 42-day window, so day-42 totals are not final outbreak sizes where infections remain",
                 x=0.07, ha="left", fontsize=11.5, color=INK, y=0.985)
    save(fig, "curves42.png")


def fig_reach(t):
    rows = [
        ("cap20", "Fixed · 20% cap", CAP),
        ("cap40", "Fixed · 40% cap", CAP),
        ("cap60", "Fixed · 60% cap", CAP),
        ("uniform20", "Fixed · uniform (20%)", UNI),
        ("uniform40", "Fixed · uniform (40%)", UNI),
        ("uniform60", "Fixed · uniform (60%)", UNI),
        ("lottery_cap20", "Lottery · 20% cap", CAP_L),
        ("lottery_uniform20", "Lottery · uniform", UNI_L),
        ("baseline", "No cap", BASE),
    ]
    reach = t["reach"].set_index("arm")
    r = t["runs"]
    fig, ax = plt.subplots(figsize=(12.4, 5.3))
    fig.subplots_adjust(left=0.20, right=0.97, top=0.88, bottom=0.12)
    rng = np.random.default_rng(3)
    for k, (arm, label, color) in enumerate(rows):
        y = len(rows) - 1 - k
        ceil = int(reach.loc[arm, "reachable_total_sec_42"])
        ax.barh(y, ceil, height=0.62, color="#EFEBE4", zorder=1)
        ax.plot([ceil, ceil], [y - 0.31, y + 0.31], color=INK, lw=2, zorder=2)
        v = r[(r.arm == arm) & (r.day == 42)].secondary.values
        ax.scatter(v + rng.uniform(-0.3, 0.3, v.size), y + rng.uniform(-0.22, 0.22, v.size), s=10, color=color,
                   alpha=0.75, zorder=3, lw=0)
        hit = float(np.mean(v == ceil))
        ax.text(80.5, y, f"ceiling {ceil} · {hit:.0%} of runs reach it · n={v.size}", va="center", fontsize=10.5, color=INK)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([lab for _, lab, _ in rows][::-1], fontsize=11.5)
    ax.set_xlim(0, 112)
    ax.set_xticks([0, 14, 30, 46, 62, 78])
    ax.set_xlabel("Secondary infections by day 42 (dots = runs) · grey bar = people reachable from the index cases")
    ax.set_title("Reachability ceiling = everyone linked to an index case by any shared home or hall hour, days 1–42",
                 loc="left", fontsize=12, color=NAVY)
    grid_x(ax)
    save(fig, "reachability.png")


def fig_admission_forest(t):
    rows = [
        ("Fixed admission\nn = 100 seeds", 100,
         pc(t, "PRIMARY_day21_fixed_uniform20_minus_cap20"), pc(t, "day42_fixed_uniform20_minus_cap20")),
        ("Daily lottery, regulars favored\nn = 100 seeds", 100,
         pc(t, "day21_lottery_uniform20_minus_cap20"), pc(t, "day42_lottery_uniform20_minus_cap20")),
        ("Equal rotation, all equally likely\nn = 20 seeds", 20,
         eqpc(t, 21, "equal_uniform20", "equal_cap20"), eqpc(t, 42, "equal_uniform20", "equal_cap20")),
    ]
    fig, ax = plt.subplots(figsize=(12.4, 4.9))
    fig.subplots_adjust(left=0.24, right=0.80, top=0.88, bottom=0.15)
    for k, (label, n, d21, d42) in enumerate(rows):
        y = len(rows) - 1 - k
        for dy, d, mk, col in ((0.13, d21, "o", NAVY), (-0.13, d42, "s", "#7E8C94")):
            ax.plot([d.ci95_diff_low, d.ci95_diff_high], [y + dy, y + dy], color=col, lw=2.2)
            ax.scatter(d.mean_diff_ref_minus_trt, y + dy, marker=mk, s=70, color=col, zorder=3)
        ax.text(23.2, y + 0.13, f"day 21: {d21.mean_diff_ref_minus_trt:.1f} ({d21.ci95_diff_low:.1f} to {d21.ci95_diff_high:.1f})",
                va="center", fontsize=11, color=NAVY)
        ax.text(23.2, y - 0.13, f"day 42: {d42.mean_diff_ref_minus_trt:.1f} ({d42.ci95_diff_low:.1f} to {d42.ci95_diff_high:.1f})",
                va="center", fontsize=11, color="#5E6B72")
    ax.axvline(0, color=INK, lw=1)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([r[0] for r in rows][::-1], fontsize=12)
    ax.set_xlim(-6, 23)
    ax.set_xlabel("Uniform − cap, secondary infections (positive = cap prevents more)")
    ax.set_title("Mean paired difference · bar = 95% bootstrap CI over seed pairs · circle day 21, square day 42",
                 loc="left", fontsize=12, color=NAVY)
    grid_x(ax)
    save(fig, "admission_forest.png")


def fig_schedules(t):
    s = t["sched"]
    fig, axes = plt.subplots(1, 2, figsize=(12.4, 4.7), sharey=True)
    fig.subplots_adjust(left=0.15, right=0.98, top=0.84, bottom=0.15, wspace=0.08)
    for ax, day in zip(axes, (21, 42)):
        sub = s[s.day == day].reset_index(drop=True)
        for k, row in sub.iterrows():
            ax.plot([row.ci95_diff_low, row.ci95_diff_high], [k, k], color=NAVY, lw=2)
            ax.scatter(row.mean_diff_ref_minus_trt, k, color=NAVY, s=50, zorder=3)
        gm = sub.mean_diff_ref_minus_trt.mean()
        ax.axvline(gm, color=CAP, lw=1.5, ls=(0, (4, 3)))
        ax.text(gm + 0.4, len(sub) - 0.4, f"mean of 6 = {gm:.1f}", color=CAP, fontsize=11)
        ax.axvline(0, color=INK, lw=1)
        ax.set_yticks(range(len(sub)))
        ax.set_yticklabels([f"Schedule {i+1}" + (" (primary)" if i == 0 else "") for i in range(len(sub))], fontsize=11)
        ax.set_xlim(-3, 32)
        ax.set_xlabel("Uniform − cap, secondary infections")
        ax.set_title(f"Day {day}", loc="left", fontsize=13, color=NAVY)
        grid_x(ax)
    fig.suptitle("Six independent lottery schedules × the same 20 epidemic seeds (201–220) · dot = mean · bar = 95% bootstrap CI within schedule",
                 x=0.10, ha="left", fontsize=11.5, color=INK, y=0.985)
    save(fig, "schedules.png")


def fig_attribution(t):
    r = t["runs"]
    e = t["eq_runs"]
    rows = [
        ("No cap (n=100)", r, "baseline"),
        ("Fixed · uniform (100)", r, "uniform20"),
        ("Fixed · 20% cap (100)", r, "cap20"),
        ("Lottery · uniform (100)", r, "lottery_uniform20"),
        ("Lottery · 20% cap (100)", r, "lottery_cap20"),
        ("Equal · uniform (20)", e, "equal_uniform20"),
        ("Equal · 20% cap (20)", e, "equal_cap20"),
    ]
    fig, ax = plt.subplots(figsize=(12.4, 5.0))
    fig.subplots_adjust(left=0.21, right=0.97, top=0.86, bottom=0.13)
    for k, (label, df, arm) in enumerate(rows):
        y = len(rows) - 1 - k
        g = df[(df.arm == arm) & (df.day == 21)]
        h, s, l = g.home_attributed.mean(), g.small_hall_attributed.mean(), g.large_hall_attributed.mean()
        ax.barh(y, h, color="#C9BFAE", height=0.62)
        ax.barh(y, s, left=h, color=NAVY, height=0.62)
        ax.barh(y, l, left=h + s, color="#8FB8B0", height=0.62)
        ax.text(h + s + l + 0.6, y, f"{h:.1f} home · {s:.1f} small · {l:.1f} large  ({h/(h+s+l):.0%} home)",
                va="center", fontsize=10.5, color=INK)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([x[0] for x in rows][::-1], fontsize=11.5)
    ax.set_xlim(0, 70)
    ax.set_xlabel("Mean secondary infections by day 21, by the room where each was charged")
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color="#C9BFAE", label="Home"), Patch(color=NAVY, label="Small hall (100 m²)"),
                       Patch(color="#8FB8B0", label="Large hall (1,000 m²)")], loc="lower right", fontsize=11)
    ax.set_title("Charged room = where the successful hourly draw happened · not a person-to-person chain", loc="left",
                 fontsize=12, color=NAVY)
    grid_x(ax)
    save(fig, "attribution.png")


def fig_tradeoff(t):
    r = t["runs"]
    ph = {"baseline": 9744, "cap20": 5712, "uniform20": 5712, "cap40": 7560, "uniform40": 7560, "cap60": 8400, "uniform60": 8400}
    fig, axes = plt.subplots(1, 2, figsize=(12.4, 4.9), sharey=True)
    fig.subplots_adjust(left=0.08, right=0.98, top=0.84, bottom=0.15, wspace=0.08)
    for ax, day in zip(axes, (21, 42)):
        for fam, color, label in (("cap", CAP, "Cap (20/40/60% of peak)"), ("uniform", UNI, "Uniform cut, same hours")):
            xs, ms, los, his = [], [], [], []
            for lvl in (20, 40, 60):
                arm = f"{fam}{lvl}"
                v = r[(r.arm == arm) & (r.day == day)].secondary
                m, lo, hi = boot_mean_ci(v)
                xs.append(100 * ph[arm] / 9744)
                ms.append(m); los.append(lo); his.append(hi)
            vb = r[(r.arm == "baseline") & (r.day == day)].secondary
            mb, lob, hib = boot_mean_ci(vb)
            xs.append(100.0); ms.append(mb); los.append(lob); his.append(hib)
            ax.plot(xs, ms, color=color, lw=2.4, marker="o", label=label)
            ax.vlines(xs, los, his, color=color, lw=2)
        for lvl, x in ((20, 58.6), (40, 77.6), (60, 86.2)):
            ax.text(x, 3, f"{lvl}%", ha="center", fontsize=10, color=SLATE)
        ax.set_xlim(55, 102)
        ax.set_ylim(0, 68)
        ax.set_xlabel("Venue person-hours kept (% of no-cap)")
        ax.set_title(f"Day {day}", loc="left", fontsize=13, color=NAVY)
        grid_y(ax)
    axes[0].set_ylabel("Mean secondary infections")
    axes[0].legend(loc="upper left", fontsize=11)
    fig.suptitle("Fixed admission · bars = 95% bootstrap CI of the mean · n = 100 seeds at 20% and no cap, 20 seeds at 40% and 60%",
                 x=0.08, ha="left", fontsize=11.5, color=INK, y=0.985)
    save(fig, "tradeoff.png")


def fig_ventilation(t):
    labels = [("4.5", "q4.5", "Half (Q = 450 / 4,500)"), ("9", "q9_sub20", "Default (Q = 900 / 9,000)"), ("18", "q18", "Double (Q = 1,800 / 18,000)")]
    arm_t = t["arm"].set_index(["arm", "day"])
    fig, axes = plt.subplots(1, 2, figsize=(12.4, 4.6), gridspec_kw=dict(width_ratios=[1.15, 1]))
    fig.subplots_adjust(left=0.20, right=0.98, top=0.84, bottom=0.15, wspace=0.22)
    ax = axes[0]
    for k, (q, tag, lab) in enumerate(labels):
        y = 2 - k
        for dy, day, mk, col in ((0.12, 21, "o", NAVY), (-0.12, 42, "s", "#7E8C94")):
            d = pc(t, f"day{day}_{tag}_uniform20_minus_cap20")
            ax.plot([d.ci95_diff_low, d.ci95_diff_high], [y + dy, y + dy], color=col, lw=2.2)
            ax.scatter(d.mean_diff_ref_minus_trt, y + dy, marker=mk, color=col, s=60, zorder=3)
    ax.axvline(0, color=INK, lw=1)
    ax.set_yticks([0, 1, 2])
    ax.set_yticklabels([l[2] for l in labels][::-1], fontsize=11)
    ax.set_xlim(-2, 30)
    ax.set_xlabel("Uniform − cap, secondary infections")
    ax.set_title("Cap advantage · circle day 21 · square day 42", loc="left", fontsize=12, color=NAVY)
    grid_x(ax)
    ax = axes[1]
    w = 0.26
    for j, (arm, color, lab) in enumerate((("baseline", BASE, "No cap"), ("uniform20", UNI, "Uniform"), ("cap20", CAP, "20% cap"))):
        vals = []
        for q, tag, _ in labels:
            a = arm if q == "9" else f"{arm}_q{q}"
            vals.append(arm_t.loc[(a, 21), "mean_secondary"] if q != "9" else
                        t["runs"][(t["runs"].arm == arm) & (t["runs"].day == 21) & (t["runs"].seed <= 220)].secondary.mean())
        ax.bar(np.arange(3) + (j - 1) * w, vals, width=w, color=color, label=lab)
    ax.set_xticks(range(3))
    ax.set_xticklabels(["Half", "Default", "Double"])
    ax.set_ylabel("Mean secondary, day 21")
    ax.set_title("Levels move; ranking holds", loc="left", fontsize=12, color=NAVY)
    ax.legend(fontsize=10.5, loc="upper right")
    grid_y(ax)
    fig.suptitle("Hall ventilation coefficient × floor area · homes fixed at Q = 150 · n = 20 paired seeds (201–220) at each level · CI = bootstrap",
                 x=0.07, ha="left", fontsize=11.5, color=INK, y=0.985)
    save(fig, "ventilation.png")


# ---------------------------------------------------------------- deck helpers

def rgb(v):
    v = v.lstrip("#")
    return RGBColor(int(v[0:2], 16), int(v[2:4], 16), int(v[4:6], 16))


def add_text(slide, text, x, y, w, h, size, color=BODY, bold=False, align=PP_ALIGN.LEFT):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    f = box.text_frame
    f.word_wrap = True
    p = f.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = text
    r.font.size = Pt(size)
    r.font.color.rgb = rgb(color)
    r.font.bold = bold
    r.font.name = "Calibri"
    return box


def lines(slide, x, y, w, h, items, size=18, color=BODY, spacing=8):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    f = box.text_frame
    f.word_wrap = True
    for i, item in enumerate(items):
        p = f.paragraphs[0] if i == 0 else f.add_paragraph()
        p.space_after = Pt(spacing)
        r = p.add_run()
        r.text = item
        r.font.size = Pt(size)
        r.font.color.rgb = rgb(color)
        r.font.name = "Calibri"
    return box


def rect(slide, x, y, w, h, fill):
    s = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid()
    s.fill.fore_color.rgb = rgb(fill)
    s.line.fill.background()
    return s


def table(slide, x, y, w, rows, col_w, size=12, row_h=0.34):
    shape = slide.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w), Inches(row_h * len(rows)))
    tb = shape.table
    for j, cw in enumerate(col_w):
        tb.columns[j].width = Inches(cw)
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            cell = tb.cell(i, j)
            cell.text = str(val)
            cell.fill.solid()
            cell.fill.fore_color.rgb = rgb("#E9E4DA" if i == 0 else ("#FFFFFF" if i % 2 else "#F7F5F0"))
            for p in cell.text_frame.paragraphs:
                for r in p.runs:
                    r.font.size = Pt(size)
                    r.font.name = "Calibri"
                    r.font.bold = i == 0
                    r.font.color.rgb = rgb(INK)
    return shape


class Deck:
    def __init__(self):
        self.prs = Presentation()
        self.prs.slide_width = Inches(13.333)
        self.prs.slide_height = Inches(7.5)
        self.prs.core_properties.title = "Who keeps the visit? Occupancy cap vs matched uniform cut, deep dive"
        self.n = 0
        self.record = []

    def slide(self, title, notes, appendix=False):
        s = self.prs.slides.add_slide(self.prs.slide_layouts[6])
        self.n += 1
        bg = s.background.fill
        bg.solid()
        bg.fore_color.rgb = rgb("#FFFFFF")
        rect(s, 0, 0, 0.16, 7.5, "#C9BFAE" if appendix else SAGE)
        add_text(s, ("Appendix · " if appendix else "") + str(self.n), 11.0, 7.08, 2.0, 0.3, 12, SLATE, align=PP_ALIGN.RIGHT)
        if title:
            add_text(s, title, 0.55, 0.25, 12.3, 0.7, 32, TITLE_C)
        s.notes_slide.notes_text_frame.text = notes
        self.record.append((self.n, title, notes))
        return s

    def picture(self, s, name, top=1.05, height=5.95, left=0.5, width=12.33):
        s.shapes.add_picture(str(FIG / name), Inches(left), Inches(top), Inches(width), Inches(height))

    def save(self):
        self.prs.save(OUT)


# ---------------------------------------------------------------- build

def main():
    t = load()
    print("figures...")
    fig_occupancy()
    fig_heatmaps(t)
    moves = fig_day_flows()
    fig_connectivity()
    fig_dmp_diagram()
    fig_dmp_durations(t)
    dec = {arm: decode_run(ROOT / "runs/cap-deep" / f"{arm}-201") for arm in ("uniform20", "cap20")}
    fig_trajectories(dec)
    fig_primary(t)
    fig_curves(t)
    fig_reach(t)
    fig_admission_forest(t)
    fig_schedules(t)
    fig_attribution(t)
    fig_tradeoff(t)
    fig_ventilation(t)

    P = pc(t, "PRIMARY_day21_fixed_uniform20_minus_cap20")
    P42 = pc(t, "day42_fixed_uniform20_minus_cap20")
    L21 = pc(t, "day21_lottery_uniform20_minus_cap20")
    L42 = pc(t, "day42_lottery_uniform20_minus_cap20")
    E21 = eqpc(t, 21, "equal_uniform20", "equal_cap20")
    E42 = eqpc(t, 42, "equal_uniform20", "equal_cap20")
    A = t["arm"].set_index(["arm", "day"])
    ER = t["eq_runs"]
    eq_mean = lambda arm, day: ER[(ER.arm == arm) & (ER.day == day)].secondary.mean()
    V = t["valid"]
    prior = V["prior_week_seeds_101_110_summary"]
    pr_home = pc(t, "PRIMARY_day21_fixed_uniform20_minus_cap20", "home_attributed")
    pr_poi = pc(t, "PRIMARY_day21_fixed_uniform20_minus_cap20", "poi_attributed")
    pr_small = pc(t, "PRIMARY_day21_fixed_uniform20_minus_cap20", "small_group_secondary")
    pr_large = pc(t, "PRIMARY_day21_fixed_uniform20_minus_cap20", "large_group_secondary")
    sd = V["schedule_sensitivity_variance_decomposition"]
    dmpj = t["dmp_json"]["empirical_50k"]
    n_total = int(len(t["audit"]) + len(t["eq_audit"]))
    n_new_by_me = 200

    d = Deck()

    # 1 title
    s = d.slide("", (
        "Today is a deep dive on one use case: last week's occupancy cap. Last week a 20% cap beat a uniform cut that removed the same venue person-hours. "
        "This week we asked how much of that result comes from the cap itself, reducing crowding, and how much comes from assumptions we built into the attendance file: "
        "who keeps a visit, household exposure, the disease clock, and how long we watch. "
        f"Everything here runs on the real local Delineo engine with dmp_mode required. {n_total:,} 42-day runs were validated: 704 from the prepared batch, "
        f"{n_new_by_me} new lottery-schedule runs, and 60 equal-rotation runs, all with zero fallback timelines. "
        "The population is invented: 80 adults, two halls. This is a methods demonstration, not a forecast for any real place."))
    rect(s, 0.16, 0, 13.17, 7.5, "#F7F5F0")
    add_text(s, "DELINEO · USE CASES TEAM", 0.8, 1.2, 11, 0.4, 16, CAP, True)
    add_text(s, "Who keeps the visit?", 0.8, 1.75, 11.5, 1.0, 50, TITLE_C)
    add_text(s, "A 20% occupancy cap vs a uniform cut with the same person-hours,\nretested under different admission rules, follow-up lengths and ventilation",
             0.8, 2.95, 11.5, 1.1, 22, BODY)
    lines(s, 0.8, 4.6, 11.5, 2.0, [
        f"{n_total:,} validated 42-day runs · Delta state machine 59 required on every infection · 0 fallback timelines",
        "Invented 80-person, two-hall population · not a calibrated forecast",
    ], size=17, color=SLATE)

    # 2 answer up front
    s = d.slide("The cap's lead depends on who keeps a visit", (
        "Here is the answer before the details. Each number is how many more secondary infections the uniform cut produced than the 20% cap by day 21, on paired seeds. "
        f"With last week's rule, where the lowest person IDs always keep their visit, the cap is ahead by {P.mean_diff_ref_minus_trt:.1f} (95% CI {P.ci95_diff_low:.1f} to {P.ci95_diff_high:.1f}, n = 100). "
        f"If admission is a daily lottery among the people scheduled that hour, the lead shrinks to {L21.mean_diff_ref_minus_trt:.1f} ({L21.ci95_diff_low:.1f} to {L21.ci95_diff_high:.1f}, n = 100). "
        f"If everyone in the group is equally likely to attend each day, it shrinks to {E21.mean_diff_ref_minus_trt:.1f} ({E21.ci95_diff_low:.1f} to {E21.ci95_diff_high:.1f}, n = 20), and by day 42 that interval crosses zero. "
        "The cap never did worse on average, but most of last week's gap came from the cap permanently keeping the same eight people per hall, and so the same two households, inside. "
        "Caveat: the equal-rotation arm has only 20 seeds and one schedule, so its interval is wide."))
    vals = [
        (f"{P.mean_diff_ref_minus_trt:.1f}", "Fixed admission", "lowest IDs keep visits · n = 100", CAP),
        (f"{L21.mean_diff_ref_minus_trt:.1f}", "Daily lottery", "among scheduled people · n = 100", "#4F8FA6"),
        (f"{E21.mean_diff_ref_minus_trt:.1f}", "Equal rotation", "everyone equally likely · n = 20", "#8FB0BC"),
    ]
    add_text(s, "Extra infections with the uniform cut vs the 20% cap, by day 21 (paired seeds)", 0.55, 1.15, 12, 0.45, 19, SLATE)
    for k, (v, lab, sub, col) in enumerate(vals):
        x = 0.55 + k * 4.2
        add_text(s, v, x, 2.0, 3.9, 1.3, 72, col, True)
        add_text(s, lab, x, 3.45, 3.9, 0.5, 24, TITLE_C, True)
        add_text(s, sub, x, 3.95, 3.9, 0.45, 16, BODY)
    ci = [(P.ci95_diff_low, P.ci95_diff_high), (L21.ci95_diff_low, L21.ci95_diff_high), (E21.ci95_diff_low, E21.ci95_diff_high)]
    for k, (lo, hi) in enumerate(ci):
        add_text(s, f"95% CI {lo:.1f} to {hi:.1f}", 0.55 + k * 4.2, 4.4, 3.9, 0.4, 15, SLATE)
    add_text(s, f"By day 42 the equal-rotation lead is {E42.mean_diff_ref_minus_trt:.1f} (95% CI {E42.ci95_diff_low:.1f} to {E42.ci95_diff_high:.1f}).",
             0.55, 5.6, 12, 0.5, 20, TITLE_C)

    # 3 last week
    s = d.slide("Last week: the cap looked decisive", (
        f"Last week, seeds 101 to 110, 21 days: no cap {prior['baseline']['mean_day21']}, 20% cap {prior['cap20']['mean_day21']}, uniform cut {prior['uniform']['mean_day21']} secondary infections. "
        "Both policies removed 41% of venue person-hours, so the comparison was matched on hours. "
        "What we did not show is who those hours belonged to. Under the cap, the admission rule kept the lowest IDs, so exactly persons 0 to 7 in the small hall and 40 to 47 in the large hall ever went in. "
        "That is two households per hall, and those two households include both index cases. Nobody else ever entered. "
        "That is the assumption this deep dive tests. Those ten old seeds are kept separate; the new primary analysis uses fresh seeds 201 to 300. "
        "We reproduced seed 101 exactly in the new batch as a check."))
    for k, (v, lab, col) in enumerate([(prior["baseline"]["mean_day21"], "No cap", BASE), (prior["cap20"]["mean_day21"], "20% cap", CAP), (prior["uniform"]["mean_day21"], "Uniform cut", UNI)]):
        x = 0.55 + k * 4.2
        add_text(s, f"{v}", x, 1.4, 3.9, 1.2, 66, col, True)
        add_text(s, lab, x, 2.65, 3.9, 0.5, 22, TITLE_C, True)
    add_text(s, "Secondary infections by day 21 · seeds 101–110 · same 41% of venue hours removed", 0.55, 3.25, 12, 0.4, 16, SLATE)
    rect(s, 0.55, 4.2, 12.2, 2.3, "#F7F5F0")
    lines(s, 0.85, 4.4, 11.6, 2.0, [
        "Not shown last week: under the cap, only persons 0–7 and 40–47 ever entered a hall.",
        "That is 2 of 10 households per hall, and both index cases were among them.",
        "At most 14 secondary infections were possible. Was the cap reducing crowding, or sealing off households?",
    ], size=19, color=BODY)

    # 4 setup
    s = d.slide("Same people, same halls, three schedules", (
        "The world is unchanged from last week. 80 adults, age 30, 20 households of four. People 0 to 39 use a 100 square-meter hall, 40 to 79 a 1,000 square-meter hall; the groups never share a room. "
        "Daytime attendance per hall follows this profile every day, peaking at 40 at noon. The cap clips every hour at 8, which is 20% of the peak. "
        "The uniform cut keeps the same total person-hours, 2,856 over 21 days across both halls, so noon still has 23 people. "
        "The cap is an edit to the attendance file: listed capacity is unset and the engine's capacity multiplier stays at 1, so there is no second, hidden cap. "
        "Anyone turned away spends that hour at home. Masks, vaccines, lockdown, self-isolation and outside introductions are all off. "
        "New this week: 42 days instead of 21, 100 seeds instead of 10, and three admission rules for who keeps a visit."))
    d.picture(s, "occupancy.png", top=1.1, height=5.2)
    add_text(s, "Transmission: P = 1 − exp(−I · 20 · 0.5 · 1 / Q) per hour · halls Q = 9 × area · homes Q = 150 · assumed, not fitted",
             0.55, 6.5, 12.3, 0.4, 15, SLATE)

    # 5 heatmaps
    s = d.slide("Who actually walks in", (
        "Each panel is one week for the 40 people of the small-hall group. A colored cell means that person is inside the hall that hour; rows are grouped by household. "
        "Top left, fixed admission with the cap: the same eight people, households 0 and 1, every single day. Everyone else never enters. "
        "Top right, fixed uniform cut: 23 people, six households, because the noon slot keeps 23. "
        "Bottom left, the daily lottery: each day a new random priority order picks who gets in among people already scheduled that hour, so all ten households take turns, "
        "but people with low IDs are scheduled in more hours and still go most often. "
        "Bottom right, equal rotation: each day a fresh random order over all 40 people, so attendance is spread evenly. "
        "Caveat: one lottery order is shared across epidemic seeds; we test other orders later."))
    d.picture(s, "attendance_heatmaps.png", top=1.0, height=6.0)

    # 6 day flows
    s = d.slide("A day of movement: who stays home", (
        "This is day 8 for everyone, all 80 people, from the attendance files the engine replays. Beige is people who would be home anyway. "
        "Peach is people the policy sent home: they were scheduled into a hall under no cap but stayed in their household that hour. "
        "Dark is the small hall, light the large hall. The cap sends many people home at noon and early afternoon; the uniform cut sends fewer home at noon but trims every hour. "
        f"Over 21 days the number of location changes, home to hall or back, is {moves['baseline']:,} with no cap, {moves['uniform20']:,} with the uniform cut and {moves['cap20']:,} with the cap. "
        "We checked 12 runs, four policies at seeds 201, 250 and 300: the locations the engine wrote out match these inputs for every person and hour, and no one is ever in two places. "
        "Point to remember: in this engine, sent home means a household room with ventilation Q = 150, which is riskier per infectious person than either hall."))
    d.picture(s, "day_flows.png", top=1.05, height=5.95)

    # 7 connectivity
    s = d.slide("Fixed admission seals off households", (
        "Here is the same idea as a network for the small-hall group. The hall is in the middle, the ten households around it. A line means at least one member entered the hall in days 1 to 21; "
        "thicker means more hall person-hours. Grey households never connect to the hall, so the only way infection can reach them is a household member who caught it in the hall, and they have none. "
        "Under the fixed cap only households 0 and 1 connect: 8 people per hall, 16 across both, so at most 14 secondary infections, since the two index cases are already infected. "
        "The fixed uniform cut connects six households per hall, so at most 46. Lottery and equal rotation connect all ten, so up to 78, the whole population minus the index cases. "
        "We built this graph directly from every hour of the movement files, not from the profile description. "
        "Caveat: reachability is a ceiling, not a prediction; it says who could be infected, not who will be."))
    d.picture(s, "connectivity.png", top=1.1, height=5.4)
    add_text(s, "Reachable secondary infections: fixed cap 14 · fixed uniform 46 · lottery and equal rotation 78", 0.55, 6.55, 12.3, 0.4, 16, TITLE_C)

    # 8 DMP machine
    s = d.slide("Disease clock: Delta state machine 59", (
        "Disease progression comes from the DMP, not from the transmission model. When a person is infected, the engine asks the DMP database for a timeline once, and that timeline is fixed for that person. "
        "Every infected person in these runs is age 30, unvaccinated, Delta, and matched machine 59, variant.Delta.general. We checked the database contents directly. "
        "From Infected, 75% become symptomatic and infectious and 25% asymptomatic and infectious, after a triangular wait of 3 to 7 days with mode 5. "
        "Asymptomatic people shed for 7 to 14 days, mode 10, then recover. Symptomatic people shed for 6 to 12 days, mode 9; 18% then go to hospital. "
        "35% of hospital patients go to ICU, and 35% of ICU patients die, so about 1.7% of infections end in death in this machine. "
        "Units: the database stores days; the sampler converts to hours; the engine multiplies by 60 to get minutes. "
        "Hospital and ICU stop shedding in the engine. Caveat: these numbers come from the project database; loading them is not clinical validation of Delta."))
    d.picture(s, "dmp_machine.png", top=1.05, height=4.95)
    add_text(s, "T(min, mode, max) in days · gold = infected, not shedding · red = sheds · grey = hospital/ICU, no longer sheds in the engine",
             0.55, 6.05, 12.3, 0.4, 14, SLATE)
    add_text(s, "DMP decides when a person sheds. Wells–Riley decides whether a shedding person infects someone sharing their room that hour.",
             0.55, 6.45, 12.3, 0.5, 17, TITLE_C)

    # 9 DMP durations
    s = d.slide("Five quiet days, then nine to ten shedding", (
        "Left, the latent period: time from infection to first shedding. The gold histogram is 50,000 standalone draws from machine 59; these are single-person samples, not epidemic runs. "
        f"The outline is what infected agents actually experienced inside the simulations. Both match the triangle: mean {dmpj['latent_mean_days']:.2f} days, 95% of draws between {dmpj['latent_q025_q975'][0]} and {dmpj['latent_q025_q975'][1]}. "
        "Right, the infectious period split by branch. The database calls the parameter 'mean', but the sampler uses it as the triangle's mode. For the asymmetric asymptomatic triangle, 7 to 14 with mode 10, the true mean is 10.33 days, not 10. "
        f"Overall mean shedding is {dmpj['infectious_mean_days']:.2f} days. "
        "One output detail: on the exact hour someone is infected, the snapshot file briefly shows a combined infected-and-infectious value before the next hour corrects it. "
        "The transmission kernel does not treat them as shedding then, and we removed that one-hour artifact before computing these durations."))
    d.picture(s, "dmp_durations.png", top=1.05, height=5.95)

    # 10 trajectories
    u_inf = dec["uniform20"][3]
    c_inf = dec["cap20"][3]
    s = d.slide("Disease clocks meet the attendance file", (
        "This combines movement and disease for real people in seed 201, small-hall group, first 21 days. Each row is a person; each column an hour. "
        "Color is disease state: pale is susceptible, gold latent, red shedding, grey hospital or recovered. A darker shade means the person is in the hall that hour, lighter means at home. "
        "Triangles mark the hour and room where an infection was charged in the hall, circles at home. "
        "Index case 0, top row, sheds from about day 5 and keeps attending: the engine has no self-isolation in this scenario. "
        "On the left, the uniform cut lets the noon crowd of 23 mix with shedding people, so hall infections reach households beyond the first two, and then spread inside those homes. "
        "On the right, only households 0 and 1 ever enter the hall, so once those eight people are infected or recovered the chain has nowhere left to go. "
        "Caveat: the engine records the room of each infection, not who the infector was, so we never draw person-to-person arrows."))
    d.picture(s, "trajectories.png", top=1.0, height=6.05)

    # 11 primary
    s = d.slide("Primary result: cap lower on every seed", (
        "Our one pre-specified comparison: fixed admission, day 21, new seeds 201 to 300, uniform minus cap. "
        f"n = 100 independent simulation seeds; we treat the seed, not the 80 people or the hourly frames, as the replicate. "
        f"Uniform: mean {P.ref_mean:.2f}, cap: mean {P.trt_mean:.2f}. Mean paired difference {P.mean_diff_ref_minus_trt:.2f}, 95% bootstrap CI {P.ci95_diff_low:.2f} to {P.ci95_diff_high:.2f}, resampling seed pairs; "
        f"Monte Carlo standard error {P.mcse_diff:.2f}. The cap was lower on {int(P.trt_strictly_lower_seeds)} of 100 seeds, with {int(P.ties)} ties and {int(P.trt_higher_seeds)} losses. "
        f"Relative to the uniform mean, that is a {P.pct_reduction_vs_ref_mean:.1f}% reduction. "
        f"Attack rate excluding the two index cases: cap {A.loc[('cap20',21),'overall_attack_rate']:.1%}, uniform {A.loc[('uniform20',21),'overall_attack_rate']:.1%}, no cap {A.loc[('baseline',21),'overall_attack_rate']:.1%} of 78 people. "
        f"Run-to-run spread: cap runs range {int(A.loc[('cap20',21),'min_secondary'])} to {int(A.loc[('cap20',21),'max_secondary'])}, uniform {int(A.loc[('uniform20',21),'min_secondary'])} to {int(A.loc[('uniform20',21),'max_secondary'])}. "
        "Notice the left panel: the cap's dots pile up against 14, its reachability ceiling. That is the clue for the rest of the talk. "
        "Pairing seeds helps the comparison, but once outbreaks diverge the two runs no longer share random draws."))
    d.picture(s, "primary.png", top=1.05, height=5.95)

    # 12 curves
    s = d.slide("Watching to day 42 widens the gap", (
        "Same fixed-admission arms, followed to day 42. Lines are the mean of 100 runs; bands show 2.5 to 97.5% of individual runs, which describes run-to-run variability, not uncertainty in the mean. "
        f"By day 42: no cap {A.loc[('baseline',42),'mean_secondary']:.1f}, uniform {A.loc[('uniform20',42),'mean_secondary']:.1f}, cap {A.loc[('cap20',42),'mean_secondary']:.1f}. "
        f"The cap's curve is flat after day 21; its outbreaks have burned through the 16 reachable people. The paired gap grows from {P.mean_diff_ref_minus_trt:.1f} to {P42.mean_diff_ref_minus_trt:.1f} ({P42.ci95_diff_low:.1f} to {P42.ci95_diff_high:.1f}). "
        f"Right panel: infections still latent or shedding. At day 42, {A.loc[('baseline',42),'fraction_runs_still_active']:.0%} of no-cap runs and {A.loc[('uniform20',42),'fraction_runs_still_active']:.0%} of uniform runs still have active infections; no cap run does. "
        "So day-42 counts for no cap and uniform are not final outbreak sizes. They are totals within a 42-day window."))
    d.picture(s, "curves42.png", top=1.05, height=5.95)

    # 13 reachability
    s = d.slide("Many cap outbreaks hit the ceiling", (
        "For every condition, the grey bar is the number of people reachable from the index cases through any shared home or hall hour, built from the movement file. Dots are individual runs at day 42. "
        f"Under the fixed 20% cap, {A.loc[('cap20',42),'fraction_hitting_reachability_ceiling']:.0%} of runs infected all 14 reachable people, and every run stayed at or below 14 by construction. "
        f"The 40% and 60% caps have ceilings of 30 and 46, and {A.loc[('cap40',42),'fraction_hitting_reachability_ceiling']:.0%} and {A.loc[('cap60',42),'fraction_hitting_reachability_ceiling']:.0%} of runs reach them. "
        "The matched uniform cuts have higher ceilings, 46, 62 and 70, and rarely reach them. "
        "Under the lottery every household is reachable, the ceiling rises to 78, and the cap's outbreaks spread well past 14. "
        "Interpretation: under fixed admission the cap's low numbers are partly a cap on who can ever be exposed, not only a cap on crowding. Reachability is a structural property of our invented file."))
    d.picture(s, "reachability.png", top=1.05, height=5.95)

    # 14 admission forest
    s = d.slide("Rotate admission and the lead shrinks", (
        "This is the key robustness check. Each row is a different rule for who keeps a visit, with the same hourly occupancy and the same person-hours. "
        f"Fixed admission: cap ahead by {P.mean_diff_ref_minus_trt:.1f} at day 21 and {P42.mean_diff_ref_minus_trt:.1f} at day 42. "
        f"Daily lottery among people scheduled that hour: {L21.mean_diff_ref_minus_trt:.1f} and {L42.mean_diff_ref_minus_trt:.1f}. The lottery still favors low IDs, who are scheduled in more hours, and the index cases are low IDs. "
        f"Equal rotation, where every person is equally likely: {E21.mean_diff_ref_minus_trt:.1f} at day 21 ({E21.ci95_diff_low:.1f} to {E21.ci95_diff_high:.1f}) and {E42.mean_diff_ref_minus_trt:.1f} at day 42, interval {E42.ci95_diff_low:.1f} to {E42.ci95_diff_high:.1f}, crossing zero. "
        f"In equal rotation the cap lost on {int(E42.trt_higher_seeds)} of 20 seeds at day 42 and tied on {int(E42.ties)}. "
        "Reading: the crowding effect is real but modest here; most of last week's gap came from who was allowed in. "
        "These are exploratory secondary comparisons, not confirmatory tests, and the equal-rotation arm uses one schedule and 20 seeds."))
    d.picture(s, "admission_forest.png", top=1.1, height=5.5)

    # 15 schedules
    s = d.slide("A different lottery draw tells the same story", (
        "One fixed lottery order shared across seeds only measures disease randomness given that order. So we generated five more independent lottery orders and ran each with the same 20 epidemic seeds, 200 new runs. "
        f"At day 21 the cap's lead across the six schedules ranges {sd['day21']['diff_schedule_means_range'][0]} to {sd['day21']['diff_schedule_means_range'][1]}, mean {sd['day21']['diff_grand_mean_across_6_schedules']:.1f}. "
        f"At day 42 it ranges {sd['day42']['diff_schedule_means_range'][0]} to {sd['day42']['diff_schedule_means_range'][1]}, mean {sd['day42']['diff_grand_mean_across_6_schedules']:.1f}. "
        f"The spread between schedules, standard deviation {sd['day21']['diff_between_schedule_sd_of_means']:.1f} at day 21, is small next to the epidemic noise within a schedule, standard deviation {sd['day21']['diff_mean_within_schedule_epidemic_sd']:.1f}. "
        "The cap is ahead in every schedule. Each bar uses 20 seeds, so individual intervals are wide. "
        "Caveat: the 20 epidemic seeds are reused across schedules, so the six schedules are not independent epidemic replicates; they are different attendance files."))
    d.picture(s, "schedules.png", top=1.1, height=5.5)

    # 16 attribution
    s = d.slide("Once visits are cut, most infections happen at home", (
        "Each infection is charged to the room where the successful hourly draw happened. Home plus hall equals secondary infections in every run and every day, which we checked. "
        f"Under fixed admission at day 21 the cap avoids {pr_poi.mean_diff_ref_minus_trt:.1f} hall infections and {pr_home.mean_diff_ref_minus_trt:.1f} home infections relative to the uniform cut. "
        "Almost all hall infections are in the small 100 square-meter hall, as in last week. "
        f"By group, the cap's advantage is {pr_small.mean_diff_ref_minus_trt:.1f} in the small-hall group and {pr_large.mean_diff_ref_minus_trt:.1f} in the large-hall group. "
        "With no cap, homes carry just under half of infections. Under every cut, cap or uniform, homes carry more than half, because a household hour has Q = 150 and people turned away go home. "
        "Charged room tells you where an infection was caught, not who caused it or whether the home case traces back to a hall; the engine does not record infectors. "
        "Chang et al. handled home transmission differently: as a neighborhood base rate, not as co-location of the people who stayed home."))
    d.picture(s, "attribution.png", top=1.05, height=5.95)

    # 17 tradeoff
    s = d.slide("Looser caps, smaller edge", (
        "Here we vary the cap level. Each point is a policy; the x axis is how many venue person-hours it keeps, so a cap and its matched uniform cut always share an x value. "
        "Fixed admission throughout. The cap curve sits below the uniform curve at every level, at both day 21 and day 42. "
        f"At day 21 the gap is {P.mean_diff_ref_minus_trt:.1f} at 20%, {pc(t,'day21_cap40_uniform40_minus_cap40').mean_diff_ref_minus_trt:.1f} at 40% and {pc(t,'day21_cap60_uniform60_minus_cap60').mean_diff_ref_minus_trt:.1f} at 60%. "
        "That ordering matches the shape Chang et al. report at metro scale: for the same visits lost, capping the peak beats uniform thinning. "
        "But note the 40% and 60% caps also have fixed-ID ceilings, 30 and 46, so this curve inherits the admission caveat from the previous slides. "
        "40% and 60% use 20 seeds each, so their intervals are wider."))
    d.picture(s, "tradeoff.png", top=1.1, height=5.6)

    # 18 ventilation
    s = d.slide("Hall air changes the level, not the ranking", (
        "Hall ventilation is the one transmission knob we have no data for, so we halved and doubled it. Q equals the coefficient times floor area; homes stay at 150. 20 paired seeds at each level, fixed admission. "
        f"With half the air, no cap reaches {A.loc[('baseline_q4.5',21),'mean_secondary']:.1f} by day 21; with double, {A.loc[('baseline_q18',21),'mean_secondary']:.1f}. "
        f"The cap's lead over uniform is {pc(t,'day21_q4.5_uniform20_minus_cap20').mean_diff_ref_minus_trt:.1f} with half air, {pc(t,'day21_q9_sub20_uniform20_minus_cap20').mean_diff_ref_minus_trt:.1f} at default on the same 20 seeds, and {pc(t,'day21_q18_uniform20_minus_cap20').mean_diff_ref_minus_trt:.1f} with double air. "
        "So better ventilation shrinks everything and narrows the gap, but the ranking holds at all three levels. "
        "The cap can barely respond to worse air, because it is already pressed against its ceiling of 14. "
        "Caveat: all three levels use fixed admission, so they share the structural limit."))
    d.picture(s, "ventilation.png", top=1.1, height=5.5)

    # 19 learned
    s = d.slide("What Delineo let us see", (
        "This is what an individual-level engine adds. First, we could ask who keeps a visit. A metapopulation model tracks counts, not people, so the household-exclusion effect cannot appear there. "
        "Second, denied visits go somewhere: home, which is the riskiest room in this engine. Third, the DMP gives each person a multi-day clock, so follow-up length matters: the gap kept growing to day 42 under fixed admission. "
        "Fourth, we could audit everything: required DMP, zero fallbacks, exact accounting, exact reproduction. "
        "The headline for the team: the cap does beat a matched uniform cut in every condition we ran, but its size depends heavily on who keeps a visit. "
        "Last week's 14-to-15 infection gap was mostly about two households being the only ones ever inside."))
    lines(s, 0.55, 1.3, 12.2, 5.4, [
        "Who keeps a visit matters as much as how crowded the room is: fixed admission seals off 8 of 10 households under the cap.",
        f"With fair rotation the cap still helps at day 21 ({E21.mean_diff_ref_minus_trt:.1f} fewer), but far less than last week's ~15, and the day-42 interval includes 0.",
        "Turned-away people go home, and homes carry most infections in every capped condition.",
        "A multi-day DMP clock makes the observation window part of the answer.",
        f"Every number is auditable: {n_total:,} validated runs, required DMP, 0 fallbacks, exact repeat and replay.",
    ], size=21, spacing=16)

    # 20 limitations
    s = d.slide("Limits and next steps", (
        "The biggest limitation: everything here sits on an invented attendance file. The admission rules are our choices, not observed behavior, and real venues are neither a fixed list of regulars nor a perfect lottery. "
        "Transmission constants, 20 quanta per hour, 0.5 cubic meters breathing, Q = 9 times area, and households at 150, are model assumptions, not fitted to cases. "
        "The DMP machine is the project database; loading it is not clinical validation of Delta or of current variants. "
        "Some arms have only 20 seeds, and the equal-rotation arm uses one attendance schedule. "
        "Next steps: rerun the equal-rotation comparison with 100 seeds and several schedules, try a mixed rule with some regulars, add a real Barnsdall attendance export when it exists, "
        "and test whether turned-away people should rebook later or visit the other hall instead of going home."))
    lines(s, 0.55, 1.3, 12.2, 5.4, [
        "Invented attendance file: admission rules are assumptions, not observed behavior.",
        "Transmission constants and home Q = 150 are assumptions, not fitted to case data.",
        "DMP machine 59 is a database model, not clinical validation of Delta.",
        "Equal rotation: 20 seeds, one schedule. Cap 40/60% and ventilation arms: 20 seeds each.",
        "Next: equal rotation at 100 seeds × several schedules; a mixed 'some regulars' rule; real attendance data; rebooking instead of going home.",
    ], size=20, spacing=16)

    # Appendix A1 validation
    s = d.slide("Validation audit", (
        "Every run was checked before use. Status complete, dmp_mode required, zero fallback timelines, DMP timeline count equal to people ever infected, and home plus hall attributed infections equal to secondary infections on every day. "
        "Every movement file places all 80 people exactly once each hour, and matched arms have identical person-hours. "
        "Controls: zero introductions stays at zero for 42 days; seed 101 rerun at 21 days matches last week byte for byte after parsing; extending seed 101 to 42 days leaves the first 21 days unchanged; "
        "a repeat of seed 201 matches exactly. All runs use engine commit 693e98c on a clean tree and one DMP database hash. "
        "One metadata note: result.json says deterministic:0 whenever randseed is false, even with an explicit seed; the manifest and config carry the true seed, and distinct seeds give distinct reproducible runs. "
        "Six aborted startup folders in failed-memory-check were excluded."), appendix=True)
    rows = [
        ["Check", "Result"],
        ["Runs validated (42-day)", f"{n_total:,} = 704 prepared batch + 200 new schedules + 60 equal rotation"],
        ["Status complete · dmp_mode required", "all runs"],
        ["Fallback timelines", "0"],
        ["DMP timelines = people ever infected", "all runs"],
        ["Home + hall charged = secondary, every day", "all runs"],
        ["80 people placed once per hour", "all 28 attendance files"],
        ["Matched person-hours (21 d / 42 d)", "2,856 / 5,712 at 20%; 3,780 / 7,560 at 40%; 4,200 / 8,400 at 60%"],
        ["Zero-introduction control", "0 infections for 1,008 hours"],
        ["Seed 101 replay · horizon extension · seed 201 repeat", "exact after parsing JSON"],
        ["Engine · DMP database", "commit 693e98c, clean · sha256 d06cacc8…"],
        ["Excluded", "6 aborted folders in failed-memory-check"],
    ]
    table(s, 0.55, 1.2, 12.2, rows, [5.0, 7.2], size=13, row_h=0.42)

    # A2 statistics
    s = d.slide("Statistical definitions", (
        "Replicate: one simulation seed. Never the 80 people or the 1,008 hourly frames. "
        "Primary contrast: uniform minus cap secondary infections at day 21, fixed admission, seeds 201 to 300. "
        "Secondary infections exclude the two index cases. Attack rate is secondary infections divided by 78. "
        "Paired difference uses the same seed in both arms. 95% confidence intervals for mean effects come from 20,000 bootstrap resamples of seed pairs. "
        "Outcome bands on curves are 2.5 to 97.5% quantiles of individual runs, describing variability, not uncertainty. "
        "Monte Carlo standard error is the SD of paired differences over the square root of n. Percent reduction is the mean difference over the uniform arm's mean. "
        "All other comparisons are exploratory; we report effect sizes and intervals, not a list of p-values."), appendix=True)
    rows = [
        ["Term", "Definition"],
        ["Replicate", "One simulation seed (n = 100 primary). Not people, not hours."],
        ["Primary contrast", "Uniform − cap, secondary infections, day 21, fixed admission, seeds 201–300"],
        ["Secondary infections", "Ever infected minus the 2 index cases"],
        ["Attack rate", "Secondary infections ÷ 78"],
        ["95% CI (effects)", "Bootstrap, 20,000 resamples of seed pairs"],
        ["Outcome band (curves)", "2.5–97.5% quantiles of individual runs"],
        ["Monte Carlo SE", "SD of paired differences ÷ √n"],
        ["% reduction", "Mean difference ÷ uniform-arm mean"],
        ["Reachability ceiling", "People linked to an index case through any shared home/hall hour"],
        ["Exploratory", "All non-primary comparisons; no multiplicity-adjusted claims"],
    ]
    table(s, 0.55, 1.2, 12.2, rows, [3.4, 8.8], size=14, row_h=0.45)
    add_text(s, f"Primary: {P.mean_diff_ref_minus_trt:.2f} (95% CI {P.ci95_diff_low:.2f}–{P.ci95_diff_high:.2f}) · MCSE {P.mcse_diff:.2f} · median {P.median_diff:.0f} · SD {P.sd_diff:.2f} · cap lower {int(P.trt_strictly_lower_seeds)}/100",
             0.55, 6.5, 12.3, 0.4, 15, TITLE_C)

    # A3 Chang
    s = d.slide("How this relates to Chang et al. 2021", (
        "Chang, Pierson, Koh, Gerardin, Redbird, Grusky and Leskovec, Nature 589, 82–87, 2021, doi 10.1038/s41586-020-2923-3. "
        "They built hourly mobility networks for 98 million people, about 57,000 census block groups and 553,000 points of interest, and ran a metapopulation SEIR model fitted to reported cases in ten metro areas. "
        "Venue transmission scales with the square of dwell fraction, inversely with area. Infections outside venues, including households, are a neighborhood base rate. "
        "They report that capping visits at 20% of each venue's maximum occupancy in Chicago cut predicted new infections by more than 80% while losing 42% of visits, "
        "and that for the same visits lost a reduced-occupancy cap always produced fewer infections than uniform reduction, Extended Data Figure 4. "
        "They also analyzed reopening by category and found a minority of venues drive most venue infections. "
        "Our study is an invented two-hall experiment, not a reproduction. We count person-hours, while they count hourly visits estimated per neighborhood. "
        "The extra questions we test are individual: which people keep visits, and what happens in the household of someone turned away. "
        "We do not claim these questions are unstudied in the wider literature."), appendix=True)
    rows = [
        ["", "Chang et al., Nature 2021", "This study"],
        ["Population", "98 M people, 10 US metros, SafeGraph", "80 invented adults, 2 halls"],
        ["Model", "Metapopulation SEIR, fitted to cases", "Individual agents, Wells–Riley, DMP clock, not fitted"],
        ["Unit removed", "Hourly visits to POIs", "Venue person-hours"],
        ["Turned-away visit", "Leaves the network", "Spent at home (Q = 150)"],
        ["Household spread", "Neighborhood base rate", "Explicit co-location at home"],
        ["Cap result", "20% cap: >80% fewer infections, 42% visits lost (Chicago)", "Cap beats matched uniform in every condition; size depends on admission rule"],
        ["Also analyzed", "Category reopening, superspreader POIs, inequity", "Admission rules, reachability, follow-up, ventilation"],
    ]
    table(s, 0.55, 1.2, 12.2, rows, [2.3, 5.0, 4.9], size=13, row_h=0.55)

    # A4 movement & snapshot details
    s = d.slide("Engine details we checked", (
        "Three implementation details matter for reading the outputs. "
        "First, snapshot timing: on the hour someone is infected, simdata shows state 3, infected and infectious, because the transmission kernel writes it before the next hour's state update sets it to 1. "
        "The kernel uses its own state array, so newly infected people do not shed during their latent window. We stripped that one-hour artifact. "
        "Second, the daily lottery only chooses among people the baseline already scheduled that hour, using one random priority order per day shared by the cap and uniform arms. "
        "That keeps occupancy identical but still favors low IDs, who are scheduled in more hours. Equal rotation draws from all 40 each day. "
        "Third, per-person hall hours over 42 days: under the fixed cap, person 0 has 420 hall hours and 32 of the 40 people in each group have zero; under equal rotation index case 0 has 74 and the median person 73."), appendix=True)
    rq = t["reach"].set_index("arm")
    eqr = t["eq_reach"].set_index("arm")
    rows = [["Attendance file (42 days)", "People ever in hall", "Households connected", "Reachable secondary", "Index case 0 hall hours", "Gini of hall hours"]]
    for arm, lab, src in [("baseline", "No cap", rq), ("cap20", "Fixed cap 20%", rq), ("uniform20", "Fixed uniform", rq),
                          ("lottery_cap20", "Lottery cap", rq), ("lottery_uniform20", "Lottery uniform", rq),
                          ("equal_cap20", "Equal-rotation cap", eqr), ("equal_uniform20", "Equal-rotation uniform", eqr)]:
        r = src.loc[arm]
        rows.append([lab, int(r.unique_attendees_total_42), int(r.connected_hh_total_42), int(r.reachable_total_sec_42),
                     int(r.person0_hall_hours_42), f"{r.gini_person_hall_hours_42:.2f}"])
    table(s, 0.55, 1.2, 12.2, rows, [3.0, 1.9, 2.0, 1.9, 1.9, 1.5], size=13, row_h=0.45)
    add_text(s, "Snapshot artifact: state 3 on the infection hour only; removed before computing latent periods and active counts.",
             0.55, 5.2, 12.3, 0.4, 15, TITLE_C)

    d.save()
    with NOTES_MD.open("w", encoding="utf-8") as f:
        f.write("# Speaker notes: Who keeps the visit? (Delineo cap deep dive)\n\n")
        f.write(f"Deck: `docs/{OUT.name}`. Figures: `results/cap-deep/figures/`.\n\n")
        for n, title, note in d.record:
            f.write(f"## Slide {n}: {title or 'Title'}\n\n{note}\n\n")
    print(OUT)
    print("slides", d.n)


if __name__ == "__main__":
    main()
