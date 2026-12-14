# Speaker Notes: Delineo Final Capstone (10-minute version)

Deck: `docs/Delineo-Final-Capstone-10min.pptx` · Talk ~9:45 over 14 slides · 5 min Q&A with backup slides 15–20.

## Slide 1 · 

[0:00–0:30 · 30 sec]

TALKING POINTS
• Introduce yourselves: Jayden Zhang and Xuanyi Wang, Delineo Use Cases team
• One question all semester: does Chang et al. (Nature 2021) hold when every person is simulated?
• Preview: 80 invented people → 5 real U.S. cities

SCRIPT
Hi everyone, we're Jayden Zhang and Xuanyi Wang from the Delineo Use Cases team. This semester we chased one question: does the best-known mobility result in COVID modeling, Chang et al. in Nature 2021, still hold inside Delineo, where every person is simulated individually? We'll take you from 80 invented people to five real U.S. cities, and show what held, what surprised us, and what we're handing back to the platform.

## Slide 2 · 

[0:30–1:20 · 50 sec]

TALKING POINTS
• Chang's claim: capping how full a venue gets beats removing the same visits evenly
• And a few venues cause most of the spread (~10% → ~85% in Chicago)
• Their model can't see turned-away people, households or disease clocks; Delineo can
• Our 3 goals: reproduce, scale up, extend

SCRIPT
Here's where we started. Chang et al. showed that capping how full each venue can get prevents more infections than removing the same number of visits evenly across a city. They also found that a small set of venues drives most of the spread. But their model works with group totals. When someone is turned away from a venue, that visit simply disappears; there's no household to send them home to, and there's no disease clock. Delineo simulates individuals, households and real disease timelines, so it can test exactly those gaps. That gave us three goals: make runs reproducible, scale from a toy world up to real cities, and extend the test to more viruses, interventions and cities.

## Slide 3 · 

[1:20–2:10 · 50 sec]

TALKING POINTS
• 4 steps: freeze inputs → run offline → require real disease clocks → audit every run
• Same random seeds across policies, so comparisons are apples to apples
• 1.3 s for a 30-day run of a 43,000-person city
• Zero fallback timelines; every infection accounted for

SCRIPT
Our method has four steps. First, we pull each city's data from the Delineo API once and lock it with hashes, so every run uses identical inputs. Second, our local runner calls the Simulation engine directly, with no website and no network. Third, we require real disease timelines from the DMP database; if one is missing, the run fails instead of quietly using a default clock. Fourth, we audit every run: each infection is traced to a home or a venue, and every policy is compared on the same random seeds. The result is fast and trustworthy. A 30-day run of a 43,000-person city takes about 1.3 seconds, and we had zero fallback timelines across the whole semester.

## Slide 4 · 

[2:10–2:40 · 30 sec]

TALKING POINTS
• Oct: website → our own local runner
• Late Oct–Nov: toy world, 80 people and 2 halls
• Late Nov: 3 real Delineo cities
• Dec: 4 viruses, 5 published interventions, 5 cities · ~3,880 runs total

SCRIPT
Here's the arc of the semester. In October we moved from website runs to our own local runner. Then we spent several weeks in a controlled toy world of 80 people and two halls. In late November we scaled up into three real Delineo cities, and this month we added four viruses, five interventions from the literature, and two more cities. That's about 3,880 validated runs in total, and the results follow that same order.

## Slide 5 · 

[2:40–3:25 · 45 sec]

TALKING POINTS
• 20% cap beat a uniform cut by 14 infections, with fixed lowest-ID admission
• Network picture: only 2 of 10 households ever entered the hall → outbreak capped at 14
• Fair rotation shrank the lead to 3.8
• Lesson: small worlds can mislead → we needed real cities

SCRIPT
Our first big result was a warning. In the toy world, a 20% cap beat a uniform cut by 14 infections. But the engine was admitting the same lowest-ID people every day. When we drew who actually entered the hall, only 2 of 10 households ever got in, so the outbreak couldn't grow past 14 people. The cap wasn't just reducing crowding; it was sealing off households. With a daily lottery the lead fell to 9.5, and with fair rotation it fell to 3.8. In a tiny world, most of the cap's advantage came from who was allowed in. That's why we needed real cities.

## Slide 6 · 

[3:25–4:20 · 55 sec]

TALKING POINTS
• Barnsdall–Tulsa: 42,899 people, 3,374 venues
• Blue cap line sits below red lockdown line at every level
• 40% cap: 263 vs 378 infections (−31%), won 29 of 30 seeds; still −14% vs hour-by-hour thinning
• Twist: nobody gets sealed off; fair rotation is now the BEST rule, fixed-ID the worst

