# Upscaling Chang et al. (2021) to Real Delineo Cities: Occupancy Caps, Admission Rules, Fractional Dwell, and Targeted Hotspot Control

**Prepared for:** Delineo Use Cases & Modeling Team  
**Date:** November 29, 2026  
**Engine Revision:** `Simulation` commit `369f3c4` (clean tree; PR #30 fractional dwell on by default, PR #29 native SoA movement interventions, PR #24 demographic DMP stratification)  
**DMP Database SHA-256:** `d06cacc8783088a6…` (`dmp_mode: required`, **0 fallback timelines** across all runs)  
**Scope:** **1,626 validated 30-day city-scale simulation runs** (1,623 ensemble runs + 3 integrity controls) across **three real Delineo platform geographies** (`N = 8,773` to `111,993` residents; `692` to `13,765` real POIs)  
**Artifacts:** Tables in `results/city-scale/` · Figures in `results/city-scale/figures/` · Slide deck (built from this report): `docs/Delineo-city-scale-upscaling.pptx` & speaker notes `docs/Delineo-city-scale-upscaling-notes.md`

---

## Executive Summary

Last week's deep dive (*Who keeps the visit?*, `docs/cap-deep-dive-methods.md`) tested Chang et al.'s (*Nature* 2021) occupancy-cap vs. uniform-cut result inside an invented 80-person, two-hall world. While the 20% cap beat the matched uniform cut on average, most of its lead (14.1 vs. 3.8 infections) came from a structural artifact of the toy world: fixed-ID admission permanently sealed 80% of households out of both halls.

This study scales the entire experimental program up by **up to 1,400× in population and 6,883× in venues**, running directly on **three real mobility zones from the Delineo platform** with the newly updated `Simulation` engine (`fractional_dwell=True` via the `MINS` partial-hour dwell section, native incumbent-first capacity enforcement, trip-level lockdown, symptomatic self-isolation, area-aware ventilation, and full age/sex-stratified DMP progression):

1. **Barnsdall–Bartlesville–North Tulsa Corridor, OK (`Zone 74`, primary deep dive):** 42,899 residents, 17,785 households, 3,374 POIs across 126 NAICS categories, 30 Census Block Groups, 30 days (720 hours), generated Nov 26, 2026 **with `MINS` fractional dwell** (34.3% of POI-hours are partial-hour visits; mean 48.0 min/hr).
2. **Barnsdall Core, OK (`Zone 71`, nested boundary scale check):** 8,773 residents, 3,614 households, 692 POIs, 8 CBGs, 30 days **with `MINS` fractional dwell**.
3. **Brooklyn / South Baltimore, MD (`Zone 68`, dense urban metro replication):** 111,993 residents, 48,947 households, 13,765 POIs across 160 categories, 83 CBGs, 30 days (pre-`MINS` full-hour schema).

### Six Headline Findings

1. **Chang et al. (2021)'s Pareto advantage holds decisively across all three real cities.** In Zone 74 (`n = 30` paired seeds), citywide native occupancy caps beat matched trip-level uniform lockdown at **every single one of 7 cap levels (80% down to 10%)**. At the 40% cap (removing 34.9% of raw / 34.2% of dwell-weighted POI-hours — matching Chang et al.'s Chicago mobility-loss regime), the cap produces **262.6** day-30 secondary infections vs. **378.2** under matched lockdown (**+115.7 fewer infections, −30.6%**, 95% bootstrap CI +94.4 to +136.2, winning **29/30 seeds**) and vs. **306.8** under exact frame-matched hourly uniform thinning (**+44.2 fewer, −14.4%**, 95% CI +26.1 to +62.2, **23/30 seeds**). The advantage replicates cleanly in **Barnsdall Core (Zone 71: −65.8% vs. lockdown, −52.7% vs. hourly uniform, 20/20 seeds)** and in **dense urban Brooklyn/Baltimore (Zone 68: −47.9% at 60% cap, −44.0% at 40% cap, −27.8% at 20% cap, 12/12 seeds at every level)**.
2. **Two distinct mechanisms drive the cap's lead — and we separate them quantitatively.** Comparing 24-hour trip lockdown → exact hour-matched uniform thinning → native occupancy cap reveals that at 40% cap (Zone 74), **62%** (+71.5 infections) of the +115.7 gain comes from **temporal peak-clipping** (removing visits during busy daytime hours instead of off-peak hours), while **38%** (+44.2 infections; **60%** at 60% cap) comes from **pure spatial crowding nonlinearity** ($O(n^2/A)$) within the same hour.
3. **Last week's "Who keeps the visit?" ordering *completely reverses* at city scale.** In a 3,374-POI city, **100.0% of residents and 100.0% of households** remain connected to the POI network under every admission rule; household sealing vanishes. At 40% cap, **fair rotation (`hourly_random`: 252.5; `daily_lottery`: 259.3)**, **engine incumbent-first (`native`: 262.6)**, and **habitual regulars (`regulars_freq`: 265.2)** all converge tightly within 5% of one another and beat both uniform controls — whereas **fixed lowest-ID (`fixed_id`: 292.6)** becomes the **worst** cap rule (+40.1 *more* infections than `hourly_random`, 95% CI +26.7 to +52.8, losing 26/30 seeds!). Because person IDs track Census Block Group order, `fixed_id` concentrates both dwell access (Gini 0.325 vs. 0.096) and epidemic burden in lower-FIPS counties (Osage 13.1/1k vs. Washington 4.3/1k, CBG p90:p10 ratio **12.7×** vs. **4.2×**).
4. **Superspreader concentration is even more extreme than Chang et al.'s Chicago benchmark — enabling targeted & hybrid policies that shatter the citywide Pareto frontier.** Across all three cities, the **top 1% of POIs** generate **75.8% (Zone 74)**, **94.4% (Zone 71)**, and **83.4% (Zone 68)** of all POI-attributed infections (Gini 0.960–0.987; top 10% = 93.2%–99.4%). **K–12 Schools** alone account for **65.6%** of POI infections in Zone 74 and **65.3%** in urban Baltimore Zone 68 (45.8 infections per 100k dwell-hours — **27× higher** than Physician Offices). Using a leak-free structural risk score ($\sum_t w_{j,t}(w_{j,t}-1)/A_j$), capping only the **top 1% of venues (33 POIs; 99% untouched; 10.7% dwell loss)** cuts baseline infections by **−71.2%** (`1,103.7 → 317.6`), outperforming a citywide 50% cap (`345.8` at 25.1% loss). Pairing **Top-1% Cap @20% + 50% Symptomatic Self-Isolation** slashes infections by **−80.3%** (`217.9`) at **10.8% dwell loss**; **Top-5% Cap @20% + 50% Self-Isolation** reaches **−83.1%** (`186.8`) at **21.3% dwell loss** — matching a **60.5%-mobility-loss citywide lockdown (`181.6`)** while preserving nearly **80% of city mobility**.
5. **The updated simulator's fractional dwell (`MINS`) materially reshapes risk by category without breaking any policy ranking.** Enabling `fractional_dwell=True` reduces Zone 74 baseline infections by **−26.8%** (`1,476.5 → 1,081.4` on paired seeds 201–220, 20/20 seeds) and selectively slashes short-dwell venues (**Restaurants −59.5%**, **Air Transport −59.0%**, **Retail/Real Estate −58.4%**, **Physician Offices −47.4%**) while barely touching full-hour **K–12 Schools (−11.4%)**, lifting schools' share of POI infections from 51.7% to 65.6%. Crucially, the Cap > Uniform advantage holds identically under legacy full-hour dwell (−32.2% at 40% cap), across a **4× ventilation sweep** (`vc = 4.5` to `18.0`: −43.9% to −19.8%), and under **open-system external force of infection** (`P_ext = 0.5%`, real `catchment_fj`: **+1,423 infections prevented, −34.1%**, 15/15 seeds!).
6. **Individual-level Delineo + DMP reveals two effects invisible to metapopulation models:** (a) an **irreducible household residual floor (~114 home infections)** as tight venue caps push the home-attributed share from **57.5%** (baseline) to **92.3%** (20% cap) and **98.1%** (10% cap); and (b) **cross-generational spillover protection**, where closing schools alone cuts youth (`0–17`) infections by **−86.3%** and indirectly slashes **senior (`65+`) infections by −52.8%** (and **−76.0%** under Top-5% Cap + Self-Isolation) by blocking household introductions.

