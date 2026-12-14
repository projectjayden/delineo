# Final Capstone Report: Multi-Virus DMPs, Co-Circulation, Landmark Literature Interventions, and Five-City Replication in Delineo

**Authors:** Jayden Zhang, Xuanyi Wang (Delineo Use Cases Team)  
**Date:** December 5, 2026  
**Engine Revision:** `Simulation` commit `369f3c4` (PR #30 fractional dwell, PR #29 native SoA movement interventions, PR #24 demographic DMP stratification)  
**New Runs Validated:** **1,010** runs (920 SoA single-virus + 90 multi-variant co-circulation; **0 fallback timelines**; cumulative semester corpus **~3,880+ validated local runs**)  
**Companion Deck (15-min Final Amalgamation):** `docs/Delineo-Final-Capstone.pptx` & `docs/Delineo-Final-Capstone-notes.md`

---

## Executive Summary

Building directly on our three-city upscaling report (`docs/city-scale-upscaling-report.md`), this final week pushes Delineo along three new frontiers: **(1) multiple distinct viruses and simultaneous two-virus co-circulation** in the same simulation, **(2) five landmark literature interventions** (*Science*, *Nature*, *PNAS*, *Nature Communications*, *Nature Human Behaviour*), and **(3) two additional U.S. cities** (*Des Moines, IA* and *Havre, MT*), expanding cross-city validation to **five real U.S. cities across four states**.

1. **Occupancy caps & Top-5% targeting work across ALL FOUR official DMP pathogens (COVID-19 Delta, Omicron, Default, and age-stratified Measles) — while symptom-based isolation weakens on stealthier and presymptomatic viruses.**
2. **Simultaneous Delta + Omicron co-circulation (`Zone 71`, n = 15) reveals evolutionary selection under symptom-based isolation:** `selfiso50` cuts Delta by **−60.5%** (`165.9 → 65.5`) while leaving asymptomatic-heavy Omicron untouched (`184.3 → 196.8`), jumping Omicron's share from **52.6% → 75.0%**. By contrast, a **40% occupancy cap crushes both variants simultaneously** (**−87.7% total**, `324.7 → 39.9`, 0 co-infections) while matched uniform lockdown barely moves (`319.9`).
3. **Upstream DMP bug discovered for Measles:** `Simulation/simulator/config.py`'s `DMP_API["state_mapping"]` omits `"Exposed"` and `"Infectious_Presymptomatic"`, silently dropping Measles's 10-day latent period and 4-day presymptomatic contagious window unless mapped (`Exposed → INFECTED`, `Infectious_Presymptomatic → INFECTIOUS`).
4. **Literature interventions unlock zero- and near-zero-disruption breakthroughs on Zone 74 (`N = 42,899`):**
   - **Whole-Household Quarantine (*Aleta et al., Nature Human Behaviour 2020*):** Cuts baseline infections **−70.7%** at 50% compliance (`317.1` vs `569.2` individual self-iso, 20/20 seeds) and **−83.4%** at 80% compliance (`179.6`, matching a 60.5%-cut citywide lockdown at just **0.19% mobility loss**!).
   - **Targeted Vaccination (*Bubar et al., Science 2021*, exact 20% supply = 8,580 doses):** Replicates the classic *Science* trade-off inside a real city — vaccinating **Students & Crowded-Hub Visitors** slashes total infections **−63.8%** (`391.5`, 20/20 seeds; even cutting senior `65+` *infections* more than seniors-first: `76.9` vs `109.2`), whereas vaccinating **Seniors 65+ First** slashes senior `65+` **hospitalizations by −65.7%** (`3.6` vs `10.7`, 20/20 seeds)!
   - **Targeted 3× HEPA / Indoor Air Upgrades (*Bazant & Bush, PNAS 2021*, 0.0% mobility loss):** Upgrading air at ONLY the 24 K–12 schools cuts citywide infections **−51.1%** (`528.3`); upgrading the top 5% (168 POIs) cuts infections **−62.9%** (`401.3`) in Oklahoma and **−61.7%** (`683.7`) in Des Moines, IA — with **zero venues closed**.
   - **Alternating A/B Household Cohorts (*Meidan et al., Nature Communications 2021*):** Cuts infections **−69.8%** (`327.0`), beating a 50% random cap at the same Top-5% POIs (`417.3`, **−21.6%**, 17/20 seeds).
   - **Adaptive Threshold-Triggered Cap (*Morris et al., Nature 2021*):** Triggering `cap40` when active cases ≥ 150 achieves **−71.1%** (`312.5`) while cutting restricted mobility days by **~31%** vs proactive day-0 caps (`24.0%` vs `34.9%` cut).
5. **Universal 5-City Replication Across 4 States (OK, MD, IA, MT):** Adding **Des Moines, IA (`Zone 29`, 17.9k)** and **Havre, MT (`Zone 32`, 6.9k, 99.7% baseline saturation)** proves occupancy caps beat matched uniform lockdown in **all 5 real cities** across baseline attack rates from **2.5% to 99.7%**.

---

## 1. Experiment A: Multi-Pathogen DMP Comparison (Zone 74, n = 15 paired seeds)

All four pathogens use official state machines in `Simulation/dmp/app/state_machine/state_machines.db` (`dmp_mode="required"`, 0 fallbacks). For Measles (SM 44–49, age-stratified `0–4`, `5–18`, `19–64`, `65+`), we patched `DMP_API["state_mapping"]` in-process so `Exposed → INFECTED` (10d latent) and `Infectious_Presymptomatic → INFECTIOUS` (3–4d presymptomatic shedding) are faithfully simulated, and set `ventilation_coeff = 2.0` to reflect Measles's ~4.5× higher airborne quanta emission.

| Pathogen (DMP Profile) | Baseline | `selfiso50` (% Drop) | `lock40` (% Drop) | `cap40_native` (% Drop) | `cap20_top5pct` (% Drop) | Cap40 vs Lock40 (Wins) |
|---|---:|---:|---:|---:|---:|---:|
| **COVID-19 Delta** (5d lat, 9.3d shed, 75% symp) | **1,085.0** | 601.3 (−44.6%) | 392.7 (−63.8%) | **265.4** (−75.5%) | **246.4** (−77.3%) | **−32.4%** (15/15) |
| **COVID-19 Omicron** (3.3d lat, 6.5d shed, 55% symp) | **1,799.9** | 991.5 (−44.9%) | 386.9 (−78.5%) | **253.7** (−85.9%) | **227.1** (−87.4%) | **−34.4%** (15/15) |
| **COVID-19 Default** (5.3d lat, 10.3d shed, 60% symp) | **1,090.5** | 682.9 (−37.4%) | 377.8 (−65.4%) | **269.7** (−75.3%) | **258.4** (−76.3%) | **−28.6%** (15/15) |
| **Measles** (10d lat + 4d presymp, age-stratified) | **307.2** | 206.9 (−32.6%) | 185.8 (−39.5%) | **163.7** (−46.7%) | **165.0** (−46.3%) | **−11.9%** (12/15) |

---

## 2. Experiment B: Simultaneous Two-Virus Co-Circulation (Delta + Omicron, Zone 71, n = 15)

Seeding 10 Delta + 10 Omicron cases simultaneously in Barnsdall Core (`N = 8,773`, `variants = ["Delta", "Omicron"]`) tests real competitive dynamics inside a single city:

| Arm (Zone 71, n=15) | Delta Ever | Omicron Ever | Co-Infected | Total Unique Ever | Omicron Share (%) |
|---|---:|---:|---:|---:|---:|
| `baseline` | 165.9 | 184.3 | 25.5 | 324.7 | **52.6%** |
| `lock40` (36.6% uniform cut) | 132.9 | 205.6 | 18.6 | 319.9 | 60.7% |
| **`selfiso50` (50% symp. isolation)** | **65.5 (−60.5%)** | **196.8 (+6.8%)** | 8.7 | 253.6 | **75.0%** |
| `selfiso80` (80% symp. isolation) | 49.5 | 88.3 | 1.3 | 136.5 | 64.1% |
| `mask50` (50% masking) | 32.8 | 46.8 | 0.2 | 79.4 | 58.8% |
| **`cap40_native` (40% occupancy cap)** | **8.5 (−94.9%)** | **31.3 (−83.0%)** | **0.0** | **39.9 (−87.7%)** | **78.6%** (near extinction) |

---

## 3. Experiment C: Five Landmark Literature Interventions (Zone 74, Delta, n = 20)

| Paper / Literature Family | Arm | Dwell Cut (%) | Day-30 Sec. (SD) | % Drop vs Base | Senior 65+ Inf / Hosp |
|---|---|---:|---:|---:|---:|
| Reference | `baseline` | 0.0% | **1,081.4** (119.3) | — | 162.5 / 14.2 |
| **Bazant & Bush (*PNAS* 2021)** | `hepa_schools_3x` (24 POIs) | **0.0%** | **528.3** (55.9) | **−51.1%** | 91.6 / 12.1 |
| **Bazant & Bush (*PNAS* 2021)** | `hepa_top1pct_3x` (33 POIs) | **0.0%** | **471.4** (47.8) | **−56.4%** | 83.1 / 11.4 |
| **Bazant & Bush (*PNAS* 2021)** | `hepa_top5pct_3x` (168 POIs) | **0.0%** | **401.3** (52.8) | **−62.9%** | 73.9 / 11.0 |
| **Meidan et al. (*Nat. Comm.* 2021)** | `ab_cohorts_top5pct` (even/odd days) | 18.1% | **327.0** (43.8) | **−69.8%** | 61.9 / 10.6 |
| Control for A/B Cohorts | `cap50_top5pct_cmp` (random 50% cap) | 9.3% | 417.3 (50.5) | −61.4% | 75.5 / 11.1 |
| **Bubar et al. (*Science* 2021)** | `vax20_uniform` (8,580 random) | **0.0%** | 730.0 (99.6) | −32.5% | 112.9 / 12.2 |
| **Bubar et al. (*Science* 2021)** | `vax20_seniors65` (8,580 oldest) | **0.0%** | 958.4 (113.3) | −11.4% | 109.2 / **3.6 (−75%)** |
| **Bubar et al. (*Science* 2021)** | `vax20_students_hubs` (8,580 hubs) | **0.0%** | **391.5** (45.1) | **−63.8%** | **76.9** / 10.7 |
| **Aleta et al. (*Nat. Hum. Beh.* 2020)** | `hh_quarantine50` (vs `selfiso50` 569.2) | **0.17%** | **317.1** (75.4) | **−70.7%** | 58.3 / 10.7 |
| **Aleta et al. (*Nat. Hum. Beh.* 2020)** | `hh_quarantine80` (vs `selfiso80` 362.3) | **0.19%** | **179.6** (41.4) | **−83.4%** | 39.2 / 9.2 |
| **Morris et al. (*Nature* 2021)** | `cap40_proactive_d0` (Day 0) | 34.9% | 258.6 (32.1) | −76.1% | 51.3 / 9.4 |
| **Morris et al. (*Nature* 2021)** | `cap40_adaptive_150` (trigger ≥150) | **24.0%** | **312.5** (42.2) | **−71.1%** | 58.1 / 9.8 |

---

## 4. Experiment D: Five-City Cross-State Synthesis (OK, MD, IA, MT)

We computed exact physical floor areas from GeoJSON `footprint` polygons for **Des Moines, IA (`Zone 29`: 1,179/1,179 POIs, median 1,370 m²)** and **Havre, MT (`Zone 32`: 390/390 POIs, median 683 m²)** and transcoded both to `DLNOPAT1` binary. Across all five real U.S. cities:

| City (Zone ID, State) | Residents / POIs | Baseline Attack Rate | 60% Cap vs Lock | 40% Cap vs Lock | 20% Cap vs Lock | Top-5% Cap vs Base | HEPA 3× Top-5% (0% Cut) |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Havre, MT (`Z32`)** | 6,865 / 390 | 99.7% (saturated) | −0.3% (14/15) | −4.9% (15/15) | **−56.7%** (15/15) | −19.0% (@11% cut) | −3.5% |
| **Barnsdall Core, OK (`Z71`)** | 8,773 / 692 | 14.6% | **−62.1%** (20/20) | **−65.8%** (20/20) | **−38.7%** (20/20) | **−93.7%** (@23% cut) | — |
| **Des Moines, IA (`Z29`)** | 17,942 / 1,179 | 10.0% | **−21.7%** (15/15) | **−36.3%** (15/15) | **−38.2%** (14/15) | **−72.5%** (@6.6% cut!) | **−61.7%** |
| **Barnsdall–Tulsa, OK (`Z74`)** | 42,899 / 3,374 | 2.6% | **−27.1%** (28/30) | **−30.6%** (29/30) | **−21.1%** (30/30) | **−78.0%** (@23% cut) | **−62.9%** |
| **Brooklyn / Balt., MD (`Z68`)** | 111,993 / 13,765 | 2.5% | **−47.9%** (12/12) | **−44.0%** (12/12) | **−27.8%** (12/12) | **−85.7%** (@32% cut) | — |
