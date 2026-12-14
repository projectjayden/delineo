"""Build the 15-minute Final Capstone Presentation organized strictly by the 8 rubric sections.

Required rubric sections covered in exact order across 16 figure-first slides (15:00 total):
  Slide 1:      Title
  Slide 2:      1. Introduction & Project Objectives
  Slide 3:      2. Technical Approach & Methodology (cap06_technical_pipeline.png)
  Slide 4:      3. Accomplishments & Deliverables (cap01_semester_arc.png)
  Slides 5–12:  4. Results & Evaluation (8 high-impact figure slides spanning toy world ->
                   real city Pareto -> admission reversal -> superspreaders -> 4 DMP viruses &
                   co-circulation -> 5 literature interventions -> zero-cost levers -> 5 U.S. cities)
  Slide 13:     5. Demonstration (cap07_demo_showcase.png + runnable scripts/live_demo.py)
  Slide 14:     6. Integration with Delineo
  Slide 15:     7. Challenges & Lessons Learned
  Slide 16:     8. Next Steps & Future Archive

Writes:
  docs/Delineo-Final-Capstone.pptx
  docs/Delineo-Final-Capstone-notes.md
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "Delineo-Final-Capstone.pptx"
NOTES_MD = ROOT / "docs" / "Delineo-Final-Capstone-notes.md"

NAVY = "#1B3A4B"
INK = "#243038"
SLATE = "#6E7B85"
CAP = "#1F6F8B"
UNI = "#C65B4A"
SAGE = "#8FB8B0"
GREEN = "#1E7145"
PURPLE = "#5B5F97"
TITLE_C = "#3F4B52"
BODY = "#3A4248"
CREAM = "#F7F5F0"
ICE = "#F2F5F7"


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


def lines(slide, x, y, w, h, items, size=14.0, color=BODY, spacing=8, bold_prefix=True):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    f = box.text_frame
    f.word_wrap = True
    for i, item in enumerate(items):
        p = f.paragraphs[0] if i == 0 else f.add_paragraph()
        p.space_after = Pt(spacing)
        if bold_prefix and ":" in item:
            pre, rest = item.split(":", 1)
            r1 = p.add_run(); r1.text = pre + ":"
            r1.font.size = Pt(size); r1.font.color.rgb = rgb(NAVY); r1.font.bold = True; r1.font.name = "Calibri"
            r2 = p.add_run(); r2.text = rest
            r2.font.size = Pt(size); r2.font.color.rgb = rgb(color); r2.font.name = "Calibri"
        else:
            r = p.add_run(); r.text = item
            r.font.size = Pt(size); r.font.color.rgb = rgb(color); r.font.name = "Calibri"
    return box


def rect(slide, x, y, w, h, fill):
    s = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid()
    s.fill.fore_color.rgb = rgb(fill)
    s.line.fill.background()
    return s


class Deck:
    def __init__(self):
        self.prs = Presentation()
        self.prs.slide_width = Inches(13.333)
        self.prs.slide_height = Inches(7.5)
        self.prs.core_properties.title = "Delineo Final Capstone: Upscaling Mobility-Driven Epidemic Policy"
        self.n = 0
        self.record: list[tuple[int, str, str, str, str]] = []

    def slide(self, title: str, pacing: str, notes: str, section: str = "", subtitle: str = ""):
        s = self.prs.slides.add_slide(self.prs.slide_layouts[6])
        self.n += 1
        bg = s.background.fill
        bg.solid()
        bg.fore_color.rgb = rgb("#FFFFFF")
        rect(s, 0, 0, 0.16, 7.5, SAGE)
        add_text(s, str(self.n), 11.8, 7.08, 1.2, 0.3, 11.5, SLATE, align=PP_ALIGN.RIGHT)
        if section:
            add_text(s, section.upper(), 0.55, 0.14, 10.5, 0.26, 10.5, CAP, bold=True)
        if title:
            add_text(s, title, 0.55, 0.34 if section else 0.22, 12.3, 0.56, 27.5, TITLE_C, bold=True)
        if subtitle:
            add_text(s, subtitle, 0.55, 0.90 if section else 0.80, 12.3, 0.30, 13.5, SLATE)
        s.notes_slide.notes_text_frame.text = f"[{pacing}] ({section or 'Title'}) {notes}"
        self.record.append((self.n, section or "Title", title or "Title", pacing, notes))
        return s

    def picture_fit(self, s, img_path: Path, left: float = 0.42, top: float = 1.24, max_w: float = 12.48, max_h: float = 5.42):
        assert img_path.is_file(), f"Missing figure: {img_path}"
        with Image.open(img_path) as im:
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
        s.shapes.add_picture(str(img_path), Inches(x), Inches(y), Inches(w), Inches(h))

    def footer(self, s, text: str):
        add_text(s, text, 0.55, 6.76, 11.4, 0.34, 12, SLATE)

    def save(self):
        self.prs.save(OUT)
        md = [
            "# Speaker Notes & 15-Minute Pacing Guide: Delineo Final Capstone\n",
            "Deck: `docs/Delineo-Final-Capstone.pptx` · Target time: **15:00** · Organized across all 8 required presentation sections.\n",
        ]
        for num, sec, title, pacing, notes in self.record:
            md.append(f"## Slide {num} · {sec} ({pacing}): {title}\n\n{notes}\n")
        NOTES_MD.write_text("\n".join(md), encoding="utf-8")


def main():
    F_CAP = ROOT / "results" / "capstone" / "figures"
    F_CITY = ROOT / "results" / "city-scale" / "figures"
    F_TOY = ROOT / "results" / "cap-deep" / "figures"

    d = Deck()

    # =========================================================================
    # SLIDE 1 — TITLE
    # =========================================================================
    s = d.slide(
        "", "0:00–0:30",
        "Hi everyone — we are Jayden Zhang and Xuanyi Wang from the Delineo Use Cases team. Over this semester, we tested whether landmark mobility-driven epidemic policies from Chang et al. (Nature 2021) and subsequent literature hold inside Delineo's individual-level simulator — scaling from 80 invented adults all the way to 5 real U.S. cities, 4 viruses, and ~3,880 validated local runs.",
    )
    rect(s, 0.16, 0, 13.17, 7.5, CREAM)
    add_text(s, "DELINEO · USE CASES TEAM · FINAL SEMESTER CAPSTONE", 0.8, 1.05, 11.5, 0.4, 15, CAP, True)
    add_text(s, "Does Chang et al. (2021) hold w/ Delineo?", 0.8, 1.65, 11.8, 0.95, 44, TITLE_C, True)
    add_text(
        s,
        "From 80 synthetic adults to 5 real U.S. cities, 4 DMP viruses,\nand zero-disruption literature interventions on the updated Delineo engine",
        0.8, 2.82, 11.5, 1.1, 21, BODY,
    )
    add_text(s, "Jayden Zhang, Xuanyi Wang", 0.8, 4.35, 11.5, 0.5, 22, NAVY, True)
    add_text(
        s,
        "~3,880+ validated local runs · 5 U.S. cities across 4 states · 4 official DMP viruses · 0 fallback timelines",
        0.8, 5.05, 11.5, 0.45, 15, SLATE,
    )

    # =========================================================================
    # SLIDE 2 — 1. INTRODUCTION & PROJECT OBJECTIVES
    # =========================================================================
    s = d.slide(
        "Motivation, semester goals, and anticipated deliverables",
        "0:30–1:25",
        "Why this project? Chang et al. (Nature 2021) famously showed that capping crowded venues beats uniform cuts — but they used a metapopulation model that drops denied visits and ignores individual households and disease clocks. Our semester had three core goals: first, build a reproducible local workflow to stress-test Chang et al. with Delineo's individual agents and DMP timelines; second, upscale from a controlled toy world into real Delineo platform cities using the updated fractional-dwell engine; third, expand to multiple viruses and literature-proposed interventions, delivering validated reports, figures, reusable code, and upstream engine feedback.",
        section="1. Introduction & Project Objectives",
    )
    cards = [
        ("Motivation", CAP, CREAM, [
            "The Literature Benchmark: Chang et al. (Nature 2021) modeled 98M people as aggregate CBG counts — no individual homes, admission rules, or multi-day DMP clocks.",
            "The Delineo Advantage: Individual agents, explicit households (Q=150), Wells–Riley area ventilation, partial-hour dwell, and demographic DMP timelines.",
            "Core Question: Do mobility-cap findings survive real individual-level dynamics — and what better levers emerge?",
        ]),
        ("Semester Objectives", NAVY, ICE, [
            "1. Local Reproducibility: Move beyond one-off web UI runs to an offline, seeded, audited ensemble harness.",
            "2. Controlled → City Scale: Diagnose mechanisms in a 2-hall toy world, then upscale 1,400× to real platform cities.",
            "3. Multi-Virus & New Levers: Stress-test 4 official DMP pathogens, co-circulation, and 5 literature interventions.",
        ]),
        ("Anticipated Deliverables", GREEN, CREAM, [
            "Offline Pipeline: Validated local runner (delineo_local.py) & city-scale study scripts with unit tests.",
            "Research Artifacts: Full quantitative reports, bootstrap tables, 20+ publication figures, and capstone deck.",
            "Platform Feedback: Concrete upstream bug catches, schema audits, and a clean GitHub-ready repository.",
        ]),
    ]
    for idx, (hdr, col, bg, items) in enumerate(cards):
        x = 0.50 + idx * 4.22
        rect(s, x, 1.25, 3.96, 5.35, bg)
        rect(s, x, 1.25, 3.96, 0.56, col)
        add_text(s, hdr, x + 0.16, 1.35, 3.65, 0.38, 17.5, "#FFFFFF", True)
        lines(s, x + 0.16, 1.98, 3.64, 4.45, items, size=13.5, spacing=11)
    d.footer(s, "Scope: Relative policy comparisons on uncalibrated Wells–Riley physics — rigorous mechanistic evaluation, not calibrated case forecasts.")

    # =========================================================================
    # SLIDE 3 — 2. TECHNICAL APPROACH & METHODOLOGY
    # =========================================================================
    s = d.slide(
        "Website-free pipeline, updated SoA physics, and paired statistical rigor",
        "1:25–2:30",
        "Here is our technical architecture. Step 1: We fetch frozen DLNOPAT1 binary city exports from the Delineo API (and reconstructed physical building areas from GeoJSON footprints for older Des Moines and Havre exports), locking inputs with SHA-256 hashes and read-only arrays. Step 2: Everything runs offline on the updated Simulation engine (commit 369f3c4) with PR #30 fractional dwell, area-aware Wells-Riley ventilation, and native SoA movement interventions — running a 43,000-person 30-day city in just 1.3 seconds. Step 3: We enforce dmp_mode='required' with zero fallbacks across 4 official DMP pathogens and rank superspreader POIs strictly from baseline geometry and mobility (zero data leakage). Step 4: Every run audits hourly incidence conservation (home + POI + seeds == ever_infected), zero-seed controls, and 20,000-resample paired bootstrap CIs.",
        section="2. Technical Approach & Methodology",
    )
    d.picture_fit(s, F_CAP / "cap06_technical_pipeline.png", top=1.28, max_h=5.30)
    d.footer(s, "Key design decision: paired simulation seeds + exact mobility-matched controls (both 24h trip lockdown and frame-matched hourly uniform).")

    # =========================================================================
    # SLIDE 4 — 3. ACCOMPLISHMENTS & DELIVERABLES
    # =========================================================================
    s = d.slide(
        "Semester accomplishments: ~3,880 validated runs across 4 escalating stages",
        "2:30–3:20",
        "Mapping our accomplishments back to our original goals: Stage 1 moved from Barnsdall website runs to a validated local runner and our first 56-run usage study. Stage 2 ran 1,191 toy-world runs — testing 9 open questions from Chang et al., fixing the 4-hour fallback clock to real Delta DMP timelines, and uncovering the fixed-ID household-sealing trap. Stage 3 upscaled 1,400x into 3 real cities (1,626 runs) on the updated fractional-dwell engine and saw the fixed-ID caveat completely reverse. Stage 4 added 1,010 new runs spanning 4 official DMP viruses, simultaneous Delta+Omicron co-circulation, 5 landmark literature interventions, and 5 U.S. cities across 4 states — all documented in clean reports and a GitHub-ready repo.",
        section="3. Accomplishments & Deliverables",
    )
    d.picture_fit(s, F_CAP / "cap01_semester_arc.png", top=1.32, max_h=5.25)
    d.footer(s, "Deliverables: 3 research reports · 21 publication figures · 46/46 unit tests passing · 2 upstream engine bug catches · clean GitHub repo.")

    # =========================================================================
    # SLIDES 5–12 — 4. RESULTS & EVALUATION
    # =========================================================================

    # Slide 5 — Toy-World Baseline & Caveat
    s = d.slide(
        "Toy world (N=80): fixed-ID caps accidentally sealed 80% of homes",
        "3:20–4:15",
        "Turning to Results and Evaluation. First, why our controlled toy world mattered: after fixing the engine's 4-hour fallback clock to real 5-day-latent Delta DMP State Machine 59, a 20% cap beat uniform cuts by 14.1 infections under fixed lowest-ID admission. But building the exact household-to-hall connectivity graph exposed the trap: fixed-ID let only 2 of 10 households ever enter the hall, capping the outbreak at 14 cases by construction. Under fair rotation, the lead shrank from 14.1 to 3.8 — motivating our real-city upscale.",
        section="4. Results & Evaluation · Toy-World Audit",
    )
    d.picture_fit(s, F_TOY / "connectivity.png", top=1.28, max_h=5.28)
    d.footer(s, "964 validated 42-day runs (Delta SM 59 required, 0 fallbacks): Fixed-ID lead = +14.1 (ceiling 14) vs Equal Rotation lead = +3.8.")

    # Slide 6 — City-Scale Pareto Frontier
    s = d.slide(
        "Real city (Zone 74, N=42,899): caps beat uniform cuts at every level",
        "4:15–5:20",
        "Scaling 536x into the real Barnsdall-Tulsa Corridor (42,899 residents, 3,374 POIs, MINS fractional dwell, n=30 paired seeds) gives a decisive answer: the blue occupancy-cap curve sits strictly below both red trip lockdown and dashed orange frame-matched hourly uniform thinning at EVERY mobility level. At 40% cap (34.9% cut), caps beat lockdown by −30.6% (262.6 vs 378.2, 29/30 seeds) and hourly uniform by −14.4% (306.8, 23/30 seeds). Below 20% cap, all curves flatten onto an irreducible ~114-case household floor (92–98% home share), while targeted and hybrid policies punch far below the entire citywide frontier.",
        section="4. Results & Evaluation · City-Scale Pareto Frontier",
    )
    d.picture_fit(s, F_CITY / "fig02_pareto_frontier.png")
    d.footer(s, "Decomposed mechanism at 40% cap: 62% of the +115.7 gain vs lockdown is temporal peak-clipping; 38% (+44.2) is pure spatial crowding O(n²/A).")

    # Slide 7 — Scale-Up Reversal
    s = d.slide(
        "The scale-up reversal: fair rotation beats fixed-ID in a real city",
        "5:20–6:20",
        "Retesting 'Who keeps the visit?' on 3,374 real venues flipped last week's conclusion on its head. Remember: further right on the x-axis means fewer cap infections (bigger cap win). In 2 halls (left), fixed-ID looked best by locking 80% of homes out. In Zone 74 (right), 100% of residents and households stay connected across all 5 admission rules! Fair hourly rotation (+54.2 vs hourly uniform, +125.7 vs lockdown) becomes the BEST rule, all four realistic rules converge within 5%, and fixed-ID becomes the WORST (+40.1 more cases than rotation) because CBG-ordered IDs cluster Osage County residents together, creating a 12.7x geographic disparity.",
        section="4. Results & Evaluation · Admission-Rule Reversal",
    )
    d.picture_fit(s, F_CITY / "fig05_admission_reversal.png")
    d.footer(s, "Dwell Gini: 0.096 (hourly random) vs 0.325 (fixed-ID 40% cap) · Osage rate jumps +58% (8.3 → 13.1/1k) under fixed-ID.")

    # Slide 8 — Superspreaders & Fractional Dwell
    s = d.slide(
        "Top 1% of venues drive 76%–94% of POI spread (K–12 schools = 65%)",
        "6:20–7:20",
        "Superspreader skew in real Delineo cities is even steeper than Chang et al.'s Chicago benchmark (top 10% = 85%): just the TOP 1% of POIs drive 76% of POI infections in Zone 74 (33 POIs), 83% in urban Brooklyn/Baltimore (137 POIs), and 94% in Barnsdall Core (6 POIs). K–12 schools alone account for ~65% of POI spread in both Oklahoma and Baltimore because of high occupancy, modest floor area, and 56.7-minute hourly dwell. Enabling PR #30 fractional dwell cuts baseline −26.8% overall and slashes short-dwell restaurants/retail −59% while barely touching full-hour schools (−11%).",
        section="4. Results & Evaluation · Superspreaders & Fractional Dwell",
    )
    d.picture_fit(s, F_CITY / "fig07_lorenz_superspreaders.png")
    d.footer(s, "Robustness verified: Cap 40% beats Lock 40% across 4× ventilation (−44% to −20%) and open-system External FOI (−34%, 15/15 seeds).")

    # Slide 9 — Multi-Virus & Simultaneous Co-Circulation
    s = d.slide(
        "4 official DMP viruses & co-circulation: self-iso selects for Omicron; caps crush both",
        "7:20–8:35",
        "This week we tested 4 distinct official DMP pathogens on Zone 74 (Panel A): Delta, fast/stealthy Omicron (3.3d latent, 45% asymptomatic — growing +66% faster at baseline), COVID Default, and age-stratified Measles (10d latent + 4d presymptomatic shedding). Occupancy caps beat uniform lockdown for ALL FOUR viruses, while symptom-based self-isolation weakens as stealth/presymptomatic shedding grows. Even better, Panel B runs Delta and Omicron SIMULTANEOUSLY in Zone 71: 50% self-isolation slashes Delta −61% while leaving Omicron completely untouched (jumping Omicron's share from 53% → 75%!), whereas a 40% occupancy cap crushes BOTH variants by −88% with zero co-infections.",
        section="4. Results & Evaluation · Multi-Virus & Co-Circulation",
    )
    d.picture_fit(s, F_CAP / "cap02_multi_virus_and_cocirc.png")
    d.footer(s, "Measles runs used our in-process mapping fix (Exposed → INFECTED, Infectious_Presymptomatic → INFECTIOUS) with 0 DMP fallbacks.")

    # Slide 10 — 5 Literature Interventions & Bubar Science Vaccine Trade-off
    s = d.slide(
        "5 landmark literature interventions: replicating Science's vaccine trade-off",
        "8:35–9:40",
        "We next implemented five landmark interventions from Science, Nature, PNAS, Nature Communications, and Nature Human Behaviour on Zone 74 (n=20 paired seeds). Panel A maps all five onto our mobility-infection frontier: Alternating A/B household cohorts (Meidan et al. 2021) beat matched 50% random caps by −22%, and Adaptive threshold-triggered Cap 40 (Morris et al. 2021) achieves −71% while cutting restricted days by a third. Panel B cleanly replicates Bubar et al. (Science 2021) with a 20% vaccine supply (8,580 doses): vaccinating students and crowded-hub visitors slashes total city cases −64% (and cuts senior infections via herd immunity), whereas vaccinating seniors 65+ first slashes senior hospitalizations −66% (3.6 vs 10.7, 20/20 seeds).",
        section="4. Results & Evaluation · Literature Interventions",
    )
    d.picture_fit(s, F_CAP / "cap03_literature_interventions.png")
    d.footer(s, "Individual-level Delineo + DMP captures both transmission-blocking herd immunity AND clinical severity shifts (SM 59 → SM 54).")

    # Slide 11 — Zero/Near-Zero Disruption Winners
    s = d.slide(
        "Zero/near-zero disruption breakthroughs: household quarantine & HEPA",
        "9:40–10:35",
        "Two literature levers outperformed every citywide mobility restriction we tested all semester. Panel A (Aleta et al., Nature Human Behaviour 2020): quarantining the ENTIRE household when one member turns symptomatic doubles individual self-isolation — cutting baseline infections −71% at 50% compliance and −83% at 80% compliance (180 cases) at just 0.19% citywide mobility loss, matching a 61%-cut lockdown at 300x less disruption! Panel B (Bazant & Bush, PNAS 2021): upgrading indoor air 3x via HEPA at ONLY the 24 schools cuts city spread −51%, and at the top 5% POIs cuts spread −63% in Oklahoma and −62% in Des Moines with ZERO venues closed.",
        section="4. Results & Evaluation · Highest-Efficiency Levers",
    )
    d.picture_fit(s, F_CAP / "cap05_quarantine_and_hepa.png")
    d.footer(s, "Also cuts indirect spillover to seniors 65+: closing/capping top-5% hotspots + self-iso slashes 65+ infections by −76%.")

    # Slide 12 — Five-City Cross-State Replication
    s = d.slide(
        "Universal replication across 5 real U.S. cities in 4 states",
        "10:35–11:30",
        "Finally, we added Des Moines, IA (17.9k) and Havre, MT (6.9k) to Barnsdall Core (8.8k), Barnsdall-Tulsa (42.9k), and Brooklyn/Baltimore, MD (112k) — spanning 5 cities, 4 states, and baseline attack rates from 2.5% to 99.7% saturation. Occupancy caps beat matched uniform lockdown in 5 out of 5 cities (Panel A), even breaking Havre's extreme saturation wall wide open at 20% cap (−57%, +2,783 fewer cases). And leak-free Top-5% structural targeting cuts spread 73% to 94% across four cities while keeping 95% of venues open (Panel B).",
        section="4. Results & Evaluation · Five-City Validation",
    )
    d.picture_fit(s, F_CAP / "cap04_five_cities_synthesis.png")
    d.footer(s, "5/5 cities validated with 0 fallback timelines: Havre MT · Barnsdall Core OK · Des Moines IA · Barnsdall–Tulsa OK · Brooklyn/Baltimore MD.")

    # =========================================================================
    # SLIDE 13 — 5. DEMONSTRATION
    # =========================================================================
    s = d.slide(
        "Live demo: 3 full 43,000-person city runs in 5.7 seconds locally",
        "11:30–12:30",
        "Now for a quick demonstration of our local toolset. By running scripts/live_demo.py offline against the frozen Zone 74 binary export (42,899 residents, 3,374 POIs, 720 hours), we execute three full 30-day simulations back-to-back in 5.7 seconds total: Baseline (1.30s → 1,000 cases), Native 40% Cap (2.88s → 267 cases, −73%), and Targeted 3x HEPA at the top 5% venues (1.06s → 402 cases, −60% at 0.0% mobility loss), verifying fractional dwell active, zero DMP fallbacks, and 100% hourly incidence conservation live. [Optional: run `cd delineo && .venv/bin/python scripts/live_demo.py` live in terminal!]",
        section="5. Demonstration",
    )
    d.picture_fit(s, F_CAP / "cap07_demo_showcase.png", top=1.28, max_h=5.32)
    d.footer(s, "Rehearsed 1-liner: `cd delineo && .venv/bin/python scripts/live_demo.py` · runs completely offline in <6 seconds on a laptop.")

    # =========================================================================
    # SLIDE 14 — 6. INTEGRATION WITH DELINEO
    # =========================================================================
    s = d.slide(
        "How our work strengthens the broader Delineo platform",
        "12:30–13:20",
        "How does this integrate back into the broader Delineo project? Four concrete platform contributions. First, we provide a flagship end-to-end validation use case proving Delineo reproduces and extends Nature/Science mobility findings at 112k-person scale. Second, our auditing caught three concrete upstream engine bugs/quirks to hand directly to the Simulation team: disabled_poi.py mutating BinaryPatterns.loc_matrix in place, config.py omitting Measles's Exposed and Infectious_Presymptomatic states, and the 1-hour state-3 snapshot artifact. Third, we stress-tested PR #30 fractional dwell and PR #29 native SoA movement interventions at city scale. Fourth, we leave a tested offline runner (delineo_local.py, updated for fractional_dwell) plus a legacy-JSON-to-DLNOPAT1 area transcoder for future teams.",
        section="6. Integration with Delineo",
    )
    quads = [
        (0.50, 1.28, CAP, CREAM, "1. Flagship Policy Use-Case Proof", [
            "Demonstrates what Delineo adds over metapopulation models: admission rules, household floors, senior spillover, and multi-virus co-circulation.",
            "Ready-to-cite benchmark across 5 platform cities (OK, MD, IA, MT) and 4 official DMP pathogens.",
        ]),
        (6.80, 1.28, UNI, ICE, "2. Concrete Upstream Engine Bug Catches", [
            "disabled_poi.py (L100): _reroute_binary_patterns mutates shared BinaryPatterns.loc_matrix in place across runs.",
            "config.py state_mapping: Missing Measles 'Exposed' & 'Infectious_Presymptomatic' silently drops 14 days of natural history.",
            "Snapshot quirk: 1-hour state-3 artifact on infection timestep documented & stripped cleanly.",
        ]),
        (0.50, 4.10, GREEN, ICE, "3. Stress-Testing New Engine Features", [
            "First city-scale ablation of PR #30 fractional dwell (MINS): quantified −26.8% baseline shift and −59% retail/dining drop.",
            "Validated PR #29 native SoA capacity/lockdown/selfiso and PR #24 demographic DMP matching with 0 fallbacks.",
        ]),
        (6.80, 4.10, NAVY, CREAM, "4. Reusable Local Research Tooling", [
            "Updated delineo_local.py + test_local.py (8/8 tests) for fractional_dwell & per-frame minutes validation.",
            "Added GeoJSON footprint-area extractor + binary transcoder so older platform cities (Des Moines, Havre) run in <1s.",
        ]),
    ]
    for x, y, col, bg, hdr, items in quads:
        rect(s, x, y, 6.02, 2.55, bg)
        rect(s, x, y, 6.02, 0.46, col)
        add_text(s, hdr, x + 0.16, y + 0.08, 5.7, 0.32, 15.5, "#FFFFFF", True)
        lines(s, x + 0.16, y + 0.56, 5.7, 1.90, items, size=12.8, spacing=6)

    # =========================================================================
    # SLIDE 15 — 7. CHALLENGES & LESSONS LEARNED
    # =========================================================================
    s = d.slide(
        "Key challenges, limitations, and lessons learned",
        "13:20–14:10",
        "We hit real modeling and engineering traps — and each one taught a lasting lesson. On the technical side: silently falling back to a 4-hour disease clock distorted early timing studies until we mandated dmp_mode='required'; toy-world fixed-ID sealing fooled us until we tested real cities; in-place matrix mutation in disabled_poi.py and missing Measles states in config.py only surfaced because we audited every run's outputs automatically. On the limitations side, we remain transparent: Wells-Riley ventilation (vc=9.0, Q_home=150) is an uncalibrated physical estimate, 30-day windows right-censor lagging hospitalizations, denied visitors go straight home instead of rebooking to another venue, and older cities like Brooklyn/Des Moines predate MINS.",
        section="7. Challenges & Lessons Learned",
    )
    rect(s, 0.50, 1.28, 6.00, 5.32, CREAM)
    rect(s, 0.50, 1.28, 6.00, 0.50, NAVY)
    add_text(s, "Challenges Overcome & Lessons Learned", 0.68, 1.37, 5.65, 0.34, 16.5, "#FFFFFF", True)
    lines(
        s, 0.68, 1.94, 5.65, 4.55,
        [
            "Never trust silent defaults: Always enforce dmp_mode='required' and check timeline_source_counts == 0 fallbacks.",
            "Scale changes conclusions: Toy-world artifacts (80% home sealing) can completely reverse in real 3,374-POI cities.",
            "Audit raw outputs every time: Automated conservation and redirect checks caught both disabled_poi mutation and Measles state drops.",
            "Legacy zone heterogeneity: Older platform exports lacked binary encoding, area scalars, and MINS — requiring polygon-area extraction.",
            "Memory & speed discipline: Streaming AuditRunner + DLNOPAT1 binary cut city runtimes from minutes to ~1.3s under 2.5 GiB RAM.",
        ],
        size=13.5, spacing=9,
    )

    rect(s, 6.80, 1.28, 6.02, 5.32, ICE)
    rect(s, 6.80, 1.28, 6.02, 0.50, UNI)
    add_text(s, "Honest Limitations & Model Scope", 6.98, 1.37, 5.65, 0.34, 16.5, "#FFFFFF", True)
    lines(
        s, 6.98, 1.94, 5.65, 4.55,
        [
            "Uncalibrated transmission: vc=9.0 and Q_home=150 are physical estimates — trust relative policy rankings, not raw case forecasts.",
            "30-day right-censoring: Baseline waves are still accelerating at day 30, truncating lagging DMP hospitalizations and deaths (~14–28d lag).",
            "No visitor rebooking: Turned-away visitors always return home rather than shifting hours or choosing a quieter alternate venue.",
            "Pre-MINS older zones: Brooklyn/Baltimore, Des Moines, and Havre predate MINS fractional dwell (verified ranking invariance in Zone 74).",
            "Multi-variant engine path: Co-circulation uses the slower legacy event queue (~4s/run) without fractional dwell support yet.",
        ],
        size=13.5, spacing=9,
    )

    # =========================================================================
    # SLIDE 16 — 8. NEXT STEPS & WHERE WORK IS SAVED
    # =========================================================================
    s = d.slide(
        "Where our work lives & roadmap for continuing teams",
        "14:10–15:00",
        "To wrap up with where everything is saved and how the next team can build on it immediately. Left: the entire cleaned repository lives in delineo/ ready to push to GitHub — zero lock files or huge blobs, 8/8 passing unit tests, an updated README, all 3 research reports, 21 figures, reproducible scripts, and the 6-second live demo. Right: four high-leverage next steps — submit two small upstream PRs to Simulation for Measles state mapping and disabled_poi copy safety; regenerate Baltimore and Frederick with the Nov 2026 MINS exporter; calibrate ventilation_coeff to 2021 reported case series and extend runs to 60–90 days; and port multi-variant co-circulation + visitor rebooking into the fast SoA engine. Thank you!",
        section="8. Next Steps & Archive",
    )
    rect(s, 0.50, 1.28, 6.00, 5.32, CREAM)
    rect(s, 0.50, 1.28, 6.00, 0.50, GREEN)
    add_text(s, "Saved & GitHub-Ready Archive (delineo/)", 0.68, 1.37, 5.65, 0.34, 16.5, "#FFFFFF", True)
    lines(
        s, 0.68, 1.94, 5.65, 4.55,
        [
            "Final Presentation & Notes: docs/Delineo-Final-Capstone.pptx + Delineo-Final-Capstone-notes.md.",
            "Research Reports: docs/capstone-final-report.md, docs/city-scale-upscaling-report.md, docs/cap-deep-dive-methods.md.",
            "Reproducible Scripts: scripts/city_scale_study.py, capstone_study.py, analyze_*.py, generate_*_figures.py, live_demo.py.",
            "Validated Results & Figures: results/city-scale/ & results/capstone/ (CSVs, SHA-256 manifests, 21 figures).",
            "Repo Hygiene Verified: Cleaned .gitignore, removed lock/.DS_Store files, updated README.md, 0 files >25 MB, 8/8 unit tests passing.",
        ],
        size=13.5, spacing=9,
    )

    rect(s, 6.80, 1.28, 6.02, 5.32, ICE)
    rect(s, 6.80, 1.28, 6.02, 0.50, CAP)
    add_text(s, "Recommended Next Steps for Future Teams", 6.98, 1.37, 5.65, 0.34, 16.5, "#FFFFFF", True)
    lines(
        s, 6.98, 1.94, 5.65, 4.55,
        [
            "1. Upstream Engine PRs: Add Exposed & Infectious_Presymptomatic to config.py; copy loc_matrix in disabled_poi.py.",
            "2. Regenerate Urban Metros with MINS: Re-export Baltimore (Z73), Frederick (Z72), and Des Moines with partial-hour dwell.",
            "3. Empirical Calibration & 90-Day Runs: Fit ventilation_coeff to real 2021 case time series & extend horizon for uncensored hospitalizations.",
            "4. Behavioral Rebooking & Native HH Quarantine: Model denied visitors shifting hours/venues, and promote whole-household quarantine into membership.py.",
            "5. Fast SoA Multi-Variant Engine: Port co-circulation into _vectorized_transmission so Delta/Omicron races run at 100k+ city scale with MINS.",
        ],
        size=13.5, spacing=9,
    )

    d.save()
    print(f"Built {OUT} ({d.n} slides) and {NOTES_MD}", flush=True)


if __name__ == "__main__":
    main()
