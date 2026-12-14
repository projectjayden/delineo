# Speaker Notes: Delineo Final Capstone (figures version)

Talk ~9:20 over 15 slides · 5 min Q&A with backup slides 16–27.

## Slide 1 · Does Chang et al. (2021) hold in Delineo?

[0:00–0:20 · 20 sec]

TALKING POINTS
• Jayden Zhang and Xuanyi Wang, Delineo Use Cases team
• One question: does Chang et al. (Nature 2021) hold when every person is simulated?
• 80 invented people → 5 real U.S. cities

SCRIPT
Hi everyone, we're Jayden Zhang and Xuanyi Wang from the Delineo Use Cases team. This semester we asked one question: does Chang et al.'s well-known Nature 2021 mobility result still hold inside Delineo, where every person is simulated individually? We'll take you from 80 invented people to five real U.S. cities.

## Slide 2 · Chang et al. said: cap crowded places, don't cut all trips

[0:20–1:00 · 40 sec]

TALKING POINTS
• Chang: capping how full a venue gets beats removing the same visits evenly
• ~10% of venues → ~85% of spread in Chicago
• Their model can't see turned-away people, households or disease clocks
• Goals: reproduce, scale up, extend interventions

SCRIPT
Chang et al. showed that capping how full each venue can get prevents more infections than removing the same visits evenly, and that a small set of venues drives most of the spread. But their model works with group totals: a turned-away visit just disappears, with no household to go home to and no disease clock. Delineo simulates individuals, households and real disease timelines, so it can test exactly those gaps. Our goals: make every run reproducible, scale from a toy world up to real cities, and extend to new interventions.

## Slide 3 · 

[1:00–1:45 · 45 sec]

TALKING POINTS
• One Python script per study, five steps
• Design → Validate → Simulate → Export → Analyze
• Validate, Simulate and Export loop over every arm × seed
• Network blocked, DMP local; paired-seed bootstrap 95% CIs

SCRIPT
Here's our pipeline; each study is one Python script. Design builds the people, homes, venues and hourly movement for every policy arm. Validate, in delineo_local.py, checks the inputs strictly and logs the hashes, engine commit and seed. Simulate runs the JHU engine directly, with the network blocked and the disease database local. Export writes hourly states, infections by venue, and a manifest marking each run complete or failed. Those middle steps loop over every arm and seed. Finally, Analyze pairs runs by seed and computes bootstrap confidence intervals.

## Slide 4 · One semester: from 80 invented people to 5 real U.S. cities

[1:45–2:10 · 25 sec]

TALKING POINTS
• Oct: local runner · Late Oct–Nov: toy world
• Late Nov: 3 real cities · Dec: viruses, papers, 5 cities
• ~3,880 validated runs

SCRIPT
Here's the semester. In October we built our local runner, then spent several weeks in a toy world of 80 people and two halls. In late November we scaled into three real Delineo cities, and this month we added four viruses, five published interventions and two more cities: about 3,880 validated runs in all.

## Slide 5 · In the toy world, the cap's lead depended on who got in

[2:10–2:45 · 35 sec]

TALKING POINTS
• 20% cap beat a uniform cut by 14 infections, with fixed lowest-ID admission
• Only 2 of 10 households ever entered the hall → outbreak capped by construction
• Fair rotation: lead shrank to 3.8 → we needed real cities

SCRIPT
Our first result was a warning. In the toy world, a 20% cap beat a uniform cut by 14 infections, but the engine admitted the same lowest-ID people every day. Only 2 of 10 households ever got into the hall, so the cap was sealing households off. With fair rotation the lead fell to 3.8. In a tiny world, who gets in mattered more than crowding, so we needed real cities.

## Slide 6 · In a real city, caps beat lockdown at every level

[2:45–3:40 · 55 sec]

TALKING POINTS
• Barnsdall–Tulsa: 42,899 people, 3,374 venues
• Blue cap curve below red lockdown and orange hourly thinning at every level
• 40% cap: 263 vs 378 (−31%, 29/30 seeds); −14% vs hourly thinning
• ~114-case household floor; green targeted points beat the whole curve

