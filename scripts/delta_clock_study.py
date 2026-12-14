"""Same halls and policies as the timing result, on the engine's Delta timeline.

The movement file is the two-hall schedule repeated for 21 days. The cap that
starts on day 3 stays on. dmp_mode is required, so every infection uses a Delta
timeline and a fallback timeline fails the run. The engine is not modified.
"""
from __future__ import annotations

import csv
import subprocess
import sys
from pathlib import Path

import ideas_study as study

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable
RUNNER = ROOT / "scripts" / "delineo_local.py"
DATA = ROOT / "data" / "local" / "delta-clock"
RUNS = ROOT / "runs" / "delta-clock"
OUT = ROOT / "results" / "delta-clock"
DAYS = 21
ARMS = ("baseline", "cap_day3", "cap_both", "cap_day5", "cap_day6", "cap_day8", "cap_day11", "cap_day14", "cap_day18")
LATE = {
    "cap_day5": "Cap starts on day 5 and stays on. Median Delta infectiousness is still ahead.",
    "cap_day6": "Cap starts on day 6, the morning the median Delta case becomes infectious.",
    "cap_day8": "Cap starts on day 8, two days into the median infectious window.",
    "cap_day11": "Cap starts on day 11, midway through the median infectious window.",
    "cap_day14": "Cap starts on day 14, near the end of the median infectious window.",
    "cap_day18": "Cap starts on day 18, after the median case has recovered.",
}
SEEDS = list(range(101, 111))


def configure():
    study.DAYS = DAYS
    study.HOURS = DAYS * 24
    study.LENGTH = study.HOURS * 60


def spec_for(mode):
    if mode in study.ARMS:
        return study.ARMS[mode]
    return dict(world="halls", seeds=["0", "40"], note=LATE[mode])


def config_for(mode, seed):
    cfg = study.config_for("baseline" if mode not in study.ARMS else mode, spec_for(mode), seed)
    cfg["length"] = study.LENGTH
    cfg["dmp_mode"] = "required"
    return cfg


def prepare():
    configure()
    DATA.mkdir(parents=True, exist_ok=True)
    for mode in ARMS:
        folder = DATA / mode
        if (folder / "patterns.json").exists():
            print("keep", mode)
            continue
        patterns, hours, peaks = study.patterns_for(mode)
        folder.mkdir(parents=True)
        study.save_json(folder / "pap.json", study.build_pap(mode, spec_for(mode)))
        study.save_json(folder / "patterns.json", patterns)
        study.save_json(folder / "provenance.json", {
            "synthetic": True, "mode": mode, "days": DAYS,
            "person_hours": hours, "peak_occupancy": peaks,
            "disease": "dmp_mode required, variant Delta, schedule repeated 21 days.",
        })
        print(f"{mode:12} hours={hours:6} peaks={peaks} frames={len(patterns)}")


def run_one(mode, seed):
    configure()
    out = RUNS / f"{mode}-{seed}"
    if (out / "manifest.json").exists() and study.read_json(out / "manifest.json").get("status") == "complete":
        print("skip", out.name)
        return
    if out.exists():
        raise SystemExit(f"Incomplete run exists: {out}")
    cfg_path = RUNS / "configs" / f"{out.name}.json"
    cfg_path.parent.mkdir(parents=True, exist_ok=True)
    study.save_json(cfg_path, config_for(mode, seed))
    cmd = [PY, str(RUNNER), "run", "--data", str(DATA / mode), "--config", str(cfg_path),
           "--output", str(out), "--max-memory-mb", "1536", "--timeout-seconds", "600"]
    subprocess.run(cmd, check=True)


def evaluate(seeds):
    for mode in ARMS:
        for seed in seeds:
            run_one(mode, seed)


def analyze():
    import pandas as pd
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    curve_rows = []
    for mode in ARMS:
        for seed in SEEDS:
            folder = RUNS / f"{mode}-{seed}"
            manifest = study.read_json(folder / "manifest.json")
            if manifest["status"] != "complete":
                raise SystemExit(f"incomplete {folder}")
            result = study.read_json(folder / "result.json")
            sources = result["metadata"]["timeline_source_counts"]
            if sources.get("fallback"):
                raise SystemExit(f"fallback timeline in {folder.name}")
            incidence = study.read_json(folder / "incidence.json")
            home = int(incidence["home"])
            poi = sum(int(r["attributed_infections"]) for r in csv.DictReader((folder / "poi-incidence.csv").open()))
            infected = study.final_infected(folder / "simdata.json.gz")
            secondary = len(infected) - 2
            if home + poi != secondary:
                raise SystemExit(f"accounting {folder.name}: {home}+{poi}!={secondary}")
            rows.append({
                "arm": mode, "seed": seed, "secondary": secondary,
                "home": home, "poi": poi, "dmp": sources.get("dmp", 0),
                "seconds": manifest["elapsed_seconds"],
            })
            with (folder / "states.csv").open(encoding="utf-8") as handle:
                for state in csv.DictReader(handle):
                    curve_rows.append({
                        "arm": mode, "seed": seed,
                        "minute": int(state["time_minutes"]),
                        "secondary": int(state["ever_infected"]) - 2,
                    })
    pd.DataFrame(rows).to_csv(OUT / "runs.csv", index=False)
    pd.DataFrame(curve_rows).to_csv(OUT / "curves.csv", index=False)
    summary = pd.DataFrame(rows).groupby("arm")[["secondary", "home", "poi"]].mean().round(2)
    print(summary.reindex(list(ARMS)).to_string())
    print("dmp timelines", pd.DataFrame(rows).dmp.min(), "to", pd.DataFrame(rows).dmp.max())


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else "evaluate"
    if command == "prepare":
        prepare()
    elif command == "smoke":
        run_one("baseline", 101)
    elif command == "evaluate":
        evaluate(SEEDS)
    elif command == "analyze":
        analyze()
    else:
        raise SystemExit("use prepare, smoke, evaluate, or analyze")
