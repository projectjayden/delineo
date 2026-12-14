"""Six-slide brief on why last week's extremes are so large.

Reads results/ideas. Does not rerun the engine.
Writes results/parameter-brief/figures and docs/Delineo-parameter-brief.pptx.
"""
from __future__ import annotations

import math
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "results" / "parameter-brief" / "figures"
OUT = ROOT / "docs" / "Delineo-parameter-brief.pptx"
FIG.mkdir(parents=True, exist_ok=True)

NAVY = "#1B3A4B"
TEAL = "#1F6F8B"
CORAL = "#C65B4A"
GOLD = "#C4922A"
GREEN = "#2F6F4E"
SLATE = "#8B97A0"
INK = "#243038"
PAPER = "#F4F0E8"
LATENT = "#E4C56A"
CREAM = "#FFFdf8"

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


def hour_of(minute):
    return minute / 60.0 - 1.0


def mean_at(curves, arm, minute):
    part = curves[(curves.arm == arm) & (curves.minute == minute)]
    return float(part.secondary.mean())


def build_figures():
    curves = pd.read_csv(ROOT / "results" / "ideas" / "curves.csv")
    runs = pd.read_csv(ROOT / "results" / "ideas" / "runs.csv")

    # --- clock: two panels, each on its own scale so 4 hours is visible ---
    fig, axes = plt.subplots(1, 2, figsize=(12.2, 3.55))
    fig.subplots_adjust(wspace=0.28, left=0.04, right=0.98, top=0.78, bottom=0.28)

    ax = axes[0]
    ax.barh(0, 4, height=0.42, color=LATENT, zorder=2)
    ax.barh(0, 20, left=4, height=0.42, color=CORAL, zorder=2)
    ax.plot([24, 48], [0, 0], color=SLATE, lw=3, solid_capstyle="butt", zorder=1)
    ax.text(2, 0.48, "latent", ha="center", va="bottom", fontsize=12, color="#6E5420")
    ax.text(14, 0.48, "infectious", ha="center", va="bottom", fontsize=12, color=CORAL)
    ax.text(36, 0.34, "recovered", ha="center", va="bottom", fontsize=12, color=SLATE)
    ax.set_xlim(0, 48)
    ax.set_ylim(-0.55, 1.15)
    ax.set_yticks([])
    ax.set_xticks([0, 24, 48])
    ax.set_xticklabels(["infected", "24 h", "48 h"])
    ax.set_xlabel("Hours since infection")
    ax.set_title("Clock we ran", loc="left", color=NAVY, fontsize=15, pad=8)
    ax.spines["left"].set_visible(False)

    ax = axes[1]
    latent_d = 125 / 24
    infectious_d = 224 / 24
    ax.barh(0, latent_d, height=0.42, color=LATENT, zorder=2)
    ax.barh(0, infectious_d, left=latent_d, height=0.42, color=TEAL, zorder=2)
    ax.plot([0, 4], [-0.48, -0.48], color=NAVY, lw=1.4, solid_capstyle="butt", clip_on=False)
    ax.plot([0, 0], [-0.40, -0.56], color=NAVY, lw=1.2, clip_on=False)
    ax.plot([4, 4], [-0.40, -0.56], color=NAVY, lw=1.2, clip_on=False)
    ax.text(2, -0.64, "4-day study, still latent", ha="center", va="top", fontsize=11, color=NAVY)
    ax.text(latent_d / 2, 0.48, "latent  ·  5.2 days", ha="center", va="bottom", fontsize=12, color="#6E5420")
    ax.text(latent_d + infectious_d / 2, 0.48, "infectious  ·  9.3 days", ha="center", va="bottom", fontsize=12, color=TEAL)
    ax.set_xlim(0, 16)
    ax.set_ylim(-1.15, 1.15)
    ax.set_yticks([])
    ax.set_xticks([0, latent_d, latent_d + infectious_d])
    ax.set_xticklabels(["infected", "day 5.2", "day 14.5"])
    ax.set_xlabel("Days since infection")
    ax.set_title("This engine's Delta timeline, median of 349", loc="left", color=NAVY, fontsize=15, pad=8)
    ax.spines["left"].set_visible(False)
    save(fig, "clock.png")

    # --- timing: three policies, one line, no callout ---
    fig, ax = plt.subplots(figsize=(7.5, 5.15))
    fig.subplots_adjust(left=0.14, right=0.97, top=0.94, bottom=0.16)
    series = [
        ("baseline", "No cap", "#9AA6AE", 2.2),
        ("cap_day3", "Cap from day 3", CORAL, 2.6),
        ("cap_both", "Cap from the first hour", TEAL, 2.6),
    ]
    for arm, label, color, lw in series:
        g = curves[curves.arm == arm].groupby("minute").secondary.mean().sort_index()
        ax.plot([hour_of(m) for m in g.index], g.values, color=color, lw=lw, label=label, solid_capstyle="round")
    ax.axvline(56, color=CORAL, lw=0.9, ls=(0, (3, 3)))
    ax.text(57.5, 49.5, "8 a.m. day 3", color=CORAL, fontsize=12, va="bottom")
    ax.set_xlim(0, 96)
    ax.set_ylim(0, 54)
    ax.set_xticks([0, 24, 48, 72, 96])
    ax.set_xticklabels(["Day 1", "Day 2", "Day 3", "Day 4", "End"])
    ax.set_ylabel("Secondary infections")
    ax.legend(loc="upper left", fontsize=12)
    ax.yaxis.grid(True, color="#E6E1D8", lw=0.8)
    ax.set_axisbelow(True)
    save(fig, "timing.png")

    # --- destination strip ---
    fig, ax = plt.subplots(figsize=(7.5, 5.15))
    fig.subplots_adjust(left=0.14, right=0.97, top=0.94, bottom=0.18)
    order = [
        ("cap_home", "Stay home", TEAL),
        ("cap_switch", "Switch halls", GREEN),
        ("cap_defer", "Come back\nlater", CORAL),
        ("baseline", "No cap", "#9AA6AE"),
    ]
    rng = np.random.default_rng(3)
    for i, (arm, _label, color) in enumerate(order):
        y = runs.loc[runs.arm == arm, "secondary"].to_numpy()
        x = i + rng.uniform(-0.12, 0.12, size=len(y))
        ax.scatter(x, y, s=46, color=color, zorder=3)
        ax.plot([i - 0.22, i + 0.22], [y.mean(), y.mean()], color=NAVY, lw=2.2, zorder=4)
    ax.set_xticks(range(len(order)), [o[1] for o in order])
    ax.set_ylim(0, 62)
    ax.set_ylabel("Secondary infections")
    ax.yaxis.grid(True, color="#E6E1D8", lw=0.8)
    ax.set_axisbelow(True)
    save(fig, "destination.png")

    # --- dwell strip ---
    fig, ax = plt.subplots(figsize=(7.5, 5.15))
    fig.subplots_adjust(left=0.16, right=0.97, top=0.94, bottom=0.18)
    dwell = [("long", "Same 16 people\nfor 8 hours", CORAL), ("short", "A new 16 people\neach hour", TEAL)]
    for i, (arm, _label, color) in enumerate(dwell):
        y = runs.loc[runs.arm == arm, "attack"].to_numpy()
        x = i + rng.uniform(-0.08, 0.08, size=len(y))
        ax.scatter(x, y, s=54, color=color, zorder=3)
        ax.plot([i - 0.18, i + 0.18], [y.mean(), y.mean()], color=NAVY, lw=2.4, zorder=4)
    ax.set_xticks(range(2), [d[1] for d in dwell])
    ax.set_ylim(-0.04, 1.08)
    ax.set_ylabel("Attack rate")
    ax.yaxis.grid(True, color="#E6E1D8", lw=0.8)
    ax.set_axisbelow(True)
    save(fig, "dwell.png")

    # --- air strip ---
    fig, ax = plt.subplots(figsize=(7.5, 5.15))
    fig.subplots_adjust(left=0.14, right=0.97, top=0.94, bottom=0.18)
    air = [
        ("baseline", "No cap", "#9AA6AE"),
        ("vent", "Small hall given\nthe large hall's air", TEAL),
        ("cap_both", "Cap from\nthe first hour", GREEN),
    ]
    for i, (arm, _label, color) in enumerate(air):
        y = runs.loc[runs.arm == arm, "secondary"].to_numpy()
        x = i + rng.uniform(-0.12, 0.12, size=len(y))
        ax.scatter(x, y, s=46, color=color, zorder=3)
        ax.plot([i - 0.22, i + 0.22], [y.mean(), y.mean()], color=NAVY, lw=2.2, zorder=4)
    ax.set_xticks(range(3), [a[1] for a in air])
    ax.set_ylim(0, 62)
    ax.set_ylabel("Secondary infections")
    ax.yaxis.grid(True, color="#E6E1D8", lw=0.8)
    ax.set_axisbelow(True)
    save(fig, "air.png")

    # --- 21-day Delta timelines. cap_day3 and cap_both are identical. ---
    delta = pd.read_csv(ROOT / "results" / "delta-clock" / "curves.csv")
    fig, ax = plt.subplots(figsize=(7.5, 5.15))
    fig.subplots_adjust(left=0.14, right=0.97, top=0.94, bottom=0.16)
    handles = []
    for arm, label, color, lw in (
        ("baseline", "No cap", "#B7C0C6", 2.6),
        ("cap_day18", "Day 18", "#5C6B73", 1.8),
        ("cap_day14", "Day 14", "#6B4C7A", 2.0),
        ("cap_day11", "Day 11", CORAL, 2.0),
        ("cap_day8", "Day 8", GOLD, 2.0),
        ("cap_day6", "Day 6", GREEN, 2.0),
        ("cap_both", "Day 1", TEAL, 2.4),
    ):
        g = delta[delta.arm == arm].groupby("minute").secondary.mean().sort_index()
        days = [(m / 60.0 - 1.0) / 24.0 for m in g.index]
        line, = ax.plot(days, g.values, color=color, lw=lw, label=label, solid_capstyle="round")
        handles.append(line)
    ax.plot([4, 4], [0, 34], color=NAVY, lw=0.8, ls=(0, (2, 2)), zorder=1)
    ax.text(4.4, 16, "Last week's\nstudy ended", color=NAVY, fontsize=11, va="center")
    ax.set_xlim(0, 21)
    ax.set_ylim(0, 68)
    ax.set_xticks([0, 4, 7, 14, 21])
    ax.set_xticklabels(["Day 1", "4", "7", "14", "21"])
    ax.set_xlabel("Day")
    ax.set_ylabel("Secondary infections")
    ax.legend(handles[::-1], [h.get_label() for h in handles[::-1]], loc="upper left", fontsize=10)
    ax.yaxis.grid(True, color="#E6E1D8", lw=0.8)
    ax.set_axisbelow(True)
    save(fig, "delta.png")

    at_morning = {arm: mean_at(curves, arm, 3420) for arm in ("baseline", "cap_day3", "cap_both")}
    return at_morning


