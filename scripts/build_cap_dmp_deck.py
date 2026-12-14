"""Short deck for the Delta occupancy-cap comparison.

Reads results/cap-dmp. Does not rerun the engine.
Writes results/cap-dmp/figures and docs/Delineo-cap-dmp.pptx.
"""
from __future__ import annotations

import gzip
import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import cap_dmp_study as study  # noqa: E402

FIG = ROOT / "results" / "cap-dmp" / "figures"
OUT = ROOT / "docs" / "Delineo-cap-dmp.pptx"
FIG.mkdir(parents=True, exist_ok=True)

NAVY = "#1B3A4B"
TEAL = "#1F6F8B"
CORAL = "#C65B4A"
GOLD = "#C4922A"
SLATE = "#8B97A0"
INK = "#243038"
PAPER = "#F4F0E8"
LATENT = "#E4C56A"
CREAM = "#FFFDF8"
BASE = "#5C6B73"

ARMS = (
    ("baseline", "No cap", BASE),
    ("uniform", "Uniform cut", CORAL),
    ("cap20", "20% cap", TEAL),
)

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 12,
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


def load():
    runs = pd.read_csv(ROOT / "results" / "cap-dmp" / "runs.csv")
    daily = pd.read_csv(ROOT / "results" / "cap-dmp" / "daily.csv")
    effects = pd.read_csv(ROOT / "results" / "cap-dmp" / "paired-effects.csv")
    zero = pd.read_csv(ROOT / "runs" / "cap-dmp" / "baseline-zero" / "states.csv")
    if int(zero.ever_infected.max()) != 0:
        raise SystemExit("Zero-seed control is not clean")
    if not (runs.dmp_timelines == runs.secondary + 2).all():
        raise SystemExit("A run's DMP sample count does not match ever-infected")
    minutes = runs.first_infectious_minute
    if minutes.min() < 3 * 1440 or minutes.max() > 7 * 1440:
        raise SystemExit("First infectious hour is outside the Delta latent window")
    return runs, daily, effects


def effect(effects, comparison, metric):
    row = effects[(effects.comparison == comparison) & (effects.metric == metric)].iloc[0]
    return row


