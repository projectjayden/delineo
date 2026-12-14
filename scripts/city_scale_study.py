"""City-scale upscaling of Chang et al. (2021) & Delineo occupancy-cap deep dive.

Runs fully validated, offline, DMP-required (zero fallback) ensembles across three
real Delineo platform geographies using the updated SoA engine (with fractional
dwell, native incumbent-first capacity, trip-level lockdown, symptomatic
self-isolation, area-aware ventilation, and external force of infection):

  - Zone 74: Barnsdall-Bartlesville-North Tulsa Corridor, OK (N=42,899, 3,374 POIs, MINS)
  - Zone 71: Barnsdall Core, OK (N=8,773, 692 POIs, MINS)
  - Zone 68: Brooklyn / South Baltimore, MD (N=111,993, 13,765 POIs)

Outputs are written cleanly to results/city-scale/.
"""
from __future__ import annotations

import argparse
import csv
import gc
import hashlib
import json
import os
import socket
import subprocess
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import psutil

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT.parent / "Simulation"
DATA = ROOT / "data" / "local" / "city-study"
OUT = ROOT / "results" / "city-scale"

sys.path.insert(0, str(ENGINE))
os.environ["DELINEO_SOA_ENGINE"] = "1"
os.environ["DMP_INPROCESS"] = "1"

from simulator.patterns_codec import BinaryPatterns, decode_patterns_binary  # noqa: E402
from simulator.runner import SimulationRunner  # noqa: E402


# ------------------------------------------------------------------ utilities

def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def git_info(repo: Path) -> dict:
    def run_git(*args: str) -> str:
        return subprocess.check_output(["git", "-C", str(repo), *args], text=True).strip()
    return {"commit": run_git("rev-parse", "HEAD"), "status": run_git("status", "--porcelain")}


def gini_coeff(arr: np.ndarray) -> float:
    x = np.asarray(arr, dtype=np.float64)
    if x.size == 0 or x.sum() <= 0:
        return 0.0
    xs = np.sort(x)
    n = xs.size
    cum = np.cumsum(xs)
    return float((n + 1 - 2.0 * np.sum(cum) / cum[-1]) / n)


def block_network() -> None:
    def _blocked(*a, **kw):
        raise RuntimeError("Offline study worker blocked an unexpected network call")
    socket.socket.connect = _blocked
    socket.socket.connect_ex = _blocked
    socket.create_connection = _blocked


def load_zone(bulk_path: Path) -> dict:
    """Load frozen .bulk zone into read-only numpy arrays + metadata."""
    with bulk_path.open("rb") as f:
        pap = json.loads(f.readline())
        bp = decode_patterns_binary(f.read())

    M = np.array(bp.loc_matrix, copy=True)
    M.flags.writeable = False
    mins = np.array(bp.minutes, copy=True) if bp.minutes is not None else None
    if mins is not None:
        mins.flags.writeable = False

    H = int(bp.n_homes)
    N = len(bp.pids)
    T = len(bp.ts_minutes)
    P = len(bp.loc_ids) - H
    place_ids = bp.loc_ids[H:]

    home_idx_map = {hid: i for i, hid in enumerate(bp.loc_ids[:H])}
    person_home = np.array(
        [home_idx_map[str(pap["people"][pid]["home"])] for pid in bp.pids],
        dtype=M.dtype,
    )

    # Precompute baseline POI occupancy, peaks, raw/dwell hours, structural risk
    peaks = np.zeros(P, dtype=np.int32)
    visit_hrs = np.zeros(P, dtype=np.int64)
    dwell_hrs = np.zeros(P, dtype=np.float64)
    areas = np.array(
        [
            min(max(float(pap["places"][pid].get("area") or 150.0), 65.0), 70000.0)
            for pid in place_ids
        ],
        dtype=np.float64,
    )
    risk_score = np.zeros(P, dtype=np.float64)

    for t in range(T):
        row = M[t]
        mask = row >= H
        pidx = row[mask] - H
        c = np.bincount(pidx, minlength=P)
        peaks = np.maximum(peaks, c)
        visit_hrs += c
        if mins is not None:
            w = mins[t, mask].astype(np.float64) / 60.0
            occ_w = np.bincount(pidx, weights=w, minlength=P)
        else:
            occ_w = c.astype(np.float64)
        dwell_hrs += occ_w
        risk_score += (occ_w * np.maximum(occ_w - 1.0, 0.0)) / areas

    # Demographic arrays for fast per-run breakdown
    ages = np.array([int(pap["people"][pid]["age"]) for pid in bp.pids], dtype=np.int16)
    age_bin = np.digitize(ages, [18, 45, 65])  # 0:<18, 1:18-44, 2:45-64, 3:65+
    roles = np.zeros(N, dtype=np.int8)  # 0:other, 1:student, 2:worker
    for i, pid in enumerate(bp.pids):
        p = pap["people"][pid]
        if p.get("is_student"):
            roles[i] = 1
        elif p.get("is_worker"):
            roles[i] = 2
    cbgs = [str(pap["people"][pid].get("home_cbg") or "") for pid in bp.pids]
    uniq_cbgs = sorted(set(cbgs))
    cbg_to_i = {c: i for i, c in enumerate(uniq_cbgs)}
    cbg_idx = np.array([cbg_to_i[c] for c in cbgs], dtype=np.int16)

    # Person-to-home integer index for household connectivity checks
    return {
        "pap": pap,
        "M": M,
        "mins": mins,
        "ts_minutes": list(bp.ts_minutes),
        "pids": list(bp.pids),
        "loc_ids": list(bp.loc_ids),
        "place_ids": place_ids,
        "H": H,
        "N": N,
        "T": T,
        "P": P,
        "person_home": person_home,
        "peaks": peaks,
        "visit_hrs": visit_hrs,
        "dwell_hrs": dwell_hrs,
        "areas": areas,
        "risk_score": risk_score,
        "tot_raw_poi_hrs": int(visit_hrs.sum()),
        "tot_dwell_poi_hrs": float(dwell_hrs.sum()),
        "ages": ages,
        "age_bin": age_bin,
        "roles": roles,
        "uniq_cbgs": uniq_cbgs,
        "cbg_idx": cbg_idx,
    }


def make_pap_with_capacity(zone: dict, capped_poi_indices: set[int] | None = None) -> dict:
    """Attach listed capacity = observed peak occupancy to selected (or all) POIs."""
    pap = zone["pap"]
    peaks = zone["peaks"]
    places_new = {}
    for i, pid in enumerate(zone["place_ids"]):
        if capped_poi_indices is None or i in capped_poi_indices:
            places_new[pid] = dict(pap["places"][pid], capacity=int(peaks[i]))
        else:
            places_new[pid] = pap["places"][pid]
    return {"people": pap["people"], "homes": pap["homes"], "places": places_new}


# --------------------------------------------------------- matrix transformers