SCRIPT
So we scaled up into the Barnsdall–Tulsa corridor: almost 43,000 residents and 3,374 real venues. The x-axis is how much venue time we remove; the y-axis is infections by day 30. Blue is the occupancy cap, red is a lockdown that removes the same visit-hours evenly. Blue is below red at every level. At a 40% cap that's 263 versus 378 infections, about 31% fewer, and the cap won on 29 of 30 paired seeds. It even beats hour-by-hour thinning by 14%. And here's the twist: in a real city nobody gets sealed off. Fair rotation, which looked weakest in the toy world, is now the best admission rule, and fixed-ID is the worst, because Delineo's IDs are ordered by neighborhood. The details are in the backup slides.

## Slide 7 · 

[4:20–5:00 · 40 sec]

TALKING POINTS
• Top 1% of venues = 76–94% of venue infections (Chang: top 10% ≈ 85%)
• 24 K–12 schools: 7% of visit-hours, 66% of venue infections
• Same 65% school share in Baltimore
• Why caps work: they clip exactly those crowded hours

SCRIPT
Why do caps work so well? Because the spread is extremely concentrated. Chang et al. found that in Chicago the top 10% of venues caused about 85% of venue infections. In Delineo it's even steeper: just the top 1% of venues cause 76 to 94 percent, depending on the city. And most of those venues are schools. In Barnsdall–Tulsa, 24 K–12 schools make up 7% of venue visit-hours but 66% of venue infections, and we see the same 65% in Baltimore. They're crowded, not very big, and people stay the whole hour. A cap clips exactly those crowded hours.

## Slide 8 · 

[5:00–5:50 · 50 sec]

TALKING POINTS
• 4 official DMP viruses: Delta, Omicron, default COVID, Measles
• Teal cap bars are tallest for every virus; self-isolation weakest (esp. Measles)
• Delta + Omicron together: self-isolation cut Delta 61%, missed Omicron → share 53% → 75%
• Cap cut both: −88%. Found + patched a Measles state bug along the way

SCRIPT
Is this only a Delta result? We ran four official DMP pathogens: Delta, Omicron, default COVID, and age-stratified Measles. On the left, the teal cap bars are the tallest for every virus. Self-isolation is the weakest lever, and weakest of all for Measles, which spreads for days before symptoms. On the right we ran Delta and Omicron at the same time in one city. Isolating symptomatic people cut Delta by 61% but barely touched Omicron, because so many Omicron cases have no symptoms. Omicron's share jumped from 53% to 75%: isolation effectively selected for the stealthier variant. The cap doesn't care about symptoms, and it cut both by 88%. Along the way we found that the engine drops Measles' presymptomatic states, and we patched it.

## Slide 9 · 

[5:50–6:40 · 50 sec]

TALKING POINTS
• Gray bar = citywide 40% cap for reference (35% of visits lost)
• Whole-household quarantine (Aleta 2020): −83% with only 0.2% of visits lost
• HEPA at 24 schools: −51%; at top 5% of venues: −63%, nothing closed
• Vaccine trade-off (Bubar 2021): students first → fewest cases; seniors first → fewest senior hospitalizations

SCRIPT
Caps work, but they remove a third of the city's venue time. So we implemented five published interventions to look for cheaper levers. The gray bar is a citywide 40% cap, for reference. The standout is household quarantine from Aleta et al.: when one person gets symptoms, the whole household stays home. At 80% compliance it cut infections 83%, better than the citywide cap, while losing only 0.2% of visits. Upgrading air with HEPA filters at just the 24 schools cut spread in half, and at the top 5% of venues by 63%, without closing anything. We also reproduced the vaccine trade-off from Bubar et al. in Science: with the same supply, vaccinating students and hub visitors minimizes total cases, while seniors-first minimizes senior hospitalizations.

## Slide 10 · 

[6:40–7:20 · 40 sec]

TALKING POINTS
• Added Des Moines, IA and Havre, MT → 5 cities, 4 states, 7k–112k people
• Cap won or tied in all 15 city × cap-level comparisons, usually by 20–65%
• Havre: almost everyone gets infected, so only the tight 20% cap helps (−57%)
• Capping only the top 5% of venues: −73% to −94% in 4 of 5 cities

SCRIPT
Finally, does this depend on one place? We added Des Moines, Iowa and Havre, Montana, for five real cities in four states, from about 7,000 to 112,000 people. In every city, at every cap level, the cap did at least as well as the matched lockdown, and usually 20 to 65 percent better. The one weak spot is Havre, where almost everyone gets infected without intervention, so loose caps can't change much, but a tight 20% cap still cut infections by 57%. And capping only the riskiest 5% of venues cut spread by 73 to 94 percent in four of the five cities.

## Slide 11 · 

[7:20–7:55 · 35 sec]

