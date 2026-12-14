# Speaker Notes & 15-Minute Pacing Guide: Delineo Final Capstone

Deck: `docs/Delineo-Final-Capstone.pptx` · Target time: **15:00** · Organized across all 8 required presentation sections.

## Slide 1 · Title (0:00–0:30): Title

Hi everyone — we are Jayden Zhang and Xuanyi Wang from the Delineo Use Cases team. Over this semester, we tested whether landmark mobility-driven epidemic policies from Chang et al. (Nature 2021) and subsequent literature hold inside Delineo's individual-level simulator — scaling from 80 invented adults all the way to 5 real U.S. cities, 4 viruses, and ~3,880 validated local runs.

## Slide 2 · 1. Introduction & Project Objectives (0:30–1:25): Motivation, semester goals, and anticipated deliverables

Why this project? Chang et al. (Nature 2021) famously showed that capping crowded venues beats uniform cuts — but they used a metapopulation model that drops denied visits and ignores individual households and disease clocks. Our semester had three core goals: first, build a reproducible local workflow to stress-test Chang et al. with Delineo's individual agents and DMP timelines; second, upscale from a controlled toy world into real Delineo platform cities using the updated fractional-dwell engine; third, expand to multiple viruses and literature-proposed interventions, delivering validated reports, figures, reusable code, and upstream engine feedback.

## Slide 3 · 2. Technical Approach & Methodology (1:25–2:30): Website-free pipeline, updated SoA physics, and paired statistical rigor

Here is our technical architecture. Step 1: We fetch frozen DLNOPAT1 binary city exports from the Delineo API (and reconstructed physical building areas from GeoJSON footprints for older Des Moines and Havre exports), locking inputs with SHA-256 hashes and read-only arrays. Step 2: Everything runs offline on the updated Simulation engine (commit 369f3c4) with PR #30 fractional dwell, area-aware Wells-Riley ventilation, and native SoA movement interventions — running a 43,000-person 30-day city in just 1.3 seconds. Step 3: We enforce dmp_mode='required' with zero fallbacks across 4 official DMP pathogens and rank superspreader POIs strictly from baseline geometry and mobility (zero data leakage). Step 4: Every run audits hourly incidence conservation (home + POI + seeds == ever_infected), zero-seed controls, and 20,000-resample paired bootstrap CIs.

## Slide 4 · 3. Accomplishments & Deliverables (2:30–3:20): Semester accomplishments: ~3,880 validated runs across 4 escalating stages

Mapping our accomplishments back to our original goals: Stage 1 moved from Barnsdall website runs to a validated local runner and our first 56-run usage study. Stage 2 ran 1,191 toy-world runs — testing 9 open questions from Chang et al., fixing the 4-hour fallback clock to real Delta DMP timelines, and uncovering the fixed-ID household-sealing trap. Stage 3 upscaled 1,400x into 3 real cities (1,626 runs) on the updated fractional-dwell engine and saw the fixed-ID caveat completely reverse. Stage 4 added 1,010 new runs spanning 4 official DMP viruses, simultaneous Delta+Omicron co-circulation, 5 landmark literature interventions, and 5 U.S. cities across 4 states — all documented in clean reports and a GitHub-ready repo.

## Slide 5 · 4. Results & Evaluation · Toy-World Audit (3:20–4:15): Toy world (N=80): fixed-ID caps accidentally sealed 80% of homes

Turning to Results and Evaluation. First, why our controlled toy world mattered: after fixing the engine's 4-hour fallback clock to real 5-day-latent Delta DMP State Machine 59, a 20% cap beat uniform cuts by 14.1 infections under fixed lowest-ID admission. But building the exact household-to-hall connectivity graph exposed the trap: fixed-ID let only 2 of 10 households ever enter the hall, capping the outbreak at 14 cases by construction. Under fair rotation, the lead shrank from 14.1 to 3.8 — motivating our real-city upscale.

## Slide 6 · 4. Results & Evaluation · City-Scale Pareto Frontier (4:15–5:20): Real city (Zone 74, N=42,899): caps beat uniform cuts at every level