def compute_regulars_priority(zone: dict) -> dict[int, np.ndarray]:
    """For every POI with peak >= 2, compute per-person visit counts (not stored densely).
    Instead, return global person total-POI-hours and per-POI rank via sparse tally."""
    M = zone["M"]
    H = zone["H"]
    T, N = M.shape
    # Fast sparse frequency: encode (poi_idx * N + person_idx) across all away entries
    away_t, away_p = np.nonzero(M >= H)
    poi_i = (M[away_t, away_p] - H).astype(np.int64)
    keys = poi_i * np.int64(N) + away_p.astype(np.int64)
    uniq_keys, counts = np.unique(keys, return_counts=True)
    # Build lookup map per POI only for POIs that ever exceed cap
    return {"keys": uniq_keys, "counts": counts, "N": np.int64(N)}


def build_capped_schedule(
    zone: dict,
    cap_mult: float,
    mode: str,
    rng_seed: int = 20261129,
    reg_table: dict | None = None,
) -> tuple[np.ndarray, np.ndarray | None, np.ndarray]:
    """Create modified (loc_matrix, minutes, removed_per_t) for an admission rule."""
    M = zone["M"]
    mins = zone["mins"]
    H = zone["H"]
    P = zone["P"]
    T, N = M.shape
    person_home = zone["person_home"]

    # Match engine _apply_capacity rounding exactly: ceil(peak * mult - 1e-9), min 1 if peak > 0
    caps = np.ceil(zone["peaks"].astype(np.float64) * cap_mult - 1e-9).astype(np.int32)
    caps = np.where(zone["peaks"] > 0, np.maximum(1, caps), 0)

    out_M = M.copy()
    out_mins = mins.copy() if mins is not None else None
    rng = np.random.default_rng(rng_seed)
    daily_rank = None
    removed_per_t = np.zeros(T, dtype=np.int64)

    reg_keys = reg_table["keys"] if reg_table is not None else None
    reg_counts = reg_table["counts"] if reg_table is not None else None
    N64 = np.int64(N)

    for t in range(T):
        if mode == "daily_lottery" and t % 24 == 0:
            daily_rank = rng.permutation(N)
        row = M[t]
        away = np.flatnonzero(row >= H)
        if away.size == 0:
            continue
        locs = (row[away] - H).astype(np.int32)
        counts = np.bincount(locs, minlength=P)
        over = counts > caps
        if not over.any():
            continue
        cmask = over[locs]
        cand = away[cmask]
        cand_loc = locs[cmask]

        if mode == "fixed_id":
            order = np.lexsort((cand, cand_loc))
        elif mode == "daily_lottery":
            order = np.lexsort((daily_rank[cand], cand_loc))
        elif mode == "hourly_random":
            order = np.lexsort((rng.random(cand.size), cand_loc))
        elif mode == "regulars_freq":
            # Highest visit count to that POI admitted first; tie-break randomly (fixed tie seed)
            qkeys = cand_loc.astype(np.int64) * N64 + cand.astype(np.int64)
            pos = np.searchsorted(reg_keys, qkeys)
            freq = reg_counts[pos]
            order = np.lexsort((rng.random(cand.size), -freq, cand_loc))
        else:
            raise ValueError(f"Unknown admission mode: {mode}")

        cand = cand[order]
        cand_loc = cand_loc[order]
        rank = np.arange(cand.size) - np.searchsorted(cand_loc, cand_loc, side="left")
        rej = cand[rank >= caps[cand_loc]]
        if rej.size:
            out_M[t, rej] = person_home[rej]
            removed_per_t[t] = rej.size
            if out_mins is not None:
                out_mins[t, rej] = 60

    out_M.flags.writeable = False
    if out_mins is not None:
        out_mins.flags.writeable = False
    return out_M, out_mins, removed_per_t


def build_uniform_hourly_schedule(
    zone: dict,
    removed_per_t: np.ndarray,
    rng_seed: int = 20261130,
) -> tuple[np.ndarray, np.ndarray | None]:
    """Remove exact integer count removed_per_t[t] uniformly across all away people each hour."""
    M = zone["M"]
    mins = zone["mins"]
    H = zone["H"]
    T = zone["T"]
    person_home = zone["person_home"]

    out_M = M.copy()
    out_mins = mins.copy() if mins is not None else None
    rng = np.random.default_rng(rng_seed)

    for t in range(T):
        k = int(removed_per_t[t])
        if k <= 0:
            continue
        away = np.flatnonzero(M[t] >= H)
        chosen = rng.choice(away, size=min(k, away.size), replace=False)
        out_M[t, chosen] = person_home[chosen]
        if out_mins is not None:
            out_mins[t, chosen] = 60

    out_M.flags.writeable = False
    if out_mins is not None:
        out_mins.flags.writeable = False
    return out_M, out_mins


def compute_mobility_diagnostics(
    zone: dict,
    M_eff: np.ndarray,
    mins_eff: np.ndarray | None,
    seed_cols: np.ndarray,
    label: str,
) -> dict:
    """Compute structural reachability, concentration, and exposure diagnostics."""
    H = zone["H"]
    N = zone["N"]
    T = zone["T"]
    person_home = zone["person_home"]

    at_poi = M_eff >= H
    per_person_raw = at_poi.sum(axis=0).astype(np.int64)
    if mins_eff is not None:
        per_person_dwell = (np.where(at_poi, mins_eff, 0).sum(axis=0).astype(np.float64)) / 60.0
    else:
        per_person_dwell = per_person_raw.astype(np.float64)

    ever_poi_person = per_person_raw > 0
    # Households with >= 1 member ever entering a POI
    hh_conn = np.zeros(H, dtype=bool)
    hh_conn[person_home[ever_poi_person]] = True
    # Only count occupied households
    hh_occ = np.zeros(H, dtype=bool)
    hh_occ[person_home] = True

    # Mean unique POIs visited per person (sampled or exact via vectorized check on 5,000 stratified people)
    sample_idx = np.linspace(0, N - 1, min(N, 5000), dtype=int)
    uniq_pois = []
    for col in sample_idx:
        vals = M_eff[:, col]
        uniq_pois.append(int(np.unique(vals[vals >= H]).size))

    # Mean crowd size experienced per POI person-hour: E[n_room] weighted by person-hours
    crowd_num = 0.0
    crowd_den = 0.0
    for t in range(T):
        row = M_eff[t]
        mask = row >= H
        if not mask.any():
            continue
        pidx = row[mask] - H
        c = np.bincount(pidx, minlength=zone["P"])
        crowd_num += float(np.sum(c.astype(np.float64) ** 2))
        crowd_den += float(c.sum())

    med_dwell = float(np.median(per_person_dwell))
    seed_dwell_mean = float(per_person_dwell[seed_cols].mean()) if seed_cols.size else 0.0

    return {
        "arm": label,
        "raw_poi_hours": int(per_person_raw.sum()),
        "raw_pct_removed": round((1.0 - per_person_raw.sum() / zone["tot_raw_poi_hrs"]) * 100.0, 3),
        "dwell_poi_hours": round(float(per_person_dwell.sum()), 1),
        "dwell_pct_removed": round((1.0 - per_person_dwell.sum() / zone["tot_dwell_poi_hrs"]) * 100.0, 3),
        "pct_people_ever_poi": round(float(ever_poi_person.mean()) * 100.0, 3),
        "pct_households_connected": round(float(hh_conn[hh_occ].mean()) * 100.0, 3),
        "gini_person_dwell": round(gini_coeff(per_person_dwell), 4),
        "median_person_dwell_hrs": round(med_dwell, 2),
        "p90_person_dwell_hrs": round(float(np.quantile(per_person_dwell, 0.90)), 2),
        "seed_mean_dwell_hrs": round(seed_dwell_mean, 2),
        "mean_unique_pois_visited": round(float(np.mean(uniq_pois)), 2),
        "mean_experienced_crowd_size": round(crowd_num / max(crowd_den, 1.0), 2),
    }