def build_figures(runs, daily):
    hours = study.DAY_HOURS
    fig, ax = plt.subplots(figsize=(7.55, 4.7))
    fig.subplots_adjust(left=0.12, right=0.98, top=0.90, bottom=0.16)
    width = 0.26
    x = range(len(hours))
    series = (
        (study.BASE_ATTEND, "No cap", BASE, -width),
        (study.UNIFORM_ATTEND, "Uniform cut", CORAL, 0),
        (study.CAP_ATTEND, "20% cap", TEAL, width),
    )
    for values, label, color, shift in series:
        ax.bar([i + shift for i in x], values, width=width, color=color, label=label, zorder=2)
    ax.set_xticks(list(x))
    ax.set_xticklabels([f"{hour:02d}" for hour in hours])
    ax.set_xlabel("Hour")
    ax.set_ylabel("People in each hall")
    ax.set_ylim(0, 48)
    ax.yaxis.grid(True, color="#E6E1D8", lw=0.8)
    ax.set_axisbelow(True)
    ax.legend(loc="upper left", fontsize=11, ncol=1)
    ax.set_title("Attendance in one hall", loc="left", color=NAVY, fontsize=15, pad=8)
    save(fig, "schedule.png")

    fig, ax = plt.subplots(figsize=(12.4, 2.15))
    fig.subplots_adjust(left=0.18, right=0.98, top=0.94, bottom=0.16)
    paths = (
        (1, 9, CORAL, "75% symptomatic"),
        (0, 10, TEAL, "25% asymptomatic"),
    )
    for y, infectious_days, color, label in paths:
        ax.barh(y, 5, height=0.55, color=LATENT, zorder=2)
        ax.barh(y, infectious_days, left=5, height=0.55, color=color, zorder=2)
        ax.text(-0.4, y, label, ha="right", va="center", fontsize=15, color=NAVY)
    ax.set_xlim(0, 16)
    ax.set_ylim(-0.7, 1.85)
    ax.set_yticks([])
    ax.set_xticks([0, 5, 15])
    ax.set_xticklabels(["infected", "day 5", "day 15"], fontsize=14)
    ax.tick_params(axis="x", labelsize=14, pad=2)
    ax.spines["left"].set_visible(False)
    save(fig, "timeline.png")

    fig, ax = plt.subplots(figsize=(12.4, 5.35))
    fig.subplots_adjust(left=0.09, right=0.96, top=0.94, bottom=0.13)
    for arm, label, color in ARMS:
        part = daily[daily.arm == arm]
        band = part.groupby("day").secondary.agg(["mean", "min", "max"])
        ax.fill_between(band.index, band["min"], band["max"], color=color, alpha=0.15, linewidth=0)
        ax.plot(band.index, band["mean"], color=color, lw=3.0, label=label, solid_capstyle="round")
        ax.text(21.35, band.loc[21, "mean"], f"{band.loc[21, 'mean']:.1f}", va="center", color=color, fontsize=16)
    ax.set_xlim(1, 24)
    ax.set_ylim(0, 64)
    ax.set_xticks([1, 7, 14, 21])
    ax.set_xticklabels(["1", "7", "14", "21"], fontsize=15)
    ax.set_xlabel("Day", fontsize=16)
    ax.set_ylabel("Secondary infections", fontsize=16)
    ax.tick_params(axis="y", labelsize=14)
    ax.yaxis.grid(True, color="#E6E1D8", lw=0.8)
    ax.set_axisbelow(True)
    ax.legend(loc="upper left", fontsize=15)
    save(fig, "curves.png")

    fig, ax = plt.subplots(figsize=(12.4, 5.35))
    fig.subplots_adjust(left=0.08, right=0.98, top=0.94, bottom=0.12)
    places = (
        ("home", "Home"),
        ("small_hall", "Small hall"),
        ("large_hall", "Large hall"),
    )
    width = 0.26
    centers = range(len(places))
    for offset, (arm, label, color) in zip((-width, 0, width), ARMS):
        means = [runs.loc[runs.arm == arm, column].mean() for column, _ in places]
        ax.bar([i + offset for i in centers], means, width=width, color=color, label=label, zorder=2)
        for i, (column, _) in enumerate(places):
            values = runs.loc[runs.arm == arm, column]
            ax.scatter(
                [i + offset] * len(values), values, s=28, color=NAVY, zorder=3, linewidths=0,
            )
    ax.set_xticks(list(centers))
    ax.set_xticklabels([name for _, name in places], fontsize=16)
    ax.set_ylabel("Infections attributed there", fontsize=16)
    ax.tick_params(axis="y", labelsize=14)
    ax.set_ylim(0, 42)
    ax.yaxis.grid(True, color="#E6E1D8", lw=0.8)
    ax.set_axisbelow(True)
    ax.legend(loc="upper right", fontsize=15)
    save(fig, "where.png")


def rgb(value):
    value = value.lstrip("#")
    return RGBColor(int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16))


def add_text(slide, text, x, y, w, h, size, color, bold=False, align=PP_ALIGN.LEFT):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.word_wrap = True
    frame.auto_size = None
    p = frame.paragraphs[0]
    p.alignment = align
    p.space_before = Pt(0)
    p.space_after = Pt(0)
    run = p.add_run()
    run.text = text
    run.font.size = Pt(size)
    run.font.color.rgb = rgb(color)
    run.font.bold = bold
    run.font.name = "Calibri"
    return box


def rect(slide, x, y, w, h, fill):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    shape.line.fill.background()
    return shape


SAGE = "#8FB8B0"
TITLE = "#5C656C"
BODY = "#3A4248"


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def chrome(slide, number):
    rect(slide, 0, 0, 0.16, 7.5, SAGE)
    add_text(slide, str(number), 12.45, 7.08, 0.55, 0.26, 13, SLATE, align=PP_ALIGN.RIGHT)


def title(slide, text):
    add_text(slide, text, 0.55, 0.28, 12.2, 0.62, 36, TITLE)


def lines(slide, x, y, w, h, items, size=18, color=BODY, spacing=8):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.word_wrap = True
    for i, item in enumerate(items):
        p = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
        p.alignment = PP_ALIGN.LEFT
        p.space_before = Pt(0)
        p.space_after = Pt(spacing)
        run = p.add_run()
        run.text = item
        run.font.size = Pt(size)
        run.font.color.rgb = rgb(color)
        run.font.name = "Calibri"
    return box