---

## 1. Motivation, Background, and Research Questions

Chang, Pierson, Koh, Gerardin, Redbird, Grusky, and Leskovec (*Nature* 589, 82–87, 2021) modeled hourly mobility across 98 million Americans and ~553,000 POIs using a metapopulation SEIR framework. Their headline policy insights were that (i) a small minority of venues drive most POI transmission (~10% of POIs caused ~85% of POI infections in Chicago), and (ii) capping each venue at a fraction of its peak occupancy prevents substantially more infections than removing the same number of visits uniformly across all hours and venues (Extended Data Fig. 4).

However, a metapopulation model tracks aggregate counts per Census Block Group (CBG) and venue, dropping removed visits from the network and modeling non-POI spread via a fixed neighborhood base rate. By contrast, **Delineo** simulates individual agents inside explicit households (`Q = 150` m³/h) and physical POIs (Wells–Riley airborne transmission with area-scaled ventilation `Q = c · clamp(area)`), coupled to the **Disease Modeling Platform (DMP)** for multi-day demographic disease progression.

Last week's Delineo study tested this contrast in a stylized 80-person, two-hall experiment (`docs/cap-deep-dive-methods.md`) and uncovered a major caveat: under fixed lowest-ID admission, a 20% cap admitted only 2 of 10 households per hall (reachability ceiling = 14 secondary infections), inflating its apparent lead over a matched uniform cut from 3.8 (equal rotation) to 14.1 (fixed IDs). That left an open scientific question: **What actually happens when we move from two invented halls to real Delineo platform cities with tens of thousands of residents, thousands of heterogeneous venues, realistic partial-hour dwell times, and multi-venue daily schedules?**

To answer this rigorously, we formulated **six pre-specified experimental modules**:

| Module | Research Question | Empirical / Theoretical Basis |
|---|---|---|
| **M0** | Do all runs preserve exact conservation, zero fallbacks, and determinism on the updated simulator? | Updated `Simulation` (`369f3c4`) introduces fractional dwell (`MINS`); every experiment requires audited accounting before interpretation. |
| **M1** | Does an occupancy cap outperform matched uniform cuts across the full 10%–80% mobility frontier in a real city (Zone 74)? | Directly upscales Chang et al. Extended Data Fig. 4; pairs BOTH trip-level uniform lockdown AND frame-matched hourly uniform thinning to separate temporal peaking from spatial crowding. |
| **M2** | Does last week's admission-rule sensitivity ("Who keeps the visit?") survive in a 3,374-POI city? | Tests 5 distinct admission rules (`fixed_id`, `regulars_freq`, `native_incumbent`, `daily_lottery`, `hourly_random`) + 4 lottery schedules + structural reachability & dwell-Gini diagnostics. |
| **M3** | How concentrated are city-scale superspreaders, and can leak-free structural targeting + non-mobility levers dominate the citywide cap frontier? | Directly upscales Chang et al. Figs. 2–3; ranks POIs strictly from baseline geometry & mobility ($\sum w(w-1)/A$, zero epidemic leakage) and benchmarks against `mask50`, `selfiso50`, and hybrid portfolios. |
| **M4** | How does the new `fractional_dwell` update reshape transmission, and do results hold across 4× ventilation and open-system external FOI? | Directly evaluates PR #30 (`fd=True` vs `False`), addresses uncalibrated `ventilation_coeff` (4.5, 9.0, 18.0), and relaxes the closed-population assumption via real `catchment_fj` (`external_foi=True`). |
| **M5** | What household, demographic (age/role), and geographic (CBG) patterns emerge from individual-level Delineo + DMP simulation? | Exploits Delineo's agent-level advantages over metapopulation models: home attribution floor, age-stratified DMP clinical burden, cross-generational spillover, and 30-CBG spatial equity. |
| **M6** | Do the headline findings replicate across distinct scales and urban fabrics? | Replicates core experiments in **Barnsdall Core (Zone 71, 8.8k)** and **dense urban Brooklyn / South Baltimore, MD (Zone 68, 112k, 13,765 POIs)**. |