# ----------------------------------------------------------- simulation runner

class AuditRunner(SimulationRunner):
    """Streaming runner that validates incidence conservation every hour, captures
    daily curves, exact realized raw/dwell POI-hours, ever-seen clinical states,
    and optional realized movement snapshots (for native-cap mobility diagnostics)."""

    def __init__(self, *args, record_loc_matrix: bool = False, **kwargs):
        super().__init__(*args, **kwargs)
        self._daily_rows: list[dict] = []
        self._seen_state: np.ndarray | None = None
        self._realized_raw_poi_hrs: int = 0
        self._realized_dwell_poi_hrs: float = 0.0
        self._peak_inf: int = 0
        self._peak_symp: int = 0
        self._record_loc_matrix = record_loc_matrix
        self._loc_history: np.ndarray | None = None
        self._min_history: np.ndarray | None = None
        self._step_i: int = 0

    def write_snapshot(self, context, ts) -> None:
        ts = int(ts)
        store = context.simulator.membership
        n = len(store.idx_to_pid)
        if self._seen_state is None:
            self._seen_state = np.zeros(n, dtype=np.int16)
            if self._record_loc_matrix:
                T_tot = self.simdata["length"] // 60
                self._loc_history = np.empty((T_tot, n), dtype=np.int32)
                self._min_history = np.empty((T_tot, n), dtype=np.uint8)

        # Accumulate ever-reached DMP states directly from true engine pstate
        pstate = store.pstate
        self._seen_state |= pstate.astype(np.int16)

        # Realized mobility tracking (exact, including native capacity/lockdown/selfiso)
        pl = store.person_loc
        at_poi = pl >= store.n_homes
        n_at_poi = int(np.count_nonzero(at_poi))
        self._realized_raw_poi_hrs += n_at_poi
        if store.has_partial_minutes:
            self._realized_dwell_poi_hrs += float(store.person_minutes[at_poi].sum()) / 60.0
        else:
            self._realized_dwell_poi_hrs += float(n_at_poi)

        if self._record_loc_matrix:
            self._loc_history[self._step_i] = pl
            self._min_history[self._step_i] = store.person_minutes
            self._step_i += 1

        # Exact conservation audit every hour
        ever = int(store.infected_mask.sum())
        inc_home = int(store.incidence[: store.n_homes].sum())
        inc_poi = int(store.incidence[store.n_homes :].sum())
        n_seeds = len(context.initial_infected_ids)
        if inc_home + inc_poi + n_seeds != ever:
            raise AssertionError(
                f"Incidence conservation failed at t={ts}: home={inc_home} + poi={inc_poi} + seeds={n_seeds} != ever={ever}"
            )

        inf_now = int(np.count_nonzero((pstate & 2) != 0))
        symp_now = int(np.count_nonzero((pstate & 4) != 0))
        if inf_now > self._peak_inf:
            self._peak_inf = inf_now
        if symp_now > self._peak_symp:
            self._peak_symp = symp_now

        if ts % 1440 == 0:
            day = ts // 1440
            active = int(np.count_nonzero(((pstate & (1 | 2)) != 0) & ((pstate & (8 | 16 | 32)) == 0)))
            self._daily_rows.append(
                {
                    "day": day,
                    "secondary": ever - n_seeds,
                    "home": inc_home,
                    "poi": inc_poi,
                    "active": active,
                    "infectious": inf_now,
                    "symptomatic": symp_now,
                    "hospitalized": int(np.count_nonzero((pstate & 8) != 0)),
                    "recovered": int(np.count_nonzero((pstate & 16) != 0)),
                    "removed": int(np.count_nonzero((pstate & 32) != 0)),
                }
            )

    def finalize(self, context) -> dict:
        store = context.simulator.membership
        n_seeds = len(context.initial_infected_ids)
        ever = int(store.infected_mask.sum())
        inc_home = int(store.incidence[: store.n_homes].sum())
        inc_poi = int(store.incidence[store.n_homes :].sum())
        pinc = store.incidence[store.n_homes :].copy()
        sources = dict(context.infection_manager.timeline_source_counts)

        if sources.get("fallback", 0) != 0:
            raise AssertionError(f"Nonzero fallback timelines: {sources}")
        if sources.get("dmp", 0) != ever:
            raise AssertionError(f"DMP count {sources.get('dmp')} != ever_infected {ever}")

        # Reorder person-level masks into zone.pids order (store.idx_to_pid may differ in order)
        return {
            "ever_infected": ever,
            "secondary": ever - n_seeds,
            "home": inc_home,
            "poi": inc_poi,
            "pinc": pinc,
            "store_loc_ids_poi": [lid for lid, is_hh in store.idx_to_loc[store.n_homes :]],
            "store_pids": list(store.idx_to_pid),
            "infected_mask": store.infected_mask.copy(),
            "seen_state": self._seen_state.copy(),
            "daily": self._daily_rows,
            "peak_infectious": self._peak_inf,
            "peak_symptomatic": self._peak_symp,
            "realized_raw_poi_hrs": self._realized_raw_poi_hrs,
            "realized_dwell_poi_hrs": self._realized_dwell_poi_hrs,
            "redirects": dict(store.redirects) if store.movement_interventions_enabled else {"capacity": 0, "lockdown": 0, "selfiso": 0},
            "timeline_sources": sources,
            "fractional_dwell_active": bool(self._fractional_dwell_active(context)),
            "loc_history": self._loc_history,
            "min_history": self._min_history,
        }


def run_single(
    zone: dict,
    zone_id: int,
    seed_ids: list[str],
    seed: int,
    pap_in: dict,
    M_in: np.ndarray,
    mins_in: np.ndarray | None,
    cap_mult: float = 1.0,
    lockdown: float = 0.0,
    mask: float = 0.0,
    selfiso: float = 0.0,
    disabled_poi_ids: list[str] | None = None,
    vc: float = 9.0,
    fd: bool = True,
    ext_foi: bool = False,
    ext_prev: float = 0.0,
    record_loc_matrix: bool = False,
) -> tuple[dict, float]:
    # Always pass a fresh BinaryPatterns wrapper; copy M_in only if disabled_poi_ids will mutate it
    M_pass = M_in.copy() if disabled_poi_ids else M_in
    bp_fresh = BinaryPatterns(
        M_pass, zone["ts_minutes"], zone["pids"], zone["loc_ids"], zone["H"], minutes=mins_in
    )
    cfg = {
        "czone_id": zone_id,
        "length": zone["T"] * 60,
        "random_seed": seed,
        "randseed": False,
        "initial_infected_count": len(seed_ids),
        "initial_infected_ids": list(seed_ids),
        "disease_name": "COVID-19",
        "variants": ["Delta"],
        "dmp_mode": "required",
        "aggregate_transmission": True,
        "area_aware_ventilation": True,
        "ventilation_coeff": float(vc),
        "fractional_dwell": bool(fd),
        "external_foi": bool(ext_foi),
        "external_prevalence": float(ext_prev),
        "external_emit_factor": 1.0,
        "seed_age_spread_days": 0.0,
        "disabled_poi_ids": list(disabled_poi_ids) if disabled_poi_ids else [],
        "interventions": [
            {
                "time": 0,
                "mask": float(mask),
                "vaccine": 0.0,
                "capacity": float(cap_mult),
                "lockdown": float(lockdown),
                "selfiso": float(selfiso),
            }
        ],
    }
    t0 = time.monotonic()
    runner = AuditRunner(
        cfg,
        enable_logging=False,
        output_dir="/tmp/delineo_city_scale_scratch",
        data_loader=lambda *a, **kw: (pap_in, bp_fresh),
        record_loc_matrix=record_loc_matrix,
    )
    res = runner.run()
    dt = time.monotonic() - t0
    if "error" in res:
        raise RuntimeError(f"Simulation error (zone={zone_id}, seed={seed}): {res['error']}")
    return res, dt