def seed101_snapshot():
    """Noon on day 8, and the day-21 room charges, for the three arms of seed 101."""
    minute = (7 * 24 + 12 + 1) * 60
    infectious_bit = 2
    invisible = 8 | 16 | 32
    arms = {}
    for arm in ("baseline", "uniform", "cap20"):
        folder = ROOT / "runs" / "cap-dmp" / f"{arm}-101"
        with gzip.open(folder / "patterns.json.gz", "rt") as handle:
            patterns = json.load(handle)
        with gzip.open(folder / "simdata.json.gz", "rt") as handle:
            simdata = json.load(handle)
        meta = patterns["meta"]
        frame = patterns[str(minute)]
        states = simdata[str(minute)]["Delta"]
        present = {"home": 0, "2001": 0, "2002": 0}
        shedding = {"home": 0, "2001": 0, "2002": 0}
        for index, loc_index in enumerate(frame["loc"]):
            kind = "home" if loc_index < meta["n_homes"] else meta["loc_ids"][loc_index]
            present[kind] += 1
            state = int(states.get(meta["pids"][index], 0))
            if state & infectious_bit and not state & invisible:
                shedding[kind] += 1
        last_key = str(max(int(key) for key in patterns if key != "meta"))
        final = patterns[last_key]
        arms[arm] = {
            "present": present,
            "shedding": shedding,
            "charged_now": {"home": int(frame["hinc"]), "2001": int(frame["pinc"][0]), "2002": int(frame["pinc"][1])},
            "charged_final": {"home": int(final["hinc"]), "2001": int(final["pinc"][0]), "2002": int(final["pinc"][1])},
        }
    midnight = (7 * 24 + 0 + 1) * 60
    evening = (7 * 24 + 18 + 1) * 60
    with gzip.open(ROOT / "runs" / "cap-dmp" / "baseline-101" / "patterns.json.gz", "rt") as handle:
        patterns = json.load(handle)
    meta = patterns["meta"]
    def place(minute_key):
        loc_index = patterns[str(minute_key)]["loc"][0]
        return meta["loc_ids"][loc_index], loc_index < meta["n_homes"]
    with gzip.open(ROOT / "runs" / "cap-dmp" / "baseline-101" / "simdata.json.gz", "rt") as handle:
        simdata = json.load(handle)
    first_state = int(simdata["7440"]["Delta"]["0"])
    midnight_id, midnight_home = place(midnight)
    noon_id, _noon_home = place(minute)
    evening_id, evening_home = place(evening)
    if first_state != 6 or not midnight_home or not evening_home or noon_id != "2001":
        raise SystemExit("Seed 101 location example no longer matches the slide text")
    if midnight_id != "0" or evening_id != "0":
        raise SystemExit("Person 0 is not in home 0 at midnight and 6 p.m.")
    return {
        "minute": minute,
        "arms": arms,
        "person0_midnight": midnight_id,
        "person0_noon": noon_id,
        "person0_evening": evening_id,
        "person0_first_state": first_state,
    }


def build_location_figure(snap):
    fig, axes = plt.subplots(1, 2, figsize=(12.4, 4.35))
    fig.subplots_adjust(left=0.07, right=0.98, top=0.74, bottom=0.16, wspace=0.28)
    places = (("home", "Home"), ("2001", "Small hall"), ("2002", "Large hall"))
    width = 0.26
    panels = (
        (axes[0], "present", "People in the room", "Noon, day 8", 80),
        (axes[1], "charged_final", "Infections charged there", "By day 21", 32),
    )
    for ax, key, ylabel, title, ymax in panels:
        for offset, (arm, label, color) in zip((-width, 0, width), ARMS):
            values = [snap["arms"][arm][key][place] for place, _ in places]
            ax.bar([i + offset for i in range(3)], values, width=width, color=color, label=label, zorder=2)
        ax.set_xticks(range(3))
        ax.set_xticklabels([name for _, name in places], fontsize=14)
        ax.set_ylabel(ylabel, fontsize=14)
        ax.tick_params(axis="y", labelsize=13)
        ax.set_ylim(0, ymax)
        ax.set_title(title, loc="left", color=NAVY, fontsize=16, pad=8)
        ax.yaxis.grid(True, color="#E6E1D8", lw=0.8)
        ax.set_axisbelow(True)
    handles, labels = axes[1].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=3, frameon=False, fontsize=14, bbox_to_anchor=(0.54, 0.99))
    save(fig, "location.png")


