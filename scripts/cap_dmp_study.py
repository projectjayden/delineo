"""Chang-style occupancy cap versus a matched uniform cut, on the Delta timeline.

Chang et al., Nature 2021, found that capping each venue at 20% of its own
peak occupancy prevented far more infections than deleting the same number of
visits uniformly, because the cap only removes crowded hours. In their Chicago
simulation that cap cut new infections by more than 80% while removing 42% of
visits.

This is that comparison on the local engine, with three deliberate limits:

- The population is invented: 80 adults, two halls, one schedule. It is not
  Chicago and it is not fitted to cases.
- dmp_mode is required. Every infection samples the bundled Delta state
  machine. A fallback timeline fails the run.
- People who lose a visit are placed in their own home for that hour. Chang
  et al. removed the visit from the mobility network and did not add a
  household contact.

The daytime profile is constructed so the 20% cap removes 41.4% of venue
person-hours, beside their reported 42%. The uniform arm keeps the same
person-hours and leaves the noon peak at 23 people instead of 8.
"""
from __future__ import annotations

import argparse
import csv
import sqlite3
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable
RUNNER = ROOT / "scripts" / "delineo_local.py"
ENGINE = ROOT.parent / "Simulation"
DATA = ROOT / "data" / "local" / "cap-dmp"
RUNS = ROOT / "runs" / "cap-dmp"
OUT = ROOT / "results" / "cap-dmp"
DB = ENGINE / "dmp" / "app" / "state_machine" / "state_machines.db"

DAYS = 21
HOURS = DAYS * 24
LENGTH = HOURS * 60
N_GROUP = 40
# Hours 08:00-17:00. Peak of 40 is the maximum occupancy the cap is taken against.
DAY_HOURS = list(range(8, 18))
BASE_ATTEND = [4, 6, 8, 10, 40, 18, 12, 8, 6, 4]
PEAK = max(BASE_ATTEND)
CAP_LEVEL = int(0.20 * PEAK)  # 8, Chang's 20% of that venue's own maximum
CROWDED = "2001"
SPACIOUS = "2002"
SEED_IDS = ["0", "40"]
ARMS = ("baseline", "cap20", "uniform")
# Machine an unvaccinated 30-year-old matches on variant.Delta.general.
# 65+ machines do not match age 30. The vaccinated machine does not match vaccine=0.
DELTA_MACHINE_ID = 59


def save_json(path, value):
    import json
    Path(path).write_text(json.dumps(value, indent=2), encoding="utf-8")


def read_json(path):
    import json
    return json.loads(Path(path).read_text(encoding="utf-8"))


def largest_remainder(counts, target):
    raw = [count * target / sum(counts) for count in counts]
    floors = [int(value) for value in raw]
    need = target - sum(floors)
    order = sorted(range(len(counts)), key=lambda i: (raw[i] - floors[i], -i), reverse=True)
    out = floors[:]
    for index in order[:need]:
        out[index] += 1
    return out


CAP_ATTEND = [min(count, CAP_LEVEL) for count in BASE_ATTEND]
UNIFORM_ATTEND = largest_remainder(BASE_ATTEND, sum(CAP_ATTEND))
ATTEND = {"baseline": BASE_ATTEND, "cap20": CAP_ATTEND, "uniform": UNIFORM_ATTEND}


def attendance(hour_of_day, mode):
    if hour_of_day not in DAY_HOURS:
        return 0
    return ATTEND[mode][hour_of_day - DAY_HOURS[0]]


def person_hours(mode):
    per_group = sum(attendance(hour, mode) for hour in range(24))
    return per_group * 2 * DAYS


def delta_edges():
    connection = sqlite3.connect(DB)
    rows = connection.execute(
        """
        SELECT source_state, target_state, transition_prob, mean_time, std_dev,
               distribution_type, min_cutoff, max_cutoff
        FROM edges WHERE state_machine_id = ? ORDER BY id
        """,
        (DELTA_MACHINE_ID,),
    ).fetchall()
    machine = connection.execute(
        "SELECT name, disease_name, variant_name, model_path, demographics FROM state_machines WHERE id = ?",
        (DELTA_MACHINE_ID,),
    ).fetchone()
    connection.close()
    if not rows or machine is None:
        raise SystemExit(f"Delta machine {DELTA_MACHINE_ID} is missing from {DB}")
    return {
        "id": DELTA_MACHINE_ID,
        "name": machine[0],
        "disease_name": machine[1],
        "variant": machine[2],
        "model_path": machine[3],
        "demographics": machine[4],
        "time_unit_in_database": "days",
        "edges": [
            {
                "source": row[0], "target": row[1], "probability": row[2],
                "mean_days": row[3], "std_dev_days": row[4], "distribution": row[5],
                "min_days": row[6], "max_days": row[7],
            }
            for row in rows
        ],
    }