SCRIPT
So we scaled up into the Barnsdall–Tulsa corridor: almost 43,000 people and 3,374 real venues. The red line removes whole trips evenly, the dashed orange line thins every hour evenly, and blue is the occupancy cap. Blue sits below both at every level. At a 40% cap that's 263 versus 378 infections, 31% fewer on 29 of 30 paired seeds, and 14% fewer than hourly thinning. Below a 20% cap, everything hits a floor of about 114 infections that happen at home. And the green points, caps on only the riskiest venues, sit below the entire citywide curve.

## Slide 7 · At city scale, the toy-world admission caveat reversed

[3:40–4:15 · 35 sec]

TALKING POINTS
• Left: toy world, fixed admission looked best
• Right: real city, 100% of households stay connected
• Fair hourly rotation is now best (+54 vs hourly uniform)
• Fixed-ID is worst: +40 infections vs rotation (IDs ordered by neighborhood)

SCRIPT
Remember the toy-world warning? On the left is that toy world, where fixed admission looked best. On the right is the real city. With 3,374 venues every household stays connected, and the ranking flips. Fair hourly rotation becomes the best rule, 54 infections better than hourly thinning, and fixed-ID becomes the worst, 40 infections behind rotation, because Delineo's IDs are ordered by neighborhood, so it keeps favoring the same county.

## Slide 8 · A few venues carry most of the spread, mostly schools

[4:15–4:55 · 40 sec]

TALKING POINTS
• Top 1% of venues = 76–94% of venue infections (Chang star: top 10% ≈ 85%)
• 7 of the 8 worst venues in Barnsdall–Tulsa are schools; caps collapse every one
• 24 K–12 schools: 7% of visit-hours, 66% of venue infections

SCRIPT
Why do caps work? Because spread is extremely concentrated. On the left, each curve is a city: the top 1% of venues cause 76 to 94 percent of venue infections, steeper than Chang's Chicago star, where the top 10% caused 85%. On the right, seven of the eight worst venues in Barnsdall–Tulsa are schools, and a 40% cap collapses every one. Overall, 24 K–12 schools are 7% of visit-hours but 66% of venue infections.

## Slide 9 · Caps cut all four viruses; self-isolation let the stealthier one win

[4:55–5:45 · 50 sec]

TALKING POINTS
• 4 official DMP viruses: Delta, Omicron, COVID default, Measles
• Cap bars (blue, green) tallest for every virus; self-isolation (purple) weakest
• Delta + Omicron together: self-isolation cuts Delta, misses Omicron → share 53% → 75%
• 40% cap cuts both: 350 → 40 infections, no co-infections

SCRIPT
Next we ran four official DMP viruses. On the left, the blue and green cap bars are the tallest for every virus. Self-isolation, in purple, is the weakest, and weakest of all for Measles, which spreads for days before symptoms. On the right, Delta and Omicron spread in the same city. Self-isolation cuts Delta, in red, but barely touches Omicron, in blue, so Omicron's share rises from 53% to 75%: isolation selects for the stealthier variant. A 40% cap cuts both, from 350 infections down to 40.

## Slide 10 · Published interventions beat citywide restrictions at 0–24% mobility cost

[5:45–6:30 · 45 sec]

TALKING POINTS
• Five published interventions placed on the same mobility frontier
• Below the curves = beats any citywide restriction
• Household quarantine and HEPA sit far below at ~100% mobility kept
• Vaccines (Bubar 2021): students & hubs first → fewest cases (392); seniors first → fewest senior hospitalizations (3.6)

SCRIPT
Caps work, but they remove a third of venue time, so we tested five published interventions. Here they're placed on the same frontier, and anything below the curves beats a citywide restriction. Household quarantine and HEPA filters sit far below, at almost no mobility lost. On the right is the vaccine trade-off from Bubar et al. in Science: with the same 20% supply, vaccinating students and crowded-hub visitors gives the fewest total cases, 392, while seniors first gives the fewest senior hospitalizations, 3.6.

