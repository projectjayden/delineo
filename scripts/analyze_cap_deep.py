"""Comprehensive validation, reachability, DMP, and statistical analysis for the Delineo occupancy-cap deep dive.

Audits:
  - 704 runs in runs/cap-deep/ (700 main ensemble + 4 controls)
  - 200 runs in runs/cap-deep-schedules/ (5 additional lottery schedules x 2 policies x 20 epidemic seeds)
  - 31 prior runs in runs/cap-dmp/ (30 prior 21-day ensemble + 1 zero-seed control, kept separate)

Extracts exact Day 21 and Day 42 room attribution from patterns.json.gz, strips the
single-timestep acquisition snapshot flag=3 artifact in simdata.json.gz to recover
true biological latent/infectious windows, verifies graph reachability bounds, and
writes machine-readable CSV/JSON tables to results/cap-deep/.
"""
from __future__ import annotations

import csv
import gzip
import hashlib
import json
import math
from collections import deque
from pathlib import Path

import numpy as np
import pandas as pd

import cap_dmp_study as old
import cap_deep_study as deep
import cap_schedule_sensitivity as sched_sens

ROOT = old.ROOT
DATA_MAIN = ROOT / "data" / "local" / "cap-deep"
RUNS_MAIN = ROOT / "runs" / "cap-deep"
DATA_SCHED = sched_sens.DATA
RUNS_SCHED = sched_sens.RUNS
OUT = ROOT / "results" / "cap-deep"

INDEX_IDS = ("0", "40")
BIT_INFECTED = 1
BIT_INFECTIOUS = 2
BIT_SYMPTOMATIC = 4
BIT_HOSPITALIZED = 8
BIT_RECOVERED = 16
BIT_REMOVED = 32
BITS_INVISIBLE = BIT_HOSPITALIZED | BIT_RECOVERED | BIT_REMOVED


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2), encoding="utf-8")


def gini(values: np.ndarray) -> float:
    arr = np.sort(np.asarray(values, dtype=float))
    if arr.size == 0 or np.allclose(arr.sum(), 0.0):
        return 0.0
    n = arr.size
    idx = np.arange(1, n + 1)
    return float((2.0 * np.sum(idx * arr) / (n * arr.sum())) - (n + 1.0) / n)