---

## 2. Geographies, Updated Simulator Mechanics, and Validation Audit

### 2.1 Three Real Delineo Platform Geographies

We queried the Delineo platform API (`/api/convenience-zones?all=true`) and froze three ready, binary-encoded (`DLNOPAT1`) 30-day (`T = 720` hourly frames, `length = 43,200` min) zones locally with recorded SHA-256 hashes (`data/local/city-study/zone{74,71,68}.bulk`):

| Geography | Zone ID | Residents | Homes | POIs (Visited) | NAICS Categories | CBGs | `MINS` Fractional Dwell? | Initial Seeds |
|---|---:|---:|---:|---:|---:|---:|---|---:|
| *Prior week synthetic toy* | *0* | *80* | *20* | *2 (2)* | *1 (invented)* | *1* | *No (full hour)* | *2 (2.5%)* |
| **Barnsdall Core, OK** | **71** | **8,773** | **3,614** | **692** | **92** | **8** | **Yes** (10.1% partial-hr entries) | **20** (0.23%) |
| **Barnsdall–Tulsa Corridor, OK** | **74** | **42,899** | **17,785** | **3,374 (3,233)** | **126** | **30** | **Yes** (34.3% of POI-hrs partial; mean 48.0 min) | **50** (0.12%) |
| **Brooklyn / South Baltimore, MD** | **68** | **111,993** | **48,947** | **13,765** | **160** | **83** | No (pre-`MINS` Aug 2026 export) | **100** (0.09%) |

**Zone 74** is our primary deep-dive geography because it was generated most recently (Nov 26, 2026) with the complete modern Delineo schema: 100% physical floor areas (`area`), 100% out-of-cluster catchment fractions (`catchment_fj`), individual age (0–100, median 41; 9.6% age 0–17; 18.7% age 65+), sex (51.1% coded 1), household size (mean 2.41, 31.0% single-person, max 7), worker/student roles (48.2% workers, 7.1% students), and the full **`MINS` fractional dwell matrix** (`30.89M` total person-hours; `11.91M` raw POI-hours; `9.53M` dwell-weighted POI-hours). Its 30 CBGs span Osage County (Barnsdall, 13,158 residents), North Tulsa County (16,374), Washington County (Bartlesville, 11,640), Rogers (1,102), Craig (484), and Oklahoma (141).

![Scale-up anatomy and fractional dwell heterogeneity](../results/city-scale/figures/fig01_scale_anatomy.png)

*Figure 1.* (A) Log-scale comparison from last week's 80-person, 2-hall toy world up to 111,993 residents and 13,765 POIs in Brooklyn/Baltimore (Zone 68). (B) Real behavioral dwell heterogeneity encoded in Zone 74's `MINS` section: K–12 Schools average **56.7 min** per listed hour, Physician Offices **47.6 min**, Restaurants **44.0 min**, and Retail Plazas **38.0 min** (Supercenters/Walmart **35.4 min**).

### 2.2 Updated Simulator Physics and Local Codebase Compatibility

Since last week's commit (`693e98c`), the `Simulation` repository advanced to `369f3c4` via **PR #30 (`fad9595`, Fractional Dwell on by default)** plus documentation updates. In the vectorized SoA transmission kernel (`simulator/transmission.py`), for each hourly timestep $t$, a person $k$ placed at POI $j$ for $m_{k,t} \in [1, 60]$ minutes contributes dwell fraction $f_{k,t} = m_{k,t}/60$ at POI $j$ and remainder $1 - f_{k,t}$ at home $h_k$:

$$W_{j,t} = \sum_{i \in j,\, \text{inf}} w_i f_{i,t} + W^{\text{ext}}_{j,t}, \qquad \lambda_{k,t} = u_k \left( \frac{q p}{Q_j} W_{j,t} f_{k,t} + \frac{q p}{Q_{\text{home}}} W_{h_k, t} (1 - f_{k,t}) \right), \qquad P(\text{inf}_{k,t}) = 1 - e^{-\lambda_{k,t}}$$

with $q = 20$ quanta/h, $p = 0.5\text{ m}^3/\text{h}$, $Q_{\text{home}} = 150\text{ m}^3/\text{h}$, and $Q_j = c \cdot \text{clamp}(\text{area}_j, 65, 70000)$ ($c = 9.0$ default). Newly infected partial visitors are attributed probabilistically to POI $j$ vs. home $h_k$ in proportion to each location's dose share. When an intervention redirects a visitor home, the engine sets their home dwell to the full 60 minutes.

**Codebase Updates & Bug Guard Applied:**
1. Updated `delineo/scripts/delineo_local.py` to accept and strictly validate the new `fractional_dwell` boolean config field and optional per-frame `minutes` maps (`1..60`), and added unit tests in `delineo/tests/test_local.py` (**8/8 local tests passing**; **38/38 core `Simulation` tests passing** including `test_fractional_dwell.py` and `test_engine_movement_interventions.py`).
2. During exploratory auditing, we identified an important implementation nuance in `Simulation/simulator/disabled_poi.py` (line 100): `_reroute_binary_patterns` mutates `binary.loc_matrix` in place. Our study runner (`scripts/city_scale_study.py`) enforces `M.flags.writeable = False` on all base movement matrices and passes an explicit copy whenever `disabled_poi_ids` is non-empty, guaranteeing zero cross-arm contamination.

### 2.3 Validation Audit & Statistical Protocol

- **Replicate unit:** One independent simulation seed (`random_seed` 201–230 in Zone 74; 201–220 in Zone 71; 201–212 in Zone 68). All paired contrasts use **20,000 paired bootstrap resamples** over seed pairs (`scripts/analyze_city_scale.py`).
- **Integrity controls:** Zero-introduction runs on both Zone 74 and Zone 68 remained at **0 infections** across all 720 hours; repeating Zone 74 seed 201 produced **bit-for-bit identical** daily curves and per-POI incidence vectors.
- **100% per-hour accounting:** Across all **1,623 ensemble runs** (`1,168,560` simulated city-hours), `home_inc + sum(poi_inc) + initial_seeds == ever_infected` held at every hour with **0 errors**, and `dmp_mode="required"` recorded **0 fallback timelines** (`timeline_source_counts["dmp"] == ever_infected` on every run). All runs executed offline with worker network sockets blocked.