def parameters():
    base_hours = person_hours("baseline")
    cap_hours = person_hours("cap20")
    return {
        "question": (
            "On one frozen mobility trace, does capping each hall at 20% of its own "
            "peak occupancy prevent more Delta infections than removing the same "
            "number of venue person-hours uniformly across the day?"
        ),
        "population": {
            "people": N_GROUP * 2,
            "age_years": 30,
            "sex": "alternating male (0) and female (1)",
            "households": 20,
            "household_size": 4,
            "groups": {
                "0-39": {"place_id": CROWDED, "label": "Small hall", "area_m2": 100},
                "40-79": {"place_id": SPACIOUS, "label": "Large hall", "area_m2": 1000},
            },
            "listed_capacity": "none (-1). The cap is a mobility edit, not a second engine limit.",
        },
        "schedule": {
            "days": DAYS,
            "length_minutes": LENGTH,
            "timestep_minutes": 60,
            "daytime_hours": DAY_HOURS,
            "baseline_attendance_by_hour": dict(zip(DAY_HOURS, BASE_ATTEND)),
            "cap20_attendance_by_hour": dict(zip(DAY_HOURS, CAP_ATTEND)),
            "uniform_attendance_by_hour": dict(zip(DAY_HOURS, UNIFORM_ATTEND)),
            "peak_occupancy": PEAK,
            "cap_fraction_of_peak": 0.20,
            "cap_people": CAP_LEVEL,
            "venue_person_hours": {mode: person_hours(mode) for mode in ARMS},
            "fraction_of_venue_hours_removed": round(1 - cap_hours / base_hours, 4),
            "who_keeps_a_visit": (
                "Lowest person ids in that group. Both index cases are local id 0, "
                "so both arms keep them in every hour they would have attended."
            ),
            "overflow": "Own household for that hour. No alternate hall and no later rebooking.",
        },
        "disease": {
            "dmp_mode": "required",
            "disease_name": "COVID-19",
            "variant": "Delta",
            "model_path": "variant.Delta.general",
            "vaccine_fraction": 0.0,
            "matched_machine": delta_edges(),
            "mapping_to_engine_flags": {
                "Infected": "INFECTED (not shedding)",
                "Infectious_Asymptomatic": "INFECTIOUS",
                "Infectious_Symptomatic": "INFECTIOUS and SYMPTOMATIC",
                "Hospitalized": "HOSPITALIZED (stops shedding)",
                "ICU": "HOSPITALIZED (stops shedding)",
                "Recovered": "RECOVERED (stops shedding)",
                "Deceased": "REMOVED",
            },
            "clock": (
                "Database waits are in days. The sampler draws a triangular wait "
                "(mode = mean, ends = min and max), converts days to hours, and the "
                "engine multiplies hours by 60 to get simulation minutes."
            ),
            "index_cases": SEED_IDS,
            "seed_age_spread_days": 0.0,
            "self_isolation": 0.0,
        },
        "transmission": {
            "kernel": "aggregate Wells-Riley, one draw per susceptible per room per hour",
            "quanta_per_hour": 20.0,
            "breathing_m3_per_hour": 0.5,
            "exposure_hours": 1.0,
            "area_aware_ventilation": True,
            "ventilation_coeff_m3_per_hour_per_m2": 9.0,
            "area_clamp_m2": [65.0, 70000.0],
            "Q_m3_per_hour": {
                "small_hall": 9.0 * 100,
                "large_hall": 9.0 * 1000,
                "household_fixed": 150.0,
            },
            "formula": "P = 1 - exp(-n_infectors * 20 * 0.5 * 1 / Q), before mask and vaccine weights",
            "external_foi": False,
            "external_prevalence": 0.0,
            "external_emit_factor": 1.0,
            "mask": 0.0,
            "vaccine": 0.0,
            "lockdown": 0.0,
            "capacity_multiplier": 1.0,
            "note": (
                "ventilation_coeff 9 is the engine default (about 3 air changes per hour "
                "times a 3 m ceiling). It is not fitted to reported cases. Both hall "
                "areas are above the 65 m² clamp, so the areas above are the areas used."
            ),
        },
        "ensemble": {
            "seeds": list(range(101, 111)),
            "pairing": "The same random_seed is used for all three arms.",
            "randseed": False,
            "bootstrap": "10,000 resamples of the 10 paired differences, generator seed 742",
        },
    }