def build_deck(runs, daily, effects, snap):
    base = runs[runs.arm == "baseline"].secondary
    cap = runs[runs.arm == "cap20"].secondary
    uniform = runs[runs.arm == "uniform"].secondary
    cap_vs_base = effect(effects, "baseline_minus_cap20", "secondary")
    uni_vs_base = effect(effects, "baseline_minus_uniform", "secondary")
    cap_vs_uni = effect(effects, "uniform_minus_cap20", "secondary")
    cap_home = effect(effects, "uniform_minus_cap20", "home")
    cap_dense = effect(effects, "uniform_minus_cap20", "dense_group_secondary")
    end = daily[daily.day == 21]
    clinical = end[end.arm == "baseline"][["infectious", "symptomatic", "hospitalized", "recovered"]].mean()
    hours_base = study.person_hours("baseline")
    hours_cut = study.person_hours("cap20")
    removed = hours_base - hours_cut
    first = runs.drop_duplicates("seed").first_infectious_minute
    day7 = {arm: daily[(daily.arm == arm) & (daily.day == 7)].secondary.mean() for arm, _, _ in ARMS}
    day14 = {arm: daily[(daily.arm == arm) & (daily.day == 14)].secondary.mean() for arm, _, _ in ARMS}
    headlines = (f"{base.mean():.1f}", f"{cap.mean():.1f}", f"{uniform.mean():.1f}")
    fewer_cap = round((1 - cap.mean() / base.mean()) * 100)
    fewer_uniform = round((1 - uniform.mean() / base.mean()) * 100)
    share = round(removed / hours_base * 100)
    if headlines != ("47.3", "11.5", "26.4") or (fewer_cap, fewer_uniform, share) != (76, 44, 41):
        raise SystemExit(f"Headline numbers changed: {headlines} {fewer_cap} {fewer_uniform} {share}")
    room = snap["arms"]["baseline"]
    if (room["shedding"]["2001"], room["charged_now"]["2001"]) != (3, 2):
        raise SystemExit("Noon presence and charge no longer match the slide")
    if (room["charged_final"]["home"], room["charged_final"]["2001"], room["charged_final"]["2002"]) != (26, 19, 2):
        raise SystemExit("Day-21 room charges no longer match the slide")

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    prs.core_properties.title = "A 20% occupancy cap on the Delta timeline"
    blank = prs.slide_layouts[6]

    def new(number):
        slide = prs.slides.add_slide(blank)
        fill = slide.background.fill
        fill.solid()
        fill.fore_color.rgb = rgb("#FFFFFF")
        chrome(slide, number)
        return slide

    s = new(1)
    title(s, "A 20% cap")
    add_text(s, "Secondary infections. Ten paired seeds.", 0.55, 1.05, 10, 0.4, 20, SLATE)
    for x, value, label, detail, color in (
        (0.55, headlines[0], "No cap", "secondary infections", BASE),
        (4.7, headlines[1], "20% cap", f"{fewer_cap}% fewer", TEAL),
        (8.85, headlines[2], "Uniform cut", f"{fewer_uniform}% fewer", CORAL),
    ):
        add_text(s, value, x, 2.35, 3.6, 1.15, 66, color, True)
        add_text(s, label, x, 3.65, 3.6, 0.42, 22, TITLE, True)
        add_text(s, detail, x, 4.12, 3.6, 0.38, 18, BODY)
    add_text(s, "Same 41% of venue hours removed.", 0.55, 5.7, 11, 0.45, 22, TITLE)
    notes(s, (
        "Open with the three numbers. No cap ends at 47.3 secondary infections. "
        "The cap ends at 11.5, which is 76 percent fewer. Removing the same number of person-hours "
        "evenly across the day ends at 26.4, which is 44 percent fewer. "
        "The cap is lower than the uniform cut on all ten seeds. "
        f"The paired gap is {cap_vs_uni.mean_avoided:.1f} infections, interval {cap_vs_uni.ci95_low:.1f} to {cap_vs_uni.ci95_high:.1f}. "
        "This is an invented two-hall population, not a city forecast."
    ))

    s = new(2)
    title(s, "Inputs")
    add_text(s, "Population", 0.55, 1.25, 3.8, 0.38, 20, TITLE, True)
    lines(s, 0.55, 1.7, 3.8, 1.7, [
        "80 adults, age 30",
        "20 households of 4",
        "Starters: people 0 and 40",
    ])
    add_text(s, "Halls", 0.55, 3.55, 3.8, 0.38, 20, TITLE, True)
    lines(s, 0.55, 4.0, 3.8, 1.4, [
        "100 m² and 1,000 m²",
        "Same hours, no shared rooms",
    ])
    add_text(s, "Schedule", 4.7, 1.25, 3.9, 0.38, 20, TITLE, True)
    lines(s, 4.7, 1.7, 3.9, 2.9, [
        "Cap: 8 people in each hall",
        "8 is 20% of the peak of 40",
        "Uniform noon: 23",
        f"{hours_cut:,} of {hours_base:,} venue hours kept",
        f"{share}% of venue hours removed",
        "Seeds 101–110, paired",
    ])
    add_text(s, "Wells–Riley", 8.85, 1.25, 4.0, 0.38, 20, TITLE, True)
    lines(s, 8.85, 1.7, 4.0, 2.2, [
        "Q = 9 × area",
        "Homes: Q = 150",
        "Quanta 20, breathing 0.5",
        "One draw per person per hour",
    ])
    add_text(s, "Off", 8.85, 4.15, 4.0, 0.38, 20, TITLE, True)
    lines(s, 8.85, 4.6, 4.0, 1.4, [
        "Mask, vaccine, lockdown",
        "Self-isolation, outside cases",
    ])
    notes(s, (
        f"Both cuts remove {removed:,} venue person-hours, which is {share} percent. "
        "A person who loses a visit spends that hour at home. "
        "Hall ventilation is 9 times floor area, so 900 and 9,000 cubic meters per hour. Homes stay at 150. "
        "The groups never share a room. "
        "Seeds 101 through 110 are paired: the same seed runs every arm. "
        "A visit with no starter stays at zero infections for all 21 days."
    ))

    s = new(3)
    title(s, "Delta timeline")
    s.shapes.add_picture(str(FIG / "timeline.png"), Inches(0.5), Inches(1.08), Inches(12.2), Inches(2.15))
    add_text(s, "Gold is latent. Color is shedding.", 0.55, 3.52, 8, 0.32, 16, SLATE)
    add_text(s, "Machine 59", 0.55, 4.05, 5.5, 0.36, 20, TITLE, True)
    lines(s, 0.55, 4.48, 5.6, 2.2, [
        "Unvaccinated Delta",
        "variant.Delta.general",
        "Required mode",
        "Fallback timelines: 0",
    ])
    add_text(s, "Waits, in days", 7.0, 4.05, 5.5, 0.36, 20, TITLE, True)
    lines(s, 7.0, 4.48, 5.6, 2.2, [
        "Latent: mean 5 (3–7)",
        "75% symptomatic: mean 9 (6–12)",
        "25% asymptomatic: mean 10 (7–14)",
        f"First shedding: day {first.min() / 1440:.1f} to {first.max() / 1440:.1f}",
    ])
    notes(s, (
        "Walk the upper bar: five days with no shedding, then nine days of symptomatic shedding. "
        "The lower bar is the asymptomatic quarter, ten days of shedding. "
        "Eighteen percent of symptomatic cases then go to hospital, and shedding stops. Self-isolation is off, so symptoms alone do not send anyone home. "
        "Required mode aborted a run if the database missed. It did not miss: fallback timelines are zero, and the sample count equals ever-infected on every run. "
        f"First shedding is day {first.min() / 1440:.1f} to {first.max() / 1440:.1f}, mean day {first.mean() / 1440:.1f}. Days 1 through 3 have no secondary infections. "
        f"At day 21 the no-cap arm averages {clinical.infectious:.1f} infectious, {clinical.symptomatic:.1f} symptomatic, and {clinical.recovered:.1f} recovered."
    ))

    s = new(4)
    title(s, "The cap flattens")
    s.shapes.add_picture(str(FIG / "curves.png"), Inches(0.5), Inches(1.05), Inches(12.2), Inches(5.25))
    add_text(s, "Mean of ten seeds. The band is the lowest and highest seed.", 0.55, 6.5, 11, 0.35, 16, SLATE)
    notes(s, (
        "All three lines sit on zero through day 3. That is the latent period. "
        f"At day 7 the means are still close: {day7['baseline']:.1f}, {day7['cap20']:.1f}, and {day7['uniform']:.1f}. "
        f"At day 14 they are {day14['baseline']:.1f}, {day14['cap20']:.1f}, and {day14['uniform']:.1f}. "
        "Teal bends after day 14. Coral and gray keep rising. "
        f"The cap avoids {cap_vs_base.mean_avoided:.1f} infections versus no cap, interval {cap_vs_base.ci95_low:.1f} to {cap_vs_base.ci95_high:.1f}. "
        f"The uniform cut avoids {uni_vs_base.mean_avoided:.1f}, interval {uni_vs_base.ci95_low:.1f} to {uni_vs_base.ci95_high:.1f}. "
        f"Cap finishes between {int(cap.min())} and {int(cap.max())}. Uniform finishes between {int(uniform.min())} and {int(uniform.max())}. The ranges do not overlap."
    ))

    s = new(5)
    title(s, "Where infections were caught")
    s.shapes.add_picture(str(FIG / "where.png"), Inches(0.5), Inches(1.05), Inches(12.2), Inches(5.25))
    add_text(s, "Means. Each dot is one seed.", 0.55, 6.5, 11, 0.35, 16, SLATE)
    means = {arm: runs[runs.arm == arm].mean(numeric_only=True) for arm in ("baseline", "cap20", "uniform")}
    notes(s, (
        f"Small hall, mean infections: {means['baseline'].small_hall:.1f} with no cap, {means['uniform'].small_hall:.1f} with the uniform cut, {means['cap20'].small_hall:.1f} with the cap. "
        f"Large hall: {means['baseline'].large_hall:.1f}, {means['uniform'].large_hall:.1f}, {means['cap20'].large_hall:.1f}. "
        f"Home: {means['baseline'].home:.1f}, {means['uniform'].home:.1f}, {means['cap20'].home:.1f}. "
        f"Of the cap's {cap_vs_uni.mean_avoided:.1f}-infection lead, {cap_dense.mean_avoided:.1f} is in the small-hall group, interval {cap_dense.ci95_low:.1f} to {cap_dense.ci95_high:.1f}, on 10 of 10 seeds. "
        f"The cap is also ahead at home by {cap_home.mean_avoided:.1f}, interval {cap_home.ci95_low:.1f} to {cap_home.ci95_high:.1f}. "
        "A denied visit is spent at home, so the remaining cap infections are mostly household infections."
    ))

    s = new(6)
    title(s, "Presence is not the charge")
    s.shapes.add_picture(str(FIG / "location.png"), Inches(0.45), Inches(1.02), Inches(12.3), Inches(4.32))
    lines(s, 0.55, 5.5, 12.2, 1.7, [
        f"Person 0: home {snap['person0_midnight']} at midnight and 6 p.m. Hall {snap['person0_noon']} at noon.",
        f"State {snap['person0_first_state']} means infectious and symptomatic.",
        f"No-cap small hall at that noon: {room['shedding']['2001']} infectious standing, {room['charged_now']['2001']} charged so far.",
        f"Day 21, no cap: {room['charged_final']['home']} home, {room['charged_final']['2001']} small hall, {room['charged_final']['2002']} large hall.",
    ], size=16, spacing=4)
    cap_snap = snap["arms"]["cap20"]
    notes(s, (
        "Seed 101 only. Left panel is who is standing where at noon on day 8. Right panel is where infections had been charged by day 21. "
        "With no cap, both halls are full at 40 and nobody is home. "
        f"The cap has {cap_snap['present']['home']} people at home and {cap_snap['present']['2001']} in each hall. "
        "The right-hand numbers are not the people standing in the room. "
        "At that noon the no-cap small hall holds 3 infectious people and only 2 infections have been charged to it. "
        "Person 0 is home 0 at midnight and at 6 p.m., and hall 2001 at noon. "
        "State 6 is the infectious bit and the symptomatic bit together, so that person is counted in both columns of the state file."
    ))

    prs.save(OUT)
    print(OUT)


def main():
    runs, daily, effects = load()
    snap = seed101_snapshot()
    build_figures(runs, daily)
    build_location_figure(snap)
    build_deck(runs, daily, effects, snap)


if __name__ == "__main__":
    main()