Scaling 536x into the real Barnsdall-Tulsa Corridor (42,899 residents, 3,374 POIs, MINS fractional dwell, n=30 paired seeds) gives a decisive answer: the blue occupancy-cap curve sits strictly below both red trip lockdown and dashed orange frame-matched hourly uniform thinning at EVERY mobility level. At 40% cap (34.9% cut), caps beat lockdown by −30.6% (262.6 vs 378.2, 29/30 seeds) and hourly uniform by −14.4% (306.8, 23/30 seeds). Below 20% cap, all curves flatten onto an irreducible ~114-case household floor (92–98% home share), while targeted and hybrid policies punch far below the entire citywide frontier.

## Slide 7 · 4. Results & Evaluation · Admission-Rule Reversal (5:20–6:20): The scale-up reversal: fair rotation beats fixed-ID in a real city

Retesting 'Who keeps the visit?' on 3,374 real venues flipped last week's conclusion on its head. Remember: further right on the x-axis means fewer cap infections (bigger cap win). In 2 halls (left), fixed-ID looked best by locking 80% of homes out. In Zone 74 (right), 100% of residents and households stay connected across all 5 admission rules! Fair hourly rotation (+54.2 vs hourly uniform, +125.7 vs lockdown) becomes the BEST rule, all four realistic rules converge within 5%, and fixed-ID becomes the WORST (+40.1 more cases than rotation) because CBG-ordered IDs cluster Osage County residents together, creating a 12.7x geographic disparity.

## Slide 8 · 4. Results & Evaluation · Superspreaders & Fractional Dwell (6:20–7:20): Top 1% of venues drive 76%–94% of POI spread (K–12 schools = 65%)

Superspreader skew in real Delineo cities is even steeper than Chang et al.'s Chicago benchmark (top 10% = 85%): just the TOP 1% of POIs drive 76% of POI infections in Zone 74 (33 POIs), 83% in urban Brooklyn/Baltimore (137 POIs), and 94% in Barnsdall Core (6 POIs). K–12 schools alone account for ~65% of POI spread in both Oklahoma and Baltimore because of high occupancy, modest floor area, and 56.7-minute hourly dwell. Enabling PR #30 fractional dwell cuts baseline −26.8% overall and slashes short-dwell restaurants/retail −59% while barely touching full-hour schools (−11%).

## Slide 9 · 4. Results & Evaluation · Multi-Virus & Co-Circulation (7:20–8:35): 4 official DMP viruses & co-circulation: self-iso selects for Omicron; caps crush both

