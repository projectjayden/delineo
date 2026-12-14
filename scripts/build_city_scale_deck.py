"""Build the city-scale upscaling slide deck directly from the validated research report.

Reads validated tables in results/city-scale/ and figures in results/city-scale/figures/.
Matches the visual identity of docs/Delineo-cap-dmp-deep-dive.pptx:
  - 16:9 widescreen (13.333 x 7.5 in), sage left accent bar (#8FB8B0), warm cream title canvas
  - Aspect-ratio-preserving centered figure placement (zero stretching)
  - Full speaker notes embedded in every slide + exported to docs/Delineo-city-scale-upscaling-notes.md

Writes:
  docs/Delineo-city-scale-upscaling.pptx
  docs/Delineo-city-scale-upscaling-notes.md
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results" / "city-scale"
FIG = RES / "figures"
OUT = ROOT / "docs" / "Delineo-city-scale-upscaling.pptx"
NOTES_MD = ROOT / "docs" / "Delineo-city-scale-upscaling-notes.md"

NAVY = "#1B3A4B"
INK = "#243038"
SLATE = "#6E7B85"
BASE = "#5C6B73"
CAP = "#1F6F8B"
UNI = "#C65B4A"
SAGE = "#8FB8B0"
TITLE_C = "#3F4B52"
BODY = "#3A4248"
CREAM = "#F7F5F0"
GREEN = "#1E7145"


def rgb(hex_str: str) -> RGBColor:
    h = hex_str.lstrip("#")
    return RGBColor(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def add_text(slide, text, x, y, w, h, size, color=BODY, bold=False, align=PP_ALIGN.LEFT):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    f = box.text_frame
    f.word_wrap = True
    f.margin_left = Inches(0.04)
    f.margin_right = Inches(0.04)
    f.margin_top = Inches(0.02)
    f.margin_bottom = Inches(0.02)
    p = f.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = text
    r.font.size = Pt(size)
    r.font.color.rgb = rgb(color)
    r.font.bold = bold
    r.font.name = "Calibri"
    return box


def lines(slide, x, y, w, h, items, size=16, color=BODY, spacing=7, bold_prefix=False):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    f = box.text_frame
    f.word_wrap = True
    f.margin_left = Inches(0.04)
    f.margin_right = Inches(0.04)
    for i, item in enumerate(items):
        p = f.paragraphs[0] if i == 0 else f.add_paragraph()
        p.space_after = Pt(spacing)
        if bold_prefix and ":" in item:
            pre, rest = item.split(":", 1)
            r1 = p.add_run()
            r1.text = pre + ":"
            r1.font.size = Pt(size)
            r1.font.color.rgb = rgb(NAVY)
            r1.font.bold = True
            r1.font.name = "Calibri"
            r2 = p.add_run()
            r2.text = rest
            r2.font.size = Pt(size)
            r2.font.color.rgb = rgb(color)
            r2.font.name = "Calibri"
        else:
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


def add_table(slide, x, y, w, rows, col_w, size=11.5, row_h=0.36):
    shape = slide.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w), Inches(row_h * len(rows)))
    tb = shape.table
    for j, cw in enumerate(col_w):
        tb.columns[j].width = Inches(cw)
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            cell = tb.cell(i, j)
            cell.text = str(val)
            cell.fill.solid()
            cell.fill.fore_color.rgb = rgb("#E9E4DA" if i == 0 else ("#FFFFFF" if i % 2 else CREAM))
            for p in cell.text_frame.paragraphs:
                for r in p.runs:
                    r.font.size = Pt(size)
                    r.font.name = "Calibri"
                    r.font.bold = (i == 0)
                    r.font.color.rgb = rgb(NAVY if i == 0 else INK)
    return shape


class Deck:
    def __init__(self):
        self.prs = Presentation()
        self.prs.slide_width = Inches(13.333)
        self.prs.slide_height = Inches(7.5)
        self.prs.core_properties.title = "Upscaling Chang et al. (2021) to Real Delineo Cities"
        self.n = 0
        self.record: list[tuple[int, str, str]] = []

    def slide(self, title: str, notes: str, subtitle: str = "", appendix: bool = False):
        s = self.prs.slides.add_slide(self.prs.slide_layouts[6])
        self.n += 1
        bg = s.background.fill
        bg.solid()
        bg.fore_color.rgb = rgb("#FFFFFF")
        rect(s, 0, 0, 0.16, 7.5, "#C9BFAE" if appendix else SAGE)
        add_text(s, ("Appendix · " if appendix else "") + str(self.n), 11.0, 7.08, 2.0, 0.3, 11.5, SLATE, align=PP_ALIGN.RIGHT)
        if title:
            add_text(s, title, 0.55, 0.22, 12.3, 0.62, 29, TITLE_C, bold=True)
        if subtitle:
            add_text(s, subtitle, 0.55, 0.80, 12.3, 0.34, 14, SLATE)
        s.notes_slide.notes_text_frame.text = notes
        self.record.append((self.n, title or "Title", notes))
        return s

    def picture_fit(self, s, name: str, left: float = 0.45, top: float = 1.18, max_w: float = 12.43, max_h: float = 5.45):
        p = FIG / name
        with Image.open(p) as im:
            iw, ih = im.size
        ar = iw / ih
        if max_w / max_h > ar:
            h = max_h
            w = h * ar
        else:
            w = max_w
            h = w / ar
        x = left + (max_w - w) / 2.0
        y = top + (max_h - h) / 2.0
        s.shapes.add_picture(str(p), Inches(x), Inches(y), Inches(w), Inches(h))

    def footer_note(self, s, text: str):
        add_text(s, text, 0.55, 6.72, 11.2, 0.36, 12.5, SLATE)

    def save(self):
        self.prs.save(OUT)
        md_lines = [
            "# Speaker Notes: Upscaling Chang et al. (2021) to Real Delineo Cities\n",
            "Deck: `docs/Delineo-city-scale-upscaling.pptx` · Report: `docs/city-scale-upscaling-report.md` · Figures: `results/city-scale/figures/`\n",
        ]
        for num, title, notes in self.record:
            md_lines.append(f"## Slide {num}: {title}\n\n{notes}\n")
        NOTES_MD.write_text("\n".join(md_lines), encoding="utf-8")


def main():
    arm = pd.read_csv(RES / "arm_summary.csv").set_index(["zone_id", "arm"])
    paired = pd.read_csv(RES / "paired_comparisons.csv").set_index("label")
    summary = json.loads((RES / "analysis_summary.json").read_text(encoding="utf-8"))
    manifest = summary["manifest"]

    d = Deck()

    # 1. Title
    s = d.slide(
        "",
        (
            "Last week we ran a deep dive on Chang et al. 2021 inside an invented 80-person, two-hall world and found a big caveat: "
            "most of the 20% cap's advantage came from fixed-ID admission sealing off 80% of households. "
            "This week we asked whether Chang et al.'s findings hold when we scale up by 1,400x into three real cities provided by the Delineo platform: "
            "Barnsdall Core (8,773 residents), the Barnsdall-Bartlesville-North Tulsa Corridor (42,899 residents, 3,374 POIs), and dense urban Brooklyn/South Baltimore, MD (111,993 residents, 13,765 POIs). "
            "Every simulation uses the updated Simulation engine (commit 369f3c4, with PR #30 fractional dwell on by default) and requires the in-process DMP database with zero fallback timelines across all 1,626 validated 30-day runs."
        ),
    )
    rect(s, 0.16, 0, 13.17, 7.5, CREAM)
    add_text(s, "DELINEO · USE CASES TEAM · CITY-SCALE UPSCALING STUDY", 0.8, 1.05, 11.5, 0.4, 15, CAP, True)
    add_text(s, "Does Chang et al. (2021) hold in a real city?", 0.8, 1.65, 11.8, 0.95, 44, TITLE_C, True)
    add_text(
        s,
        "Upscaling occupancy caps, admission rules, and superspreader targeting\nfrom 2 invented halls to 3 real Delineo geographies on the updated fractional-dwell engine",
        0.8, 2.82, 11.5, 1.15, 20, BODY,
    )
    lines(
        s, 0.8, 4.45, 11.5, 2.1,
        [
            f"{manifest['total_validated_runs']:,} validated 30-day runs · 3 real Delineo platform zones (N = 8,773 to 111,993 · 692 to 13,765 POIs)",
            "Updated Simulation engine (commit 369f3c4 · PR #30 fractional dwell MINS · native SoA capacity/lockdown/self-isolation)",
            "Age/sex-stratified DMP required on every infection · 0 fallback timelines · uncalibrated relative-policy study",
        ],
        size=15.5, color=SLATE, spacing=10,
    )

    # 2. Answer Up Front
    p74 = paired.loc["z74_lock40_minus_cap40"]
    p68 = paired.loc["z68_lock40_minus_cap40"]
    p_hyb = paired.loc["z74_base_minus_top5_cap20_selfiso50"]
    s = d.slide(
        "Yes — and upscaling reverses last week's admission-rule caveat",
        (
            "Here is the headline up front. First, Chang et al.'s Pareto advantage holds decisively across all three real Delineo cities. "
            f"In our primary 42,899-person Barnsdall-Tulsa Corridor (Zone 74), a 40% cap reduces infections by {p74['pct_reduction']:.1f}% relative to an exact mobility-matched lockdown "
            f"(262.6 vs 378.2 secondary infections, winning 29 of 30 paired seeds) and by 14.4% relative to frame-matched hourly uniform thinning. "
            f"Second, in dense urban Brooklyn/Baltimore (111,993 residents, 13,765 POIs), the 40% cap beats matched lockdown by {p68['pct_reduction']:.1f}% (609.9 vs 1,088.7, 12/12 seeds) and the 60% cap beats lockdown by 47.9%. "
            f"Third, leak-free targeting of just the top 5% structural-risk venues plus 50% symptomatic self-isolation cuts baseline infections by {p_hyb['pct_reduction']:.1f}% while preserving 79% of city dwell-hours. "
            "Fourth, last week's fixed-ID household-sealing artifact vanishes completely at city scale — and fair rotation actually outperforms fixed-ID admission."
        ),
        "Headline results across 1,626 validated 30-day runs (Zone 74, Zone 71, Zone 68 · DMP required · 0 fallbacks)",
    )
    kpis = [
        (f"−{p74['pct_reduction']:.1f}%", "Barnsdall–Tulsa (Z74)", "40% cap vs matched lockdown\n262.6 vs 378.2 · wins 29/30 seeds", CAP),
        (f"−{p68['pct_reduction']:.1f}%", "Brooklyn / Balt. (Z68)", "40% cap vs matched lockdown\n609.9 vs 1,088.7 · wins 12/12 seeds", UNI),
        (f"−{p_hyb['pct_reduction']:.1f}%", "Targeted + Self-Iso", "Cap top-5% POIs + 50% self-iso\nvs baseline · only 21.3% dwell cut", GREEN),
    ]
    for k, (big, head, sub, col) in enumerate(kpis):
        x = 0.55 + k * 4.2
        add_text(s, big, x, 1.65, 3.9, 1.15, 64, col, True)
        add_text(s, head, x, 2.95, 3.9, 0.45, 21, TITLE_C, True)
        add_text(s, sub, x, 3.45, 3.9, 0.95, 14.5, BODY)
    rect(s, 0.55, 4.80, 12.2, 1.85, CREAM)
    lines(
        s, 0.85, 4.98, 11.6, 1.55,
        [
            "Scale-up reversal: In a 3,374-POI city, 100% of households stay connected — fixed-ID becomes the WORST cap rule (+40.1 more cases than hourly rotation) and triples CBG disparity.",
            "Simulator update (PR #30): Fractional dwell cuts baseline transmission −26.8% and shifts POI risk sharply from short-dwell restaurants (−59.5%) toward full-hour K–12 schools (65.6% share).",
            "Household floor: Tight caps drive home share from 57.5% → 98.1% (~114 home cases), showing why venue caps need individual/household levers to push further.",
        ],
        size=14.5, color=BODY, spacing=8, bold_prefix=True,
    )

    # 3. Bridge from Last Week
    s = d.slide(
        "Bridging last week's two-hall world to three real Delineo cities",
        (
            "Last week's experiment isolated mechanisms cleanly, but its 80-person, two-hall world could not test multi-venue mixing, realistic dwell heterogeneity, "
            "age-stratified demographics, or heavy-tailed POI distributions. This week we froze three real binary-encoded zones directly from the Delineo platform API, "
            "updated delineo_local.py for PR #30's fractional_dwell flag (8/8 local tests + 38/38 engine tests passing), and guarded against an in-place loc_matrix mutation we discovered in disabled_poi.py."
        ),
        "Every experiment tests a pre-specified mechanism on frozen platform exports with SHA-256 provenance",
    )
    add_table(
        s, 0.55, 1.35, 12.2,
        [
            ["Geography (Zone ID)", "Residents", "Homes", "POIs (Cats)", "CBGs", "Fractional Dwell (MINS)", "Role in Study"],
            ["Last Week Toy (0)", "80", "20", "2 (1)", "1", "No (full-hour synthetic)", "Reference baseline"],
            ["Barnsdall Core (71)", "8,773", "3,614", "692 (92)", "8", "Yes (10.1% partial entries)", "Nested boundary scale check"],
            ["Barnsdall–Tulsa (74)", "42,899", "17,785", "3,374 (126)", "30", "Yes (34.3% POI-hrs; 48.0m)", "Primary deep dive (M0–M5)"],
            ["Brooklyn / Balt. (68)", "111,993", "48,947", "13,765 (160)", "83", "No (Aug 2026 urban export)", "Dense urban replication (M6)"],
        ],
        [2.45, 1.15, 1.0, 1.55, 0.75, 2.55, 2.75],
        size=12, row_h=0.48,
    )
    rect(s, 0.55, 4.15, 12.2, 2.45, CREAM)
    lines(
        s, 0.82, 4.30, 11.7, 2.2,
        [
            "Codebase & Simulator Compatibility: Updated delineo_local.py + test_local.py to validate fractional_dwell and per-frame minutes (1..60); verified 8/8 local and 38/38 Simulation unit tests.",
            "Audit Catch (disabled_poi.py): Discovered _reroute_binary_patterns mutates BinaryPatterns.loc_matrix in place; enforced read-only base matrices + copy-on-disable so cross-arm contamination is impossible.",
            "Strict Accounting: Zero-seed controls stayed at 0 across 720h in Zones 74 & 68; seed-201 repeat was bit-exact; 100% of 1,623 runs satisfied home + poi + seeds == ever_infected with 0 DMP fallbacks.",
        ],
        size=14.5, color=BODY, spacing=10, bold_prefix=True,
    )

    # 4. Fig 1: Scale & Dwell Anatomy
    s = d.slide(
        "1,400× scale-up — plus real behavioral dwell heterogeneity",
        (
            "Panel A shows the log-scale jump from 80 invented adults and 2 halls up to 42,899 residents and 3,374 POIs in Zone 74 and 111,993 residents and 13,765 POIs in Brooklyn/Baltimore. "
            "Panel B shows why PR #30 (fractional dwell) matters so much in Zone 74: 34.3% of all POI-hours are partial-hour visits, averaging 48.0 minutes instead of the legacy 60-minute assumption. "
            "Dwell varies dramatically by venue type — K-12 schools average 56.7 minutes per listed hour, physician offices 47.6, restaurants 44.0, and retail plazas/supercenters 35 to 38 minutes."
        ),
        "Zone 74 spans 30 CBGs across 6 Oklahoma counties with ages 0–100 (9.6% youth, 18.7% seniors 65+)",
    )
    d.picture_fit(s, "fig01_scale_anatomy.png")
    d.footer_note(s, "Zone 74: 30.89M total person-hours · 11.91M raw POI-hours · 9.53M dwell-weighted POI-hours · 100% of POIs carry floor area and catchment f_j.")

    # 5. Fig 2: Full Pareto Frontier
    s = d.slide(
        "City-scale Pareto frontier: caps beat uniform cuts at every level",
        (
            "This is the real-city upscale of Chang et al. Extended Data Figure 4 on Zone 74 (n=20 to 30 seeds per point). "
            "The blue native occupancy cap curve sits strictly below both the red trip-level uniform lockdown curve and the dashed orange frame-matched hourly uniform curve across every single mobility budget from 80% down to 10%. "
            "Because schools and workplaces sustain flat daytime plateaus, a 20% cap removes 60.5% of POI-hours here (vs 42% in Chicago), placing the 40% cap (34.9% cut) closest to Chicago's knee: 262.6 vs 378.2 lockdown (−30.6%). "
            "Even more striking: targeted hotspot policies and non-mobility hybrids (green diamonds/crosses and purple stars) punch far below the entire citywide cap frontier, while tight caps converge onto the ~114-case household floor."
        ),
        "Zone 74 (N = 42,899, 3,374 POIs) · native incumbent-first caps vs matched uniform cuts, targeted POIs & hybrids",
    )
    d.picture_fit(s, "fig02_pareto_frontier.png")
    d.footer_note(s, "Shaded bands = ±1 SD across paired seeds (n=30 for baseline, 60%, 40%, 20% and all targeted arms; n=20 for 80%, 50%, 30%, 10%).")

    # 6. Fig 3: Mechanism Decomposition
    s = d.slide(
        "Two mechanisms drive the cap's lead: temporal peaking & venue crowding",
        (
            "Left: paired-seed trajectories for all 30 seeds at the exact 34.9% mobility cut. Native 40% cap beats matched lockdown on 29 of 30 seeds (−30.6%) and beats exact frame-matched hourly uniform thinning on 23 of 30 seeds (−14.4%). "
            "Right: stacking the two contrasts cleanly separates why occupancy caps outperform uniform mobility cuts. "
            "Moving from 24-hour trip lockdown to frame-matched hourly uniform removes the same hours but concentrates cuts in daytime peak hours — that temporal peaking effect accounts for +71.5 infections (62% of the total lead at 40% cap). "
            "Moving from hourly uniform to the occupancy cap clips the densest venues within the same hour — pure spatial crowding nonlinearity (O(n^2/A)) adds another +44.2 infections (38% at 40% cap, and 60% at 60% cap)."
        ),
        "Comparing trip lockdown → frame-matched hourly uniform → native cap isolates pure cross-venue crowding",
    )
    d.picture_fit(s, "fig03_mechanism_decomposition.png")
    d.footer_note(s, "Mean experienced crowd size per POI person-hour: 94.4 (baseline) → 61.9 (lock40) / 62.5 (unif40) → 52.7 (cap40) → 26.2 (cap20).")

    # 7. Fig 4: Epidemic Curves
    s = d.slide(
        "Caps bend the active wave while baseline accelerates past day 30",
        (
            "Left: 30-day cumulative secondary infections with 2.5 to 97.5% individual-run bands. Right: active currently-infectious residents over time. "
            "All arms share the initial surge from the 50 seeded index cases peaking around days 8 to 13 inside seed households. "
            "After day 15, baseline takes off exponentially (878 residents still latent or shedding at day 30), while Lockdown 40% rebounds weakly, Cap 40% holds flat, "
            "and both Native 20% Cap and our low-disruption Top-5% Cap + 50% Self-Isolation portfolio drive active shedding rapidly downward."
        ),
        "30-day trajectories on Zone 74 (n = 30 paired seeds; bands show 2.5–97.5% run variability)",
    )
    d.picture_fit(s, "fig04_epidemic_curves.png")
    d.footer_note(s, "Day-30 active (latent + shedding) cases: baseline 878.4 · lock40 224.7 · cap40 120.4 · top5+selfiso 56.8 · cap20 25.5.")

    # 8. Fig 5: Scale-Up Reversal!
    s = d.slide(
        "The scale-up reversal: fair rotation beats fixed-ID in a real city",
        (
            "This is our most surprising scientific discovery. Last week, in the 80-person two-hall toy world (left), fixed lowest-ID admission inflated the cap's lead to +14.1 because it sealed off 80% of households, while equal rotation shrank the lead to +3.8. "
            "When we test five distinct admission rules at 40% cap on real Zone 74 (right, n=30 seeds), the ordering completely reverses! "
            "Maximum rotation (hourly_random: 252.5, lead +54.2 vs hourly uniform and +125.7 vs lockdown) is the BEST rule, followed tightly by daily_lottery (259.3), engine native incumbent-first (262.6), and habitual regulars (265.2). "
            "Fixed lowest-ID (292.6) becomes the WORST cap rule — producing +40.1 MORE infections than hourly rotation (95% CI +26.7 to +52.8, losing 26 of 30 seeds) and failing to beat hourly uniform reliably (CI crosses zero). "
            "Across four independent daily-lottery schedules, between-schedule SD is just 2.82 vs epidemic SD 36.3."
        ),
        "Five admission rules tested at identical 40% occupancy ceilings and identical 34.9% raw POI-hour cuts (Zone 74, n = 30)",
    )
    d.picture_fit(s, "fig05_admission_reversal.png")
    d.footer_note(s, "At 20% cap, all 5 admission rules converge onto the household residual floor (140.5–146.2), all beating lock20 (181.6) & unif20 (155.7).")

    # 9. Fig 6: Why Fixed-ID Fails
    s = d.slide(
        "Why fixed-ID fails at city scale: no sealing, just county clustering",
        (
            "Why did fixed-ID flip from best in a 2-hall toy world to worst in a 3,374-POI city? Two mechanisms shown here. "
            "First (Panel A), household sealing completely disappears: 100.0% of all 42,899 residents and 100.0% of households still visit POIs in every arm (averaging 25 to 44 unique venues over 30 days). "
            "Second, because Delineo person IDs are ordered by CBG FIPS code, fixed-ID spikes per-resident dwell inequality (Gini 0.325 at 40% cap and 0.506 at 20% cap vs 0.096 under hourly rotation). "
            "Panel B exposes the consequence: fixed-ID packs low-ID Osage and Rogers County residents repeatedly into the same high-risk schools without hitting any 8-person saturation ceiling, "
            "driving Osage's attack rate up +58% (8.3 → 13.1 per 1,000) while starving high-ID Washington County (7.3 → 4.3 per 1,000)."
        ),
        "Structural mobility & county-level exposure diagnostics from 30-day realized Zone 74 movement matrices",
    )
    d.picture_fit(s, "fig06_admission_diagnostics.png")
    d.footer_note(s, "Habitual regulars, native incumbent-first, daily lottery, and hourly random all keep dwell Gini low (0.096–0.158) and converge within 5%.")

    # 10. Fig 7: Superspreader Lorenz Curves
    s = d.slide(
        "Extreme superspreader concentration across all three cities",
        (
            "Chang et al. famously reported that 10% of POIs accounted for ~85% of POI infections in Chicago (gold star). "
            "In our three real Delineo cities, concentration is even steeper: averaged over baseline seeds, just the TOP 1% of POIs account for 75.8% of POI infections in Zone 74 (33 of 3,374 POIs, Gini 0.960), "
            "83.4% in dense urban Brooklyn/Baltimore Zone 68 (137 of 13,765 POIs, Gini 0.985), and 94.4% in Barnsdall Core Zone 71 (6 of 692 POIs, Gini 0.987). "
            "Panel B shows the top 8 individual venues in Zone 74 — seven K-12 schools plus one dense corporate office — and how a 40% or 20% cap collapses every single hotspot by >85% to 98%."
        ),
        "Multi-seed-averaged POI infection Lorenz curves (zoomed to top 25% of venues) vs Chang et al. (2021) Chicago",
    )
    d.picture_fit(s, "fig07_lorenz_superspreaders.png")
    d.footer_note(s, "Top 10% of POIs capture 93.2% (Zone 74), 98.0% (Zone 71), and 99.4% (Zone 68) of all POI-attributed infections.")

    # 11. Fig 8: NAICS Category Anatomy
    s = d.slide(
        "K–12 schools drive 65% of POI spread in both Oklahoma and Baltimore",
        (
            "Panel A decomposes Zone 74's POI infections by NAICS category under both legacy full-hour dwell (beige) and new fractional dwell (teal). "
            "Just 24 K-12 schools (7.0% of dwell-hours) produce 307.7 baseline POI infections — 65.6% of all POI transmission! "
            "Remarkably, the exact same 65.3% school share appears in dense urban Brooklyn/Baltimore (Zone 68: 40 schools = 910.7 of 1,394.9 POI infections). "
            "Panel B shows the physics: schools combine high simultaneous occupancy, modest floor area (median 2,955 m²), and 56.7-minute hourly dwell, producing 45.8 infections per 100,000 dwell-hours — 27x higher than Physician Offices (1.7) and 20x higher than Restaurants (2.3)."
        ),
        "NAICS venue-category risk decomposition (Zone 74, n = 30 baseline seeds) & dwell-duration physics",
    )
    d.picture_fit(s, "fig08_category_hotspots.png")
    d.footer_note(s, "Bubble size in Panel B is proportional to square-root of total category dwell-hours; airports/malls have clamped Q = 9 × 70,000 m³/h.")

    # 12. Fig 9: Targeted & Non-Mobility Leaderboard
    s = d.slide(
        "Leak-free hotspot targeting + self-isolation shatter citywide caps",
        (
            "Can policymakers exploit this extreme superspreader skew without cheating using epidemic outputs? Yes! "
            "We ranked all 3,374 POIs strictly from baseline mobility and floor area alone (sum of w*(w-1)/area, zero epidemic leakage). "
            "Capping just the top 1% structural-risk venues (33 POIs; 99% of city venues untouched; 10.7% dwell loss) cuts infections −71.2% (318 cases), beating a citywide 50% cap. "
            "Closing only the 24 schools (7.0% dwell loss) matches a 35%-cut citywide lockdown (370 vs 378). "
            "On the non-mobility side, 50% masking achieves −65.0% at 0% mobility loss, and 50% symptomatic self-isolation cuts −47.7% at 0.09% mobility loss. "
            "Combining Top-1% Cap + 50% Self-Isolation achieves −80.3% (218 cases) at 10.8% dwell loss; Top-5% Cap + 50% Self-Isolation achieves −83.1% (187 cases) at 21.3% loss — matching a 61% citywide lockdown at one-third the mobility cost."
        ),
        "Policy efficiency comparison on Zone 74 (day 30, n = 30 paired seeds) · ranking uses zero epidemic data leakage",
    )
    d.picture_fit(s, "fig09_targeted_efficiency.png")
    d.footer_note(s, "Structural top-1% (33 POIs) carries 54.6% of theoretical Wells–Riley crowding risk; top-5% (168 POIs) carries 71.1%.")

    # 13. Fig 10: Fractional Dwell Ablation
    s = d.slide(
        "Simulator update (PR #30): fractional dwell cuts risk 27% & shifts hotspots",
        (
            "We directly ablated the updated simulator's new fractional_dwell feature across 20 paired seeds on Zone 74. "
            "Panel A shows that enabling fractional_dwell cuts baseline secondary infections by −26.8% (1,476.5 → 1,081.4, lower on 20/20 seeds) while leaving the Cap > Uniform ranking completely intact (−32.2% vs −30.6% at 40% cap). "
            "Panel B reveals why this simulator update is epidemiologically vital: because pairwise Wells-Riley exposure scales quadratically with dwell fraction (f_i * f_k), "
            "short-dwell categories plunge — Restaurants −59.5%, Air Transport −59.0%, Real Estate/Retail −58.4%, Physician Offices −47.4% — while full-hour K-12 Schools drop only −11.4%. "
            "Ignoring partial-hour dwell overstates brief commercial stops and understates schools' share of POI spread (51.7% legacy vs 65.6% with MINS)."
        ),
        "Paired ablation of fractional_dwell=True vs False on Zone 74 (seeds 201–220; MINS real minutes section)",
    )
    d.picture_fit(s, "fig10_fractional_dwell_impact.png")
    d.footer_note(s, "Matches Simulation/simulator/config.py note: fractional dwell lowers facility transmission substantially; relative policy rankings remain invariant.")

    # 14. Fig 11: Ventilation & External FOI Robustness
    s = d.slide(
        "Robust across 4× ventilation and open-system outside commuters",
        (
            "Two major physical assumptions could challenge any closed-city finding: uncalibrated indoor ventilation (ventilation_coeff = 9.0) and zero outside commuter introductions. "
            "Panel A sweeps ventilation 4x from half air (vc = 4.5, baseline 3,328) to double air (vc = 18.0, baseline 440): the 40% cap beats matched lockdown at every level, and worse indoor air AMPLIFIES the cap's relative advantage from −19.8% → −30.6% → −43.9% (15/15 seeds). "
            "Panel B turns on the engine's open-system External FOI using every POI's real catchment_fj at 0.5% external prevalence: baseline explodes 10.8x to 11,736 infections (27.4% attack rate), "
            "yet Cap 40% beats Lock 40% by +1,423 infections (−34.1%, 15/15 seeds) and Cap 20% beats Lock 20% by +598 (−41.5%, 15/15 seeds)."
        ),
        "Physical and open-system stress tests on Zone 74 (n = 15 paired seeds per stress regime)",
    )
    d.picture_fit(s, "fig11_robustness_vent_extfoi.png")
    d.footer_note(s, "External FOI adds one-way background emission W_ext = n_internal · ((1 − f_j)/f_j) · P_ext at every POI; cap wins 15/15 seeds at both 40% and 20%.")

    # 15. Fig 12: Home Floor & Age-Stratified Spillover
    s = d.slide(
        "What Delineo sees beyond metapopulations: home floor & senior spillover",
        (
            "Agent-level simulation with explicit households and demographic DMP progression reveals two crucial insights Chang et al.'s metapopulation cannot report. "
            "Panel A shows the irreducible household residual floor: as venue caps cut POI spread from 469 down to 2 cases, the home-attributed share climbs from 57.5% to 98.1%, plateauing near ~114 home infections from the 50 seed households. "
            "Panel B shows real age-stratified attack rates: youth 0–17 suffer 87.5 infections per 1,000 (students 107.3/1k, 5.5x workers). "
            "Closing only the 24 schools slashes youth infections −86.3% AND indirectly cuts senior (65+) infections by −52.8% (20.6 → 9.7/1k) by blocking household introductions — and Top-5% Cap + Self-Isolation cuts 65+ infections −76.0%."
        ),
        "Room-of-infection attribution & DMP age-stratified attack rates across 42,899 residents (Zone 74, n = 30)",
    )
    d.picture_fit(s, "fig12_home_floor_and_demographics.png")
    d.footer_note(s, "30-day hospitalizations drop 46.6 → 28.7 (−38.4%) under Top-5% + Self-Iso; hospitalizations lag infection by ~14 days in DMP and are right-censored at day 30.")

    # 16. Fig 14: CBG Spatial Equity
    s = d.slide(
        "Spatial equity across 30 CBGs: fair caps cut risk everywhere",
        (
            "Zone 74 spans 30 Census Block Groups across rural Osage County (Barnsdall), suburban North Tulsa, and Washington County (Bartlesville). "
            "At baseline (colored circles), infection rates span 16.7 to 37.9 per 1,000 (p90:p10 = 1.78x). "
            "Both Native 40% Cap (teal squares) and our Top-5% Cap + 50% Self-Isolation hybrid (dark green diamonds) pull infection rates down across all 30 CBGs uniformly. "
            "By contrast, Fixed-ID 40% Cap (red X markers) leaves low-ID Osage and Rogers CBGs elevated while cutting Washington CBGs sharply — creating a 12.7x p90:p10 geographic disparity."
        ),
        "30-day attack rate per 1,000 residents across all 30 Census Block Groups (Zone 74, n = 30 seeds)",
    )
    d.picture_fit(s, "fig14_cbg_spatial_map.png")
    d.footer_note(s, "County means (per 1k, base → cap40_native → cap40_fixed): Osage 29.0 → 8.3 → 13.1 | Tulsa 25.9 → 6.6 → 6.3 | Washington 26.3 → 7.3 → 4.3.")

    # 17. Fig 13: Cross-City Replication
    s = d.slide(
        "Replicates across rural town, regional corridor, and urban Baltimore",
        (
            "Finally, does all of this hold outside Barnsdall-Tulsa? Panel A compares the cap's percentage reduction vs matched uniform lockdown across all three real geographies at 60%, 40%, and 20% caps. "
            "Every single city, at every single cap level, shows a large, statistically decisive cap advantage: −39% to −66% in Barnsdall Core (Zone 71, 20/20 seeds), −21% to −31% in Barnsdall-Tulsa (Zone 74), "
            "and −28% to −48% in dense urban Brooklyn/South Baltimore, MD (Zone 68, 111,993 residents, 13,765 POIs, winning 12/12 seeds at every level!). "
            "Panel B shows Zone 68's policy stack: capping at 60% removes just 10.9% of POI-hours yet prevents 956 more infections than matched lockdown (1,042 vs 1,998); "
            "and Top-5% Targeted Cap (403 cases at 31.9% cut) beats a citywide 55.3%-cut lockdown (425 cases)."
        ),
        "External replication across 3 Delineo platform geographies spanning 8,773 to 111,993 residents (1,626 total runs)",
    )
    d.picture_fit(s, "fig13_cross_city_replication.png")
    d.footer_note(s, "Zone 68 (Brooklyn/Baltimore, MD): 100 initial seeds, 12 paired seeds/arm; Zone 71 (Barnsdall Core): 20 seeds, 20 paired seeds/arm.")

    # 18. Synthesis, Limits & Next Steps
    s = d.slide(
        "Takeaways, limitations, and next steps for Delineo",
        (
            "To summarize: upscaling Chang et al. 2021 to three real Delineo cities confirms that peak-occupancy caps robustly beat matched uniform mobility cuts — "
            "not because of household sealing (which disappears at city scale), but through genuine temporal peak-clipping and cross-venue crowding nonlinearity. "
            "Even better, leak-free structural targeting of the top 1 to 5% densest venues paired with symptomatic self-isolation dominates every citywide cap on the Pareto frontier. "
            "Important limitations remain: Wells-Riley ventilation constants are uncalibrated physical estimates, 30-day waves are right-censored (truncating lagging hospitalizations), "
            "turned-away visitors go straight home rather than rebooking to quieter hours or alternate venues, and Zone 68 predates MINS. "
            "Next steps: regenerate Baltimore/Frederick zones with MINS, calibrate ventilation_coeff against real 2021 case time series, extend horizons to 60–90 days, and model visitor rebooking."
        ),
        "Grounded synthesis of what holds at city scale and where model assumptions remain open",
    )
    rect(s, 0.55, 1.30, 5.9, 5.25, CREAM)
    add_text(s, "What Holds & What Changed at City Scale", 0.80, 1.48, 5.4, 0.45, 19, CAP, True)
    lines(
        s, 0.80, 2.02, 5.4, 4.35,
        [
            "Chang et al. holds universally: Caps beat matched lockdown across 3 cities (8.8k–112k), 7 cap levels, 4× air, fractional dwell, and open-system FOI.",
            "Admission caveat reverses: 100% of households stay connected; fair rotation & native incumbent-first beat fixed-ID (+40.1 cases, 3× fairer CBGs).",
            "Targeting dominates: Capping just 1–5% of structurally crowded POIs + 50% self-isolation achieves −80% to −83% at 11–21% dwell cost.",
            "Fractional dwell matters: PR #30 cuts baseline −26.8% and reallocates risk away from quick retail/dining (−59%) toward schools (65.6% share).",
            "Individual-level value: Exposes the ~114-case home floor and 53%–76% indirect protection of seniors (65+).",
        ],
        size=13.8, color=BODY, spacing=9, bold_prefix=True,
    )

    rect(s, 6.80, 1.30, 5.95, 5.25, "#F2F5F7")
    add_text(s, "Limitations & Recommended Next Steps", 7.05, 1.48, 5.45, 0.45, 19, UNI, True)
    lines(
        s, 7.05, 2.02, 5.45, 4.35,
        [
            "Uncalibrated transmission: ventilation_coeff = 9.0 and Q_home = 150 are physical estimates; treat relative policy rankings, not raw attack rates, as primary.",
            "30-day window truncation: Baseline waves are still growing at day 30, right-censoring lagging DMP hospitalizations and deaths.",
            "No venue rebooking: Denied visitors return home rather than shifting hours or switching venues; rebooking should be modeled next.",
            "Zone 68 schema gap: Regenerate Baltimore & Frederick zones with the Nov 2026 MINS exporter so urban metros include fractional dwell.",
            "Upstream fix candidate: Patch disabled_poi._reroute_binary_patterns to copy loc_matrix instead of mutating shared BinaryPatterns in place.",
        ],
        size=13.8, color=BODY, spacing=9, bold_prefix=True,
    )

    # ---------------- APPENDIX SLIDES ----------------

    # 19. Appendix A: Validation Audit
    s = d.slide(
        "Validation audit, provenance, and code updates",
        (
            "Appendix slide summarizing every integrity check across all 1,626 runs. Zero silent fallbacks, 100% hourly incidence conservation, "
            "verified zero-seed controls on Zones 74 and 68, bit-exact repeatability on seed 201, SHA-256 hashes of all inputs and DMP database, "
            "and passing unit tests on both the updated local runner and the Simulation engine."
        ),
        "Every run audited automatically before analysis — 0 failures, 0 fallbacks",
        appendix=True,
    )
    add_table(
        s, 0.55, 1.32, 12.2,
        [
            ["Audit Check", "Scope / Evidence", "Result"],
            ["Engine revision & tree", f"Simulation commit {manifest['engine_git']['commit'][:12]} (PR #30 fractional dwell)", "PASS (clean tree)"],
            ["Unit tests (local + engine)", "delineo/tests/test_local.py (8/8) + Simulation core suite (38/38)", "PASS (46/46)"],
            ["DMP mode & zero fallbacks", f"dmp_mode='required', DB sha256 {manifest['dmp_db_sha256'][:12]}…", f"PASS (0 / {manifest['total_ensemble_runs']:,} runs)"],
            ["Hourly incidence conservation", "home + sum(poi) + seeds == ever_infected at every hour (1.17M hrs)", "PASS (100%)"],
            ["Zero-introduction controls", "Zone 74 & Zone 68 with 0 initial seeds, external_foi=False, 720h", "PASS (0 cases)"],
            ["Exact seed repeatability", "Zone 74 seed 201 executed twice independently", "PASS (bit-exact)"],
            ["Immutability & offline guard", "M.flags.writeable=False + socket.connect blocked in worker", "PASS (0 leaks)"],
            ["Frozen input provenance", f"z74={manifest['inputs_sha256']['zone74.bulk'][:10]} · z71={manifest['inputs_sha256']['zone71.bulk'][:10]} · z68={manifest['inputs_sha256']['zone68.bulk'][:10]}", "PASS (archived)"],
        ],
        [3.1, 6.9, 2.2],
        size=11.5, row_h=0.47,
    )

    # 20. Appendix B: Zone 74 Full Numeric Table
    s = d.slide(
        "Zone 74 complete paired contrasts (frontier & admission rules)",
        (
            "Reference numeric table of key Zone 74 paired bootstrap contrasts (20,000 resamples over simulation seeds), including both raw and dwell-weighted mobility cuts, "
            "means, paired differences, 95% bootstrap confidence intervals, percentage reductions, and seed win counts."
        ),
        "Barnsdall–Tulsa Corridor (N = 42,899, 3,374 POIs, 50 initial seeds, day-30 secondary infections)",
        appendix=True,
    )
    tbl_keys = [
        ("60% Cap vs Lock (n=30)", "z74_lock60_minus_cap60"),
        ("60% Cap vs Hourly Unif (n=30)", "z74_unif60_minus_cap60"),
        ("40% Cap vs Lock (n=30, PRIMARY)", "z74_lock40_minus_cap40"),
        ("40% Cap vs Hourly Unif (n=30, PRIMARY)", "z74_unif40_minus_cap40"),
        ("40% Hourly Rand vs Hourly Unif (n=30)", "z74_unif40_minus_cap40_hourly_random"),
        ("40% Daily Lottery vs Hourly Unif (n=30)", "z74_unif40_minus_cap40_daily_lottery"),
        ("40% Regulars vs Hourly Unif (n=30)", "z74_unif40_minus_cap40_regulars_freq"),
        ("40% Fixed-ID vs Hourly Unif (n=30)", "z74_unif40_minus_cap40_fixed_id"),
        ("20% Cap vs Lock (n=30, PRIMARY)", "z74_lock20_minus_cap20"),
        ("20% Cap vs Hourly Unif (n=30, PRIMARY)", "z74_unif20_minus_cap20"),
        ("Fractional Dwell OFF vs ON Base (n=20)", "z74_nofd_minus_fd_baseline"),
        ("Open-System Ext FOI 40% Cap vs Lock (15)", "z74_extfoi_lock40_minus_cap40"),
    ]
    rows_b = [["Contrast", "Ref Mean", "Trt Mean", "Diff (95% CI)", "% Red.", "Wins"]]
    for lbl, key in tbl_keys:
        r = paired.loc[key]
        rows_b.append([
            lbl,
            f"{r['ref_mean']:.1f}",
            f"{r['trt_mean']:.1f}",
            f"{r['mean_diff']:+.1f} ({r['ci95_low']:+.1f} to {r['ci95_high']:+.1f})",
            f"{r['pct_reduction']:+.1f}%",
            f"{int(r['trt_lower_seeds'])}/{int(r['n_pairs'])}",
        ])
    add_table(s, 0.45, 1.25, 12.43, rows_b, [3.85, 1.15, 1.15, 3.63, 1.35, 1.30], size=10.5, row_h=0.40)

    # 21. Appendix C: Four-Scale Cross-City Synthesis Table
    s = d.slide(
        "Cross-city synthesis across four scales (80 to 112k residents)",
        (
            "Side-by-side comparison spanning last week's 80-person two-hall toy world and all three real Delineo platform geographies, "
            "highlighting universal replication of both superspreader concentration and the occupancy-cap Pareto advantage."
        ),
        "Every real geography reproduces Chang et al. (2021) while revealing individual-level household floors",
        appendix=True,
    )
    add_table(
        s, 0.45, 1.35, 12.43,
        [
            ["Geography", "N / POIs", "Baseline Sec.", "Top-1% POI (Gini)", "60% Cap vs Lock", "40% Cap vs Lock", "20% Cap vs Lock", "Top-5% Cap vs Base"],
            ["Toy 2-Hall (prior wk)", "80 / 2", "46.8 (d21)", "N/A (2 halls)", "−23% (fixed)", "−35% (fixed)", "−54% fix / −15% rot", "N/A"],
            ["Barnsdall Core (Z71)", "8.8k / 692", "1,276.8", "94.4% (0.987)", "−62.1% (20/20)", "−65.8% (20/20)", "−38.7% (20/20)", "−93.7% @ 21% cut"],
            ["Barnsdall–Tulsa (Z74)", "42.9k / 3.4k", "1,103.7", "75.8% (0.960)", "−27.1% (28/30)", "−30.6% (29/30)", "−21.1% (30/30)", "−78.0% @ 21% cut"],
            ["Brooklyn / Balt. (Z68)", "112k / 13.8k", "2,817.5", "83.4% (0.985)", "−47.9% (12/12)", "−44.0% (12/12)", "−27.8% (12/12)", "−85.7% @ 32% cut"],
        ],
        [2.05, 1.35, 1.15, 1.55, 1.50, 1.50, 1.68, 1.65],
        size=10.5, row_h=0.58,
    )
    rect(s, 0.45, 4.65, 12.43, 1.95, CREAM)
    lines(
        s, 0.72, 4.82, 11.9, 1.65,
        [
            "Why Barnsdall Core (Z71) shows the largest % gap (−65.8%): Smaller boundary concentrates baseline spread into just 4 local schools (94.4% in top 1% POIs), so capping peaks crushes almost the entire epidemic.",
            "Why Urban Brooklyn/Baltimore (Z68) excels at 60% cap (−47.9% at just 10.9% cut): Urban POIs exhibit sharper noon/commute spikes than rural zones, letting a mild 60% cap clip crowding with minimal disruption.",
            "Full reproducibility: All 3 frozen .bulk files, scripts (city_scale_study.py, analyze_city_scale.py, generate_city_figures.py, build_city_scale_deck.py), CSVs, and this report live in delineo/.",
        ],
        size=13.5, color=BODY, spacing=8, bold_prefix=True,
    )

    # 22. Appendix D: Physics & Statistical Definitions
    s = d.slide(
        "Updated engine physics & statistical definitions",
        (
            "Summary of exact Wells-Riley equations with PR #30 fractional dwell, DMP state mapping, structural risk scoring without data leakage, "
            "and paired bootstrap conventions used throughout the research report and deck."
        ),
        "Reference specification matching Simulation commit 369f3c4 and docs/city-scale-upscaling-report.md",
        appendix=True,
    )
    rect(s, 0.55, 1.30, 5.9, 5.25, CREAM)
    add_text(s, "Updated Wells–Riley & Movement Physics", 0.80, 1.48, 5.4, 0.4, 18, NAVY, True)
    lines(
        s, 0.80, 1.96, 5.4, 4.45,
        [
            "Fractional Dwell (PR #30): Partial visitor with m ∈ [1..60] min has dwell fraction f = m/60 at POI j and (1 − f) at home h; dose splits additively and infection is attributed proportionally.",
            "Wells–Riley Constants: q = 20 quanta/h, p = 0.5 m³/h, Q_home = 150 m³/h, Q_j = c · clamp(area_j, 65, 70000) with default c = 9.0 (swept 4.5, 9.0, 18.0).",
            "Native Movement Interventions: Applied in order lockdown (per-trip uniform draw) → selfiso (SYMPTOMATIC bit & compliance) → capacity (incumbents stay, excess newcomers redirected home for full 60 min).",
            "Leak-Free Structural Risk Score: S_j = Σ_t w_{j,t}·max(w_{j,t}−1, 0) / clamp(area_j), computed strictly from baseline mobility & geometry with zero epidemic data.",
        ],
        size=13.2, color=BODY, spacing=9, bold_prefix=True,
    )

    rect(s, 6.80, 1.30, 5.95, 5.25, "#F2F5F7")
    add_text(s, "Statistical & Epidemiological Definitions", 7.05, 1.48, 5.45, 0.4, 18, NAVY, True)
    lines(
        s, 7.05, 1.96, 5.45, 4.45,
        [
            "Experimental Replicate: One independent simulation seed (random_seed 201–230 in Z74, 201–220 in Z71, 201–212 in Z68). Residents and hourly frames are never treated as independent replicates.",
            "Primary Outcome: Cumulative secondary infections by day 30 (ever_infected − initial_seeds), decomposed exactly into home-attributed and POI-attributed counts.",
            "Uncertainty Quantification: 95% confidence intervals from 20,000 paired bootstrap resamples over seed pairs; curve bands depict 2.5–97.5% individual-run quantiles (stochastic variability).",
            "DMP State Tracking: Ever-symptomatic, ever-hospitalized, and ever-removed accumulated hourly from true engine pstate (artifact-free; avoids 1-hour snapshot state-3 quirk).",
        ],
        size=13.2, color=BODY, spacing=9, bold_prefix=True,
    )

    d.save()
    print(f"Built {OUT} ({d.n} slides) and {NOTES_MD}", flush=True)


if __name__ == "__main__":
    main()