## Slide 11 · Two near-zero-disruption levers: quarantine households, clean the air

[6:30–7:10 · 40 sec]

TALKING POINTS
• Aleta 2020: whole-household quarantine vs isolating only the sick person
• 50%: 317 vs 569 · 80%: 180 vs 362, at under 0.2% of visits lost
• Bazant & Bush 2021: 3× clean air at 24 schools −51%; top 5% of venues ~−62% (OK and Des Moines)
• Zero venues closed

SCRIPT
Two levers stood out. On the left, Aleta et al.: quarantining the whole household when one member gets symptoms cuts infections nearly in half compared with isolating just that person, 317 versus 569 at 50% compliance, and down to 180 at 80%, while losing under 0.2% of visits. On the right, Bazant and Bush: tripling clean air at just the 24 schools cuts spread 51%, and at the top 5% of venues about 62% in both Oklahoma and Des Moines, without closing anything.

## Slide 12 · The cap never lost in any of the five cities

[7:10–7:50 · 40 sec]

TALKING POINTS
• 5 cities, 4 states, 6.9k–112k people
• Cap never lost to a matched lockdown (15/15 comparisons won or tied)
• Havre: 99.7% infected at baseline, only the 20% cap separates (−57%)
• Capping only the top 5% of venues: −73% to −94% in 4 of 5 cities

SCRIPT
Finally, five real cities in four states. On the left, each bar is how much better the cap did than a matched lockdown, and it never lost. Havre, Montana is the edge case: nearly everyone there gets infected without intervention, so only the tight 20% cap separates, by 57%. On the right, capping only the riskiest 5% of venues cuts infections 73 to 94 percent in four of the five cities, with most venues untouched.

## Slide 13 · What we hand back to Delineo

[7:50–8:20 · 30 sec]

TALKING POINTS
• Flagship use case: a Nature result reproduced in real cities
• 3 engine issues found (matrix edit, Measles states, snapshot)
• First city-scale test of fractional dwell and native interventions
• Reusable tooling for the next team

SCRIPT
How does this feed back into Delineo? It's a flagship use case: a Nature result reproduced and extended in real cities. Because we audited every run, we caught three engine issues, including the Measles bug, which go to the Simulation team. We gave fractional dwell and native interventions their first city-scale test. And we're leaving tested tooling the next team can run on day one.

## Slide 14 · What we learned, and our limits

[8:20–8:55 · 35 sec]

TALKING POINTS
• Never trust a silent default (4-hour fallback clock)
• Small worlds can mislead (fixed-ID flipped)
• Audit every run automatically
• Limits: uncalibrated air, 30-day window, no rebooking → comparisons, not forecasts

SCRIPT
Three lessons. Never trust a silent default: our early studies quietly used a 4-hour disease clock, so now a run fails without a real timeline. Small worlds can mislead: the admission rule that looked best with two halls was worst in a real city. And audit everything automatically; that's how we found the engine bugs. Our limits: ventilation isn't calibrated to case data, 30 days cuts off late hospitalizations, and turned-away people don't rebook, so these are comparisons, not forecasts.

## Slide 15 · Caps held up. Here's where the next team goes.

[8:55–9:20 · 25 sec]

TALKING POINTS
• Wrap: Chang's finding held in 5 cities and 4 viruses
• Cheapest levers: household quarantine, cleaner air at key venues
• Next: upstream fixes, fresh city data, calibrate & run longer, rebooking
• Thank you → questions

SCRIPT
To wrap up: in Delineo, Chang et al.'s core finding held in five cities and for four viruses, and the cheapest levers were household quarantine and cleaner air at a few key venues. Next, the team should submit our upstream fixes, refresh the older city data, calibrate and run longer, and model rebooking. Thank you, we're happy to take questions.

## Slide 16 · Validation audit: how we know the runs are right (backup)