TALKING POINTS
• Optional live: cd delineo && .venv/bin/python scripts/live_demo.py
• Baseline 1,000 → 40% cap 267 (−73%) → HEPA top 5% 402 (−60%, nothing closed)
• Under 6 seconds total; accounting check + 0 fallbacks
• Single seed: an illustration, not the averaged results

SCRIPT
Here's what the tooling looks like in practice. One command runs three full 30-day simulations of the 43,000-person city back to back. Baseline gives 1,000 infections. A 40% occupancy cap gives 267, about 73% fewer. HEPA upgrades at only the riskiest 5% of venues give 402, 60% fewer, without closing a single venue. The whole thing takes under six seconds, and every run checks its own infection accounting. This is one seed, so treat it as an illustration; the earlier slides average 15 to 30 seeds.

## Slide 12 · 

[7:55–8:30 · 35 sec]

TALKING POINTS
• A flagship use case: Delineo reproduces and extends a Nature result
• 3 engine issues found (in-place matrix edit, Measles states, snapshot artifact)
• First city-scale test of fractional dwell and native movement interventions
• Tested tooling the next team can run on day one

SCRIPT
How does this feed back into Delineo? Four ways. First, it's a flagship use case: Delineo reproducing and extending a Nature result in real cities. Second, because we audited every run, we caught three concrete engine issues, including the Measles bug and a function that edits a shared matrix in place, and those are going to the Simulation team. Third, we gave the newest engine features, fractional dwell and native movement interventions, their first city-scale test. And fourth, we're leaving tested tooling the next team can run on day one.

## Slide 13 · 

[8:30–9:10 · 40 sec]

TALKING POINTS
• Never trust a silent default (4-hour fallback clock)
• Small worlds can mislead (fixed-ID flipped)
• Audit every run automatically (that's how we found the bugs)
• Limits: uncalibrated air, 30-day window, no rebooking → comparisons, not forecasts

SCRIPT
Three lessons. One: never trust a silent default. Our early timing studies were quietly using a 4-hour disease clock, so now a run fails if it can't get a real timeline. Two: small worlds can mislead. The admission rule that looked best with two halls was the worst in a real city. Three: audit everything automatically; that's how we found the engine bugs. And some honest limits: our ventilation constants aren't calibrated to case data, 30 days cuts off late hospitalizations, and turned-away people go home instead of rebooking. So read these results as comparisons between policies, not forecasts.

## Slide 14 · 

[9:10–9:45 · 35 sec]

TALKING POINTS
• One-line wrap: Chang's finding held in 5 cities and 4 viruses
• Cheapest levers: household quarantine and cleaner air at key venues
• Next team: upstream fixes, fresh city data, calibrate + run longer, model rebooking
• Thank you → open for questions

SCRIPT
To wrap up: in Delineo, Chang et al.'s core finding held, in five real cities and for four viruses, and the cheapest levers turned out to be household quarantine and cleaner air at a few key venues. For the next team, the steps are clear: submit our two small upstream fixes, regenerate the older cities with measured dwell data, calibrate ventilation and run longer, and let turned-away visitors rebook. Everything is saved in the delineo repository. Thank you, and we're happy to take questions.

## Slide 15 ·  (backup)

Use if asked how we know the simulations are trustworthy. Key points: required DMP timelines with zero fallbacks, conservation checks every hour, zero-seed controls, bit-exact repeat, hashed inputs, and paired-seed bootstrap statistics.

## Slide 16 ·  (backup)

Full table behind slide 9. A/B cohorts beat a random 50% cap at the same venues by 21.6% (17/20 seeds). The adaptive cap gets −71% while restricting about a third fewer visit-hours than a day-0 cap.

## Slide 17 ·  (backup)

Use if asked about generalization. Havre is the edge case: at baseline nearly everyone gets infected within 30 days, so loose caps can't separate from lockdown; at a 20% cap the difference is 2,783 fewer infections.

## Slide 18 ·  (backup)

Left: all residents and households still visit venues in every arm, so there's no household sealing; but fixed-ID makes access far more unequal (Gini 0.325 vs 0.096 under hourly rotation). Right: low-ID Osage County's infection rate rises from 8.3 to 13.1 per 1,000, while high-ID Washington County drops to 4.3.

## Slide 19 ·  (backup)

Turning on fractional dwell cuts baseline infections 26.8% (1,476.5 → 1,081.4, 20/20 seeds) but leaves the cap-beats-lockdown ranking intact (−32.2% vs −30.6%). Short-stay venues like restaurants drop about 59%; schools only 11%, which is why schools' share rises to 66%.

## Slide 20 ·  (backup)

Left: across a 4× range of indoor air quality the 40% cap beats matched lockdown at every level, and worse air makes the cap's advantage larger (−19.8% → −30.6% → −43.9%). Right: with outside commuters bringing infection in, baseline grows about 11×, yet the 40% cap still beats lockdown by 1,423 infections (15/15 seeds).