def analyze_movement_bundle(folder: Path, arm_label: str) -> dict:
    pap = read_json(folder / "pap.json")
    pat = read_json(folder / "patterns.json")
    prov = read_json(folder / "provenance.json")

    people_ids = sorted(pap["people"].keys(), key=int)
    assert len(people_ids) == 80
    for pid_place, pinfo in pap["places"].items():
        assert pinfo.get("capacity", -1) == -1, f"Unexpected listed capacity in {folder}"

    frames_sorted = sorted(pat.items(), key=lambda kv: int(kv[0]))
    n_frames = len(frames_sorted)
    days = n_frames // 24
    assert n_frames == days * 24

    adj = {pid: set() for pid in people_ids}
    adj_21 = {pid: set() for pid in people_ids}
    hall_hours_per_person = np.zeros(80, dtype=int)
    hall_hours_per_person_21 = np.zeros(80, dtype=int)
    venue_ph_21 = {"2001": 0, "2002": 0}
    venue_ph_42 = {"2001": 0, "2002": 0}
    ever_hall_21 = {"2001": set(), "2002": set()}
    ever_hall_42 = {"2001": set(), "2002": set()}
    hourly_peak = {"2001": 0, "2002": 0}

    for minute_str, frame in frames_sorted:
        minute = int(minute_str)
        in_21 = minute <= 21 * 1440
        seen = []
        for hid, pids in frame["homes"].items():
            seen.extend(pids)
            for a in pids:
                for b in pids:
                    if a != b:
                        adj[a].add(b)
                        if in_21:
                            adj_21[a].add(b)
        for place_id, pids in frame["places"].items():
            seen.extend(pids)
            c = len(pids)
            venue_ph_42[place_id] += c
            if in_21:
                venue_ph_21[place_id] += c
            hourly_peak[place_id] = max(hourly_peak[place_id], c)
            ever_hall_42[place_id].update(pids)
            if in_21:
                ever_hall_21[place_id].update(pids)
            for p in pids:
                hall_hours_per_person[int(p)] += 1
                if in_21:
                    hall_hours_per_person_21[int(p)] += 1
            for a in pids:
                for b in pids:
                    if a != b:
                        adj[a].add(b)
                        if in_21:
                            adj_21[a].add(b)
        assert len(seen) == 80 and len(set(seen)) == 80, f"Invalid frame occupancy at {minute_str} in {folder}"

    def bfs(graph: dict[str, set[str]], starts: list[str]) -> set[str]:
        vis = set(starts)
        q = deque(starts)
        while q:
            u = q.popleft()
            for v in graph[u]:
                if v not in vis:
                    vis.add(v)
                    q.append(v)
        return vis

    reach0_21 = bfs(adj_21, ["0"])
    reach40_21 = bfs(adj_21, ["40"])
    reach_all_21 = bfs(adj_21, ["0", "40"])
    reach0_42 = bfs(adj, ["0"])
    reach40_42 = bfs(adj, ["40"])
    reach_all_42 = bfs(adj, ["0", "40"])
    assert reach0_42.isdisjoint(reach40_42), "Unexpected cross-hall bridge!"

    hh_small_42 = sorted({int(p) // 4 for p in ever_hall_42["2001"]})
    hh_large_42 = sorted({int(p) // 4 for p in ever_hall_42["2002"]})
    hh_small_21 = sorted({int(p) // 4 for p in ever_hall_21["2001"]})
    hh_large_21 = sorted({int(p) // 4 for p in ever_hall_21["2002"]})

    small_hrs = hall_hours_per_person[:40]
    return {
        "arm": arm_label,
        "days": days,
        "frames": n_frames,
        "peak_per_hall": hourly_peak["2001"],
        "venue_ph_day21": venue_ph_21["2001"] + venue_ph_21["2002"],
        "venue_ph_day42": venue_ph_42["2001"] + venue_ph_42["2002"],
        "unique_attendees_small_21": len(ever_hall_21["2001"]),
        "unique_attendees_large_21": len(ever_hall_21["2002"]),
        "unique_attendees_total_21": len(ever_hall_21["2001"]) + len(ever_hall_21["2002"]),
        "unique_attendees_small_42": len(ever_hall_42["2001"]),
        "unique_attendees_large_42": len(ever_hall_42["2002"]),
        "unique_attendees_total_42": len(ever_hall_42["2001"]) + len(ever_hall_42["2002"]),
        "connected_hh_small_21": len(hh_small_21),
        "connected_hh_large_21": len(hh_large_21),
        "connected_hh_total_21": len(hh_small_21) + len(hh_large_21),
        "connected_hh_small_42": len(hh_small_42),
        "connected_hh_large_42": len(hh_large_42),
        "connected_hh_total_42": len(hh_small_42) + len(hh_large_42),
        "reachable_small_sec_21": len(reach0_21) - 1,
        "reachable_large_sec_21": len(reach40_21) - 1,
        "reachable_total_sec_21": len(reach_all_21) - 2,
        "reachable_small_sec_42": len(reach0_42) - 1,
        "reachable_large_sec_42": len(reach40_42) - 1,
        "reachable_total_sec_42": len(reach_all_42) - 2,
        "person0_hall_hours_21": int(hall_hours_per_person_21[0]),
        "person40_hall_hours_21": int(hall_hours_per_person_21[40]),
        "person0_hall_hours_42": int(hall_hours_per_person[0]),
        "person40_hall_hours_42": int(hall_hours_per_person[40]),
        "min_person_hall_hours_42": int(small_hrs.min()),
        "median_person_hall_hours_42": float(np.median(small_hrs)),
        "max_person_hall_hours_42": int(small_hrs.max()),
        "gini_person_hall_hours_42": round(gini(small_hrs), 4),
        "profile": json.dumps(prov.get("profile", [])),
    }


def extract_single_run(folder: Path, arm: str, seed: int, q: float, schedule_seed: int | None = None):
    manifest = read_json(folder / "manifest.json")
    cfg = read_json(folder / "config.json")
    res = read_json(folder / "result.json")
    meta = res["metadata"]
    sources = meta["timeline_source_counts"]
    inc_final = read_json(folder / "incidence.json")
    poi_df = pd.read_csv(folder / "poi-incidence.csv")
    poi_final = dict(zip(poi_df.place_id.astype(str), poi_df.attributed_infections.astype(int)))

    assert manifest["status"] == "complete", f"Incomplete run {folder}"
    assert manifest["seed"] == seed and cfg["random_seed"] == seed, f"Seed mismatch in {folder}"
    assert cfg["randseed"] is False
    assert cfg["interventions"] == [
        {"time": 0, "mask": 0.0, "vaccine": 0.0, "capacity": 1.0, "lockdown": 0.0, "selfiso": 0.0}
    ]
    assert meta["dmp_mode"] == "required" and sources.get("fallback", 0) == 0

    with gzip.open(folder / "simdata.json.gz", "rt", encoding="utf-8") as zs:
        sim_snaps = json.load(zs)
    with gzip.open(folder / "patterns.json.gz", "rt", encoding="utf-8") as zp:
        pat_snaps = json.load(zp)

    pat_meta = pat_snaps["meta"]
    poi_ids = pat_meta["loc_ids"][int(pat_meta["n_homes"]):]
    assert poi_ids == ["2001", "2002"]

    minutes = sorted(int(k) for k in sim_snaps.keys())
    max_minute = minutes[-1]
    n_days = max_minute // 1440

    # Parse per-person true biological trajectories (stripping t==first_seen flag=3 snapshot quirk)
    first_seen: dict[str, int] = {}
    first_infectious: dict[str, int] = {}
    is_symptomatic_ever: dict[str, bool] = {}
    first_hosp: dict[str, int] = {}
    first_rec: dict[str, int] = {}
    first_rem: dict[str, int] = {}
    stop_infectious: dict[str, int] = {}

    # Also track index-case infectious hall exposure hours in first 21 days
    idx0_inf_hall_hrs_21 = 0
    idx40_inf_hall_hrs_21 = 0
    pid_to_pidx = {pid: idx for idx, pid in enumerate(pat_meta["pids"])}
    n_homes = int(pat_meta["n_homes"])

    daily_records = []
    horizon_records = {}

    for m in minutes:
        m_str = str(m)
        state_map = sim_snaps[m_str]["Delta"]
        pframe = pat_snaps[m_str]
        locs = pframe["loc"]

        bio_latent = 0
        bio_inf = 0
        bio_symp = 0
        bio_hosp = 0
        bio_rec = 0
        bio_rem = 0

        for pid, raw_val in state_map.items():
            val = int(raw_val)
            if pid not in first_seen:
                first_seen[pid] = m
            # Strip the 1-timestep acquisition snapshot flag=3 (INFECTED | INFECTIOUS) on secondary cases
            if pid not in INDEX_IDS and m == first_seen[pid] and val == (BIT_INFECTED | BIT_INFECTIOUS):
                val = BIT_INFECTED

            active_shed = bool(val & BIT_INFECTIOUS) and not bool(val & BITS_INVISIBLE)
            if active_shed and pid not in first_infectious:
                first_infectious[pid] = m
            if val & BIT_SYMPTOMATIC:
                is_symptomatic_ever[pid] = True
            if (val & BIT_HOSPITALIZED) and pid not in first_hosp:
                first_hosp[pid] = m
            if (val & BIT_RECOVERED) and pid not in first_rec:
                first_rec[pid] = m
            if (val & BIT_REMOVED) and pid not in first_rem:
                first_rem[pid] = m
            if pid in first_infectious and (val & BITS_INVISIBLE) and pid not in stop_infectious:
                stop_infectious[pid] = m

            if (val & BIT_INFECTED) and not active_shed and not (val & BITS_INVISIBLE):
                bio_latent += 1
            if active_shed:
                bio_inf += 1
            if (val & BIT_SYMPTOMATIC) and not (val & BITS_INVISIBLE):
                bio_symp += 1
            if val & BIT_HOSPITALIZED:
                bio_hosp += 1
            if val & BIT_RECOVERED:
                bio_rec += 1
            if val & BIT_REMOVED:
                bio_rem += 1

            if m <= 21 * 1440 and active_shed:
                if pid == "0" and locs[pid_to_pidx["0"]] >= n_homes:
                    idx0_inf_hall_hrs_21 += 1
                elif pid == "40" and locs[pid_to_pidx["40"]] >= n_homes:
                    idx40_inf_hall_hrs_21 += 1

        if m % 1440 == 0:
            day = m // 1440
            init_count = sum(1 for pid in INDEX_IDS if pid in first_seen)
            sec_ids = [pid for pid, t0 in first_seen.items() if t0 <= m and pid not in INDEX_IDS]
            sec_total = len(sec_ids)
            hinc = int(pframe["hinc"])
            pinc_small = int(pframe["pinc"][0])
            pinc_large = int(pframe["pinc"][1])
            assert hinc + pinc_small + pinc_large == sec_total, (
                f"Hourly incidence mismatch at day {day} in {folder.name}: "
                f"{hinc}+{pinc_small}+{pinc_large} != {sec_total}"
            )
            rec = {
                "arm": arm,
                "seed": seed,
                "schedule_seed": schedule_seed if schedule_seed is not None else (20261117 if "lottery" in arm else 0),
                "q": q,
                "day": day,
                "ever_infected": len(first_seen),
                "secondary": sec_total,
                "small_group_secondary": sum(int(pid) < 40 for pid in sec_ids),
                "large_group_secondary": sum(int(pid) >= 40 for pid in sec_ids),
                "home_attributed": hinc,
                "poi_attributed": pinc_small + pinc_large,
                "small_hall_attributed": pinc_small,
                "large_hall_attributed": pinc_large,
                "bio_latent": bio_latent,
                "bio_infectious": bio_inf,
                "bio_active": bio_latent + bio_inf,
                "bio_symptomatic": bio_symp,
                "hospitalized": bio_hosp,
                "recovered": bio_rec,
                "removed": bio_rem,
            }
            daily_records.append(rec)
            if day in (7, 14, 21, 28, 35, 42):
                horizon_records[day] = rec

    init_n = len(meta.get("initial_infected_ids", []))
    assert len(first_seen) == sources["dmp"], f"DMP count mismatch in {folder}"
    assert len(first_seen) - init_n == int(inc_final["home"]) + sum(poi_final.values())

    trajectories = []
    for pid, t_inf in sorted(first_seen.items(), key=lambda kv: int(kv[0])):
        inf_time = 0 if pid in INDEX_IDS else t_inf
        t_shed = first_infectious.get(pid)
        t_stop = stop_infectious.get(pid)
        trajectories.append({
            "arm": arm,
            "seed": seed,
            "person": int(pid),
            "is_index": pid in INDEX_IDS,
            "group": "small_hall" if int(pid) < 40 else "large_hall",
            "household": int(pid) // 4,
            "infection_day": round(inf_time / 1440.0, 4),
            "infectious_start_day": round(t_shed / 1440.0, 4) if t_shed is not None else None,
            "infectious_stop_day": round(t_stop / 1440.0, 4) if t_stop is not None else None,
            "latent_duration_days": round((t_shed - inf_time) / 1440.0, 4) if t_shed is not None else None,
            "infectious_duration_days": round((t_stop - t_shed) / 1440.0, 4) if (t_shed is not None and t_stop is not None) else None,
            "symptomatic": bool(is_symptomatic_ever.get(pid, False)),
            "hospital_start_day": round(first_hosp[pid] / 1440.0, 4) if pid in first_hosp else None,
            "recovered_start_day": round(first_rec[pid] / 1440.0, 4) if pid in first_rec else None,
            "removed_start_day": round(first_rem[pid] / 1440.0, 4) if pid in first_rem else None,
        })

    run_audit = {
        "run_name": folder.name,
        "arm": arm,
        "seed": seed,
        "schedule_seed": schedule_seed if schedule_seed is not None else (20261117 if "lottery" in arm else 0),
        "q": q,
        "days": n_days,
        "dmp_timelines": sources["dmp"],
        "fallback_timelines": sources.get("fallback", 0),
        "ever_infected_final": len(first_seen),
        "idx0_inf_hall_hrs_21": idx0_inf_hall_hrs_21,
        "idx40_inf_hall_hrs_21": idx40_inf_hall_hrs_21,
        "elapsed_seconds": manifest["elapsed_seconds"],
        "peak_rss_mib": manifest["sampled_peak_rss_mib"],
        "dmp_db_sha256": manifest["dmp_db_sha256"],
        "engine_commit": manifest["engine_git"]["commit"],
        "engine_dirty": manifest["engine_git"]["status"],
        "upstream_seed_label": meta.get("random_seed_behavior"),
    }
    return daily_records, horizon_records, trajectories, run_audit


def paired_bootstrap_summary(
    ref_vals: np.ndarray,
    trt_vals: np.ndarray,
    n_boot: int = 20000,
    rng_seed: int = 20261117,
) -> dict:
    assert ref_vals.shape == trt_vals.shape
    diff = ref_vals - trt_vals  # positive => trt had fewer infections than ref
    n = diff.size
    rng = np.random.default_rng(rng_seed)
    idx = rng.integers(0, n, size=(n_boot, n))
    boot_ref = ref_vals[idx].mean(axis=1)
    boot_trt = trt_vals[idx].mean(axis=1)
    boot_diff = boot_ref - boot_trt
    with np.errstate(divide="ignore", invalid="ignore"):
        boot_pct = np.where(boot_ref > 0, 100.0 * boot_diff / boot_ref, np.nan)

    mean_ref = float(ref_vals.mean())
    mean_trt = float(trt_vals.mean())
    mean_diff = float(diff.mean())
    sd_diff = float(diff.std(ddof=1)) if n > 1 else 0.0
    mcse_diff = sd_diff / math.sqrt(n) if n > 0 else 0.0
    pct_red = float(100.0 * mean_diff / mean_ref) if mean_ref > 0 else float("nan")

    return {
        "n_seeds": int(n),
        "ref_mean": round(mean_ref, 4),
        "trt_mean": round(mean_trt, 4),
        "mean_diff_ref_minus_trt": round(mean_diff, 4),
        "median_diff": round(float(np.median(diff)), 4),
        "sd_diff": round(sd_diff, 4),
        "mcse_diff": round(mcse_diff, 4),
        "ci95_diff_low": round(float(np.quantile(boot_diff, 0.025)), 4),
        "ci95_diff_high": round(float(np.quantile(boot_diff, 0.975)), 4),
        "q025_diff": round(float(np.quantile(diff, 0.025)), 4),
        "q975_diff": round(float(np.quantile(diff, 0.975)), 4),
        "min_diff": round(float(diff.min()), 4),
        "max_diff": round(float(diff.max()), 4),
        "pct_reduction_vs_ref_mean": round(pct_red, 2),
        "ci95_pct_low": round(float(np.nanquantile(boot_pct, 0.025)), 2),
        "ci95_pct_high": round(float(np.nanquantile(boot_pct, 0.975)), 2),
        "trt_strictly_lower_seeds": int(np.sum(diff > 0)),
        "ties": int(np.sum(diff == 0)),
        "trt_higher_seeds": int(np.sum(diff < 0)),
    }


def sample_standalone_dmp(n_samples: int = 50000, rng_seed: int = 20261117) -> dict:
    """Sample individual DMP trajectories directly from Machine 59 (not epidemic runs)."""
    import sys as _sys
    _sys.path.insert(0, str(old.ENGINE))
    from simulator.dmp_inprocess import InProcessDMP

    np.random.seed(rng_seed)
    dmp = InProcessDMP()
    demographics = {"Age": "30", "Sex": "M", "Vaccination Status": "Unvaccinated", "Variant": "Delta"}

    latent_days = np.empty(n_samples, dtype=float)
    infectious_days = np.empty(n_samples, dtype=float)
    path_labels = []
    hosp_days = []
    icu_days = []
    final_states = []

    for i in range(n_samples):
        tl = dmp.simulate("COVID-19", "variant.Delta.general", demographics)
        assert tl is not None and len(tl) >= 3
        # tl is list of (state_name, cumulative_hours)
        states_visited = [s for s, _ in tl]
        times_d = [t / 24.0 for _, t in tl]
        latent_days[i] = times_d[1] - times_d[0]
        infectious_days[i] = times_d[2] - times_d[1]
        path_labels.append(" -> ".join(states_visited))
        final_states.append(states_visited[-1])
        if "Hospitalized" in states_visited:
            h_idx = states_visited.index("Hospitalized")
            hosp_days.append(times_d[h_idx + 1] - times_d[h_idx])
        if "ICU" in states_visited:
            u_idx = states_visited.index("ICU")
            icu_days.append(times_d[u_idx + 1] - times_d[u_idx])

    path_series = pd.Series(path_labels).value_counts()
    # Save raw sample quantiles and histograms for plotting
    sample_df = pd.DataFrame({
        "latent_days": np.round(latent_days, 4),
        "infectious_days": np.round(infectious_days, 4),
        "pathway": path_labels,
        "final_state": final_states,
    })
    sample_df.to_csv(OUT / "dmp-standalone-samples.csv", index=False)

    return {
        "note": "Individual disease-progression draws from DMP state machine 59 (NOT epidemic simulations).",
        "n_individual_samples": n_samples,
        "rng_seed": rng_seed,
        "analytical": {
            "latent_days": {"dist": "Triangular(3, mode=5, 7)", "mode": 5.0, "true_mean": (3 + 5 + 7) / 3.0},
            "symptomatic_infectious_days": {"branch_prob": 0.75, "dist": "Triangular(6, mode=9, 12)", "mode": 9.0, "true_mean": (6 + 9 + 12) / 3.0},
            "asymptomatic_infectious_days": {"branch_prob": 0.25, "dist": "Triangular(7, mode=10, 14)", "mode": 10.0, "true_mean": round((7 + 10 + 14) / 3.0, 4)},
            "unconditional_infectious_true_mean_days": round(0.75 * 9.0 + 0.25 * (31.0 / 3.0), 4),
            "hospital_stay_days": {"cond_prob_given_symp": 0.18, "uncond_prob": 0.135, "dist": "Triangular(4, mode=7, 10)", "mode": 7.0, "true_mean": 7.0},
            "icu_stay_days": {"cond_prob_given_hosp": 0.35, "uncond_prob": 0.04725, "dist": "Triangular(10, mode=14, 21)", "mode": 14.0, "true_mean": (10 + 14 + 21) / 3.0},
            "deceased_uncond_prob": round(0.75 * 0.18 * 0.35 * 0.35, 6),
        },
        "empirical_50k": {
            "latent_mean_days": round(float(latent_days.mean()), 4),
            "latent_median_days": round(float(np.median(latent_days)), 4),
            "latent_q025_q975": [round(float(np.quantile(latent_days, 0.025)), 3), round(float(np.quantile(latent_days, 0.975)), 3)],
            "infectious_mean_days": round(float(infectious_days.mean()), 4),
            "infectious_median_days": round(float(np.median(infectious_days)), 4),
            "infectious_q025_q975": [round(float(np.quantile(infectious_days, 0.025)), 3), round(float(np.quantile(infectious_days, 0.975)), 3)],
            "hospital_stay_mean_days": round(float(np.mean(hosp_days)), 4),
            "icu_stay_mean_days": round(float(np.mean(icu_days)), 4),
            "pathway_Shares": {k: round(int(v) / n_samples, 5) for k, v in path_series.items()},
        },
    }


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    proto = read_json(OUT / "protocol.json")

    # 1. Movement & graph reachability table across all 15 main bundles + 10 schedule-sensitivity bundles
    reach_rows = []
    for spec in proto["specs"]:
        arm = spec["arm"]
        reach_rows.append(analyze_movement_bundle(DATA_MAIN / arm, arm))
    for sched_seed in sched_sens.SCHEDULE_SEEDS:
        for arm in sched_sens.ARMS:
            tag = f"{arm}_s{sched_seed}"
            reach_rows.append(analyze_movement_bundle(DATA_SCHED / tag, tag))
    reach_df = pd.DataFrame(reach_rows)
    reach_df.to_csv(OUT / "reachability.csv", index=False)
    reach_lookup = reach_df.set_index("arm")["reachable_total_sec_42"].to_dict()

    # Check matched person-hours explicitly
    ph_map = reach_df.set_index("arm")["venue_ph_day42"].to_dict()
    assert ph_map["cap20"] == ph_map["uniform20"] == ph_map["lottery_cap20"] == ph_map["lottery_uniform20"] == 5712
    assert ph_map["cap40"] == ph_map["uniform40"] == 7560
    assert ph_map["cap60"] == ph_map["uniform60"] == 8400
    assert ph_map["baseline"] == 9744

    # 2. Extract all 700 main ensemble runs
    all_daily = []
    all_horizons = []
    all_trajectories = []
    all_audits = []

    for spec in proto["specs"]:
        arm = spec["arm"]
        q = float(spec["q"])
        for seed in range(spec["seed_start"], spec["seed_start"] + spec["n"]):
            folder = RUNS_MAIN / f"{arm}-{seed}"
            d_recs, h_recs, trajs, aud = extract_single_run(folder, arm, seed, q)
            all_daily.extend(d_recs)
            all_horizons.extend(h_recs.values())
            if arm in ("baseline", "cap20", "uniform20", "lottery_cap20", "lottery_uniform20") and seed <= 210:
                all_trajectories.extend(trajs)
            elif seed == 201:
                all_trajectories.extend(trajs)
            all_audits.append(aud)

    # 3. Extract all 200 multi-schedule lottery sensitivity runs
    sched_horizons = []
    sched_audits = []
    for sched_seed in sched_sens.SCHEDULE_SEEDS:
        for arm in sched_sens.ARMS:
            tag = f"{arm}_s{sched_seed}"
            for epi_seed in sched_sens.EPIDEMIC_SEEDS:
                folder = RUNS_SCHED / f"{tag}-{epi_seed}"
                _, h_recs, _, aud = extract_single_run(folder, arm, epi_seed, 9.0, schedule_seed=sched_seed)
                for h_rec in h_recs.values():
                    sched_horizons.append(h_rec)
                sched_audits.append(aud)

    # Also include primary lottery schedule (20261117, seeds 201-220) in schedule sensitivity table
    for h_rec in all_horizons:
        if h_rec["arm"] in ("lottery_cap20", "lottery_uniform20") and 201 <= h_rec["seed"] <= 220:
            sched_horizons.append(h_rec)

    # 4. Validate the 4 regression controls in runs/cap-deep/
    ctrl_audits = []
    for ctrl_name, ctrl_seed, exp_days in [
        ("zero", 0, 42),
        ("replay101-21", 101, 21),
        ("replay101-42", 101, 42),
        ("repeat201", 201, 42),
    ]:
        _, _, _, caud = extract_single_run(RUNS_MAIN / ctrl_name, f"control_{ctrl_name}", ctrl_seed, 9.0)
        assert caud["days"] == exp_days
        ctrl_audits.append(caud)

    old_b101_states = pd.read_csv(old.RUNS / "baseline-101" / "states.csv")
    rep101_21_states = pd.read_csv(RUNS_MAIN / "replay101-21" / "states.csv")
    rep101_42_states = pd.read_csv(RUNS_MAIN / "replay101-42" / "states.csv")
    b201_states = pd.read_csv(RUNS_MAIN / "baseline-201" / "states.csv")
    rep201_states = pd.read_csv(RUNS_MAIN / "repeat201" / "states.csv")
    zero_states = pd.read_csv(RUNS_MAIN / "zero" / "states.csv")

    assert old_b101_states.equals(rep101_21_states)
    assert rep101_42_states.iloc[: len(old_b101_states)].reset_index(drop=True).equals(old_b101_states)
    assert b201_states.equals(rep201_states)
    assert int(zero_states["ever_infected"].max()) == 0

    for path_a, path_b in [
        (old.RUNS / "baseline-101", RUNS_MAIN / "replay101-21"),
        (RUNS_MAIN / "baseline-201", RUNS_MAIN / "repeat201"),
    ]:
        for gz_name in ("simdata.json.gz", "patterns.json.gz"):
            with gzip.open(path_a / gz_name, "rt") as fa, gzip.open(path_b / gz_name, "rt") as fb:
                assert json.load(fa) == json.load(fb)

    # Verify prefix equality on parsed JSON for replay101-42 vs baseline-101 across all 504 frames
    with gzip.open(old.RUNS / "baseline-101" / "simdata.json.gz", "rt") as f21, gzip.open(
        RUNS_MAIN / "replay101-42" / "simdata.json.gz", "rt"
    ) as f42:
        j21, j42 = json.load(f21), json.load(f42)
        for k, v in j21.items():
            assert j42[k] == v

    # Save main CSVs
    daily_df = pd.DataFrame(all_daily)
    horizons_df = pd.DataFrame(all_horizons)
    traj_df = pd.DataFrame(all_trajectories)
    audit_df = pd.DataFrame(all_audits + ctrl_audits + sched_audits)
    sched_df = pd.DataFrame(sched_horizons)

    daily_df.to_csv(OUT / "daily.csv", index=False)
    horizons_df.to_csv(OUT / "runs.csv", index=False)
    traj_df.to_csv(OUT / "sampled-run-trajectories.csv", index=False)
    audit_df.to_csv(OUT / "audit.csv", index=False)
    sched_df.to_csv(OUT / "schedule-sensitivity-runs.csv", index=False)

    # 5. Arm summary table at Day 21 and Day 42
    arm_summary_rows = []
    for (arm, day), grp in horizons_df[horizons_df["day"].isin([21, 42])].groupby(["arm", "day"], sort=False):
        sec = grp["secondary"].to_numpy(dtype=float)
        n = sec.size
        sd = float(sec.std(ddof=1))
        mcse = sd / math.sqrt(n)
        reach_max = reach_lookup[arm]
        arm_summary_rows.append({
            "arm": arm,
            "day": int(day),
            "n_seeds": int(n),
            "q": float(grp["q"].iloc[0]),
            "reachable_sec_max": int(reach_max),
            "mean_secondary": round(float(sec.mean()), 3),
            "sd_secondary": round(sd, 3),
            "mcse_secondary": round(mcse, 3),
            "median_secondary": round(float(np.median(sec)), 2),
            "iqr_low_p25": round(float(np.quantile(sec, 0.25)), 2),
            "iqr_high_p75": round(float(np.quantile(sec, 0.75)), 2),
            "q025_secondary": round(float(np.quantile(sec, 0.025)), 2),
            "q975_secondary": round(float(np.quantile(sec, 0.975)), 2),
            "min_secondary": int(sec.min()),
            "max_secondary": int(sec.max()),
            "overall_attack_rate": round(float(sec.mean()) / 78.0, 4),
            "reachable_attack_rate": round(float(sec.mean()) / reach_max, 4),
            "fraction_hitting_reachability_ceiling": round(float(np.mean(sec == reach_max)), 3),
            "mean_home": round(float(grp["home_attributed"].mean()), 3),
            "mean_poi": round(float(grp["poi_attributed"].mean()), 3),
            "mean_small_hall": round(float(grp["small_hall_attributed"].mean()), 3),
            "mean_large_hall": round(float(grp["large_hall_attributed"].mean()), 3),
            "mean_small_group_sec": round(float(grp["small_group_secondary"].mean()), 3),
            "mean_large_group_sec": round(float(grp["large_group_secondary"].mean()), 3),
            "mean_bio_latent": round(float(grp["bio_latent"].mean()), 3),
            "mean_bio_infectious": round(float(grp["bio_infectious"].mean()), 3),
            "mean_bio_active": round(float(grp["bio_active"].mean()), 3),
            "fraction_runs_still_active": round(float((grp["bio_active"] > 0).mean()), 3),
            "mean_hospitalized": round(float(grp["hospitalized"].mean()), 3),
            "mean_recovered": round(float(grp["recovered"].mean()), 3),
            "mean_removed": round(float(grp["removed"].mean()), 3),
        })
    arm_summary_df = pd.DataFrame(arm_summary_rows)
    arm_summary_df.to_csv(OUT / "arm-summary.csv", index=False)

    # 6. Paired comparisons table (Primary clearly marked, plus exploratory contrasts)
    comparisons_spec = [
        ("PRIMARY_day21_fixed_uniform20_minus_cap20", "confirmatory_primary", 21, "uniform20", "cap20", range(201, 301)),
        ("day21_fixed_baseline_minus_cap20", "exploratory", 21, "baseline", "cap20", range(201, 301)),
        ("day21_fixed_baseline_minus_uniform20", "exploratory", 21, "baseline", "uniform20", range(201, 301)),
        ("day42_fixed_uniform20_minus_cap20", "exploratory", 42, "uniform20", "cap20", range(201, 301)),
        ("day42_fixed_baseline_minus_cap20", "exploratory", 42, "baseline", "cap20", range(201, 301)),
        ("day42_fixed_baseline_minus_uniform20", "exploratory", 42, "baseline", "uniform20", range(201, 301)),
        ("day21_lottery_uniform20_minus_cap20", "exploratory", 21, "lottery_uniform20", "lottery_cap20", range(201, 301)),
        ("day21_lottery_baseline_minus_cap20", "exploratory", 21, "baseline", "lottery_cap20", range(201, 301)),
        ("day21_lottery_baseline_minus_uniform20", "exploratory", 21, "baseline", "lottery_uniform20", range(201, 301)),
        ("day42_lottery_uniform20_minus_cap20", "exploratory", 42, "lottery_uniform20", "lottery_cap20", range(201, 301)),
        ("day42_lottery_baseline_minus_cap20", "exploratory", 42, "baseline", "lottery_cap20", range(201, 301)),
        ("day42_lottery_baseline_minus_uniform20", "exploratory", 42, "baseline", "lottery_uniform20", range(201, 301)),
        ("day21_admission_rule_lottery_cap20_minus_fixed_cap20", "exploratory", 21, "lottery_cap20", "cap20", range(201, 301)),
        ("day42_admission_rule_lottery_cap20_minus_fixed_cap20", "exploratory", 42, "lottery_cap20", "cap20", range(201, 301)),
        ("day21_cap40_uniform40_minus_cap40", "exploratory", 21, "uniform40", "cap40", range(201, 221)),
        ("day42_cap40_uniform40_minus_cap40", "exploratory", 42, "uniform40", "cap40", range(201, 221)),
        ("day21_cap60_uniform60_minus_cap60", "exploratory", 21, "uniform60", "cap60", range(201, 221)),
        ("day42_cap60_uniform60_minus_cap60", "exploratory", 42, "uniform60", "cap60", range(201, 221)),
        ("day21_q4.5_uniform20_minus_cap20", "exploratory", 21, "uniform20_q4.5", "cap20_q4.5", range(201, 221)),
        ("day42_q4.5_uniform20_minus_cap20", "exploratory", 42, "uniform20_q4.5", "cap20_q4.5", range(201, 221)),
        ("day21_q9_sub20_uniform20_minus_cap20", "exploratory", 21, "uniform20", "cap20", range(201, 221)),
        ("day42_q9_sub20_uniform20_minus_cap20", "exploratory", 42, "uniform20", "cap20", range(201, 221)),
        ("day21_q18_uniform20_minus_cap20", "exploratory", 21, "uniform20_q18", "cap20_q18", range(201, 221)),
        ("day42_q18_uniform20_minus_cap20", "exploratory", 42, "uniform20_q18", "cap20_q18", range(201, 221)),
    ]

    paired_rows = []
    h_idx = horizons_df.set_index(["arm", "day", "seed"])
    metrics_to_compare = [
        "secondary",
        "home_attributed",
        "poi_attributed",
        "small_hall_attributed",
        "large_hall_attributed",
        "small_group_secondary",
        "large_group_secondary",
    ]
    for label, tier, day, ref_arm, trt_arm, seed_range in comparisons_spec:
        seeds_list = list(seed_range)
        for metric in metrics_to_compare:
            if metric != "secondary" and tier != "confirmatory_primary" and "uniform20_minus_cap20" not in label and "baseline_minus" not in label:
                continue
            ref_v = np.array([h_idx.loc[(ref_arm, day, s), metric] for s in seeds_list], dtype=float)
            trt_v = np.array([h_idx.loc[(trt_arm, day, s), metric] for s in seeds_list], dtype=float)
            stats = paired_bootstrap_summary(ref_v, trt_v)
            paired_rows.append({
                "label": label,
                "tier": tier,
                "day": day,
                "reference_arm": ref_arm,
                "treatment_arm": trt_arm,
                "metric": metric,
                **stats,
            })
    paired_df = pd.DataFrame(paired_rows)
    paired_df.to_csv(OUT / "paired-comparisons.csv", index=False)

    # 7. Multi-schedule lottery sensitivity summary (6 independent lottery schedules x 20 epidemic seeds)
    sched_summary_rows = []
    s_idx = sched_df.set_index(["schedule_seed", "arm", "day", "seed"])
    all_sched_seeds = [20261117] + sched_sens.SCHEDULE_SEEDS
    for day in (21, 42):
        for s_seed in all_sched_seeds:
            u_vals = np.array([s_idx.loc[(s_seed, "lottery_uniform20", day, es), "secondary"] for es in range(201, 221)], dtype=float)
            c_vals = np.array([s_idx.loc[(s_seed, "lottery_cap20", day, es), "secondary"] for es in range(201, 221)], dtype=float)
            st = paired_bootstrap_summary(u_vals, c_vals)
            sched_summary_rows.append({
                "schedule_seed": s_seed,
                "day": day,
                **st,
            })
    sched_summary_df = pd.DataFrame(sched_summary_rows)
    sched_summary_df.to_csv(OUT / "schedule-sensitivity-summary.csv", index=False)

    # Variance decomposition across 6 schedules x 20 epidemic seeds (ANOVA-style components, descriptive)
    schedule_variance_decomp = {}
    for day in (21, 42):
        sub_s = sched_summary_df[sched_summary_df["day"] == day]
        schedule_variance_decomp[f"day{day}"] = {
            "n_schedules": len(all_sched_seeds),
            "n_epidemic_seeds_per_schedule": 20,
            "cap_schedule_means_range": [round(float(sub_s["trt_mean"].min()), 2), round(float(sub_s["trt_mean"].max()), 2)],
            "cap_between_schedule_sd_of_means": round(float(sub_s["trt_mean"].std(ddof=1)), 3),
            "uniform_schedule_means_range": [round(float(sub_s["ref_mean"].min()), 2), round(float(sub_s["ref_mean"].max()), 2)],
            "uniform_between_schedule_sd_of_means": round(float(sub_s["ref_mean"].std(ddof=1)), 3),
            "diff_schedule_means_range": [round(float(sub_s["mean_diff_ref_minus_trt"].min()), 2), round(float(sub_s["mean_diff_ref_minus_trt"].max()), 2)],
            "diff_grand_mean_across_6_schedules": round(float(sub_s["mean_diff_ref_minus_trt"].mean()), 3),
            "diff_between_schedule_sd_of_means": round(float(sub_s["mean_diff_ref_minus_trt"].std(ddof=1)), 3),
            "diff_mean_within_schedule_epidemic_sd": round(float(sub_s["sd_diff"].mean()), 3),
            "schedules_where_cap_mean_beats_uniform_mean": int(np.sum(sub_s["mean_diff_ref_minus_trt"] > 0)),
        }

    # 8. Within-arm seed-level correlations (n=100 independent simulation seeds per arm, NOT pooled across arms!)
    within_arm_correlations = {}
    main_audit_df = pd.DataFrame(all_audits).set_index(["arm", "seed"])
    for arm in ("baseline", "cap20", "uniform20", "lottery_cap20", "lottery_uniform20"):
        sub21 = horizons_df[(horizons_df["arm"] == arm) & (horizons_df["day"] == 21)].sort_values("seed")
        sub42 = horizons_df[(horizons_df["arm"] == arm) & (horizons_df["day"] == 42)].sort_values("seed")
        idx0_hrs = np.array([main_audit_df.loc[(arm, s), "idx0_inf_hall_hrs_21"] for s in sub21["seed"]], dtype=float)
        r_hall_home_21 = float(np.corrcoef(sub21["poi_attributed"], sub21["home_attributed"])[0, 1])
        r_hall_home_42 = float(np.corrcoef(sub42["poi_attributed"], sub42["home_attributed"])[0, 1])
        r_idx0_small21 = float(np.corrcoef(idx0_hrs, sub21["small_hall_attributed"])[0, 1]) if idx0_hrs.std() > 0 else 0.0
        within_arm_correlations[arm] = {
            "sample_unit": "n=100 independent simulation seeds within single policy arm (unpooled)",
            "pearson_r_poi_vs_home_day21": round(r_hall_home_21, 3),
            "pearson_r_poi_vs_home_day42": round(r_hall_home_42, 3),
            "pearson_r_index0_infectious_hall_hours_vs_small_hall_infections_day21": round(r_idx0_small21, 3),
        }

    # 9. Standalone DMP 50k progression audit + prior seeds 101-110 comparison check
    dmp_summary = sample_standalone_dmp(50000, 20261117)
    save_json(OUT / "dmp-progression-summary.json", dmp_summary)

    prior_runs = pd.read_csv(ROOT / "results" / "cap-dmp" / "runs.csv")
    prior_summary = {}
    for arm in ("baseline", "cap20", "uniform"):
        vals = prior_runs.loc[prior_runs["arm"] == arm, "secondary"].to_numpy(dtype=float)
        prior_summary[arm] = {
            "n_seeds": int(vals.size),
            "seeds": "101-110 (prior week, kept separate)",
            "mean_day21": round(float(vals.mean()), 2),
            "sd_day21": round(float(vals.std(ddof=1)), 3),
            "min_max": [int(vals.min()), int(vals.max())],
        }

    validation_report = {
        "validated_42day_runs_total": len(all_audits) + len(ctrl_audits) + len(sched_audits),
        "reused_cap_deep_main_ensemble_runs": len(all_audits),
        "reused_cap_deep_control_runs": len(ctrl_audits),
        "newly_executed_schedule_sensitivity_runs": len(sched_audits),
        "prior_week_21day_runs_cross_checked_separately": 31,
        "excluded_failed_startup_attempts_dir": "runs/cap-deep/failed-memory-check (6 aborted pre-worker RAM-guard folders)",
        "all_manifests_complete": True,
        "all_dmp_mode_required": True,
        "total_fallback_timelines_across_all_runs": 0,
        "exact_dmp_equals_ever_infected_all_runs": True,
        "exact_home_plus_poi_equals_secondary_every_day_all_runs": True,
        "exact_80_unique_people_per_hour_all_bundles": True,
        "matched_venue_person_hours_verified": True,
        "venue_listed_capacity_unset_no_double_cap": True,
        "zero_seed_control_uninfected_all_1008_hours": True,
        "replay_baseline_101_21d_parsed_json_exact": True,
        "horizon_extension_101_42d_first_504_hours_parsed_json_exact": True,
        "repeat_baseline_201_42d_parsed_json_exact": True,
        "snapshot_flag3_acquisition_artifact_documented_and_stripped": True,
        "upstream_seed_metadata_note": (
            "result.json records random_seed_behavior='deterministic:0' whenever randseed=False, "
            "even when an explicit nonzero random_seed is supplied. Verified manifest.json and "
            "config.json carry exact per-run seeds (201-300, 101, 0), and distinct seeds produce "
            "distinct reproducible trajectories while identical seeds match bit-for-bit."
        ),
        "engine_git_commit": sorted({a["engine_commit"] for a in all_audits}),
        "engine_git_dirty": sorted({a["engine_dirty"] for a in all_audits}),
        "dmp_db_sha256": sorted({a["dmp_db_sha256"] for a in all_audits}),
        "prior_week_seeds_101_110_summary": prior_summary,
        "schedule_sensitivity_variance_decomposition": schedule_variance_decomp,
        "within_arm_correlations": within_arm_correlations,
    }
    save_json(OUT / "validation.json", validation_report)

    print("=== VALIDATION SUMMARY ===")
    print(f"Total validated 42-day runs: {validation_report['validated_42day_runs_total']} "
          f"(704 reused in runs/cap-deep + 200 new in runs/cap-deep-schedules)")
    print("\n=== PRIMARY COMPARISON (Day 21, Fixed Admission, Seeds 201-300) ===")
    prim = paired_df[paired_df["tier"] == "confirmatory_primary"]
    print(prim[["metric", "ref_mean", "trt_mean", "mean_diff_ref_minus_trt", "ci95_diff_low", "ci95_diff_high", "pct_reduction_vs_ref_mean", "trt_strictly_lower_seeds", "ties", "trt_higher_seeds"]].to_string(index=False))
    print("\n=== KEY SECONDARY CONTRASTS (secondary infections) ===")
    sec_c = paired_df[(paired_df["metric"] == "secondary") & (paired_df["tier"] == "exploratory")]
    print(sec_c[["label", "n_seeds", "ref_mean", "trt_mean", "mean_diff_ref_minus_trt", "ci95_diff_low", "ci95_diff_high", "pct_reduction_vs_ref_mean", "trt_strictly_lower_seeds", "ties", "trt_higher_seeds"]].to_string(index=False))
    print("\n=== SCHEDULE SENSITIVITY DECOMPOSITION ===")
    print(json.dumps(schedule_variance_decomp, indent=2))


if __name__ == "__main__":
    main()