Use if asked how we know the simulations are trustworthy. Key points: required DMP timelines with zero fallbacks, conservation checks every hour, zero-seed controls, bit-exact repeat, hashed inputs, and paired-seed bootstrap statistics.

## Slide 17 · All five literature interventions on Barnsdall–Tulsa (Delta, n = 20) (backup)

Full table behind slide 9. A/B cohorts beat a random 50% cap at the same venues by 21.6% (17/20 seeds). The adaptive cap gets −71% while restricting about a third fewer visit-hours than a day-0 cap.

## Slide 18 · Five-city detail: cap vs matched lockdown at each level (backup)

Use if asked about generalization. Havre is the edge case: at baseline nearly everyone gets infected within 30 days, so loose caps can't separate from lockdown; at a 20% cap the difference is 2,783 fewer infections.

## Slide 19 · Why caps win: they clip crowded venues, not just busy hours (backup)

Use if asked why caps beat lockdown. Left: per-seed trajectories at a 34.9% cut, cap beats lockdown on 29/30 seeds and hourly thinning on 23/30. Right: the cap's edge over lockdown splits into timing (peak-clipping) and venue crowding; crowding is 60% of the edge at a 60% cap, 38% at 40%, 32% at 20%.

## Slide 20 · Epidemic curves: every policy bends the curve after the seed peak (backup)

Use if asked about dynamics. The 50 seed cases peak around days 8–12 under every arm; after that the baseline keeps accelerating (878 active at day 30) while caps and targeted policies flatten. The policies separate in the second half of the month.

## Slide 21 · Targeted policies: most of the protection for a fraction of the mobility (backup)

Use if asked about targeting. Top-5% cap at 20% plus 50% self-isolation: −83% at 21% of dwell-hours removed, matching a 61% citywide lockdown (−84%). Closing only the 24 schools: −67% at 7% removed. Masking 50%: −65% at no mobility cost.

## Slide 22 · Schools drive 65.6% of venue spread: long stays in tight rooms (backup)

Use if asked why schools. 24 schools cause 307.7 venue infections (65.6%) with fractional dwell; average stay 56.7 minutes, the longest of any category, in modest floor area. Risk density 45.8 per 100k dwell-hours, about 27× physician offices (1.7).

## Slide 23 · Tight caps expose a ~114-case home floor; school control shields seniors (backup)

Use if asked about limits of caps or about age groups. Left: as caps tighten, venue infections vanish and home share rises from 58% to 98%: a household floor of ~114 cases. Right: youth carry the baseline burden; closing schools cuts seniors' rate 53% and top-5% cap plus self-isolation 76%.

## Slide 24 · Equity: caps lower risk evenly; fixed-ID creates a 12.7× gap (backup)

Use if asked about fairness. Ranked by baseline rate, every block group falls under the native 40% cap (p90:p10 = 4.2×). Fixed-ID admission spreads them out to a 12.7× gap, hurting low-ID Osage block groups most.

## Slide 25 · Why fixed-ID flipped from best to worst at city scale (backup)

Left: all residents and households still visit venues in every arm, so there's no household sealing; but fixed-ID makes access far more unequal (Gini 0.325 vs 0.096 under hourly rotation). Right: low-ID Osage County's infection rate rises from 8.3 to 13.1 per 1,000, while high-ID Washington County drops to 4.3.

## Slide 26 · Engine update PR #30: counting real minutes changes where risk sits (backup)

Turning on fractional dwell cuts baseline infections 26.8% (1,476.5 → 1,081.4, 20/20 seeds) but leaves the cap-beats-lockdown ranking intact (−32.2% vs −30.6%). Short-stay venues like restaurants drop about 59%; schools only 11%, which is why schools' share rises to 66%.

## Slide 27 · Robust to 4× ventilation and to outside infections (backup)

Left: across a 4× range of indoor air quality the 40% cap beats matched lockdown at every level, and worse air makes the cap's advantage larger (−19.8% → −30.6% → −43.9%). Right: with outside commuters bringing infection in, baseline grows about 11×, yet the 40% cap still beats lockdown by 1,423 infections (15/15 seeds).