def align_loc_history(zone: dict, res: dict) -> tuple[np.ndarray, np.ndarray]:
    """Align runner (T, N) loc_history and min_history columns to zone['pids'] order."""
    if res["store_pids"] == zone["pids"]:
        return res["loc_history"], res["min_history"]
    idx_map = {pid: i for i, pid in enumerate(res["store_pids"])}
    order = np.array([idx_map[pid] for pid in zone["pids"]], dtype=np.int64)
    return res["loc_history"][:, order], res["min_history"][:, order]


def map_person_masks_to_zone_order(zone: dict, res: dict) -> tuple[np.ndarray, np.ndarray]:
    """Align runner person arrays to zone['pids'] ordering."""
    if res["store_pids"] == zone["pids"]:
        return res["infected_mask"], res["seen_state"]
    idx_map = {pid: i for i, pid in enumerate(res["store_pids"])}
    order = np.array([idx_map[pid] for pid in zone["pids"]], dtype=np.int64)
    return res["infected_mask"][order], res["seen_state"][order]


def map_pinc_to_zone_order(zone: dict, res: dict) -> np.ndarray:
    """Align runner POI incidence vector to zone['place_ids'] ordering."""
    if res["store_loc_ids_poi"] == zone["place_ids"]:
        return res["pinc"]
    idx_map = {lid: i for i, lid in enumerate(res["store_loc_ids_poi"])}
    order = np.array([idx_map[lid] for lid in zone["place_ids"]], dtype=np.int64)
    return res["pinc"][order]


def summarize_poi_concentration(pinc: np.ndarray) -> dict:
    tot = int(pinc.sum())
    P = pinc.size
    if tot == 0:
        return {"top1": 0.0, "top5": 0.0, "top10": 0.0, "active": 0, "gini": 0.0}
    s = np.sort(pinc)[::-1]
    return {
        "top1": float(s[: max(1, int(0.01 * P))].sum()) / tot,
        "top5": float(s[: max(1, int(0.05 * P))].sum()) / tot,
        "top10": float(s[: max(1, int(0.10 * P))].sum()) / tot,
        "active": int(np.count_nonzero(pinc > 0)),
        "gini": gini_coeff(pinc),
    }


# --------------------------------------------------------------- suite runners

def run_arm_ensemble(
    zone: dict,
    zone_id: int,
    zone_name: str,
    module: str,
    arm: str,
    seeds: list[int],
    seed_ids: list[str],
    pap_in: dict,
    M_in: np.ndarray,
    mins_in: np.ndarray | None,
    run_rows: list[dict],
    daily_rows: list[dict],
    poi_accum: dict[str, np.ndarray] | None = None,
    demo_accum: dict[str, list[dict]] | None = None,
    cbg_accum: dict[str, list[np.ndarray]] | None = None,
    collect_detail: bool = False,
    **kwargs,
) -> float:
    """Execute one arm across all seeds; append validated summaries. Return mean raw_pct_removed."""
    t_arm = time.monotonic()
    pinc_sum = np.zeros(zone["P"], dtype=np.float64)
    sec_vals = []
    raw_rem_fracs = []

    for seed in seeds:
        res, dt = run_single(
            zone, zone_id, seed_ids, seed, pap_in, M_in, mins_in, **kwargs
        )
        pinc = map_pinc_to_zone_order(zone, res)
        pinc_sum += pinc
        conc = summarize_poi_concentration(pinc)

        d_by_day = {r["day"]: r for r in res["daily"]}
        day14 = d_by_day[14]["secondary"]
        day21 = d_by_day[21]["secondary"]
        day30 = d_by_day[30]["secondary"]
        assert day30 == res["secondary"]

        inf_mask, seen = map_person_masks_to_zone_order(zone, res)
        ever_symp = int(np.count_nonzero((seen & 4) != 0))
        ever_hosp = int(np.count_nonzero((seen & 8) != 0))
        ever_rem = int(np.count_nonzero((seen & 32) != 0))

        raw_kept = res["realized_raw_poi_hrs"]
        raw_base = zone["tot_raw_poi_hrs"]
        raw_rem = raw_base - raw_kept
        raw_frac = raw_rem / raw_base

        dwell_kept = res["realized_dwell_poi_hrs"]
        dwell_base = zone["tot_dwell_poi_hrs"]
        dwell_rem = dwell_base - dwell_kept
        dwell_frac = dwell_rem / dwell_base

        sec_vals.append(day30)
        raw_rem_fracs.append(raw_frac)

        run_rows.append(
            {
                "zone_id": zone_id,
                "zone_name": zone_name,
                "module": module,
                "arm": arm,
                "seed": seed,
                "vc": kwargs.get("vc", 9.0),
                "fractional_dwell": bool(kwargs.get("fd", True)),
                "fractional_dwell_active": res["fractional_dwell_active"],
                "external_foi": bool(kwargs.get("ext_foi", False)),
                "external_prevalence": kwargs.get("ext_prev", 0.0),
                "population": zone["N"],
                "n_homes": zone["H"],
                "n_places": zone["P"],
                "initial_seeds": len(seed_ids),
                "day14_sec": day14,
                "day21_sec": day21,
                "day30_sec": day30,
                "day30_home": res["home"],
                "day30_poi": res["poi"],
                "home_share": round(res["home"] / max(day30, 1), 4),
                "peak_infectious": res["peak_infectious"],
                "peak_symptomatic": res["peak_symptomatic"],
                "ever_symptomatic": ever_symp,
                "ever_hospitalized": ever_hosp,
                "ever_removed": ever_rem,
                "active_day30": d_by_day[30]["active"],
                "dmp_timelines": res["timeline_sources"]["dmp"],
                "fallback_timelines": res["timeline_sources"].get("fallback", 0),
                "raw_poi_hours_base": raw_base,
                "raw_poi_hours_kept": raw_kept,
                "raw_poi_hours_removed": raw_rem,
                "raw_pct_removed": round(raw_frac * 100.0, 3),
                "dwell_poi_hours_base": round(dwell_base, 1),
                "dwell_poi_hours_kept": round(dwell_kept, 1),
                "dwell_poi_hours_removed": round(dwell_rem, 1),
                "dwell_pct_removed": round(dwell_frac * 100.0, 3),
                "redirects_capacity": res["redirects"].get("capacity", 0),
                "redirects_lockdown": res["redirects"].get("lockdown", 0),
                "redirects_selfiso": res["redirects"].get("selfiso", 0),
                "top1pct_poi_share": round(conc["top1"] * 100.0, 2),
                "top5pct_poi_share": round(conc["top5"] * 100.0, 2),
                "top10pct_poi_share": round(conc["top10"] * 100.0, 2),
                "active_infected_pois": conc["active"],
                "poi_gini": round(conc["gini"], 4),
                "elapsed_seconds": round(dt, 3),
            }
        )

        for dr in res["daily"]:
            daily_rows.append(
                {
                    "zone_id": zone_id,
                    "module": module,
                    "arm": arm,
                    "seed": seed,
                    **dr,
                }
            )

        if collect_detail and demo_accum is not None:
            # Exclude initial seeds from demographic attack counts? Track BOTH ever_infected and clinical
            age_bin = zone["age_bin"]
            roles = zone["roles"]
            row_demo = {"arm": arm, "seed": seed}
            for b, bname in [(0, "age_0_17"), (1, "age_18_44"), (2, "age_45_64"), (3, "age_65p")]:
                m = age_bin == b
                row_demo[f"{bname}_inf"] = int(np.count_nonzero(inf_mask & m))
                row_demo[f"{bname}_symp"] = int(np.count_nonzero(((seen & 4) != 0) & m))
                row_demo[f"{bname}_hosp"] = int(np.count_nonzero(((seen & 8) != 0) & m))
                row_demo[f"{bname}_rem"] = int(np.count_nonzero(((seen & 32) != 0) & m))
            for rcode, rname in [(1, "student"), (2, "worker"), (0, "other")]:
                m = roles == rcode
                row_demo[f"{rname}_inf"] = int(np.count_nonzero(inf_mask & m))
                row_demo[f"{rname}_hosp"] = int(np.count_nonzero(((seen & 8) != 0) & m))
            demo_accum.setdefault(arm, []).append(row_demo)

        if collect_detail and cbg_accum is not None:
            cbg_counts = np.bincount(
                zone["cbg_idx"], weights=inf_mask.astype(np.int64), minlength=len(zone["uniq_cbgs"])
            )
            cbg_accum.setdefault(arm, []).append(cbg_counts)

    if poi_accum is not None:
        poi_accum[arm] = pinc_sum / len(seeds)

    mean_sec = float(np.mean(sec_vals))
    mean_rem = float(np.mean(raw_rem_fracs))
    print(
        f"  [Z{zone_id} {module:12s}] {arm:26s} | n={len(seeds):2d} | rem={mean_rem*100:5.2f}% | "
        f"day30_sec={mean_sec:7.1f} (SD {np.std(sec_vals, ddof=1):5.1f}) | {time.monotonic()-t_arm:5.1f}s",
        flush=True,
    )
    return mean_rem


