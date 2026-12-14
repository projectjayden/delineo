"""Nine follow-up ideas on the local Delineo engine.

Worlds are invented. The engine is not modified. Each arm is one call to
scripts/delineo_local.py. Designs were fixed before the runs; seed 101 is not
used to drop an arm.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import random
import subprocess
import sys
from math import ceil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable
RUNNER = ROOT / "scripts" / "delineo_local.py"
DATA = ROOT / "data" / "local" / "ideas"
RUNS = ROOT / "runs" / "ideas"
OUT = ROOT / "results" / "ideas"

DAYS = 4
HOURS = DAYS * 24
LENGTH = HOURS * 60
N = 40
PEAK = (8, 12, 17)
OFF = (9, 10, 11, 13, 14, 15, 16)
DAYTIME = PEAK + OFF
CAP = 8
UNIFORM = {8: 18, 12: 18, 17: 18, 9: 4, 10: 4, 11: 4, 13: 4, 14: 4, 15: 3, 16: 3}
SMALL, LARGE = "2001", "2002"
SEEDS = list(range(101, 111))

# Overflow people 8-39 each miss 3 peak hours. Rebook those 96 visits onto the
# 7 quiet hours, 3 quiet hours per person, without double-booking an hour.
DEFER_QUOTA = {9: 14, 10: 14, 11: 14, 13: 14, 14: 14, 15: 13, 16: 13}


def save_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2), encoding="utf-8")


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def defer_map():
    people = list(range(8, 40))
    assigned = {p: [] for p in people}
    need = {p: 3 for p in people}
    idx = 0
    for hour, quota in DEFER_QUOTA.items():
        got = 0
        scanned = 0
        while got < quota and scanned < len(people) * 4:
            person = people[idx % len(people)]
            idx += 1
            scanned += 1
            if need[person] > 0 and hour not in assigned[person]:
                assigned[person].append(hour)
                need[person] -= 1
                got += 1
        if got != quota:
            raise RuntimeError(f"defer hour {hour} filled {got} of {quota}")
    if any(need.values()):
        raise RuntimeError(f"defer leftover {need}")
    return assigned


DEFER = defer_map()


def pap_halls(area_small=50, catchment=None):
    people = {str(i): {"age": 30, "sex": i % 2, "home": str(i // 4)} for i in range(80)}
    homes = {str(i): {"cbg": "synthetic"} for i in range(20)}
    places = {
        SMALL: {"cbg": "synthetic", "label": "Small hall", "area": area_small, "capacity": 80},
        LARGE: {"cbg": "synthetic", "label": "Large hall", "area": 1000, "capacity": 80},
    }
    if catchment is not None:
        for place in places.values():
            place["catchment_fj"] = catchment
    return {"people": people, "homes": homes, "places": places}


def pap_skip():
    people = {str(i): {"age": 30, "sex": i % 2, "home": str(i // 4)} for i in range(80)}
    homes = {str(i): {"cbg": "synthetic"} for i in range(20)}
    places = {
        SMALL: {"cbg": "synthetic", "label": "Must-attend hall", "area": 50, "capacity": 40},
        LARGE: {"cbg": "synthetic", "label": "Can-skip hall", "area": 50, "capacity": 40},
    }
    return {"people": people, "homes": homes, "places": places}


def pap_dwell(n, home_size):
    people = {str(i): {"age": 30, "sex": i % 2, "home": str(i // home_size)} for i in range(n)}
    homes = {str(i): {"cbg": "synthetic"} for i in range(n // home_size)}
    places = {SMALL: {"cbg": "synthetic", "label": "Study room", "area": 80, "capacity": 16}}
    return {"people": people, "homes": homes, "places": places}


def loc_halls(mode, pid, hod, day):
    """Return a place id, or None for home."""
    group = 0 if pid < N else N
    local = pid - group
    own = SMALL if group == 0 else LARGE
    other = LARGE if own == SMALL else SMALL
    # Day index 0 is the first day. Day 5 and day 6 are the Delta latent window.
    cap_from = {
        "cap_day2": 1, "cap_day3": 2, "cap_day5": 4, "cap_day6": 5,
        "cap_day8": 7, "cap_day11": 10, "cap_day14": 13, "cap_day18": 17,
    }
    use_cap = mode == "cap_both" or (mode in cap_from and day >= cap_from[mode])
    if mode == "baseline" or mode == "vent" or mode == "vax" or mode == "close" or mode == "ext_base":
        schedule = "base"
    elif mode == "ext_cap":
        schedule = "cap"
    elif use_cap:
        schedule = "cap"
    elif mode in cap_from:
        schedule = "base"
    else:
        schedule = mode

    if schedule == "base":
        if hod in PEAK:
            return own
        if hod in OFF and local < CAP:
            return own
        return None
    if schedule == "cap":
        if hod in DAYTIME and local < CAP:
            return own
        return None
    if schedule == "uniform":
        if hod in UNIFORM and local < UNIFORM[hod]:
            return own
        return None
    if schedule == "cap_home":
        if own == LARGE:
            if hod in PEAK or (hod in OFF and local < CAP):
                return own
            return None
        if hod in DAYTIME and local < CAP:
            return own
        return None
    if schedule == "cap_switch":
        if own == LARGE:
            if hod in PEAK or (hod in OFF and local < CAP):
                return own
            return None
        if local < CAP and hod in DAYTIME:
            return own
        if hod in PEAK:
            return other
        return None
    if schedule == "cap_defer":
        if own == LARGE:
            if hod in PEAK or (hod in OFF and local < CAP):
                return own
            return None
        if local < CAP and hod in DAYTIME:
            return own
        if hod in DEFER.get(pid, []):
            return own
        return None
    if schedule == "curfew":
        if hod in OFF and local < CAP:
            return own
        return None
    if schedule == "split":
        # 176 person-hours, peak 20. Morning 0-19, afternoon 20-39, bridge hour 12.
        if group != 0 and group != N:
            return None
        shift = local  # 0-39 within the group
        if hod in (8, 9, 10, 11) and shift < 20:
            return own
        if hod == 12 and (shift < 8 or 20 <= shift < 28):
            return own
        if hod in (13, 14, 15, 16) and shift >= 20:
            return own
        return None
    raise ValueError(mode)


def loc_skip(mode, pid, hod):
    own = SMALL if pid < N else LARGE
    local = pid if pid < N else pid - N
    if mode == "both_full":
        if hod in PEAK or (hod in OFF and local < CAP):
            return own
        return None
    if mode == "one_skips":
        if pid < N:
            if hod in PEAK or (hod in OFF and local < CAP):
                return own
            return None
        if hod in OFF and local < CAP:
            return own
        return None
    raise ValueError(mode)


def loc_dwell(mode, pid, hod):
    if not 8 <= hod <= 15:
        return None
    if mode == "long":
        return SMALL if pid < 16 else None
    if mode == "short":
        cohort = hod - 8
        if cohort * 16 <= pid < (cohort + 1) * 16:
            return SMALL
        return None
    raise ValueError(mode)


def patterns_for(mode):
    if mode in ("long", "short"):
        n = 16 if mode == "long" else 128
        homes = {str(i): str(i // 2) for i in range(n)}
        locate = lambda pid, hod, day: loc_dwell(mode, pid, hod)
    elif mode in ("both_full", "one_skips"):
        n = 80
        homes = {str(i): str(i // 4) for i in range(n)}
        locate = lambda pid, hod, day: loc_skip(mode, pid, hod)
    else:
        n = 80
        homes = {str(i): str(i // 4) for i in range(n)}
        locate = lambda pid, hod, day: loc_halls(mode, pid, hod, day)
    patterns = {}
    peaks = {}
    person_hours = 0
    for minute in range(60, LENGTH + 1, 60):
        hour = minute // 60 - 1
        hod = hour % 24
        day = hour // 24
        frame = {"homes": {}, "places": {}}
        seen = set()
        for pid in range(n):
            place = locate(pid, hod, day)
            key = str(pid)
            if place is None:
                frame["homes"].setdefault(homes[key], []).append(key)
            else:
                frame["places"].setdefault(place, []).append(key)
                person_hours += 1
                peaks[place] = max(peaks.get(place, 0), len(frame["places"][place]))
            seen.add(key)
        if len(seen) != n:
            raise RuntimeError(f"incomplete frame {minute} {mode}")
        patterns[str(minute)] = frame
    return patterns, person_hours, peaks


ARMS = {
    "baseline": dict(world="halls", seeds=["0", "40"], note="Both halls, full peaks."),
    "cap_both": dict(world="halls", seeds=["0", "40"], note="20% cap in both halls. Overflow stays home."),
    "uniform": dict(world="halls", seeds=["0", "40"], note="Same person-hours removed as cap_both, spread across the day."),
    "cap_home": dict(world="halls", seeds=["0", "40"], note="Small hall capped. Overflow stays home. Large hall unchanged."),
    "cap_switch": dict(world="halls", seeds=["0", "40"], note="Small hall capped. Overflow joins the large hall that hour."),
    "cap_defer": dict(world="halls", seeds=["0", "40"], note="Small hall capped. Each denied peak visit is rebooked onto a later quiet hour."),
    "curfew": dict(world="halls", seeds=["0", "40"], note="Peak hours are empty in both halls. Quiet hours stay open."),
    "split": dict(world="halls", seeds=["0", "40"], note="Same person-hours as baseline. Each hall's crowd is split so the peak is 20."),
    "cap_day2": dict(world="halls", seeds=["0", "40"], note="Baseline on day 1. Both-hall cap from hour 24."),
    "cap_day3": dict(world="halls", seeds=["0", "40"], note="Baseline on days 1-2. Both-hall cap from hour 48."),
    "vent": dict(world="halls", seeds=["0", "40"], area=1000, note="Baseline movement. Small hall area set to 1000 m², matching the large hall's ventilation."),
    "vax": dict(world="halls", seeds=["0", "40"], vaccine=0.5, note="Baseline movement. Vaccine fraction 0.5 from hour 0. The engine assigns it by a fixed threshold shuffle, not by hall."),
    "close": dict(world="halls", seeds=["0", "40"], disabled=[SMALL], note="Small hall closed all four days. Those visits stay home."),
    "ext_base": dict(world="halls", seeds=["0", "40"], catchment=0.5, foi=0.05, note="Baseline movement plus outside infectious visitors. f_j=0.5, prevalence=0.05."),
    "ext_cap": dict(world="halls", seeds=["0", "40"], catchment=0.5, foi=0.05, note="Both-hall cap, same outside introductions as ext_base."),
    "both_full": dict(world="skip", seeds=["0", "40"], note="Two identical 50 m² halls. Both groups keep the full schedule."),
    "one_skips": dict(world="skip", seeds=["0", "40"], note="Must-attend group keeps the full schedule. The other group stays home at peaks."),
    "long": dict(world="dwell", seeds=["0"], note="16 people together for 8 hours in an 80 m² room."),
    "short": dict(world="dwell", seeds=["0"], note="Same room and occupancy of 16, but each person stays one hour. Eight cohorts."),
}


def build_pap(mode, spec):
    if spec["world"] == "skip":
        return pap_skip()
    if spec["world"] == "dwell":
        return pap_dwell(16 if mode == "long" else 128, 2)
    return pap_halls(area_small=spec.get("area", 50), catchment=spec.get("catchment"))


def config_for(mode, spec, seed):
    interventions = [{
        "time": 0, "mask": 0.0, "vaccine": spec.get("vaccine", 0.0),
        "capacity": 1.0, "lockdown": 0.0, "selfiso": 0.0,
    }]
    return {
        "czone_id": 0,
        "length": LENGTH,
        "random_seed": seed,
        "randseed": False,
        "initial_infected_count": len(spec["seeds"]),
        "initial_infected_ids": list(spec["seeds"]),
        "disease_name": "COVID-19",
        "variants": ["Delta"],
        "dmp_mode": "off",
        "aggregate_transmission": True,
        "area_aware_ventilation": True,
        "ventilation_coeff": 9.0,
        "external_foi": bool(spec.get("foi")),
        "external_prevalence": spec.get("foi", 0.0),
        "external_emit_factor": 1.0,
        "seed_age_spread_days": 0.0,
        "disabled_poi_ids": list(spec.get("disabled", [])),
        "interventions": interventions,
    }


def prepare():
    if DATA.exists():
        raise SystemExit(f"{DATA} already exists")
    design_rows = []
    for mode, spec in ARMS.items():
        patterns, hours, peaks = patterns_for(mode)
        folder = DATA / mode
        folder.mkdir(parents=True)
        pap = build_pap(mode, spec)
        save_json(folder / "pap.json", pap)
        save_json(folder / "patterns.json", patterns)
        save_json(folder / "provenance.json", {
            "synthetic": True, "mode": mode, "world": spec["world"], "note": spec["note"],
            "person_hours": hours, "peak_occupancy": peaks,
            "disease": "Engine simplified timeline, dmp_mode off.",
        })
        design_rows.append({
            "arm": mode, "world": spec["world"], "person_hours": hours,
            "peak_small": peaks.get(SMALL, 0), "peak_large": peaks.get(LARGE, 0),
            "note": spec["note"],
        })
        print(f"{mode:14} hours={hours:5} peaks={peaks}")
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "design.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(design_rows[0]))
        writer.writeheader()
        writer.writerows(design_rows)
    # How many people a 0.5 vaccine covers under the engine's threshold shuffle.
    thresholds = [ceil((100.0 * i) / 80) / 100.0 for i in range(80)]
    random.Random(0).shuffle(thresholds)
    print("vaccine fraction 0.5 covers", sum(t <= 0.5 for t in thresholds), "of 80")


def run_one(mode, seed):
    spec = ARMS[mode]
    out = RUNS / f"{mode}-{seed}"
    if (out / "manifest.json").exists() and read_json(out / "manifest.json").get("status") == "complete":
        print("skip", out.name)
        return
    if out.exists():
        raise SystemExit(f"Incomplete run exists: {out}")
    cfg_path = RUNS / "configs" / f"{out.name}.json"
    cfg_path.parent.mkdir(parents=True, exist_ok=True)
    save_json(cfg_path, config_for(mode, spec, seed))
    cmd = [PY, str(RUNNER), "run", "--data", str(DATA / mode), "--config", str(cfg_path),
           "--output", str(out), "--max-memory-mb", "768", "--timeout-seconds", "180"]
    subprocess.run(cmd, check=True)


def final_infected(path):
    with gzip.open(path, "rt", encoding="utf-8") as handle:
        blob = json.load(handle)
    last = max(blob, key=lambda k: int(k))
    return set(next(iter(blob[last].values())))


def analyze():
    import numpy as np
    OUT.mkdir(parents=True, exist_ok=True)
    design = {row["arm"]: row for row in csv.DictReader((OUT / "design.csv").open())}
    base_hours = int(design["baseline"]["person_hours"])
    rows = []
    curve_rows = []
    for mode, spec in ARMS.items():
        n_seed = len(spec["seeds"])
        pop = 16 if mode == "long" else 128 if mode == "short" else 80
        for seed in SEEDS:
            folder = RUNS / f"{mode}-{seed}"
            manifest = read_json(folder / "manifest.json")
            if manifest["status"] != "complete":
                raise SystemExit(f"incomplete {folder}")
            incidence = read_json(folder / "incidence.json")
            home = int(incidence["home"])
            poi = sum(int(r["attributed_infections"]) for r in csv.DictReader((folder / "poi-incidence.csv").open()))
            infected = final_infected(folder / "simdata.json.gz")
            ever = len(infected)
            secondary = ever - n_seed
            if home + poi != secondary:
                raise SystemExit(f"accounting {folder.name}: {home}+{poi}!={secondary}")
            if spec["world"] == "dwell":
                dense = secondary
                sparse = 0
            else:
                dense = len([p for p in infected if int(p) < N]) - (1 if "0" in spec["seeds"] else 0)
                sparse = len([p for p in infected if int(p) >= N]) - (1 if any(int(s) >= N for s in spec["seeds"]) else 0)
            hours = int(design[mode]["person_hours"])
            rows.append({
                "arm": mode, "world": spec["world"], "seed": seed,
                "ever": ever, "secondary": secondary, "home": home, "poi": poi,
                "attack": round(secondary / (pop - n_seed), 4),
                "dense_secondary": dense, "sparse_secondary": sparse,
                "person_hours": hours, "hours_removed": base_hours - hours if spec["world"] == "halls" else "",
                "seconds": manifest["elapsed_seconds"], "peak_mib": manifest["sampled_peak_rss_mib"],
            })
            with (folder / "states.csv").open(encoding="utf-8") as handle:
                for state in csv.DictReader(handle):
                    curve_rows.append({
                        "arm": mode, "world": spec["world"], "seed": seed,
                        "minute": int(state["time_minutes"]),
                        "secondary": int(state["ever_infected"]) - n_seed,
                    })
    with (OUT / "runs.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    with (OUT / "curves.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(curve_rows[0]))
        writer.writeheader()
        writer.writerows(curve_rows)

    def boot(values):
        a = np.asarray(values, dtype=float)
        rng = np.random.default_rng(742)
        means = rng.choice(a, size=(10000, len(a)), replace=True).mean(1)
        return float(a.mean()), float(np.quantile(means, 0.025)), float(np.quantile(means, 0.975))

    by = {(r["arm"], r["seed"]): r for r in rows}
    pairs = [
        ("cap_both", "baseline"), ("uniform", "baseline"), ("cap_both", "uniform"),
        ("cap_home", "baseline"), ("cap_switch", "baseline"), ("cap_defer", "baseline"),
        ("cap_switch", "cap_home"), ("cap_defer", "cap_home"),
        ("curfew", "baseline"), ("split", "baseline"), ("curfew", "cap_both"),
        ("cap_day2", "baseline"), ("cap_day3", "baseline"), ("cap_both", "cap_day2"),
        ("vent", "baseline"), ("vax", "baseline"), ("close", "baseline"), ("vent", "cap_both"),
        ("ext_cap", "ext_base"), ("one_skips", "both_full"),
    ]
    effects = []
    for treatment, reference in pairs:
        for metric in ("secondary", "home", "poi", "attack", "dense_secondary", "sparse_secondary"):
            delta = [by[reference, s][metric] - by[treatment, s][metric] for s in SEEDS]
            mean, lo, hi = boot(delta)
            effects.append({
                "comparison": f"{reference}_minus_{treatment}", "metric": metric,
                "mean_avoided": round(mean, 3), "ci_low": round(lo, 3), "ci_high": round(hi, 3),
                "treatment_lower_on_n": int(sum(d > 0 for d in delta)),
                "tie_n": int(sum(d == 0 for d in delta)),
            })
    with (OUT / "paired-effects.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(effects[0]))
        writer.writeheader()
        writer.writerows(effects)
    print("secondary effects")
    for row in effects:
        if row["metric"] == "secondary":
            print(row)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("prepare", "smoke", "evaluate", "analyze"))
    args = parser.parse_args()
    if args.command == "prepare":
        prepare()
    elif args.command == "smoke":
        for mode in ARMS:
            run_one(mode, 101)
    elif args.command == "evaluate":
        for seed in SEEDS:
            for mode in ARMS:
                run_one(mode, seed)
    else:
        analyze()


if __name__ == "__main__":
    main()
