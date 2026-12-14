"""Validate and summarize the equal-rotation runs (runs/cap-deep-equal).

Uses the same checks and bootstrap as analyze_cap_deep.py and writes
results/cap-deep/equal-rotation-{runs,daily,audit,reachability,paired}.csv.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

import analyze_cap_deep as A

DATA = A.ROOT / "data" / "local" / "cap-deep-equal"
RUNS = A.ROOT / "runs" / "cap-deep-equal"
ARMS = ("equal_baseline", "equal_cap20", "equal_uniform20")
SEEDS = range(201, 221)


def main() -> None:
    reach = pd.DataFrame([A.analyze_movement_bundle(DATA / arm, arm) for arm in ARMS])
    horizons, audits, daily = [], [], []
    for arm in ARMS:
        for seed in SEEDS:
            d, h, _, a = A.extract_single_run(RUNS / f"{arm}-{seed}", arm, seed, 9.0)
            horizons += list(h.values())
            audits.append(a)
            daily += d
    hdf = pd.DataFrame(horizons)
    adf = pd.DataFrame(audits)
    assert int(adf.fallback_timelines.sum()) == 0
    idx = hdf.set_index(["arm", "day", "seed"])
    rows = []
    for day in (21, 42):
        for ref, trt in (("equal_uniform20", "equal_cap20"), ("equal_baseline", "equal_cap20"), ("equal_baseline", "equal_uniform20")):
            rv = np.array([idx.loc[(ref, day, s), "secondary"] for s in SEEDS], float)
            tv = np.array([idx.loc[(trt, day, s), "secondary"] for s in SEEDS], float)
            rows.append(dict(day=day, reference_arm=ref, treatment_arm=trt, **A.paired_bootstrap_summary(rv, tv)))
    reach.to_csv(A.OUT / "equal-rotation-reachability.csv", index=False)
    hdf.to_csv(A.OUT / "equal-rotation-runs.csv", index=False)
    pd.DataFrame(daily).to_csv(A.OUT / "equal-rotation-daily.csv", index=False)
    adf.to_csv(A.OUT / "equal-rotation-audit.csv", index=False)
    pd.DataFrame(rows).to_csv(A.OUT / "equal-rotation-paired.csv", index=False)
    print(pd.DataFrame(rows)[["day", "reference_arm", "treatment_arm", "mean_diff_ref_minus_trt", "ci95_diff_low", "ci95_diff_high"]].to_string(index=False))


if __name__ == "__main__":
    main()