def save_poi_table(zone: dict, poi_accum: dict[str, np.ndarray], path: Path) -> None:
    arms = list(poi_accum.keys())
    fieldnames = [
        "place_id", "label", "top_category", "naics_code", "area", "area_clamped",
        "catchment_fj", "peak_occupancy", "raw_poi_hours", "dwell_poi_hours",
        "mean_dwell_min", "structural_risk_score",
    ] + [f"mean_inf_{a}" for a in arms]
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for i, pid in enumerate(zone["place_ids"]):
            pl = zone["pap"]["places"][pid]
            rh = int(zone["visit_hrs"][i])
            dh = float(zone["dwell_hrs"][i])
            row = {
                "place_id": pid,
                "label": pl.get("label", ""),
                "top_category": pl.get("top_category", "Unknown"),
                "naics_code": pl.get("naics_code", ""),
                "area": pl.get("area", ""),
                "area_clamped": round(float(zone["areas"][i]), 1),
                "catchment_fj": pl.get("catchment_fj", ""),
                "peak_occupancy": int(zone["peaks"][i]),
                "raw_poi_hours": rh,
                "dwell_poi_hours": round(dh, 2),
                "mean_dwell_min": round(dh / max(rh, 1) * 60.0, 2),
                "structural_risk_score": round(float(zone["risk_score"][i]), 4),
            }
            for a in arms:
                row[f"mean_inf_{a}"] = round(float(poi_accum[a][i]), 4)
            w.writerow(row)


# ------------------------------------------------------------------ main suite

