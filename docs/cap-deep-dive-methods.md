# Occupancy cap deep dive: methods, results, limitations

Deck: [Delineo-cap-dmp-deep-dive.pptx](Delineo-cap-dmp-deep-dive.pptx) (PDF beside it). Speaker notes: [Delineo-cap-dmp-deep-dive-notes.md](Delineo-cap-dmp-deep-dive-notes.md). Tables: `results/cap-deep/`. Figures: `results/cap-deep/figures/`.

## Question

Does capping crowded venue occupancy prevent more infections than removing the same venue person-hours uniformly, and how much does the answer depend on who keeps a visit, household exposure, disease progression and follow-up length?

## Main finding

The 20% cap beat the matched uniform cut on average in every condition run, but the size of its lead depends mostly on the admission rule.

| Admission rule | Seeds | Uniform − cap, day 21 (95% CI) | Uniform − cap, day 42 (95% CI) |
| --- | --- | --- | --- |
| Fixed: lowest IDs keep visits (last week's rule) | 100 | 14.1 (13.3 to 15.0) | 20.2 (19.3 to 21.2) |
| Daily lottery among people scheduled that hour | 100 | 9.5 (8.2 to 10.8) | 19.8 (18.4 to 21.2) |
| Equal rotation over all 40 people each day | 20 | 3.8 (1.4 to 6.1) | 2.4 (−0.8 to 6.2) |

Under fixed admission the cap only ever admits persons 0–7 and 40–47: two households per hall, both index households. At most 14 secondary infections are reachable, and 62% of fixed-cap runs reach that ceiling by day 42. Last week's gap was mostly about who could ever be exposed, not only about crowding.

## Design

World (unchanged from last week): 80 invented adults, age 30, alternating sex, 20 households of four. People 0–39 attend a 100 m² hall and 40–79 a 1,000 m² hall; groups never share a room. Index cases 0 and 40 are infected at minute 0, with `seed_age_spread_days` 0. Masks, vaccination, lockdown, self-isolation and outside introductions are off. Listed venue capacity is −1 and the engine capacity multiplier is 1, so the cap exists only as an edit to attendance. Turned-away people spend that hour at home.

Attendance per hall, 08:00–17:00:

- Baseline `4, 6, 8, 10, 40, 18, 12, 8, 6, 4`
- 20% cap `4, 6, 8, 8, 8, 8, 8, 8, 6, 4`
- Matched uniform `2, 4, 5, 6, 23, 11, 7, 5, 3, 2`

Over 21 days: 4,872, 2,856 and 2,856 venue person-hours across both halls (41.4% removed). Over 42 days: 9,744 and 5,712. The 40% and 60% caps (16 and 24 people) and their matched uniform cuts keep 7,560 and 8,400 person-hours over 42 days.

Admission rules:

- **Fixed:** the lowest IDs among those scheduled keep visits (last week's rule).
- **Daily lottery** (`cap_deep_study.py`): each day draws one priority permutation (seed 20261117), shared by the cap and uniform arms and by all epidemic seeds. Attendees are chosen only from people the baseline already scheduled that hour. Low IDs are scheduled in more hours, so they are still favored: index case 0 has 328 hall hours under the lottery cap and 191 under the lottery uniform cut, of 420 at baseline.
- **Lottery schedule sensitivity** (`cap_schedule_sensitivity.py`): five more independent permutation seeds (20261118–20261122), each run on epidemic seeds 201–220.
- **Equal rotation** (`cap_equal_rotation_sensitivity.py`, prepared and run by another assistant, independently validated here): each day draws one permutation of all 40 people per group, and hour j admits the first `count[j]` people. Every person has about the same expected hall hours. Index case 0 has 74 hall hours under the cap and 72 under the uniform cut over 42 days.

Disease: `dmp_mode: required`. Every infected person matched machine 59, *COVID-19 | variant=Delta | Vaccination Status=Unvaccinated*, path `variant.Delta.general`. Transitions, read from the database (triangular, `T(min, mode, max)` days):

- Infected → asymptomatic infectious, 25%, T(3, 5, 7)
- Infected → symptomatic infectious, 75%, T(3, 5, 7)
- Asymptomatic → recovered, 100%, T(7, 10, 14)
- Symptomatic → hospitalized, 18%, or recovered, 82%, T(6, 9, 12)
- Hospitalized → ICU, 35%, or recovered, 65%, T(4, 7, 10)
- ICU → recovered, 65%, or deceased, 35%, T(10, 14, 21)

The database field `mean_time` is used as the triangle's mode. True means are 10.33 days for the asymptomatic period and 15 days for ICU. Units are database days, then sampler hours, then engine minutes (×60). In 50,000 standalone single-person draws (not epidemic runs), the latent mean is 5.00 days (95% range 3.46–6.55) and the infectious mean is 9.33 days. Pathway shares are 62.0% symptomatic → recovered, 24.9% asymptomatic, 8.5% hospital → recovered, 3.1% ICU → recovered and 1.5% died.

Transmission: aggregate Wells–Riley, P = 1 − exp(−I · 20 · 0.5 · 1 / Q) per susceptible per room per hour. Hall Q is the coefficient times area (default 9, giving 900 and 9,000 m³/h). Homes use Q = 150. These are assumptions, not fitted. DMP decides when a person sheds; Wells–Riley decides whether shedding people infect a roommate that hour.

## Runs

| Set | Runs | Status |
| --- | --- | --- |
| `runs/cap-deep` main ensemble (5 arms × 100 seeds; 4 cap-level arms × 20; 6 ventilation arms × 20) | 700 | reused, validated |
| `runs/cap-deep` controls (zero, replay101-21, replay101-42, repeat201) | 4 | reused, validated |
| `runs/cap-deep-schedules` (5 schedules × 2 arms × 20 seeds) | 200 | new, validated |
| `runs/cap-deep-equal` (3 arms × 20 seeds) | 60 | run by another assistant, validated here |
| `runs/cap-dmp` seeds 101–110 plus zero control | 31 | prior week, kept separate |

`runs/cap-deep/failed-memory-check/` holds 6 aborted folders from startup. It is excluded.

## Validation

All 964 42-day runs passed every check:

- Manifest `complete`, `dmp_mode` required, and **0 fallback timelines**.
- DMP timeline count equals people ever infected.
- Home plus hall charged infections equals secondary infections on every day.
- All 28 attendance files place 80 people exactly once each hour.
- Matched person-hours were confirmed, and venue capacity is unset.
- Emitted locations match input movement for every person-hour, checked on 12 runs (baseline, uniform, cap and lottery cap at seeds 201, 250 and 300).
- The zero-introduction control has 0 infections for 1,008 hours.
- Seed 101 at 21 days reproduces last week's run exactly (parsed JSON).
- Seed 101 extended to 42 days leaves its first 504 hours unchanged.
- A repeat of seed 201 matches exactly.
- All runs use engine commit `693e98c1391ae5878bdd869f5b1314ea927d5dc3` on a clean tree and DMP database sha256 `d06cacc8…`.

No engine code was changed.

Notes found while auditing:

- `result.json` reports `random_seed_behavior: deterministic:0` whenever `randseed` is false, even with an explicit seed. The manifest and config carry the real seed.
- On the hour someone is infected, `simdata.json.gz` shows state 3 (infected | infectious) because the transmission kernel writes it before the next hour's state update sets 1. The kernel's own state array keeps the person non-shedding through the latent period. Latent durations and active counts strip this one-hour artifact.
- Reachability was built from the co-location graph of every hour of every attendance file. A person is reachable if linked to an index case through any shared home or hall hour.

## Statistics

- Replicate: one simulation seed. People and hours are not replicates.
- Primary contrast (pre-specified): uniform − cap secondary infections at day 21, fixed admission, seeds 201–300.
- Secondary infections: ever infected minus the 2 index cases.
- Attack rate: secondary infections ÷ 78.
- 95% CIs for mean effects: 20,000 bootstrap resamples of seed pairs.
- Outcome bands on epidemic curves: 2.5–97.5% quantiles of individual runs (variability, not uncertainty).
- MCSE: SD of paired differences ÷ √n.
- % reduction: mean difference ÷ uniform-arm mean.
- All other contrasts are exploratory. No multiplicity-adjusted claims are made.

Seed pairing gives both arms the same starting random stream. Once outbreaks diverge, the draws are no longer aligned.

Primary result, n = 100:

- Uniform mean 26.21 (SD 4.37, median 26.5, range 17–39). Cap mean 12.09 (SD 1.85, median 12, range 10–14).
- Mean paired difference 14.12, 95% CI 13.28–14.98, MCSE 0.44, median 14, SD 4.40.
- The cap was lower on 100 of 100 seeds (0 ties, 0 losses), a 53.9% reduction (CI 52.0–55.7%).
- Attack rate: cap 15.5%, uniform 33.6%, no cap 60.0%.

Exploratory results (`paired-comparisons.csv`, `schedule-sensitivity-summary.csv`, `equal-rotation-paired.csv`):

- **Day 42, fixed admission:** no cap 60.1, uniform 32.7, cap 12.5. 82% of no-cap runs and 49% of uniform runs still had latent or shedding people at day 42; no cap run did. Day-42 totals are window totals, not final sizes.
- **Lottery schedules:** across 6 schedules × 20 seeds, the day-21 lead ranged 7.6–12.6 (mean 9.9). The between-schedule SD of 1.7 is small next to the within-schedule epidemic SD of 6.6. The cap led in every schedule.
- **Cap level (day 21):** the lead was 14.1 at 20%, 13.8 at 40% and 10.7 at 60%. The 40% and 60% fixed caps have reachability ceilings of 30 and 46.
- **Ventilation (day 21, seeds 201–220):** the lead was 18.2 at half air, 14.6 at default and 9.3 at double air. The ranking held at all three levels.
- **Charged room, day 21:** homes carry 48% of infections with no cap and 58–71% under every cut. In the fixed primary contrast, the cap avoided 7.1 hall and 7.0 home infections.
- **Groups:** the cap's fixed-admission advantage was 12.7 in the small-hall group and 1.4 in the large-hall group.

Within-arm correlations use n = 100 seeds per arm and are not pooled across arms (`validation.json`). They are descriptive only.

## Relation to Chang et al. 2021

Chang, Pierson, Koh, Gerardin, Redbird, Grusky & Leskovec, *Mobility network models of COVID-19 explain inequities and inform reopening*, Nature 589, 82–87 (2021), [doi:10.1038/s41586-020-2923-3](https://doi.org/10.1038/s41586-020-2923-3).

Their model is a metapopulation SEIR on hourly SafeGraph networks (98 million people; about 57,000 census block groups; about 553,000 POIs; 5.4 billion edges), fitted to reported cases in ten metro areas. POI transmission scales with squared dwell fraction and inversely with area. Non-POI infection, including households, is a census-block-group base rate. They report:

- Capping at 20% of maximum occupancy in Chicago cut predicted new infections by more than 80% while losing 42% of visits.
- The reduced-occupancy strategy always produced fewer infections than uniform reduction for the same visits (Extended Data Fig. 4).
- They also analyzed category-specific reopening and superspreader POIs (10% of POIs accounted for 85% of POI infections in Chicago).

This study is an invented two-hall experiment, not a reproduction. Its unit is the venue person-hour (a three-hour stay counts three times), not the hourly visit counts estimated per block group. Turned-away people are placed at home, whereas removed visits leave their network. Infections are charged to rooms; the engine does not record infectors, so no transmission chains are claimed. This study does not claim that admission-rule effects are unstudied elsewhere.

## Limitations

- The attendance file is invented, and the admission rules are assumptions, not observed behavior.
- Wells–Riley constants and home Q = 150 are unfitted.
- Machine 59 is a project database model; loading it is not clinical validation of Delta.
- Equal rotation has 20 seeds and one schedule. The cap-level and ventilation arms have 20 seeds each.
- Ventilation and cap-level sensitivity use fixed admission, so they inherit its reachability limits.

## Reproduce

From `delineo/`, with `.venv`:

```bash
python scripts/cap_deep_study.py prepare && python scripts/cap_deep_study.py execute      # 704 runs (already complete; skips finished)
python scripts/cap_schedule_sensitivity.py prepare && python scripts/cap_schedule_sensitivity.py execute
python scripts/cap_equal_rotation_sensitivity.py                                          # 60 runs (already complete)
python scripts/analyze_cap_deep.py                                                       # validation + tables
python scripts/analyze_equal_rotation.py                                                 # equal-rotation validation + tables
python scripts/build_cap_deep_deck.py                                                    # figures, deck, notes
```
