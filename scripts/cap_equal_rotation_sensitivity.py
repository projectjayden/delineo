"""Symmetric daily-rotation sensitivity check (no permanent off-peak regulars).

Tests whether the 20% occupancy cap still outperforms matched uniform thinning
when BOTH structural household exclusion AND baseline attendance concentration
(where IDs 0-3 attended 10 hours/day including index cases 0 and 40) are removed.

Each day d draws one permutation perm_d of all 40 people per group:
  - equal_baseline:  perm_d[:BASE_ATTEND[j]] attend at hour j
  - equal_cap20:     perm_d[:CAP_ATTEND[j]] attend at hour j
  - equal_uniform20: perm_d[:UNIFORM_ATTEND[j]] attend at hour j

Every person now has identical expected venue hours (~121.8 h in baseline,
~71.4 h in both equal_cap20 and equal_uniform20 over 42 days), all 20 households
are reachable (max 78 secondary), and hourly room occupancies are unchanged.
Evaluated on paired epidemic seeds 201-220 (60 runs total, dmp_mode='required').
"""
from __future__ import annotations

import concurrent.futures
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

import cap_dmp_study as old
import cap_deep_study as deep

ROOT = old.ROOT
DATA = ROOT / "data" / "local" / "cap-deep-equal"
RUNS = ROOT / "runs" / "cap-deep-equal"
DAYS = 42
SCHEDULE_SEED = 20261117
SEEDS = list(range(201, 221))
ARMS = ("equal_baseline", "equal_cap20", "equal_uniform20")


def save_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2), encoding="utf-8")


def profile_for(arm: str) -> list[int]:
    base_name = arm.replace("equal_", "")
    return deep.profile(base_name)


def build_equal_patterns(arm: str, schedule_seed: int = SCHEDULE_SEED, days: int = DAYS) -> dict:
    counts = profile_for(arm)
    rng = np.random.default_rng(schedule_seed)
    daily_perms = [rng.permutation(40).tolist() for _ in range(days)]
    out = {}
    for h in range(days * 24):
        hod = h % 24
        frame = {"homes": {}, "places": {}}
        present = {}
        if 8 <= hod < 18:
            keep = counts[hod - 8]
            chosen = daily_perms[h // 24][:keep]
            for start, place in ((0, "2001"), (40, "2002")):
                for offset in chosen:
                    present[str(start + offset)] = place
        for i in range(80):
            p = str(i)
            if p in present:
                frame["places"].setdefault(present[p], []).append(p)
            else:
                frame["homes"].setdefault(str(i // 4), []).append(p)
        assert sum(map(len, frame["homes"].values())) + sum(map(len, frame["places"].values())) == 80
        out[str((h + 1) * 60)] = frame
    return out


def prepare_and_run() -> None:
    pap = old.build_pap()
    for arm in ARMS:
        folder = DATA / arm
        if not (folder / "patterns.json").exists():
            save_json(folder / "pap.json", pap)
            save_json(folder / "patterns.json", build_equal_patterns(arm))
            save_json(
                folder / "provenance.json",
                {
                    "synthetic": True,
                    "days": DAYS,
                    "arm": arm,
                    "schedule_seed": SCHEDULE_SEED,
                    "profile": profile_for(arm),
                    "description": (
                        "Symmetric daily permutation across all 40 people per group; "
                        "eliminates both household exclusion and index-case attendance skew."
                    ),
                },
            )

    def run_one(job: tuple[str, int]) -> str:
        arm, seed = job
        name = f"{arm}-{seed}"
        dest = RUNS / name
        if (dest / "manifest.json").exists() and json.loads((dest / "manifest.json").read_text()).get("status") == "complete":
            return name
        cfg = old.base_config(seed, zero_seeds=False)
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
            str(DATA / arm),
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

    jobs = [(arm, seed) for seed in SEEDS for arm in ARMS]
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
        for idx, done in enumerate(ex.map(run_one, jobs), 1):
            if idx % 20 == 0 or idx == len(jobs):
                print(f"{idx}/{len(jobs)} complete ({done})", flush=True)


if __name__ == "__main__":
    prepare_and_run()