---

## 3. Result 1: The City-Scale Pareto Frontier and Two-Part Mechanism

### 3.1 Full 8-Level Mobility–Infection Trade-Off (Zone 74)

In Zone 74, we swept native incumbent-first occupancy caps (`capacity = peak_j`, multiplier $c \in \{0.80, 0.60, 0.50, 0.40, 0.30, 0.20, 0.10\}$) against two exact mobility-matched uniform benchmarks:
- **Trip-level uniform lockdown (`lock{c}`):** Engine native `lockdown` set to the exact raw POI-hour removal fraction of cap $c$, cancelling entire trips uniformly across all 24 hours and all POIs.
- **Frame-matched hourly uniform thinning (`uniform{c}_hourly`):** Removes the *exact same integer number of visits as cap $c$ at every single hour $t$*, distributed uniformly across all open POIs that hour. This is a deliberately *stricter* control because it already matches the cap's time-of-day profile.

| Policy Arm (Zone 74) | Seeds | Raw Cut (%) | Dwell Cut (%) | Day-30 Sec. Mean (SD) | Home / POI (Home %) | Diff vs. Matched Lock (95% CI) | % Drop vs. Lock | Cap Wins |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `baseline` | 30 | 0.0% | 0.0% | **1,103.7** (117.5) | 634.9 / 468.8 (57.5%) | — | — | — |
| `cap80_native` vs `lock80` | 20 | 4.5% | 4.5% | **788.0** vs 929.0 | 488.6 / 299.4 (62.0%) | **+141.0** (+76.5 to +207.5) | **−15.2%** | 18/20 |
| `cap60_native` vs `lock60` | 30 | 16.3% | 15.9% | **484.3** vs 664.2 | 334.9 / 149.4 (69.1%) | **+180.0** (+132.4 to +227.7) | **−27.1%** | 28/30 |
| `cap50_native` vs `lock50` | 20 | 25.5% | 25.1% | **345.8** vs 473.2 | 256.9 / 88.8 (74.3%) | **+127.4** (+103.8 to +152.0) | **−26.9%** | 20/20 |
| **`cap40_native` vs `lock40`** | **30** | **34.9%** | **34.2%** | **262.6** vs 378.2 | 207.9 / 54.7 (79.2%) | **+115.7** (+94.4 to +136.2) | **−30.6%** | **29/30** |
| `cap30_native` vs `lock30` | 20 | 46.5% | 45.7% | **189.8** vs 271.9 | 162.4 / 27.4 (85.6%) | **+82.2** (+64.0 to +102.0) | **−30.2%** | 20/20 |
| **`cap20_native` vs `lock20`** | **30** | **60.5%** | **59.7%** | **143.3** vs 181.6 | 132.3 / 11.0 (92.3%) | **+38.3** (+30.9 to +45.9) | **−21.1%** | **30/30** |
| `cap10_native` vs `lock10` | 20 | 75.8% | 75.2% | **116.2** vs 129.4 | 114.0 / 2.2 (98.1%) | **+13.2** (+7.7 to +18.6) | **−10.2%** | 16/20 |

![City-scale Pareto frontier](../results/city-scale/figures/fig02_pareto_frontier.png)

*Figure 2.* Full 8-level Mobility–Infection Pareto frontier for Zone 74 (`N = 42,899`). The native occupancy cap curve (blue) sits strictly below both trip-level uniform lockdown (red) and frame-matched hourly uniform thinning (dashed orange) at every mobility budget. Targeted hotspot and hybrid policies (green diamonds/crosses and purple stars) break far below the entire citywide cap frontier.

