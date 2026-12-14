"""Multi-schedule lottery sensitivity extension for cap_deep_study.

Evaluates 5 additional independent daily-lottery admission schedules
(schedule seeds 20261118-20261122) alongside the primary lottery schedule
(20261117), across 20 paired epidemic seeds (201-220) per schedule for both
lottery_cap20 and lottery_uniform20 (5 * 2 * 20 = 200 new runs, 42 days,
dmp_mode='required').

Stores inputs in data/local/cap-deep-schedules/ and outputs in
runs/cap-deep-schedules/ so the original 704 runs in runs/cap-deep/ remain
completely untouched.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

import cap_dmp_study as old
import cap_deep_study as deep

ROOT = old.ROOT
DATA = ROOT / "data" / "local" / "cap-deep-schedules"
RUNS = ROOT / "runs" / "cap-deep-schedules"
DAYS = 42
SCHEDULE_SEEDS = [20261118, 20261119, 20261120, 20261121, 20261122]
EPIDEMIC_SEEDS = list(range(201, 221))
ARMS = ("lottery_cap20", "lottery_uniform20")


def save_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2), encoding="utf-8")


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def build_lottery_patterns(arm: str, schedule_seed: int, days: int = DAYS) -> dict:
    counts = deep.profile(arm)
    out = {}
    rng = np.random.default_rng(schedule_seed)
    ranks = [rng.permutation(40).tolist() for _ in range(days)]
    for h in range(days * 24):
        hod = h % 24
        frame = {"homes": {}, "places": {}}
        present = {}
        if 8 <= hod < 18:
            j = hod - 8
            eligible = list(range(old.BASE_ATTEND[j]))
            keep = counts[j]
            order_pos = {person_offset: idx for idx, person_offset in enumerate(ranks[h // 24])}
            eligible = sorted(eligible, key=lambda i: order_pos[i])
            for start, place in ((0, "2001"), (40, "2002")):
                for i in eligible[:keep]:
                    present[str(start + i)] = place
        for i in range(80):
            p = str(i)
            if p in present:
                frame["places"].setdefault(present[p], []).append(p)
            else:
                frame["homes"].setdefault(str(i // 4), []).append(p)
        assert sum(map(len, frame["homes"].values())) + sum(map(len, frame["places"].values())) == 80
        out[str((h + 1) * 60)] = frame
    return out


def prepare() -> None:
    pap = old.build_pap()
    for sched_seed in SCHEDULE_SEEDS:
        for arm in ARMS:
            tag = f"{arm}_s{sched_seed}"
            folder = DATA / tag
            if (folder / "patterns.json").exists():
                continue
            save_json(folder / "pap.json", pap)
            save_json(folder / "patterns.json", build_lottery_patterns(arm, sched_seed, DAYS))
            save_json(
                folder / "provenance.json",
                {
                    "synthetic": True,
                    "days": DAYS,
                    "arm": arm,
                    "schedule_seed": sched_seed,
                    "profile": deep.profile(arm),
                    "description": (
                        "Independent daily priority permutation over baseline-eligible "
                        "attendees, shared between lottery_cap20 and lottery_uniform20 "
                        "for this schedule_seed."
                    ),
                },
            )
    print(f"Prepared {len(SCHEDULE_SEEDS) * len(ARMS)} schedule bundles in {DATA}")


def run_one(job: tuple[str, int, int]) -> str:
    arm, sched_seed, epi_seed = job
    tag = f"{arm}_s{sched_seed}"
    name = f"{tag}-{epi_seed}"
    dest = RUNS / name
    if (dest / "manifest.json").exists() and read_json(dest / "manifest.json").get("status") == "complete":
        return name
    if dest.exists():
        raise RuntimeError(f"Incomplete output exists: {dest}")
    cfg = old.base_config(epi_seed, zero_seeds=False)
    cfg.update(length=DAYS * 1440, ventilation_coeff=9.0)
    cfg_path = RUNS / "configs" / f"{name}.json"
    save_json(cfg_path, cfg)
    cmd = [
        sys.executable,
        str(old.RUNNER),
        "run",
        "--engine",
        str(old.ENGINE),
        "--data",
        str(DATA / tag),
        "--config",
        str(cfg_path),
        "--output",
        str(dest),
        "--max-memory-mb",
        "512",
        "--timeout-seconds",
        "600",
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"{name} failed:\n{res.stdout[-1000:]}\n{res.stderr[-2000:]}")
    return name


def execute(workers: int = 2) -> None:
    jobs = [
        (arm, sched_seed, epi_seed)
        for sched_seed in SCHEDULE_SEEDS
        for epi_seed in EPIDEMIC_SEEDS
        for arm in ARMS
    ]
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        for idx, done_name in enumerate(ex.map(run_one, jobs), 1):
            if idx % 25 == 0 or idx == len(jobs):
                print(f"{idx}/{len(jobs)} complete ({done_name})", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("prepare", "execute"))
    parser.add_argument("--workers", type=int, default=2)
    args = parser.parse_args()
    if args.command == "prepare":
        prepare()
    else:
        execute(workers=args.workers)


if __name__ == "__main__":
    main()