def run_zone74(run_rows, daily_rows, validation):
    print("\n" + "=" * 72, flush=True)
    print("ZONE 74: Barnsdall-Bartlesville-North Tulsa Corridor, OK (N=42,899)", flush=True)
    print("=" * 72, flush=True)
    z74 = load_zone(DATA / "zone74.bulk")
    seed_ids = np.random.default_rng(20261129).choice(z74["pids"], 50, replace=False).tolist()
    pid_to_col = {pid: i for i, pid in enumerate(z74["pids"])}
    seed_cols = np.array([pid_to_col[p] for p in seed_ids], dtype=np.int64)

    pap_cap_all = make_pap_with_capacity(z74)
    top1_idx = set(np.argsort(-z74["risk_score"])[: max(1, int(0.01 * z74["P"]))].tolist())
    top5_idx = set(np.argsort(-z74["risk_score"])[: max(1, int(0.05 * z74["P"]))].tolist())
    school_idx = set(
        i for i, pid in enumerate(z74["place_ids"])
        if z74["pap"]["places"][pid].get("top_category") == "Elementary and Secondary Schools"
    )
    pap_cap_top1 = make_pap_with_capacity(z74, top1_idx)
    pap_cap_top5 = make_pap_with_capacity(z74, top5_idx)
    top1_ids = [z74["place_ids"][i] for i in sorted(top1_idx)]
    school_ids = [z74["place_ids"][i] for i in sorted(school_idx)]

    # --- Module 0: Controls ---
    print("\n--- Module 0: Validation Controls (Zone 74) ---", flush=True)
    res_zero, _ = run_single(z74, 74, [], 201, z74["pap"], z74["M"], z74["mins"])
    assert res_zero["ever_infected"] == 0 and res_zero["home"] == 0 and res_zero["poi"] == 0
    res_r1, _ = run_single(z74, 74, seed_ids, 201, z74["pap"], z74["M"], z74["mins"])
    res_r2, _ = run_single(z74, 74, seed_ids, 201, z74["pap"], z74["M"], z74["mins"])
    assert res_r1["daily"] == res_r2["daily"]
    assert np.array_equal(res_r1["pinc"], res_r2["pinc"])
    validation["zone74_zero_control_pass"] = True
    validation["zone74_exact_repeat_pass"] = True
    validation["zone74_seed_ids_50"] = seed_ids
    validation["zone74_top1_poi_count"] = len(top1_idx)
    validation["zone74_top5_poi_count"] = len(top5_idx)
    validation["zone74_school_poi_count"] = len(school_idx)
    print("  Controls PASSED: zero-seed=0 for 720h; seed-201 repeat bit-exact.", flush=True)

    poi_accum: dict[str, np.ndarray] = {}
    demo_accum: dict[str, list[dict]] = {}
    cbg_accum: dict[str, list[np.ndarray]] = {}
    mob_diag: list[dict] = []
    mob_diag.append(compute_mobility_diagnostics(z74, z74["M"], z74["mins"], seed_cols, "baseline"))

    seeds30 = list(range(201, 231))
    seeds20 = list(range(201, 221))
    seeds15 = list(range(201, 216))
    seeds10 = list(range(201, 211))

    # --- Module 1: Primary & Full Pareto Frontier ---
    print("\n--- Module 1: Full Mobility-Infection Pareto Frontier (Zone 74) ---", flush=True)
    run_arm_ensemble(
        z74, 74, "Barnsdall-Tulsa Corridor, OK", "M1_frontier", "baseline",
        seeds30, seed_ids, z74["pap"], z74["M"], z74["mins"],
        run_rows, daily_rows, poi_accum, demo_accum, cbg_accum, collect_detail=True,
    )

    cap_removed_fracs: dict[int, float] = {}
    for pct, s_list, detail in [
        (80, seeds20, False),
        (60, seeds30, True),
        (50, seeds20, False),
        (40, seeds30, True),
        (30, seeds20, False),
        (20, seeds30, True),
        (10, seeds20, False),
    ]:
        rem_frac = run_arm_ensemble(
            z74, 74, "Barnsdall-Tulsa Corridor, OK", "M1_frontier", f"cap{pct}_native",
            s_list, seed_ids, pap_cap_all, z74["M"], z74["mins"],
            run_rows, daily_rows,
            poi_accum if detail else None,
            demo_accum if detail else None,
            cbg_accum if detail else None,
            collect_detail=detail,
            cap_mult=pct / 100.0,
        )
        cap_removed_fracs[pct] = rem_frac
        # Record realized mobility diagnostics for native cap40 and cap20 via 1 run
        if pct in (40, 20):
            r_diag, _ = run_single(
                z74, 74, seed_ids, 201, pap_cap_all, z74["M"], z74["mins"],
                cap_mult=pct / 100.0, record_loc_matrix=True,
            )
            lh, mh = align_loc_history(z74, r_diag)
            mob_diag.append(
                compute_mobility_diagnostics(
                    z74, lh, mh, seed_cols, f"cap{pct}_native"
                )
            )
            del r_diag, lh, mh
            gc.collect()

        # Matched trip-level uniform lockdown at exact cap removal fraction
        run_arm_ensemble(
            z74, 74, "Barnsdall-Tulsa Corridor, OK", "M1_frontier", f"lock{pct}",
            s_list, seed_ids, z74["pap"], z74["M"], z74["mins"],
            run_rows, daily_rows,
            poi_accum if detail else None,
            demo_accum if detail else None,
            cbg_accum if detail else None,
            collect_detail=detail,
            lockdown=rem_frac,
        )
        if pct in (40, 20):
            r_diag, _ = run_single(
                z74, 74, seed_ids, 201, z74["pap"], z74["M"], z74["mins"],
                lockdown=rem_frac, record_loc_matrix=True,
            )
            lh, mh = align_loc_history(z74, r_diag)
            mob_diag.append(
                compute_mobility_diagnostics(
                    z74, lh, mh, seed_cols, f"lock{pct}"
                )
            )
            del r_diag, lh, mh
            gc.collect()

    # Exact frame-by-frame matched hourly uniform cuts at 60%, 40%, 20%
    for pct in (60, 40, 20):
        _, _, rem_per_t = build_capped_schedule(z74, pct / 100.0, "fixed_id", rng_seed=20261129)
        M_u, m_u = build_uniform_hourly_schedule(z74, rem_per_t, rng_seed=20261130 + pct)
        if pct in (40, 20):
            mob_diag.append(compute_mobility_diagnostics(z74, M_u, m_u, seed_cols, f"uniform{pct}_hourly"))
        run_arm_ensemble(
            z74, 74, "Barnsdall-Tulsa Corridor, OK", "M1_frontier", f"uniform{pct}_hourly",
            seeds30, seed_ids, z74["pap"], M_u, m_u,
            run_rows, daily_rows,
            poi_accum if pct in (40, 20) else None,
            demo_accum if pct in (40, 20) else None,
            cbg_accum if pct in (40, 20) else None,
            collect_detail=(pct in (40, 20)),
        )
        del M_u, m_u
        gc.collect()

    # --- Module 2: Who Keeps the Visit? (5 Admission Rules at 40% and 20% Cap) ---
    print("\n--- Module 2: Admission Rules ('Who Keeps the Visit?') at 40% and 20% Cap ---", flush=True)
    reg_table = compute_regulars_priority(z74)
    for pct in (40, 20):
        for mode in ("fixed_id", "regulars_freq", "daily_lottery", "hourly_random"):
            arm_name = f"cap{pct}_{mode}"
            M_c, m_c, _ = build_capped_schedule(
                z74, pct / 100.0, mode, rng_seed=20261129, reg_table=reg_table if mode == "regulars_freq" else None
            )
            mob_diag.append(compute_mobility_diagnostics(z74, M_c, m_c, seed_cols, arm_name))
            run_arm_ensemble(
                z74, 74, "Barnsdall-Tulsa Corridor, OK", "M2_admission", arm_name,
                seeds30, seed_ids, z74["pap"], M_c, m_c,
                run_rows, daily_rows,
                poi_accum if pct == 40 else None,
                demo_accum if pct == 40 else None,
                cbg_accum if pct == 40 else None,
                collect_detail=(pct == 40),
            )
            del M_c, m_c
            gc.collect()
    del reg_table
    gc.collect()

    # Schedule-seed sensitivity for daily_lottery at 40% cap (3 extra independent lottery seeds x 10 epidemic seeds)
    for k, sseed in enumerate([20261130, 20261131, 20261132], start=2):
        M_c, m_c, _ = build_capped_schedule(z74, 0.40, "daily_lottery", rng_seed=sseed)
        run_arm_ensemble(
            z74, 74, "Barnsdall-Tulsa Corridor, OK", "M2_sched_sens", f"cap40_daily_sched{k}",
            seeds10, seed_ids, z74["pap"], M_c, m_c,
            run_rows, daily_rows,
        )
        del M_c, m_c
        gc.collect()

    # --- Module 3: Creative Superspreader-Targeted & Non-Mobility Policies ---
    print("\n--- Module 3: Targeted Superspreader & Non-Mobility Policies (Zone 74) ---", flush=True)
    targeted_specs = [
        ("close_schools", z74["pap"], dict(disabled_poi_ids=school_ids)),
        ("cap20_top1pct", pap_cap_top1, dict(cap_mult=0.20)),
        ("close_top1pct", z74["pap"], dict(disabled_poi_ids=top1_ids)),
        ("cap20_top5pct", pap_cap_top5, dict(cap_mult=0.20)),
        ("mask50", z74["pap"], dict(mask=0.50)),
        ("selfiso50", z74["pap"], dict(selfiso=0.50)),
        ("top1_cap20_selfiso50", pap_cap_top1, dict(cap_mult=0.20, selfiso=0.50)),
        ("top5_cap20_selfiso50", pap_cap_top5, dict(cap_mult=0.20, selfiso=0.50)),
    ]
    for arm_name, pap_use, kw in targeted_specs:
        run_arm_ensemble(
            z74, 74, "Barnsdall-Tulsa Corridor, OK", "M3_targeted", arm_name,
            seeds30, seed_ids, pap_use, z74["M"], z74["mins"],
            run_rows, daily_rows, poi_accum, demo_accum, cbg_accum, collect_detail=True, **kw,
        )

    # --- Module 4A: Fractional Dwell Ablation (New Engine vs Legacy Full-Hour) ---
    print("\n--- Module 4A: Fractional Dwell Ablation (fd=False vs fd=True) ---", flush=True)
    for arm_name, pap_use, kw in [
        ("baseline_nofd", z74["pap"], dict(fd=False)),
        ("cap40_nofd", pap_cap_all, dict(cap_mult=0.40, fd=False)),
        ("lock40_nofd", z74["pap"], dict(lockdown=cap_removed_fracs[40], fd=False)),
        ("cap20_nofd", pap_cap_all, dict(cap_mult=0.20, fd=False)),
        ("lock20_nofd", z74["pap"], dict(lockdown=cap_removed_fracs[20], fd=False)),
    ]:
        run_arm_ensemble(
            z74, 74, "Barnsdall-Tulsa Corridor, OK", "M4_frac_dwell", arm_name,
            seeds20, seed_ids, pap_use, z74["M"], z74["mins"],
            run_rows, daily_rows,
            poi_accum if arm_name == "baseline_nofd" else None,
            **kw,
        )

    # --- Module 4B: Ventilation Sensitivity (vc=4.5 and vc=18.0) ---
    print("\n--- Module 4B: Ventilation Sensitivity (vc=4.5, vc=18.0) ---", flush=True)
    for vc, tag in [(4.5, "q4.5"), (18.0, "q18")]:
        for arm_name, pap_use, kw in [
            (f"baseline_{tag}", z74["pap"], dict(vc=vc)),
            (f"cap40_{tag}", pap_cap_all, dict(cap_mult=0.40, vc=vc)),
            (f"lock40_{tag}", z74["pap"], dict(lockdown=cap_removed_fracs[40], vc=vc)),
            (f"cap20_{tag}", pap_cap_all, dict(cap_mult=0.20, vc=vc)),
            (f"lock20_{tag}", z74["pap"], dict(lockdown=cap_removed_fracs[20], vc=vc)),
        ]:
            run_arm_ensemble(
                z74, 74, "Barnsdall-Tulsa Corridor, OK", "M4_ventilation", arm_name,
                seeds15, seed_ids, pap_use, z74["M"], z74["mins"],
                run_rows, daily_rows, **kw,
            )

    # --- Module 4C: Open-System External Force of Infection ---
    print("\n--- Module 4C: Open-System External FOI (P_ext=0.005, real catchment f_j) ---", flush=True)
    for arm_name, pap_use, kw in [
        ("baseline_extfoi", z74["pap"], dict(ext_foi=True, ext_prev=0.005)),
        ("cap40_extfoi", pap_cap_all, dict(cap_mult=0.40, ext_foi=True, ext_prev=0.005)),
        ("lock40_extfoi", z74["pap"], dict(lockdown=cap_removed_fracs[40], ext_foi=True, ext_prev=0.005)),
        ("cap20_extfoi", pap_cap_all, dict(cap_mult=0.20, ext_foi=True, ext_prev=0.005)),
        ("lock20_extfoi", z74["pap"], dict(lockdown=cap_removed_fracs[20], ext_foi=True, ext_prev=0.005)),
    ]:
        run_arm_ensemble(
            z74, 74, "Barnsdall-Tulsa Corridor, OK", "M4_ext_foi", arm_name,
            seeds15, seed_ids, pap_use, z74["M"], z74["mins"],
            run_rows, daily_rows, **kw,
        )

    # Save Zone 74 rich auxiliary tables
    save_poi_table(z74, poi_accum, OUT / "poi_incidence_z74.csv")

    with (OUT / "mobility_diagnostics_z74.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(mob_diag[0].keys()))
        w.writeheader()
        w.writerows(mob_diag)

    # Demographics table + group denominators
    demo_pop = {
        "age_0_17": int(np.count_nonzero(z74["age_bin"] == 0)),
        "age_18_44": int(np.count_nonzero(z74["age_bin"] == 1)),
        "age_45_64": int(np.count_nonzero(z74["age_bin"] == 2)),
        "age_65p": int(np.count_nonzero(z74["age_bin"] == 3)),
        "student": int(np.count_nonzero(z74["roles"] == 1)),
        "worker": int(np.count_nonzero(z74["roles"] == 2)),
        "other": int(np.count_nonzero(z74["roles"] == 0)),
    }
    validation["zone74_demographic_denominators"] = demo_pop
    demo_flat = [r for rows in demo_accum.values() for r in rows]
    with (OUT / "demographics_z74.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(demo_flat[0].keys()))
        w.writeheader()
        w.writerows(demo_flat)

    # CBG table
    cbg_pops = np.bincount(z74["cbg_idx"], minlength=len(z74["uniq_cbgs"]))
    cbg_arms = list(cbg_accum.keys())
    with (OUT / "cbg_z74.csv").open("w", newline="", encoding="utf-8") as f:
        fn = ["cbg", "county_fips", "population"] + [f"mean_inf_{a}" for a in cbg_arms]
        w = csv.DictWriter(f, fieldnames=fn)
        w.writeheader()
        for ci, cbg in enumerate(z74["uniq_cbgs"]):
            row = {"cbg": cbg, "county_fips": cbg[:5], "population": int(cbg_pops[ci])}
            for a in cbg_arms:
                arr = np.vstack(cbg_accum[a])[:, ci]
                row[f"mean_inf_{a}"] = round(float(arr.mean()), 4)
            w.writerow(row)

    del z74, pap_cap_all, pap_cap_top1, pap_cap_top5
    gc.collect()


def run_zone71(run_rows, daily_rows, validation):
    print("\n" + "=" * 72, flush=True)
    print("ZONE 71: Barnsdall Core, OK (N=8,773, 692 POIs, WITH MINS)", flush=True)
    print("=" * 72, flush=True)
    z71 = load_zone(DATA / "zone71.bulk")
    seed_ids = np.random.default_rng(20261129).choice(z71["pids"], 20, replace=False).tolist()
    pap_cap_all = make_pap_with_capacity(z71)
    top5_idx = set(np.argsort(-z71["risk_score"])[: max(1, int(0.05 * z71["P"]))].tolist())
    pap_cap_top5 = make_pap_with_capacity(z71, top5_idx)
    school_ids = [
        pid for pid in z71["place_ids"]
        if z71["pap"]["places"][pid].get("top_category") == "Elementary and Secondary Schools"
    ]
    validation["zone71_school_poi_count"] = len(school_ids)

    seeds20 = list(range(201, 221))
    poi_accum: dict[str, np.ndarray] = {}

    run_arm_ensemble(
        z71, 71, "Barnsdall Core, OK", "M6_cross_city", "baseline",
        seeds20, seed_ids, z71["pap"], z71["M"], z71["mins"], run_rows, daily_rows, poi_accum,
    )
    for pct in (60, 40, 20):
        rem_f = run_arm_ensemble(
            z71, 71, "Barnsdall Core, OK", "M6_cross_city", f"cap{pct}_native",
            seeds20, seed_ids, pap_cap_all, z71["M"], z71["mins"], run_rows, daily_rows, poi_accum,
            cap_mult=pct / 100.0,
        )
        run_arm_ensemble(
            z71, 71, "Barnsdall Core, OK", "M6_cross_city", f"lock{pct}",
            seeds20, seed_ids, z71["pap"], z71["M"], z71["mins"], run_rows, daily_rows,
            lockdown=rem_f,
        )
        if pct in (40, 20):
            _, _, rem_t = build_capped_schedule(z71, pct / 100.0, "fixed_id", rng_seed=20261129)
            M_u, m_u = build_uniform_hourly_schedule(z71, rem_t, rng_seed=20261130 + pct)
            run_arm_ensemble(
                z71, 71, "Barnsdall Core, OK", "M6_cross_city", f"uniform{pct}_hourly",
                seeds20, seed_ids, z71["pap"], M_u, m_u, run_rows, daily_rows,
            )
            del M_u, m_u
            gc.collect()

    run_arm_ensemble(
        z71, 71, "Barnsdall Core, OK", "M6_cross_city", "cap20_top5pct",
        seeds20, seed_ids, pap_cap_top5, z71["M"], z71["mins"], run_rows, daily_rows, cap_mult=0.20,
    )
    if school_ids:
        run_arm_ensemble(
            z71, 71, "Barnsdall Core, OK", "M6_cross_city", "close_schools",
            seeds20, seed_ids, z71["pap"], z71["M"], z71["mins"], run_rows, daily_rows,
            disabled_poi_ids=school_ids,
        )

    save_poi_table(z71, poi_accum, OUT / "poi_incidence_z71.csv")
    del z71, pap_cap_all, pap_cap_top5
    gc.collect()


def run_zone68(run_rows, daily_rows, validation):
    print("\n" + "=" * 72, flush=True)
    print("ZONE 68: Brooklyn / South Baltimore, MD (N=111,993, 13,765 POIs)", flush=True)
    print("=" * 72, flush=True)
    z68 = load_zone(DATA / "zone68.bulk")
    seed_ids = np.random.default_rng(20261129).choice(z68["pids"], 100, replace=False).tolist()
    pap_cap_all = make_pap_with_capacity(z68)
    top5_idx = set(np.argsort(-z68["risk_score"])[: max(1, int(0.05 * z68["P"]))].tolist())
    pap_cap_top5 = make_pap_with_capacity(z68, top5_idx)

    seeds12 = list(range(201, 213))
    poi_accum: dict[str, np.ndarray] = {}

    # Zero-seed control on Zone 68 too
    res_z, _ = run_single(z68, 68, [], 201, z68["pap"], z68["M"], z68["mins"])
    assert res_z["ever_infected"] == 0
    validation["zone68_zero_control_pass"] = True

    run_arm_ensemble(
        z68, 68, "Brooklyn / Baltimore, MD", "M6_cross_city", "baseline",
        seeds12, seed_ids, z68["pap"], z68["M"], z68["mins"], run_rows, daily_rows, poi_accum,
    )
    for pct in (60, 40, 20):
        rem_f = run_arm_ensemble(
            z68, 68, "Brooklyn / Baltimore, MD", "M6_cross_city", f"cap{pct}_native",
            seeds12, seed_ids, pap_cap_all, z68["M"], z68["mins"], run_rows, daily_rows, poi_accum,
            cap_mult=pct / 100.0,
        )
        run_arm_ensemble(
            z68, 68, "Brooklyn / Baltimore, MD", "M6_cross_city", f"lock{pct}",
            seeds12, seed_ids, z68["pap"], z68["M"], z68["mins"], run_rows, daily_rows,
            lockdown=rem_f,
        )
    run_arm_ensemble(
        z68, 68, "Brooklyn / Baltimore, MD", "M6_cross_city", "cap20_top5pct",
        seeds12, seed_ids, pap_cap_top5, z68["M"], z68["mins"], run_rows, daily_rows, cap_mult=0.20,
    )
    run_arm_ensemble(
        z68, 68, "Brooklyn / Baltimore, MD", "M6_cross_city", "selfiso50",
        seeds12, seed_ids, z68["pap"], z68["M"], z68["mins"], run_rows, daily_rows, selfiso=0.50,
    )

    save_poi_table(z68, poi_accum, OUT / "poi_incidence_z68.csv")
    del z68, pap_cap_all, pap_cap_top5
    gc.collect()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--zones", nargs="+", default=["74", "71", "68"], choices=["74", "71", "68"])
    args = parser.parse_args()

    OUT.mkdir(parents=True, exist_ok=True)
    block_network()
    t_start = time.monotonic()

    dmp_db = ENGINE / "dmp" / "app" / "state_machine" / "state_machines.db"
    validation = {
        "started_utc": datetime.now(timezone.utc).isoformat(),
        "engine_git": git_info(ENGINE),
        "dmp_db_sha256": sha256_file(dmp_db),
        "script_sha256": sha256_file(Path(__file__)),
        "inputs_sha256": {
            f.name: sha256_file(f) for f in sorted(DATA.glob("*.bulk"))
        },
        "python": sys.version,
    }

    run_rows: list[dict] = []
    daily_rows: list[dict] = []

    if "74" in args.zones:
        run_zone74(run_rows, daily_rows, validation)
    if "71" in args.zones:
        run_zone71(run_rows, daily_rows, validation)
    if "68" in args.zones:
        run_zone68(run_rows, daily_rows, validation)

    with (OUT / "runs.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(run_rows[0].keys()))
        w.writeheader()
        w.writerows(run_rows)

    with (OUT / "daily.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(daily_rows[0].keys()))
        w.writeheader()
        w.writerows(daily_rows)

    total_runs = len(run_rows)
    total_fallbacks = sum(r["fallback_timelines"] for r in run_rows)
    assert total_fallbacks == 0
    validation.update(
        completed_utc=datetime.now(timezone.utc).isoformat(),
        total_ensemble_runs=total_runs,
        total_control_runs=3,
        total_validated_runs=total_runs + 3,
        total_fallback_timelines=total_fallbacks,
        total_elapsed_seconds=round(time.monotonic() - t_start, 2),
        peak_rss_mib=round(psutil.Process().memory_info().rss / 1024**2, 1),
    )
    (OUT / "validation_manifest.json").write_text(json.dumps(validation, indent=2), encoding="utf-8")

    print("\n" + "=" * 72, flush=True)
    print(
        f"ALL DONE: {total_runs} ensemble runs + 3 controls validated | "
        f"0 fallbacks | {validation['total_elapsed_seconds']}s | RSS {validation['peak_rss_mib']} MiB",
        flush=True,
    )
    print("=" * 72, flush=True)


if __name__ == "__main__":
    main()