def rgb(value):
    value = value.lstrip("#")
    return RGBColor(int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16))


def add_text(slide, text, x, y, w, h, size, color, bold=False, align=PP_ALIGN.LEFT):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.word_wrap = True
    p = frame.paragraphs[0]
    p.alignment = align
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


def header(slide, title, subtitle):
    rect(slide, 0, 0, 13.333, 0.08, TEAL)
    add_text(slide, title, 0.48, 0.18, 12.4, 0.42, 26, NAVY, True)
    add_text(slide, subtitle, 0.48, 0.62, 12.4, 0.42, 14, SLATE)


def footer(slide, n, note="Fast-clock runs from last week  ·  seeds 101–110"):
    add_text(slide, note, 0.48, 7.15, 10.5, 0.26, 12, SLATE)
    add_text(slide, str(n), 12.15, 7.15, 0.7, 0.26, 12, SLATE, align=PP_ALIGN.RIGHT)


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def side(slide, text):
    rect(slide, 8.15, 1.22, 4.75, 5.7, PAPER)
    add_text(slide, text, 8.35, 1.4, 4.4, 5.35, 15, INK)


def build_deck(at_morning):
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    prs.core_properties.title = "Why last week's results look this extreme"
    blank = prs.slide_layouts[6]

    def new():
        slide = prs.slides.add_slide(blank)
        fill = slide.background.fill
        fill.solid()
        fill.fore_color.rgb = rgb(CREAM)
        return slide

    # 1
    s = new()
    rect(s, 0, 0, 13.333, 7.5, NAVY)
    rect(s, 0, 0, 0.16, 7.5, TEAL)
    add_text(s, "DELINEO  ·  THIS WEEK", 0.72, 1.7, 11, 0.34, 15, TEAL, True)
    add_text(s, "Why last week's results\nlook this extreme", 0.72, 2.15, 11.5, 1.7, 40, "#FFFFFF", True)
    add_text(s, "The disease clock was four hours, not Delta.\nOne new run uses the Delta timeline. The rest is last week's clock.",
             0.72, 4.35, 11, 0.9, 20, "#C5D0D6")
    add_text(s, "Same rooms  ·  not a COVID forecast",
             0.72, 6.4, 11, 0.35, 15, "#9AB0B8")
    notes(s, (
        "Say that the four later results are last week's runs. The Delta slide is a new 21-day run. "
        "The professors asked how the day-3 cap can end near 39. The answer is the clock, "
        "and the same clock produces the other extremes: coming back later, the eight-hour room, "
        "and the air change that deletes no visits."
    ))

    # 2
    s = new()
    header(s, "The timeline is the parameter that is off",
           "Quanta, breathing, and hall ventilation are ordinary. Infectiousness is not.")
    s.shapes.add_picture(str(FIG / "clock.png"), Inches(0.45), Inches(1.15), Inches(12.4), Inches(3.6))
    cards = [
        ("4 hours vs 5.2 days",
         "We ran a 4-hour latent period and a 20-hour infectious period. The engine's own unvaccinated Delta timelines, 349 of them, take a median of 125 hours to become infectious, then stay infectious for 224 hours."),
        ("Four days stays near zero",
         "None of those 349 are infectious inside 48 hours. In the 21-day Delta run, the no-cap mean at the end of day 4 is 0.4. Last week's clock was already at 43."),
        ("What the Delta run then found",
         "The next slide is that run. Waiting until day 3 and capping from the first hour become the same policy, because nobody is infectious yet. The same-day return and the eight-hour class were not rerun."),
    ]
    for i, (title, body) in enumerate(cards):
        x = 0.4 + i * 4.28
        rect(s, x, 4.9, 4.1, 2.05, PAPER)
        add_text(s, title, x + 0.16, 5.0, 3.78, 0.36, 14, TEAL, True)
        add_text(s, body, x + 0.16, 5.38, 3.78, 1.45, 12, INK)
    footer(s, 2)
    notes(s, (
        "Point at the left bar first. Four hours latent, twenty hours infectious, then recovered. "
        "Then the right bar. The bracket under it is our old four-day study, and it ends before the median Delta case is infectious. "
        "Say the config was labeled Delta and dmp_mode was off, so that label did not load this timeline. "
        "The third card points at the next slide, which is the run. Twenty quanta an hour and half a cubic meter of breathing are plausible. "
        "Nine cubic meters an hour per square meter is about three air changes if the ceiling is three meters. "
        "Homes are the odd one: ventilation is fixed at 150, which is why a household hour is 6.4 percent."
    ))

    # 3
    s = new()
    header(s, "A later cap climbs toward no cap",
           "Day 21 means. Day 1 is 12.4. Day 8 is 27.2. Day 11 is 40.6. Day 14 is 50.1. Day 18 is 52.7. No cap is 54.7.")
    s.shapes.add_picture(str(FIG / "delta.png"), Inches(0.28), Inches(1.2), Inches(7.7), Inches(5.28))
    side(s, (
        "The median case is infectious from about day 6 to about day 15. Day 1, day 3, and day 5 all finish near 12. Day 6 finishes at 15.8.\n\n"
        "Day 8 finishes at 27.2 and is lower than no cap on every seed. Day 11 finishes at 40.6, still lower on every seed. The gap is closing.\n\n"
        "Day 14 finishes at 50.1. One seed ties no cap, and none finish higher. Day 18 finishes at 52.7, beside no cap at 54.7. On two seeds the day-18 cap is the higher one.\n\n"
        "A cap that starts after the infectious window has missed the two starters. Their contacts are already infected."
    ))
    footer(s, 3, "New runs  ·  21 days  ·  Delta timeline  ·  seeds 101–110")
    notes(s, (
        "Read the legend from the bottom of the fan upward. Teal is day 1, and day 3 and day 5 sit on that same line. "
        "Green is day 6, the morning the median case becomes infectious, still near 16. "
        "Then gold, day 8, at 27. Coral, day 11, at 41. Purple, day 14, at 50. Gray, day 18, on top of no cap at 55. "
        "The claim is the climb. Each later start leaves more of the nine-day infectious window uncapped. "
        "Day 8 still beats no cap on all ten seeds. Day 14 barely does. Day 18 does not, reliably. "
        "Do not call 55 a forecast. Same two halls, two staff every day, three weeks, the Delta timeline."
    ))

    # 4
    s = new()
    header(s, "A day-3 cap arrives after the outbreak",
           f"At 8 a.m. on day 3 the day-3 cap is already at {at_morning['cap_day3']:.1f}. It finishes at 39.4. No cap is at {at_morning['baseline']:.1f} and finishes at 43.4.")
    s.shapes.add_picture(str(FIG / "timing.png"), Inches(0.28), Inches(1.2), Inches(7.7), Inches(5.28))
    side(s, (
        "Red and gray are the same curve until the dashed line. The cap then prevents about four infections. "
        "Teal, the cap from the first hour, never leaves single digits. It ends at 7.7.\n\n"
        "A person infected at 8 a.m. is infectious at noon and recovered by the next morning. "
        "The two starters are infectious from 3 a.m. on day 1 and recover that night. Wednesday is a later generation, in a group that finishes 35.4 infected out of 39.\n\n"
        "23.6 of the 39.4 were caught at home, from people infected on day 1 or 2. The cap does not enter the house.\n\n"
        "On the Delta timeline, the previous slide, that Wednesday is before anyone is infectious. The day-3 cap and the immediate cap finish equal."
    ))
    footer(s, 4)
    notes(s, (
        "Point at where red and gray split, which is only after the dashed line, and both are already near 39. "
        "Then point at teal. The engine can produce a low number in this exact world. "
        "Walk one generation: infected at the Monday morning peak, infectious at noon, recovered Tuesday morning. "
        "The starters themselves are done after day 1. "
        "Then the household number. More than half the total is home, so a hall cap cannot unwind it. "
        "Close by saying the lesson does not transfer to a five-day latent period. Day 3 would mean something else there."
    ))

    # 4
    s = new()
    header(s, "Coming back the same day rebuilds the small hall",
           "Stay home 12.9. Switch halls 13.8. Come back later 40.2. No cap 43.4. The navy marks are the ten-seed means.")
    s.shapes.add_picture(str(FIG / "destination.png"), Inches(0.28), Inches(1.2), Inches(7.7), Inches(5.28))
    side(s, (
        "Coming back later was higher than staying home on all ten seeds. Switching halls was not reliably better or worse than staying home: the seeds cross.\n\n"
        "The returned visits are placed into the small hall's quiet hours. On this clock, people infected at the morning peak are infectious by then, so those hours become another peak of 22. "
        "Hall infections go back to 15.5, against 3.0 if the overflow stays home. The large hall is about a 0.1% chance per infectious person per hour, which is why moving the visit there does not do the same thing.\n\n"
        "A same-afternoon return would not meet a same-morning case that had become infectious, if infectiousness took five days. This gap is the four-hour clock."
    ))
    footer(s, 5)
    notes(s, (
        "Point at the first two columns together, then the jump to the third. "
        "Say the person-hours are not the explanation: coming back later removes zero visits relative to no cap, and it ends within three infections of no cap. "
        "Stay home removes the overflow from the room and ends at 13. "
        "The mechanism is where they stand during an infectious window that is already open. "
        "Mention the peak of 22 in the hours that used to hold 8. "
        "Then the boundary: do not tell a room that postponing a visit during a real COVID wave is pointless. "
        "That claim needs the Delta timeline, where the morning's cases are still latent in the afternoon."
    ))

    # 5
    s = new()
    header(s, "Eight hours spreads because four hours fits inside it",
           "Same room, same 16 people present, 512 person-hours either way. Attack rate is secondary infections divided by everyone who was not the starter.")
    s.shapes.add_picture(str(FIG / "dwell.png"), Inches(0.28), Inches(1.2), Inches(7.7), Inches(5.28))
    side(s, (
        "The eight-hour group averages 0.52, and the seeds run from 0.07 to 0.93. The one-hour visits average 0.01.\n\n"
        "The starter is infectious from 3 a.m. on day 1. Someone infected at 8 a.m. is infectious at noon, and in the long room those same people are still there until 4 p.m., then again the next day. A second generation fits in the visit. In the one-hour design the 8 a.m. group has gone home before anyone new is infectious, and the other seven groups never meet the starter.\n\n"
        "A five-day latent period fits in neither visit. Both columns would sit near zero. The spread from 0.07 to 0.93 belongs to this clock."
    ))
    footer(s, 6)
    notes(s, (
        "Point at the left column's vertical spread before you say the average. The average 0.52 hides seeds that barely move and seeds that infect almost everyone. "
        "Then the right column, piled on the floor. "
        "The density is the same, 16 people. The difference is whether the visit is longer than the latent period. "
        "Be precise: the starter is already infectious at 8 a.m. The second generation is the people the starter infects, who become infectious four hours later. "
        "Say that this is the result most directly manufactured by the fallback timeline. "
        "On Delta, a school day is not long enough for that second generation."
    ))

    # 6
    s = new()
    header(s, "Changing the air, and deleting no visits, lands near the cap",
           "No cap 43.4. The small hall given the large hall's floor area, 10.6. Cap from the first hour, 7.7.")
    s.shapes.add_picture(str(FIG / "air.png"), Inches(0.28), Inches(1.2), Inches(7.7), Inches(5.28))
    side(s, (
        "The mean gap between the air change and the cap is about three infections, and it is not stable across the ten seeds. The gap against no cap is stable.\n\n"
        "Ventilation in this engine is 9 times the floor area. The small hall was entered as 50 m² and simulated as 65, so Q is 585 and one infectious person gives each other person about a 1.7% chance in an hour. At 1,000 m², Q is 9,000 and the chance is 0.1%. The schedule is untouched. Hall infections fall to 1.9.\n\n"
        "8.7 of the 10.6 that remain are caught at home. Household ventilation is still the fixed 150, about 6.4% per hour. The air change never touches that.\n\n"
        "This formula does not depend on the four-hour clock. The count of 10.6 does. A longer Delta run would be needed before ranking air against a cap in a real week."
    ))
    footer(s, 7)
    notes(s, (
        "Point at the middle column next to the cap, then back at no cap so the drop is the claim, not a ranking of air over the cap. "
        "Say explicitly that we cannot separate 10.6 from 7.7 with these ten seeds. "
        "Then the arithmetic: 20 quanta times 0.5 breathing, divided by 585, is the small-hall hour. Divided by 9,000, it is the ventilated hour. "
        "The area was the lever the engine gives us. It is not a measured change to an HVAC system, and the 50 square meter room was already being simulated as 65. "
        "End on the households. Most of what remains after the air change is home transmission, which we did not retune. "
        "And the boundary: the direction, dilute the dangerous room, should survive a slower disease. The size of the 43-to-11 drop should not be quoted as a COVID result."
    ))

    prs.save(OUT)
    print(OUT)


if __name__ == "__main__":
    for stale in ("when.png", "before_after.png", "generation.png", "one_hour.png"):
        path = FIG / stale
        if path.exists():
            path.unlink()
    morning = build_figures()
    print("morning", {k: round(v, 2) for k, v in morning.items()})
    build_deck(morning)
