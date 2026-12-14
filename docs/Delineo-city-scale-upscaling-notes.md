# Speaker Notes: Upscaling Chang et al. (2021) to Real Delineo Cities

Deck: `docs/Delineo-city-scale-upscaling.pptx` · Report: `docs/city-scale-upscaling-report.md` · Figures: `results/city-scale/figures/`

## Slide 1: Title

Last week we ran a deep dive on Chang et al. 2021 inside an invented 80-person, two-hall world and found a big caveat: most of the 20% cap's advantage came from fixed-ID admission sealing off 80% of households. This week we asked whether Chang et al.'s findings hold when we scale up by 1,400x into three real cities provided by the Delineo platform: Barnsdall Core (8,773 residents), the Barnsdall-Bartlesville-North Tulsa Corridor (42,899 residents, 3,374 POIs), and dense urban Brooklyn/South Baltimore, MD (111,993 residents, 13,765 POIs). Every simulation uses the updated Simulation engine (commit 369f3c4, with PR #30 fractional dwell on by default) and requires the in-process DMP database with zero fallback timelines across all 1,626 validated 30-day runs.

## Slide 2: Yes — and upscaling reverses last week's admission-rule caveat

Here is the headline up front. First, Chang et al.'s Pareto advantage holds decisively across all three real Delineo cities. In our primary 42,899-person Barnsdall-Tulsa Corridor (Zone 74), a 40% cap reduces infections by 30.6% relative to an exact mobility-matched lockdown (262.6 vs 378.2 secondary infections, winning 29 of 30 paired seeds) and by 14.4% relative to frame-matched hourly uniform thinning. Second, in dense urban Brooklyn/Baltimore (111,993 residents, 13,765 POIs), the 40% cap beats matched lockdown by 44.0% (609.9 vs 1,088.7, 12/12 seeds) and the 60% cap beats lockdown by 47.9%. Third, leak-free targeting of just the top 5% structural-risk venues plus 50% symptomatic self-isolation cuts baseline infections by 83.1% while preserving 79% of city dwell-hours. Fourth, last week's fixed-ID household-sealing artifact vanishes completely at city scale — and fair rotation actually outperforms fixed-ID admission.

## Slide 3: Bridging last week's two-hall world to three real Delineo cities

Last week's experiment isolated mechanisms cleanly, but its 80-person, two-hall world could not test multi-venue mixing, realistic dwell heterogeneity, age-stratified demographics, or heavy-tailed POI distributions. This week we froze three real binary-encoded zones directly from the Delineo platform API, updated delineo_local.py for PR #30's fractional_dwell flag (8/8 local tests + 38/38 engine tests passing), and guarded against an in-place loc_matrix mutation we discovered in disabled_poi.py.

## Slide 4: 1,400× scale-up — plus real behavioral dwell heterogeneity

Panel A shows the log-scale jump from 80 invented adults and 2 halls up to 42,899 residents and 3,374 POIs in Zone 74 and 111,993 residents and 13,765 POIs in Brooklyn/Baltimore. Panel B shows why PR #30 (fractional dwell) matters so much in Zone 74: 34.3% of all POI-hours are partial-hour visits, averaging 48.0 minutes instead of the legacy 60-minute assumption. Dwell varies dramatically by venue type — K-12 schools average 56.7 minutes per listed hour, physician offices 47.6, restaurants 44.0, and retail plazas/supercenters 35 to 38 minutes.

## Slide 5: City-scale Pareto frontier: caps beat uniform cuts at every level

This is the real-city upscale of Chang et al. Extended Data Figure 4 on Zone 74 (n=20 to 30 seeds per point). The blue native occupancy cap curve sits strictly below both the red trip-level uniform lockdown curve and the dashed orange frame-matched hourly uniform curve across every single mobility budget from 80% down to 10%. Because schools and workplaces sustain flat daytime plateaus, a 20% cap removes 60.5% of POI-hours here (vs 42% in Chicago), placing the 40% cap (34.9% cut) closest to Chicago's knee: 262.6 vs 378.2 lockdown (−30.6%). Even more striking: targeted hotspot policies and non-mobility hybrids (green diamonds/crosses and purple stars) punch far below the entire citywide cap frontier, while tight caps converge onto the ~114-case household floor.

## Slide 6: Two mechanisms drive the cap's lead: temporal peaking & venue crowding

Left: paired-seed trajectories for all 30 seeds at the exact 34.9% mobility cut. Native 40% cap beats matched lockdown on 29 of 30 seeds (−30.6%) and beats exact frame-matched hourly uniform thinning on 23 of 30 seeds (−14.4%). Right: stacking the two contrasts cleanly separates why occupancy caps outperform uniform mobility cuts. Moving from 24-hour trip lockdown to frame-matched hourly uniform removes the same hours but concentrates cuts in daytime peak hours — that temporal peaking effect accounts for +71.5 infections (62% of the total lead at 40% cap). Moving from hourly uniform to the occupancy cap clips the densest venues within the same hour — pure spatial crowding nonlinearity (O(n^2/A)) adds another +44.2 infections (38% at 40% cap, and 60% at 60% cap).

## Slide 7: Caps bend the active wave while baseline accelerates past day 30

Left: 30-day cumulative secondary infections with 2.5 to 97.5% individual-run bands. Right: active currently-infectious residents over time. All arms share the initial surge from the 50 seeded index cases peaking around days 8 to 13 inside seed households. After day 15, baseline takes off exponentially (878 residents still latent or shedding at day 30), while Lockdown 40% rebounds weakly, Cap 40% holds flat, and both Native 20% Cap and our low-disruption Top-5% Cap + 50% Self-Isolation portfolio drive active shedding rapidly downward.

## Slide 8: The scale-up reversal: fair rotation beats fixed-ID in a real city

This is our most surprising scientific discovery. Last week, in the 80-person two-hall toy world (left), fixed lowest-ID admission inflated the cap's lead to +14.1 because it sealed off 80% of households, while equal rotation shrank the lead to +3.8. When we test five distinct admission rules at 40% cap on real Zone 74 (right, n=30 seeds), the ordering completely reverses! Maximum rotation (hourly_random: 252.5, lead +54.2 vs hourly uniform and +125.7 vs lockdown) is the BEST rule, followed tightly by daily_lottery (259.3), engine native incumbent-first (262.6), and habitual regulars (265.2). Fixed lowest-ID (292.6) becomes the WORST cap rule — producing +40.1 MORE infections than hourly rotation (95% CI +26.7 to +52.8, losing 26 of 30 seeds) and failing to beat hourly uniform reliably (CI crosses zero). Across four independent daily-lottery schedules, between-schedule SD is just 2.82 vs epidemic SD 36.3.

## Slide 9: Why fixed-ID fails at city scale: no sealing, just county clustering

Why did fixed-ID flip from best in a 2-hall toy world to worst in a 3,374-POI city? Two mechanisms shown here. First (Panel A), household sealing completely disappears: 100.0% of all 42,899 residents and 100.0% of households still visit POIs in every arm (averaging 25 to 44 unique venues over 30 days). Second, because Delineo person IDs are ordered by CBG FIPS code, fixed-ID spikes per-resident dwell inequality (Gini 0.325 at 40% cap and 0.506 at 20% cap vs 0.096 under hourly rotation). Panel B exposes the consequence: fixed-ID packs low-ID Osage and Rogers County residents repeatedly into the same high-risk schools without hitting any 8-person saturation ceiling, driving Osage's attack rate up +58% (8.3 → 13.1 per 1,000) while starving high-ID Washington County (7.3 → 4.3 per 1,000).

## Slide 10: Extreme superspreader concentration across all three cities

Chang et al. famously reported that 10% of POIs accounted for ~85% of POI infections in Chicago (gold star). In our three real Delineo cities, concentration is even steeper: averaged over baseline seeds, just the TOP 1% of POIs account for 75.8% of POI infections in Zone 74 (33 of 3,374 POIs, Gini 0.960), 83.4% in dense urban Brooklyn/Baltimore Zone 68 (137 of 13,765 POIs, Gini 0.985), and 94.4% in Barnsdall Core Zone 71 (6 of 692 POIs, Gini 0.987). Panel B shows the top 8 individual venues in Zone 74 — seven K-12 schools plus one dense corporate office — and how a 40% or 20% cap collapses every single hotspot by >85% to 98%.

## Slide 11: K–12 schools drive 65% of POI spread in both Oklahoma and Baltimore

Panel A decomposes Zone 74's POI infections by NAICS category under both legacy full-hour dwell (beige) and new fractional dwell (teal). Just 24 K-12 schools (7.0% of dwell-hours) produce 307.7 baseline POI infections — 65.6% of all POI transmission! Remarkably, the exact same 65.3% school share appears in dense urban Brooklyn/Baltimore (Zone 68: 40 schools = 910.7 of 1,394.9 POI infections). Panel B shows the physics: schools combine high simultaneous occupancy, modest floor area (median 2,955 m²), and 56.7-minute hourly dwell, producing 45.8 infections per 100,000 dwell-hours — 27x higher than Physician Offices (1.7) and 20x higher than Restaurants (2.3).

## Slide 12: Leak-free hotspot targeting + self-isolation shatter citywide caps

Can policymakers exploit this extreme superspreader skew without cheating using epidemic outputs? Yes! We ranked all 3,374 POIs strictly from baseline mobility and floor area alone (sum of w*(w-1)/area, zero epidemic leakage). Capping just the top 1% structural-risk venues (33 POIs; 99% of city venues untouched; 10.7% dwell loss) cuts infections −71.2% (318 cases), beating a citywide 50% cap. Closing only the 24 schools (7.0% dwell loss) matches a 35%-cut citywide lockdown (370 vs 378). On the non-mobility side, 50% masking achieves −65.0% at 0% mobility loss, and 50% symptomatic self-isolation cuts −47.7% at 0.09% mobility loss. Combining Top-1% Cap + 50% Self-Isolation achieves −80.3% (218 cases) at 10.8% dwell loss; Top-5% Cap + 50% Self-Isolation achieves −83.1% (187 cases) at 21.3% loss — matching a 61% citywide lockdown at one-third the mobility cost.

## Slide 13: Simulator update (PR #30): fractional dwell cuts risk 27% & shifts hotspots

We directly ablated the updated simulator's new fractional_dwell feature across 20 paired seeds on Zone 74. Panel A shows that enabling fractional_dwell cuts baseline secondary infections by −26.8% (1,476.5 → 1,081.4, lower on 20/20 seeds) while leaving the Cap > Uniform ranking completely intact (−32.2% vs −30.6% at 40% cap). Panel B reveals why this simulator update is epidemiologically vital: because pairwise Wells-Riley exposure scales quadratically with dwell fraction (f_i * f_k), short-dwell categories plunge — Restaurants −59.5%, Air Transport −59.0%, Real Estate/Retail −58.4%, Physician Offices −47.4% — while full-hour K-12 Schools drop only −11.4%. Ignoring partial-hour dwell overstates brief commercial stops and understates schools' share of POI spread (51.7% legacy vs 65.6% with MINS).

## Slide 14: Robust across 4× ventilation and open-system outside commuters

Two major physical assumptions could challenge any closed-city finding: uncalibrated indoor ventilation (ventilation_coeff = 9.0) and zero outside commuter introductions. Panel A sweeps ventilation 4x from half air (vc = 4.5, baseline 3,328) to double air (vc = 18.0, baseline 440): the 40% cap beats matched lockdown at every level, and worse indoor air AMPLIFIES the cap's relative advantage from −19.8% → −30.6% → −43.9% (15/15 seeds). Panel B turns on the engine's open-system External FOI using every POI's real catchment_fj at 0.5% external prevalence: baseline explodes 10.8x to 11,736 infections (27.4% attack rate), yet Cap 40% beats Lock 40% by +1,423 infections (−34.1%, 15/15 seeds) and Cap 20% beats Lock 20% by +598 (−41.5%, 15/15 seeds).

## Slide 15: What Delineo sees beyond metapopulations: home floor & senior spillover

Agent-level simulation with explicit households and demographic DMP progression reveals two crucial insights Chang et al.'s metapopulation cannot report. Panel A shows the irreducible household residual floor: as venue caps cut POI spread from 469 down to 2 cases, the home-attributed share climbs from 57.5% to 98.1%, plateauing near ~114 home infections from the 50 seed households. Panel B shows real age-stratified attack rates: youth 0–17 suffer 87.5 infections per 1,000 (students 107.3/1k, 5.5x workers). Closing only the 24 schools slashes youth infections −86.3% AND indirectly cuts senior (65+) infections by −52.8% (20.6 → 9.7/1k) by blocking household introductions — and Top-5% Cap + Self-Isolation cuts 65+ infections −76.0%.

## Slide 16: Spatial equity across 30 CBGs: fair caps cut risk everywhere

Zone 74 spans 30 Census Block Groups across rural Osage County (Barnsdall), suburban North Tulsa, and Washington County (Bartlesville). At baseline (colored circles), infection rates span 16.7 to 37.9 per 1,000 (p90:p10 = 1.78x). Both Native 40% Cap (teal squares) and our Top-5% Cap + 50% Self-Isolation hybrid (dark green diamonds) pull infection rates down across all 30 CBGs uniformly. By contrast, Fixed-ID 40% Cap (red X markers) leaves low-ID Osage and Rogers CBGs elevated while cutting Washington CBGs sharply — creating a 12.7x p90:p10 geographic disparity.

## Slide 17: Replicates across rural town, regional corridor, and urban Baltimore

Finally, does all of this hold outside Barnsdall-Tulsa? Panel A compares the cap's percentage reduction vs matched uniform lockdown across all three real geographies at 60%, 40%, and 20% caps. Every single city, at every single cap level, shows a large, statistically decisive cap advantage: −39% to −66% in Barnsdall Core (Zone 71, 20/20 seeds), −21% to −31% in Barnsdall-Tulsa (Zone 74), and −28% to −48% in dense urban Brooklyn/South Baltimore, MD (Zone 68, 111,993 residents, 13,765 POIs, winning 12/12 seeds at every level!). Panel B shows Zone 68's policy stack: capping at 60% removes just 10.9% of POI-hours yet prevents 956 more infections than matched lockdown (1,042 vs 1,998); and Top-5% Targeted Cap (403 cases at 31.9% cut) beats a citywide 55.3%-cut lockdown (425 cases).

## Slide 18: Takeaways, limitations, and next steps for Delineo

To summarize: upscaling Chang et al. 2021 to three real Delineo cities confirms that peak-occupancy caps robustly beat matched uniform mobility cuts — not because of household sealing (which disappears at city scale), but through genuine temporal peak-clipping and cross-venue crowding nonlinearity. Even better, leak-free structural targeting of the top 1 to 5% densest venues paired with symptomatic self-isolation dominates every citywide cap on the Pareto frontier. Important limitations remain: Wells-Riley ventilation constants are uncalibrated physical estimates, 30-day waves are right-censored (truncating lagging hospitalizations), turned-away visitors go straight home rather than rebooking to quieter hours or alternate venues, and Zone 68 predates MINS. Next steps: regenerate Baltimore/Frederick zones with MINS, calibrate ventilation_coeff against real 2021 case time series, extend horizons to 60–90 days, and model visitor rebooking.

## Slide 19: Validation audit, provenance, and code updates

Appendix slide summarizing every integrity check across all 1,626 runs. Zero silent fallbacks, 100% hourly incidence conservation, verified zero-seed controls on Zones 74 and 68, bit-exact repeatability on seed 201, SHA-256 hashes of all inputs and DMP database, and passing unit tests on both the updated local runner and the Simulation engine.

## Slide 20: Zone 74 complete paired contrasts (frontier & admission rules)

Reference numeric table of key Zone 74 paired bootstrap contrasts (20,000 resamples over simulation seeds), including both raw and dwell-weighted mobility cuts, means, paired differences, 95% bootstrap confidence intervals, percentage reductions, and seed win counts.

## Slide 21: Cross-city synthesis across four scales (80 to 112k residents)

Side-by-side comparison spanning last week's 80-person two-hall toy world and all three real Delineo platform geographies, highlighting universal replication of both superspreader concentration and the occupancy-cap Pareto advantage.

## Slide 22: Updated engine physics & statistical definitions

Summary of exact Wells-Riley equations with PR #30 fractional dwell, DMP state mapping, structural risk scoring without data leakage, and paired bootstrap conventions used throughout the research report and deck.