**Key structural observation on operating points:** In Zone 74, a 20% cap removes **60.5%** of POI-hours (compared to 42% in Chang et al.'s Chicago), because real K–12 schools and workplaces sustain flat multi-hour daytime plateaus close to their daily peak. Consequently, the **40% cap (34.9% cut)** sits closest to Chicago's ~40% visit-loss knee, where the cap achieves **−76.2%** reduction from baseline and its sharpest relative lead (**−30.6%**) over matched lockdown. Below a 20% cap, both policies eliminate >94% of POI infections and compress against the **~114-case household residual floor**.

### 3.2 Decomposing Temporal Peak-Clipping vs. Spatial Crowding-Clipping

Comparing all three matched policies at 60%, 40%, and 20% caps cleanly separates *why* occupancy caps beat uniform mobility cuts:

- **60% Cap (16.3% cut):** `lock60` (**664.2**) → `uniform60_hourly` (**592.8**, temporal peak gain = **+71.4** [40%]) → `cap60_native` (**484.3**, pure spatial crowding gain = **+108.6** [60%], 95% CI +73.7 to +141.2, wins 26/30).
- **40% Cap (34.9% cut):** `lock40` (**378.2**) → `uniform40_hourly` (**306.8**, temporal peak gain = **+71.5** [62%]) → `cap40_native` (**262.6**, pure spatial crowding gain = **+44.2** [38%], 95% CI +26.1 to +62.2, wins 23/30).
- **20% Cap (60.5% cut):** `lock20` (**181.6**) → `uniform20_hourly` (**155.7**, temporal peak gain = **+25.9** [68%]) → `cap20_native` (**143.3**, pure spatial crowding gain = **+12.4** [32%], 95% CI +6.4 to +18.4, wins 21/30).

In terms of physical exposure, our mobility diagnostics confirm that at the exact same 34.9% raw cut, mean experienced crowd size per POI person-hour drops from **94.4** (baseline) to **61.9** (`lock40`) and **62.5** (`uniform40_hourly`), versus **52.7** under `cap40_native` (and **26.2** under `cap20_native` vs. **37.8–39.3** under matched uniform).

![Paired-seed trajectories and temporal vs spatial mechanism split](../results/city-scale/figures/fig03_mechanism_decomposition.png)

![30-day cumulative and active infectious curves](../results/city-scale/figures/fig04_epidemic_curves.png)

*Figures 3 & 4.* Left/Right decomposition of the cap's lead into temporal peak-clipping and pure spatial crowding nonlinearity, alongside 30-day cumulative and active-shedding trajectories showing baseline still accelerating (`878` active at day 30) while `cap20` (`25.5` active) and `top5_cap20_selfiso50` (`56.8` active) suppress onward growth.

---

## 4. Result 2: The Scale-Up Reversal of "Who Keeps the Visit?"

Last week's most provocative finding was that in an 80-person, 2-hall world, the 20% cap's advantage collapsed from **+14.1** under fixed lowest-ID admission to **+3.8** under equal rotation (crossing zero by day 42). We directly tested whether this caveat survives upscaling to **42,899 residents and 3,374 real POIs** by implementing **five distinct admission rules** at identical hourly occupancy ceilings (`40%` and `20%` caps, `n = 30` paired seeds each):

1. **`hourly_random` (Maximum Rotation):** Independent uniform random subset of scheduled visitors admitted at every POI, every hour.
2. **`daily_lottery` (Daily Priority):** One fresh citywide random permutation per day (direct city-scale analog of last week's daily lottery).
3. **`native_incumbent` (Updated Engine Default):** `_apply_capacity` — visitors already inside from hour $t-1$ retain their spot; excess newcomers are randomly redirected home.
4. **`regulars_freq` (Habitual Regulars):** Visitors with the highest 30-day cumulative visit count to that specific POI (employees, enrolled students, regulars) keep priority.
5. **`fixed_id` (Lowest Person IDs):** Direct analog of last week's fixed rule. In Delineo's `papdata`, person IDs `1..42,899` are ordered sequentially by Census Block Group FIPS code.

| 40% Cap Admission Rule (Zone 74, n=30) | Day-30 Sec. Mean (SD) | Lead vs. `uniform40_hourly` (95% CI) | Lead vs. `lock40` (95% CI) | % Residents / Homes Ever Visiting a POI | Person Dwell Gini | CBG Rate p90:p10 |
|---|---:|---:|---:|---:|---:|---:|
| **`cap40_hourly_random`** | **252.5** (27.6) | **+54.2** (+36.0 to +72.6) · 24/30 | **+125.7** (+110.2 to +142.9) · 30/30 | **100.0% / 100.0%** | **0.096** | 4.59× |
| **`cap40_daily_lottery`** | **259.3** (30.0) | **+47.5** (+28.7 to +66.3) · 24/30 | **+118.9** (+100.7 to +138.7) · 30/30 | **100.0% / 100.0%** | **0.117** | 4.38× |
| **`cap40_native` (incumbent)** | **262.6** (41.1) | **+44.2** (+26.1 to +62.2) · 23/30 | **+115.7** (+94.4 to +136.2) · 29/30 | **100.0% / 100.0%** | **0.122** | 4.16× |
| **`cap40_regulars_freq`** | **265.2** (30.5) | **+41.5** (+23.4 to +60.0) · 22/30 | **+113.0** (+93.9 to +132.1) · 30/30 | **100.0% / 100.0%** | **0.158** | 3.93× |
| **`cap40_fixed_id` (lowest ID)** | **292.6** (42.9) | +14.2 (−6.0 to +34.0) · 18/30 | +85.6 (+68.3 to +104.3) · 29/30 | **100.0% / 100.0%** | **0.325** | **12.69×** |

![Scale-up reversal of admission rules](../results/city-scale/figures/fig05_admission_reversal.png)

![Dwell inequality and county distortion under fixed-ID](../results/city-scale/figures/fig06_admission_diagnostics.png)

*Figures 5 & 6.* **The Scale-Up Reversal.** In the 2-hall toy world (left), fixed-ID looked 3.7× stronger than equal rotation because it sealed off 80% of households. In real Zone 74 (right), **100.0% of residents and households** remain connected to the POI network (visiting 26–44 unique POIs over 30 days even under caps!), so household sealing disappears completely. Instead, `fixed_id` becomes the **worst** cap rule (**+40.1 more infections than `hourly_random`**, 95% CI +26.7 to +52.8, losing 26/30 seeds!) because CBG-ordered IDs pack low-ID residents (Osage & Rogers counties) together into the same high-risk schools and workplaces every hour without hitting any tiny 8-person saturation ceiling (40% of Newman MS is still 262 students!). Osage County's attack rate jumps **+57.8%** (`8.3 → 13.1/1k`) while high-ID Washington County drops **−41.1%** (`7.3 → 4.3/1k`), tripling geographic inequality (`p90:p10 = 12.69×`).

**Tight convergence of realistic rules & schedule-seed stability:** All four non-biased admission rules (`hourly_random`, `daily_lottery`, `native_incumbent`, `regulars_freq`) agree within **5%** (`252.5–265.2` at 40% cap; `140.5–146.2` at 20% cap), and all decisively beat both matched uniform controls. Across **4 independent daily-lottery schedule seeds** (`n = 10` epidemic seeds each), the between-schedule SD of the cap's lead is only **2.82 infections** versus a within-schedule epidemic SD of **36.3** (13× smaller), confirming that results are not artifacts of a lucky lottery draw.

---

## 5. Result 3: Superspreader Concentration, NAICS Anatomy, and Pareto-Dominating Targeted Policies

### 5.1 Extreme Superspreader Concentration Across All Three Cities

Averaged across baseline seeds, POI-attributed infections exhibit extreme heavy-tailed concentration — **even steeper than Chang et al.'s Chicago benchmark (top 10% = 85%)**:

- **Zone 74 (Barnsdall–Tulsa, 3,374 POIs):** Top **1%** (33 POIs) cause **75.8%** of POI infections; top **5%** cause **88.1%**; top **10%** cause **93.2%** (Gini **0.960**). Only 117.1 POIs per seed (3.5%) record any infection.
- **Zone 71 (Barnsdall Core, 692 POIs):** Top **1%** (6 POIs) cause **94.4%**; top **10%** cause **98.0%** (Gini **0.987**).
- **Zone 68 (Brooklyn / Baltimore, 13,765 POIs):** Top **1%** (137 POIs) cause **83.4%**; top **5%** cause **95.3%**; top **10%** cause **99.4%** (Gini **0.985**).

![Lorenz curves and top 8 venues](../results/city-scale/figures/fig07_lorenz_superspreaders.png)

### 5.2 NAICS Category Anatomy: Why K–12 Schools Dominate Both Oklahoma and Baltimore

In Zone 74, just **24 K–12 Schools** (`Elementary and Secondary Schools`) account for **7.04% of city dwell-hours** yet generate **307.7 of 468.8 baseline POI infections (65.6%)** — led by Barnsdall ES (`72.6`), Osage Hills Public School (`50.7`), Avant Public School (`43.8`), and Newman MS (`41.0`). Strikingly, the exact same category dominance appears in **dense urban Brooklyn/Baltimore (Zone 68)**, where **40 K–12 Schools** account for **65.3%** (`910.7 / 1,394.9`) of all POI infections!

Why do schools outrank larger venues like Tulsa International Airport (peak `1,162`) or Physician Offices (`22.5%` of all dwell-hours)? Three Wells–Riley factors multiply together:
1. **High sustained occupancy** (peaks 165–654 students/staff simultaneously);
2. **Modest physical floor area** (median **2,955 m²**, vs. clamped **70,000 m²** at airports/malls); and
3. **Near-full-hour dwell time** (**56.7 min/hr** mean, vs. **44.0 min/hr** at restaurants and **35.4 min/hr** at Walmart/supercenters), yielding **45.8 infections per 100,000 dwell-hours** — **27× higher** than Physician Offices (`1.68`) and **20× higher** than Restaurants (`2.30`).

![NAICS category anatomy and risk density](../results/city-scale/figures/fig08_category_hotspots.png)

### 5.3 Leak-Free Structural Targeting & Hybrid Policies Dominate the Frontier

To avoid circular "oracle" targeting, we ranked all 3,374 Zone 74 POIs strictly from **baseline mobility and physical geometry alone** (zero epidemic data leakage!) using the theoretical Wells–Riley pairwise crowding integral:

$$S_j = \sum_{t=1}^{720} \frac{w_{j,t}\,\max(w_{j,t} - 1, 0)}{\text{clamp}(\text{area}_j, 65, 70000)}, \qquad w_{j,t} = \sum_{k \in j} \frac{m_{k,t}}{60}$$

The top 1% of POIs (33 venues) carry **54.6%** of total structural risk $S_j$ while representing only **16.2%** of city POI-hours; the top 5% (168 venues) carry **71.1%** of structural risk. Testing targeted venue policies alongside non-mobility benchmarks (`mask50`, `selfiso50`) and hybrid portfolios reveals massive efficiency gains (`n = 30` paired seeds each):

| Policy Arm (Zone 74, n=30) | Venues Touched | Dwell Cut (%) | Day-30 Sec. Mean (SD) | % Drop vs. Baseline (95% CI) | Comparison vs. Citywide Benchmark |
|---|---|---:|---:|---:|---|
| `mask50` (50% masking) | 0% (behavioral) | **0.0%** | **386.4** (47.1) | **−65.0%** (63.0–66.8%) | Matches `lock40` (378.2) at **0% mobility cost** |
| `selfiso50` (50% symptomatic iso) | 0% (symptomatic) | **0.09%** | **577.1** (135.3) | **−47.7%** (43.0–52.1%) | Beats `lock60` (664.2) at **0.09% mobility cost** |
| `close_schools` | 24 (0.7%) | **7.0%** | **370.0** (43.5) | **−66.5%** (65.0–67.9%) | Matches `lock40` (378.2) at **1/5th the dwell cost** |
| `cap20_top1pct` (cap 33 POIs) | 33 (1.0%) | **10.7%** | **317.6** (36.7) | **−71.2%** (69.8–72.5%) | Beats citywide `cap50` (345.8) at **<1/2 the cost** |
| `close_top1pct` (close 33 POIs) | 33 (1.0%) | **16.4%** | **291.7** (32.5) | **−73.6%** (72.0–75.0%) | Beats citywide `cap60` (484.3) at **same 16% cost** |
| `cap20_top5pct` (cap 168 POIs) | 168 (5.0%) | **21.3%** | **242.5** (26.7) | **−78.0%** (77.0–79.0%) | Beats citywide `cap40` (262.6) at **38% less cost** |
| **`top1_cap20_selfiso50`** | **33 (1.0%) + iso** | **10.8%** | **217.9** (24.0) | **−80.3%** (79.3–81.2%) | **80% epidemic cut while keeping 89% of mobility!** |
| **`top5_cap20_selfiso50`** | **168 (5.0%) + iso** | **21.3%** | **186.8** (19.2) | **−83.1%** (82.3–83.9%) | **Matches 61%-cut `lock20` (181.6) at 1/3rd the cost!** |

![Policy efficiency leaderboard](../results/city-scale/figures/fig09_targeted_efficiency.png)

*Figure 9.* Side-by-side comparison of 30-day infection reduction vs. citywide POI dwell-hours removed. Non-mobility, structural-hotspot, and hybrid portfolios dramatically outperform blunt citywide mobility cuts.

---

## 6. Result 4: Impact of the Updated Simulator (`fractional_dwell`) and Physical Robustness

### 6.1 Fractional Dwell Ablation (PR #30: `fd=True` vs. `fd=False`)

Running 20 paired seeds (`201–220`) on Zone 74 with `fractional_dwell=False` (legacy full-hour assumption) vs. `fractional_dwell=True` (updated default) quantifies the exact impact of PR #30:

- **Citywide level shift:** Enabling fractional dwell cuts baseline day-30 secondary infections by **−26.8%** (`1,476.5 → 1,081.4`, paired diff **+395.1**, 95% CI +332.9 to +452.5, lower on **20/20 seeds**), reduces `cap40` by **−18.4%** (`314.7 → 256.8`), and shifts the baseline home-attributed share upward from **54.5% to 57.5%** (both because POI exposure shrinks by $f_i f_k$ and because the $(1 - f_k)$ remainder is spent inside `Q = 150` homes!).
- **Profound venue-category reallocation:** Because pairwise Wells–Riley dose scales quadratically with dwell fraction ($f_i f_k$), short-dwell venue categories experience dramatic drops when fractional dwell turns on — **Restaurants −59.5%** (`27.1 → 11.0`), **Air Transport −59.0%** (`19.0 → 7.8`), **Lessors of Real Estate/Malls −58.4%** (`9.5 → 3.9`), **Hospitals −49.1%**, and **Physician Offices −47.4%** — whereas full-hour **K–12 Schools drop only −11.4%** (`347.1 → 307.7`). As a result, schools' share of all POI infections jumps from **51.7% (legacy) to 65.6% (updated engine)**!
- **Policy ranking invariance:** The Cap > Uniform advantage holds identically under legacy full-hour dwell (`lock40_nofd 464.4 vs. cap40_nofd 314.7`, **−32.2%**, 19/20 seeds; `lock20_nofd 204.3 vs. cap20_nofd 162.9`, **−20.2%**, 19/20 seeds).

![Fractional dwell ablation](../results/city-scale/figures/fig10_fractional_dwell_impact.png)

### 6.2 4× Ventilation Sweep & Open-System External Force of Infection

Because `ventilation_coeff = 9.0` is an uncalibrated physical estimate (`SIMULATION_ENGINE.md`), and real cities are open systems with daily outside commuters, we stress-tested the Cap vs. Lockdown ranking under both perturbations (`n = 15` paired seeds each):

- **4× Ventilation Sweep (`vc = 4.5, 9.0, 18.0`):**
  - **Half air (`vc = 4.5`):** Baseline triples to **3,328.1** (7.8% attack rate). `cap40` beats `lock40` **473.5 vs. 844.3** (**+370.8, −43.9%**, 15/15 seeds); `cap20` beats `lock20` **189.5 vs. 286.0** (**−33.7%**, 15/15 seeds).
  - **Double air (`vc = 18.0`):** Baseline drops to **440.3**. `cap40` still beats `lock40` **178.5 vs. 222.5** (**+44.0, −19.8%**, 14/15 seeds); `cap20` beats `lock20` **125.4 vs. 143.2** (**−12.4%**, 14/15 seeds). Worse indoor air **amplifies** the crowding nonlinearity and makes occupancy caps even more superior to uniform cuts.
- **Open-System External FOI (`external_foi=True, external_prevalence=0.005`, real `catchment_fj`):**
  - Continuous background emission from out-of-cluster visitors raises Zone 74 baseline infections **10.8×** to **11,735.7** (27.4% 30-day attack rate; 1,099 infected POIs).
  - Yet **`cap40_extfoi` beats `lock40_extfoi` by +1,423.4 infections (`2,749.0 vs. 4,172.4`, −34.1%**, 95% CI 32.0–36.1%, **15/15 seeds**) and **`cap20_extfoi` beats `lock20_extfoi` by +598.4 (`845.0 vs. 1,443.4`, −41.5%**, 95% CI 38.2–44.5%, **15/15 seeds**)! Occupancy caps do *not* rely on a closed system or local extinction to beat uniform cuts.

![Ventilation and External FOI robustness](../results/city-scale/figures/fig11_robustness_vent_extfoi.png)

---

## 7. Result 5: What Individual-Level Delineo + DMP Sees Beyond Metapopulation Models

### 7.1 The Irreducible Household Residual Floor

Unlike Chang et al. (2021), Delineo redirects every turned-away visitor back into their own household (`Q = 150` m³/h). Across our Zone 74 frontier, as POI-attributed infections collapse from **468.8** (baseline) → **54.7** (`cap40`) → **11.0** (`cap20`) → **2.2** (`cap10`), the **home-attributed share rises monotonically from 57.5% → 79.2% → 92.3% → 98.1%**, approaching an irreducible floor of **~114 home infections** seeded inside the 50 initial households plus early 1-hop introductions. Cutting venue mobility beyond ~35–45% yields rapidly diminishing returns unless paired with **within-household or individual levers** (masking, vaccination, or early testing/isolation).

### 7.2 Age-Stratified Clinical Burden and Cross-Generational Spillover

Because Zone 74 models realistic ages (0–100) and roles through DMP-required progression:
- **Baseline disparities by age & role:** Youth (`0–17`, `n = 4,138`) experience **87.5 infections per 1,000** (and enrolled **Students** experience **107.3/1k**), **4.3–5.5× higher** than working-age adults (`18–44`: 20.7/1k; `45–64`: 19.9/1k; **Workers**: 19.3/1k) and seniors (`65+`: **20.6/1k**).
- **Indirect protection of seniors (`65+`) via household decoupling:** Closing only the 24 K–12 Schools (where seniors virtually never attend!) slashes youth infections by **−86.3%** (`87.5 → 12.0/1k`) **AND slashes senior (`65+`) infections by −52.8%** (`20.6 → 9.7/1k`, `165.5 → 78.2` cases) solely by cutting household introductions from school-aged family members. Pairing **Top-5% Cap @20% + 50% Self-Isolation** slashes senior infections by **−76.0%** (`165.5 → 39.7`) and reduces total 30-day hospitalizations from **46.6 → 28.7 (−38.4%)** (note that DMP hospitalizations lag infection by ~14 days, so day-30 counts reflect infections from days 1–16 only; baseline's accelerating wave would produce far more hospitalizations past day 30).

![Household floor and age-stratified spillover](../results/city-scale/figures/fig12_home_floor_and_demographics.png)

### 7.3 Spatial Equity Across 30 Census Block Groups

Across Zone 74's 30 CBGs, baseline infection rates span **16.7 to 37.9 per 1,000** (mean 25.8, p90:p10 = 1.78×, Gini 0.115), with rural Osage County/Barnsdall highest (`29.0/1k`, anchored by dense local schools) and Tulsa/Washington corridors slightly lower (`25.9–26.3/1k`). Unbiased caps (`cap40_native`, `cap20_top5pct`, `top5_cap20_selfiso50`) reduce infection rates across **all 30 CBGs** uniformly, whereas `cap40_fixed_id` introduces severe artificial geographic inequity (`p90:p10 = 12.69×`, Gini `0.351`).

![Spatial CBG equity across 30 census block groups](../results/city-scale/figures/fig14_cbg_spatial_map.png)

---

## 8. Result 6: Cross-City & Multi-Scale Replication (8.8k to 112k Residents)

To verify that our findings are not specific to Oklahoma or to one zone size, we replicated the core design in **Barnsdall Core (Zone 71, 8,773 residents, 692 POIs, `MINS`)** and **dense East Coast urban Brooklyn / South Baltimore, MD (Zone 68, 111,993 residents, 13,765 POIs, 160 categories)**:

| Geography (Scale) | Baseline Day-30 Sec. | Top-1% POI Share (Gini) | 60% Cap vs. Lock (% Diff · Wins) | 40% Cap vs. Lock (% Diff · Wins) | 20% Cap vs. Lock (% Diff · Wins) | Top-5% Targeted Cap vs. Base |
|---|---:|---:|---:|---:|---:|---:|
| *Toy Two-Hall (`N=80`)* | *46.8 (d21)* | *— (2 halls)* | *−23% (fixed)* | *−35% (fixed)* | *−54% fixed / −15% eq. rot.* | *—* |
| **Barnsdall Core (`Z71`, 8.8k)** | **1,276.8** | **94.4%** (0.987) | **293.8 vs 774.5** (−62.1% · 20/20) | **104.4 vs 304.8** (−65.8% · 20/20) | **62.2 vs 101.5** (−38.7% · 20/20) | **80.5** (−93.7% @ 20.9% dwell cut) |
| **Barnsdall–Tulsa (`Z74`, 42.9k)** | **1,103.7** | **75.8%** (0.960) | **484.3 vs 664.2** (−27.1% · 28/30) | **262.6 vs 378.2** (−30.6% · 29/30) | **143.3 vs 181.6** (−21.1% · 30/30) | **242.5** (−78.0% @ 21.3% dwell cut) |
| **Brooklyn / Balt. (`Z68`, 112.0k)** | **2,817.5** | **83.4%** (0.985) | **1,042.1 vs 1,998.3** (−47.9% · 12/12) | **609.9 vs 1,088.7** (−44.0% · 12/12) | **306.5 vs 424.8** (−27.8% · 12/12) | **402.8** (−85.7% @ 31.9% cut) |

**Urban Baltimore highlights (`Zone 68`):** Even in a dense Mid-Atlantic metro with **13,765 venues**, a **60% cap** removes only **10.9%** of POI-hours yet cuts baseline infections by **−63.0%** (`2,817.5 → 1,042.1`), preventing **+956.2 more infections** than a matched 10.9% lockdown (`1,998.3`, **−47.9%**, 12/12 seeds!). Meanwhile, **50% symptomatic self-isolation** cuts baseline by **−55.3%** (`1,258.3`) at just **0.07% mobility loss**, and **Top-5% Targeted Cap @20%** (`402.8` at 31.9% cut) outperforms a citywide **55.3%-cut lockdown (`424.8`)**!

![Cross-city replication across 3 real Delineo geographies](../results/city-scale/figures/fig13_cross_city_replication.png)

*Figure 13.* Universal directional replication across Barnsdall Core (8.8k), Barnsdall–Tulsa Corridor (42.9k), and Brooklyn/Baltimore, MD (112k): occupancy caps beat matched uniform lockdown at every cap level in every city, and structural top-5% targeting achieves >78%–94% reductions at a fraction of citywide lockdown costs.

---

## 9. Limitations, Scope, and Reproduction

### 9.1 Key Limitations

1. **Uncalibrated transmission constants:** Wells–Riley constants (`q = 20`, `p = 0.5`, `ventilation_coeff = 9.0`, `Q_home = 150`) are physical estimates, not fitted to reported case curves. Relative policy rankings and mechanistic trade-offs are far more reliable than absolute attack-rate predictions (`SIMULATION_ENGINE.md`).
2. **30-day mobility horizon:** Platform convenience zones span 720 hours (30 days). At baseline, waves are still growing at day 30 (`active = 878` in Zone 74; `2,343` in Zone 68), so day-30 counts are window totals rather than final epidemic sizes, and lagging DMP hospitalizations/deaths (~14–28 days post-infection) are right-censored.
3. **No behavioral substitution or rebooking:** Turned-away visitors always return home rather than shifting to another venue or a quieter hour; real-world rebooking could flatten peaks further or redistribute risk to neighboring open venues.
4. **Schema asymmetry across older platform zones:** Zone 68 (Brooklyn, MD, generated Aug 2026) predates the `MINS` fractional-dwell exporter, so its absolute POI transmission reflects full-hour visits (consistent with our Zone 74 `fd=False` ablation, which preserved every cap-vs-uniform ranking).
5. **Hospitalized movement quirk & synthetic mobility:** Per `SIMULATION_ENGINE.md`, hospitalized agents stop shedding and inhaling but remain in movement logs; and Delineo populations/schedules are synthetic SafeGraph-derived reconstructions rather than observed individual traces.

### 9.2 Exact Reproduction Commands

All inputs, scripts, tables, figures, and decks are self-contained inside `/Users/winniechan/delineoProj/delineo`:

```bash
cd /Users/winniechan/delineoProj/delineo
# 1. Verify updated local runner & Simulation engine unit tests
.venv/bin/python -m unittest discover -s tests -v
cd ../Simulation && ../delineo/.venv/bin/python -m unittest tests/test_fractional_dwell.py tests/test_engine_movement_interventions.py tests/test_incidence.py tests/test_dmp_required_smoke.py -v

# 2. Run full 3-city validated simulation suite (1,626 runs; uses frozen data/local/city-study/zone{74,71,68}.bulk)
cd /Users/winniechan/delineoProj/delineo
.venv/bin/python -u scripts/city_scale_study.py --zones 74 71 68

# 3. Run statistical bootstrap analysis & table generation
.venv/bin/python -u scripts/analyze_city_scale.py

# 4. Generate all 14 publication figures
MPLCONFIGDIR=/tmp/mpl_cache .venv/bin/python -u scripts/generate_city_figures.py

# 5. Build slide deck & speaker notes directly from the validated report & tables
.venv/bin/python -u scripts/build_city_scale_deck.py
```