This week we tested 4 distinct official DMP pathogens on Zone 74 (Panel A): Delta, fast/stealthy Omicron (3.3d latent, 45% asymptomatic — growing +66% faster at baseline), COVID Default, and age-stratified Measles (10d latent + 4d presymptomatic shedding). Occupancy caps beat uniform lockdown for ALL FOUR viruses, while symptom-based self-isolation weakens as stealth/presymptomatic shedding grows. Even better, Panel B runs Delta and Omicron SIMULTANEOUSLY in Zone 71: 50% self-isolation slashes Delta −61% while leaving Omicron completely untouched (jumping Omicron's share from 53% → 75%!), whereas a 40% occupancy cap crushes BOTH variants by −88% with zero co-infections.

## Slide 10 · 4. Results & Evaluation · Literature Interventions (8:35–9:40): 5 landmark literature interventions: replicating Science's vaccine trade-off

We next implemented five landmark interventions from Science, Nature, PNAS, Nature Communications, and Nature Human Behaviour on Zone 74 (n=20 paired seeds). Panel A maps all five onto our mobility-infection frontier: Alternating A/B household cohorts (Meidan et al. 2021) beat matched 50% random caps by −22%, and Adaptive threshold-triggered Cap 40 (Morris et al. 2021) achieves −71% while cutting restricted days by a third. Panel B cleanly replicates Bubar et al. (Science 2021) with a 20% vaccine supply (8,580 doses): vaccinating students and crowded-hub visitors slashes total city cases −64% (and cuts senior infections via herd immunity), whereas vaccinating seniors 65+ first slashes senior hospitalizations −66% (3.6 vs 10.7, 20/20 seeds).

## Slide 11 · 4. Results & Evaluation · Highest-Efficiency Levers (9:40–10:35): Zero/near-zero disruption breakthroughs: household quarantine & HEPA

Two literature levers outperformed every citywide mobility restriction we tested all semester. Panel A (Aleta et al., Nature Human Behaviour 2020): quarantining the ENTIRE household when one member turns symptomatic doubles individual self-isolation — cutting baseline infections −71% at 50% compliance and −83% at 80% compliance (180 cases) at just 0.19% citywide mobility loss, matching a 61%-cut lockdown at 300x less disruption! Panel B (Bazant & Bush, PNAS 2021): upgrading indoor air 3x via HEPA at ONLY the 24 schools cuts city spread −51%, and at the top 5% POIs cuts spread −63% in Oklahoma and −62% in Des Moines with ZERO venues closed.

## Slide 12 · 4. Results & Evaluation · Five-City Validation (10:35–11:30): Universal replication across 5 real U.S. cities in 4 states

Finally, we added Des Moines, IA (17.9k) and Havre, MT (6.9k) to Barnsdall Core (8.8k), Barnsdall-Tulsa (42.9k), and Brooklyn/Baltimore, MD (112k) — spanning 5 cities, 4 states, and baseline attack rates from 2.5% to 99.7% saturation. Occupancy caps beat matched uniform lockdown in 5 out of 5 cities (Panel A), even breaking Havre's extreme saturation wall wide open at 20% cap (−57%, +2,783 fewer cases). And leak-free Top-5% structural targeting cuts spread 73% to 94% across four cities while keeping 95% of venues open (Panel B).

## Slide 13 · 5. Demonstration (11:30–12:30): Live demo: 3 full 43,000-person city runs in 5.7 seconds locally

Now for a quick demonstration of our local toolset. By running scripts/live_demo.py offline against the frozen Zone 74 binary export (42,899 residents, 3,374 POIs, 720 hours), we execute three full 30-day simulations back-to-back in 5.7 seconds total: Baseline (1.30s → 1,000 cases), Native 40% Cap (2.88s → 267 cases, −73%), and Targeted 3x HEPA at the top 5% venues (1.06s → 402 cases, −60% at 0.0% mobility loss), verifying fractional dwell active, zero DMP fallbacks, and 100% hourly incidence conservation live. [Optional: run `cd delineo && .venv/bin/python scripts/live_demo.py` live in terminal!]

## Slide 14 · 6. Integration with Delineo (12:30–13:20): How our work strengthens the broader Delineo platform

How does this integrate back into the broader Delineo project? Four concrete platform contributions. First, we provide a flagship end-to-end validation use case proving Delineo reproduces and extends Nature/Science mobility findings at 112k-person scale. Second, our auditing caught three concrete upstream engine bugs/quirks to hand directly to the Simulation team: disabled_poi.py mutating BinaryPatterns.loc_matrix in place, config.py omitting Measles's Exposed and Infectious_Presymptomatic states, and the 1-hour state-3 snapshot artifact. Third, we stress-tested PR #30 fractional dwell and PR #29 native SoA movement interventions at city scale. Fourth, we leave a tested offline runner (delineo_local.py, updated for fractional_dwell) plus a legacy-JSON-to-DLNOPAT1 area transcoder for future teams.

## Slide 15 · 7. Challenges & Lessons Learned (13:20–14:10): Key challenges, limitations, and lessons learned

We hit real modeling and engineering traps — and each one taught a lasting lesson. On the technical side: silently falling back to a 4-hour disease clock distorted early timing studies until we mandated dmp_mode='required'; toy-world fixed-ID sealing fooled us until we tested real cities; in-place matrix mutation in disabled_poi.py and missing Measles states in config.py only surfaced because we audited every run's outputs automatically. On the limitations side, we remain transparent: Wells-Riley ventilation (vc=9.0, Q_home=150) is an uncalibrated physical estimate, 30-day windows right-censor lagging hospitalizations, denied visitors go straight home instead of rebooking to another venue, and older cities like Brooklyn/Des Moines predate MINS.

## Slide 16 · 8. Next Steps & Archive (14:10–15:00): Where our work lives & roadmap for continuing teams

To wrap up with where everything is saved and how the next team can build on it immediately. Left: the entire cleaned repository lives in delineo/ ready to push to GitHub — zero lock files or huge blobs, 8/8 passing unit tests, an updated README, all 3 research reports, 21 figures, reproducible scripts, and the 6-second live demo. Right: four high-leverage next steps — submit two small upstream PRs to Simulation for Measles state mapping and disabled_poi copy safety; regenerate Baltimore and Frederick with the Nov 2026 MINS exporter; calibrate ventilation_coeff to 2021 reported case series and extend runs to 60–90 days; and port multi-variant co-circulation + visitor rebooking into the fast SoA engine. Thank you!