def build_pap():
    people = {str(i): {"age": 30, "sex": i % 2, "home": str(i // 4)} for i in range(N_GROUP * 2)}
    homes = {str(i): {"cbg": "synthetic"} for i in range(N_GROUP // 2)}
    places = {
        CROWDED: {"cbg": "synthetic", "label": "Small hall", "area": 100, "capacity": -1},
        SPACIOUS: {"cbg": "synthetic", "label": "Large hall", "area": 1000, "capacity": -1},
    }
    return {"people": people, "homes": homes, "places": places}


def build_patterns(mode):
    patterns = {}
    for minute in range(60, LENGTH + 1, 60):
        hour = minute // 60 - 1
        hod = hour % 24
        frame = {"homes": {}, "places": {}}
        present = {}
        for start, place in ((0, CROWDED), (N_GROUP, SPACIOUS)):
            keep = attendance(hod, mode)
            for offset in range(keep):
                present[str(start + offset)] = place
        for pid in range(N_GROUP * 2):
            key = str(pid)
            if key in present:
                frame["places"].setdefault(present[key], []).append(key)
            else:
                frame["homes"].setdefault(str(pid // 4), []).append(key)
        patterns[str(minute)] = frame
    return patterns


def base_config(seed, zero_seeds=False):
    return {
        "czone_id": 0,
        "length": LENGTH,
        "random_seed": seed,
        "randseed": False,
        "initial_infected_count": 0 if zero_seeds else 2,
        "initial_infected_ids": [] if zero_seeds else list(SEED_IDS),
        "disease_name": "COVID-19",
        "variants": ["Delta"],
        "dmp_mode": "required",
        "aggregate_transmission": True,
        "area_aware_ventilation": True,
        "ventilation_coeff": 9.0,
        "external_foi": False,
        "external_prevalence": 0.0,
        "external_emit_factor": 1.0,
        "seed_age_spread_days": 0.0,
        "disabled_poi_ids": [],
        "interventions": [
            {"time": 0, "mask": 0.0, "vaccine": 0.0, "capacity": 1.0, "lockdown": 0.0, "selfiso": 0.0}
        ],
    }


def prepare():
    if DATA.exists():
        raise SystemExit(f"{DATA} already exists")
    if sum(CAP_ATTEND) != sum(UNIFORM_ATTEND):
        raise SystemExit("Cap and uniform daytime totals differ")
    if max(CAP_ATTEND) != CAP_LEVEL or max(UNIFORM_ATTEND) <= CAP_LEVEL:
        raise SystemExit("Uniform peak must stay above the cap")
    removed = 1 - person_hours("cap20") / person_hours("baseline")
    if not 0.40 <= removed <= 0.44:
        raise SystemExit(f"Visit cut {removed:.3f} is outside 40-44%")
    pap = build_pap()
    spec = parameters()
    for mode in ARMS:
        folder = DATA / mode
        folder.mkdir(parents=True)
        save_json(folder / "pap.json", pap)
        save_json(folder / "patterns.json", build_patterns(mode))
        save_json(folder / "provenance.json", {
            "synthetic": True,
            "mobility_mode": mode,
            "description": spec["question"],
            "not": "Not Chicago, not Barnsdall, not a fitted reproduction of Chang et al. 2021.",
        })
    save_json(DATA / "parameters.json", spec)
    config_dir = ROOT / "configs" / "cap-dmp"
    config_dir.mkdir(parents=True, exist_ok=True)
    for mode in ARMS:
        save_json(config_dir / f"{mode}.json", base_config(101))
    print("venue person-hours", {mode: person_hours(mode) for mode in ARMS})
    print("fraction removed", round(removed, 4))
    print("uniform peak", max(UNIFORM_ATTEND), "cap peak", max(CAP_ATTEND))


def run_one(arm, seed, zero_seeds=False):
    name = f"{arm}-zero" if zero_seeds else f"{arm}-{seed}"
    out = RUNS / name
    if (out / "manifest.json").exists() and read_json(out / "manifest.json").get("status") == "complete":
        print("skip", out.name)
        return
    if out.exists():
        raise SystemExit(f"Incomplete run exists: {out}")
    cfg_path = RUNS / "configs" / f"{name}.json"
    cfg_path.parent.mkdir(parents=True, exist_ok=True)
    save_json(cfg_path, base_config(seed, zero_seeds=zero_seeds))
    cmd = [PY, str(RUNNER), "run", "--engine", str(ENGINE), "--data", str(DATA / arm),
           "--config", str(cfg_path), "--output", str(out),
           "--max-memory-mb", "768", "--timeout-seconds", "600"]
    subprocess.run(cmd, check=True)


def final_infected(path):
    import gzip
    import json
    with gzip.open(path, "rt", encoding="utf-8") as handle:
        blob = json.load(handle)
    last = max(blob, key=lambda key: int(key))
    return set(next(iter(blob[last].values())))


def daily_rows(path):
    with path.open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    by_day = {}
    for row in rows:
        minute = int(row["time_minutes"])
        if minute % 1440 == 0:
            by_day[minute // 1440] = row
    return by_day


def boot(values):
    import numpy as np
    sample = np.asarray(values, dtype=float)
    rng = np.random.default_rng(742)
    means = rng.choice(sample, size=(10000, len(sample)), replace=True).mean(1)
    return float(sample.mean()), float(np.quantile(means, 0.025)), float(np.quantile(means, 0.975))


def analyze(seeds):
    import numpy as np
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    curves = []
    for seed in seeds:
        for arm in ARMS:
            folder = RUNS / f"{arm}-{seed}"
            manifest = read_json(folder / "manifest.json")
            result = read_json(folder / "result.json")
            if manifest["status"] != "complete":
                raise SystemExit(f"Incomplete {folder}")
            sources = result["metadata"]["timeline_source_counts"]
            if sources.get("fallback") or result["metadata"]["dmp_mode"] != "required":
                raise SystemExit(f"{folder.name} did not stay on required DMP")
            incidence = read_json(folder / "incidence.json")
            poi = {row["place_id"]: int(row["attributed_infections"])
                   for row in csv.DictReader((folder / "poi-incidence.csv").open(encoding="utf-8"))}
            infected = final_infected(folder / "simdata.json.gz")
            secondary = len(infected) - len(SEED_IDS)
            home = int(incidence["home"])
            poi_total = sum(poi.values())
            if home + poi_total != secondary:
                raise SystemExit(f"Accounting failed for {folder.name}: {home}+{poi_total}!={secondary}")
            if sources.get("dmp") != len(infected):
                raise SystemExit(f"DMP samples {sources.get('dmp')} != ever-infected {len(infected)} in {folder.name}")
            dense = len([pid for pid in infected if int(pid) < N_GROUP]) - 1
            sparse = len([pid for pid in infected if int(pid) >= N_GROUP]) - 1
            days = daily_rows(folder / "states.csv")
            first_infectious = next(
                (int(row["time_minutes"]) for row in csv.DictReader((folder / "states.csv").open(encoding="utf-8"))
                 if int(row["Infectious"]) > 0),
                None,
            )
            if first_infectious is None or first_infectious < 3 * 1440:
                raise SystemExit(
                    f"{folder.name} became infectious at minute {first_infectious}; "
                    "Delta latency should be at least 3 days"
                )
            rows.append({
                "arm": arm, "seed": seed, "secondary": secondary, "home": home, "poi": poi_total,
                "small_hall": poi.get(CROWDED, 0), "large_hall": poi.get(SPACIOUS, 0),
                "dense_group_secondary": dense, "sparse_group_secondary": sparse,
                "dmp_timelines": sources.get("dmp"),
                "first_infectious_minute": first_infectious,
                "seconds": manifest["elapsed_seconds"],
            })
            for day, row in days.items():
                curves.append({
                    "arm": arm, "seed": seed, "day": day,
                    "secondary": int(row["ever_infected"]) - len(SEED_IDS),
                    "infectious": int(row["Infectious"]),
                    "symptomatic": int(row["Symptomatic"]),
                    "hospitalized": int(row["Hospitalized"]),
                    "recovered": int(row["Recovered"]),
                    "removed": int(row["Removed"]),
                })
    with (OUT / "runs.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    with (OUT / "daily.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(curves[0]))
        writer.writeheader()
        writer.writerows(curves)

    by = {(row["arm"], row["seed"]): row for row in rows}
    effects = []
    for treatment, reference in (("cap20", "baseline"), ("uniform", "baseline"), ("cap20", "uniform")):
        for metric in ("secondary", "home", "poi", "small_hall", "large_hall",
                       "dense_group_secondary", "sparse_group_secondary"):
            delta = [by[(reference, seed)][metric] - by[(treatment, seed)][metric] for seed in seeds]
            mean, low, high = boot(delta)
            effects.append({
                "comparison": f"{reference}_minus_{treatment}",
                "metric": metric,
                "mean_avoided": round(mean, 3),
                "ci95_low": round(low, 3),
                "ci95_high": round(high, 3),
                "treatment_lower_on_n_seeds": sum(value > 0 for value in delta),
                "ties": sum(value == 0 for value in delta),
            })
    with (OUT / "paired-effects.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(effects[0]))
        writer.writeheader()
        writer.writerows(effects)

    summary = []
    for arm in ARMS:
        part = [row for row in rows if row["arm"] == arm]
        summary.append({
            "arm": arm,
            "n": len(part),
            "mean_secondary": round(float(np.mean([row["secondary"] for row in part])), 2),
            "min_secondary": min(row["secondary"] for row in part),
            "max_secondary": max(row["secondary"] for row in part),
            "extinct": sum(row["secondary"] == 0 for row in part),
            "mean_home": round(float(np.mean([row["home"] for row in part])), 2),
            "mean_poi": round(float(np.mean([row["poi"] for row in part])), 2),
            "mean_small_hall": round(float(np.mean([row["small_hall"] for row in part])), 2),
            "mean_large_hall": round(float(np.mean([row["large_hall"] for row in part])), 2),
            "mean_dense_group_secondary": round(float(np.mean([row["dense_group_secondary"] for row in part])), 2),
            "mean_sparse_group_secondary": round(float(np.mean([row["sparse_group_secondary"] for row in part])), 2),
            "mean_first_infectious_day": round(float(np.mean([row["first_infectious_minute"] for row in part])) / 1440, 2),
        })
    with (OUT / "arm-summary.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(summary[0]))
        writer.writeheader()
        writer.writerows(summary)

    curve_summary = []
    for arm in ARMS:
        for day in range(1, DAYS + 1):
            part = [row["secondary"] for row in curves if row["arm"] == arm and row["day"] == day]
            curve_summary.append({
                "arm": arm, "day": day,
                "mean_secondary": round(float(np.mean(part)), 2),
            })
    with (OUT / "curve-summary.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(curve_summary[0]))
        writer.writeheader()
        writer.writerows(curve_summary)

    base = next(row["mean_secondary"] for row in summary if row["arm"] == "baseline")
    print("arm summary")
    for row in summary:
        reduction = None if row["arm"] == "baseline" or base == 0 else round(100 * (1 - row["mean_secondary"] / base), 1)
        print(row | {"percent_fewer_than_baseline_mean": reduction})
    print("paired secondary")
    for row in effects:
        if row["metric"] == "secondary":
            print(row)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("prepare", "evaluate", "zero", "analyze"))
    parser.add_argument("--seeds", default="101-110")
    args = parser.parse_args()
    if "-" in args.seeds:
        start, end = args.seeds.split("-")
        seeds = list(range(int(start), int(end) + 1))
    else:
        seeds = [int(piece) for piece in args.seeds.split(",")]
    if args.command == "prepare":
        prepare()
    elif args.command == "zero":
        run_one("baseline", 0, zero_seeds=True)
    elif args.command == "evaluate":
        for seed in seeds:
            for arm in ARMS:
                run_one(arm, seed)
    else:
        analyze(seeds)


if __name__ == "__main__":
    main()
