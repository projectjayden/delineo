"""Final Capstone Study: Multi-Virus DMPs, Co-Circulation, 5 Literature Interventions, & 5 U.S. Cities.

Experiments:
  A. Multi-Pathogen DMP Comparison on Zone 74 (N=42,899, 3,374 POIs, MINS):
       COVID-19 Delta, COVID-19 Omicron, COVID-19 Default, and Measles (age-stratified,
       with Exposed & Infectious_Presymptomatic state mapping) under baseline, cap40,
       lock40, selfiso50, and cap20_top5pct.
  B. Simultaneous Two-Virus Co-Circulation (Delta + Omicron) in the SAME simulation
       on Zone 71 (N=8,773, 692 POIs): baseline, cap40, lock40, selfiso50, selfiso80, mask50.
  C. Five Literature-Grounded Interventions on Zone 74 (N=42,899):
       1. Bazant & Bush (PNAS 2021): 3x HEPA/ventilation at Top-1%, Top-5%, or Schools (0% mob loss)
       2. Meidan et al. (Nat. Comm. 2021): Alternating A/B household cohorts at Top-5% POIs vs matched cap50
       3. Bubar et al. (Science 2021): 20% vaccine supply -> Uniform vs Seniors-65+ vs Students/Hubs
       4. Aleta et al. (Nat. Hum. Behav. 2020): Reactive Whole-Household Quarantine (50%, 80%) vs individual selfiso
       5. Morris et al. (Nature 2021): Proactive vs Delayed (Day 10) vs Adaptive Threshold-Triggered Cap40
  D. Two Additional Real Cities: Des Moines, IA (Zone 29, N=17,942) & Havre, MT (Zone 32, N=6,865),
       extending cross-city replication to 5 real U.S. cities across 4 states.

Outputs saved to results/capstone/.
"""
from __future__ import annotations

import csv
import gc
import hashlib
import json
import os
import socket
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import psutil

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT.parent / "Simulation"
DATA = ROOT / "data" / "local" / "city-study"
OUT = ROOT / "results" / "capstone"

sys.path.insert(0, str(ENGINE))
sys.path.insert(0, str(ROOT / "scripts"))
os.environ["DELINEO_SOA_ENGINE"] = "1"
os.environ["DMP_INPROCESS"] = "1"

from simulator.config import DMP_API  # noqa: E402
from simulator.patterns_codec import BinaryPatterns  # noqa: E402
from simulator.runner import SimulationRunner  # noqa: E402
from city_scale_study import (  # noqa: E402
    AuditRunner,
    block_network,
    git_info,
    load_zone,
    make_pap_with_capacity,
    map_person_masks_to_zone_order,
    sha256_file,
)


# ------------------------------------------------ specialized literature runners

class TargetedVaxAuditRunner(AuditRunner):
    """Bubar et al. (Science 2021): override person.iv_threshold BEFORE interventions
    so a 20% vaccine supply targets either seniors (65+) or students/high-contact hubs."""

    def __init__(self, *args, priority_pids: set[str] | None = None, **kwargs):
        super().__init__(*args, **kwargs)
        self._priority_pids = priority_pids

    def build_context(self, loaded):
        ctx = super().build_context(loaded)
        if self._priority_pids is not None:
            for pid, person in ctx.simulator.people.items():
                # Threshold 0.05 guarantees compliance for vaccine=0.20; 0.95 excludes everyone else
                person.iv_threshold = 0.05 if str(pid) in self._priority_pids else 0.95
        return ctx


class HouseholdQuarantineAuditRunner(AuditRunner):
    """Aleta et al. (Nature Human Behaviour 2020): when ANY member of household h
    is SYMPTOMATIC, the ENTIRE household stays home if their household compliance draw < q_level."""

    def __init__(self, *args, hh_q_level: float = 0.0, **kwargs):
        super().__init__(*args, **kwargs)
        self._hh_q_level = float(hh_q_level)

    def build_context(self, loaded):
        ctx = super().build_context(loaded)
        if self._hh_q_level > 0.0:
            store = ctx.simulator.membership
            # Dedicated per-household compliance draw (independent of transmission RNG)
            hh_rng = np.random.default_rng([int(self.simdata.get("random_seed") or 0), 777])
            hh_comply = hh_rng.random(store.n_homes) < self._hh_q_level
            orig_apply = store.apply_movement_with_interventions
            H = store.n_homes

            def _apply_with_hh_q(ts, interventions):
                ok = orig_apply(ts, interventions)
                if not ok:
                    return False
                symp = (store.pstate & 4) != 0
                if not symp.any():
                    return True
                hl = store.home_loc
                symp_homes = np.zeros(H, dtype=bool)
                valid_s = symp & (hl >= 0) & (hl < H)
                if valid_s.any():
                    symp_homes[hl[valid_s]] = True
                quar_homes = symp_homes & hh_comply
                if not quar_homes.any():
                    return True
                at_fac = (store.person_loc >= H) & (hl >= 0) & (hl < H)
                hit = at_fac & quar_homes[np.clip(hl, 0, H - 1)]
                if hit.any():
                    store.person_loc[hit] = hl[hit]
                    if store.has_partial_minutes:
                        store.person_minutes[hit] = 60
                    store.redirects["selfiso"] += int(np.count_nonzero(hit))
                return True

            store.apply_movement_with_interventions = _apply_with_hh_q
        return ctx


class AdaptiveCapAuditRunner(AuditRunner):
    """Morris et al. (Nature 2021): trigger 40% cap whenever active infections >= high_thresh,
    release back to 100% open whenever active infections < low_thresh."""

    def __init__(self, *args, high_thresh: int = 150, low_thresh: int = 100, cap_level: float = 0.40, **kwargs):
        super().__init__(*args, **kwargs)
        self._high = high_thresh
        self._low = low_thresh
        self._cap_level = cap_level
        self._cap_active = False
        self._hours_capped = 0

    def build_context(self, loaded):
        ctx = super().build_context(loaded)
        store = ctx.simulator.membership
        orig_apply = store.apply_movement_with_interventions

        def _apply_adaptive(ts, interventions):
            pstate = store.pstate
            active = int(np.count_nonzero(((pstate & (1 | 2)) != 0) & ((pstate & (8 | 16 | 32)) == 0)))
            if not self._cap_active and active >= self._high:
                self._cap_active = True
            elif self._cap_active and active < self._low:
                self._cap_active = False
            eff_iv = dict(interventions)
            if self._cap_active:
                eff_iv["capacity"] = self._cap_level
                self._hours_capped += 1
            else:
                eff_iv["capacity"] = 1.0
            return orig_apply(ts, eff_iv)

        store.apply_movement_with_interventions = _apply_adaptive
        return ctx

    def finalize(self, context):
        res = super().finalize(context)
        res["hours_capped"] = self._hours_capped
        return res


class CoCircRunner(SimulationRunner):
    """Multi-variant co-circulation runner (legacy event-queue path) tracking Delta, Omicron,
    and co-infections cleanly over 30 days with zero fallback timelines."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._daily: list[dict] = []

    def write_snapshot(self, context, ts) -> None:
        ts_i = int(ts)
        if ts_i % 1440 == 0:
            d_set = set(context.variant_infected.get("Delta", {}).keys())
            o_set = set(context.variant_infected.get("Omicron", {}).keys())
            self._daily.append(
                {
                    "day": ts_i // 1440,
                    "delta_ever": len(d_set),
                    "omicron_ever": len(o_set),
                    "coinfected": len(d_set & o_set),
                    "any_ever": len(d_set | o_set),
                }
            )

    def finalize(self, context) -> dict:
        sources = dict(context.infection_manager.timeline_source_counts)
        if sources.get("fallback", 0) != 0:
            raise AssertionError(f"Co-circulation fallback nonzero: {sources}")
        d_set = set(context.variant_infected.get("Delta", {}).keys())
        o_set = set(context.variant_infected.get("Omicron", {}).keys())
        return {
            "delta_ever": len(d_set),
            "omicron_ever": len(o_set),
            "coinfected": len(d_set & o_set),
            "any_ever": len(d_set | o_set),
            "sources": sources,
            "daily": self._daily,
        }


# ----------------------------------------------------------- schedule helpers

def make_hepa_pap(zone: dict, target_poi_indices: set[int], factor: float = 3.0) -> dict:
    """Bazant & Bush (PNAS 2021): upgrade effective air-exchange rate (Q -> factor * Q)
    at selected POIs only (equivalent to MERV-13 + HEPA portable filtration, 0% mobility loss)."""
    pap = zone["pap"]
    places_new = {}
    for i, pid in enumerate(zone["place_ids"]):
        pl = pap["places"][pid]
        if i in target_poi_indices:
            base_a = min(max(float(pl.get("area") or 150.0), 65.0), 70000.0)
            # Note: clamp max is 70,000 so scaling area by 3x cleanly triples Q for all venues < 23,333 m^2 (including 100% of schools!)
            places_new[pid] = dict(pl, area=min(base_a * factor, 70000.0))
        else:
            places_new[pid] = pl
    return {"people": pap["people"], "homes": pap["homes"], "places": places_new}


def build_ab_cohort_schedule(zone: dict, target_poi_indices: set[int], rng_seed: int = 20261205) -> tuple[np.ndarray, np.ndarray | None]:
    """Meidan et al. (Nat. Comm. 2021): assign each HOUSEHOLD permanently to Cohort A or B.
    At target_poi_indices, Cohort A attends days 0,1,2 (Mon-Wed) mod 7; Cohort B attends days 3,4,5,6 (Thu-Sun) mod 7,
    Wait — to keep exact 50/50 weekday balance across 30 days, alternate odd/even days (A on even days, B on odd days)!"""
    M = zone["M"]
    mins = zone["mins"]
    H = zone["H"]
    T, N = M.shape
    person_home = zone["person_home"]

    rng = np.random.default_rng(rng_seed)
    hh_cohort = rng.integers(0, 2, size=H)  # 0 = Cohort A (even days), 1 = Cohort B (odd days)
    person_cohort = hh_cohort[person_home]

    target_loc_arr = np.array([H + i for i in sorted(target_poi_indices)], dtype=M.dtype)
    out_M = M.copy()
    out_mins = mins.copy() if mins is not None else None

    for t in range(T):
        day_parity = (t // 24) % 2
        row = M[t]
        in_target = np.isin(row, target_loc_arr)
        if not in_target.any():
            continue
        blocked = in_target & (person_cohort != day_parity)
        if blocked.any():
            out_M[t, blocked] = person_home[blocked]
            if out_mins is not None:
                out_mins[t, blocked] = 60

    out_M.flags.writeable = False
    if out_mins is not None:
        out_mins.flags.writeable = False
    return out_M, out_mins


def run_soa_arm(
    zone: dict,
    zone_id: int,
    zone_name: str,
    experiment: str,
    virus_label: str,
    arm: str,
    seeds: list[int],
    seed_ids: list[str],
    pap_in: dict,
    M_in: np.ndarray,
    mins_in: np.ndarray | None,
    run_rows: list[dict],
    demo_rows: list[dict] | None = None,
    disease_name: str = "COVID-19",
    variant: str = "Delta",
    model_path: str | None = "variant.Delta.general",
    vc: float = 9.0,
    interventions: list[dict] | None = None,
    disabled_poi_ids: list[str] | None = None,
    runner_cls=AuditRunner,
    runner_kwargs: dict | None = None,
) -> float:
    t_arm = time.monotonic()
    ivs = interventions or [{"time": 0, "mask": 0.0, "vaccine": 0.0, "capacity": 1.0, "lockdown": 0.0, "selfiso": 0.0}]
    r_kw = runner_kwargs or {}
    secs = []
    raw_rem_fracs = []

    for seed in seeds:
        M_pass = M_in.copy() if disabled_poi_ids else M_in
        bp_fresh = BinaryPatterns(M_pass, zone["ts_minutes"], zone["pids"], zone["loc_ids"], zone["H"], minutes=mins_in)
        cfg = {
            "czone_id": zone_id,
            "length": zone["T"] * 60,
            "random_seed": seed,
            "randseed": False,
            "initial_infected_count": len(seed_ids),
            "initial_infected_ids": list(seed_ids),
            "disease_name": disease_name,
            "variants": [variant],
            "model_path_by_variant": {variant: model_path} if model_path is not None else {},
            "dmp_mode": "required",
            "aggregate_transmission": True,
            "area_aware_ventilation": True,
            "ventilation_coeff": float(vc),
            "fractional_dwell": True,
            "external_foi": False,
            "external_prevalence": 0.0,
            "external_emit_factor": 1.0,
            "seed_age_spread_days": 0.0,
            "disabled_poi_ids": list(disabled_poi_ids) if disabled_poi_ids else [],
            "interventions": ivs,
        }
        t0 = time.monotonic()
        runner = runner_cls(
            cfg,
            enable_logging=False,
            output_dir="/tmp/delineo_cap_scratch",
            data_loader=lambda *a, **kw: (pap_in, bp_fresh),
            **r_kw,
        )
        res = runner.run()
        dt = time.monotonic() - t0
        if "error" in res:
            raise RuntimeError(f"Error {experiment}/{arm} seed={seed}: {res['error']}")

        d_by_day = {r["day"]: r for r in res["daily"]}
        day30 = res["secondary"]
        inf_mask, seen = map_person_masks_to_zone_order(zone, res)
        raw_base = zone["tot_raw_poi_hrs"]
        dwell_base = zone["tot_dwell_poi_hrs"]
        raw_frac = (raw_base - res["realized_raw_poi_hrs"]) / raw_base
        dwell_frac = (dwell_base - res["realized_dwell_poi_hrs"]) / dwell_base
        secs.append(day30)
        raw_rem_fracs.append(raw_frac)

        # Senior 65+ and youth 0-17 quick metrics on every run
        m_y = zone["age_bin"] == 0
        m_s = zone["age_bin"] == 3
        y_inf = int(np.count_nonzero(inf_mask & m_y))
        s_inf = int(np.count_nonzero(inf_mask & m_s))
        s_hosp = int(np.count_nonzero(((seen & 8) != 0) & m_s))

        run_rows.append(
            {
                "zone_id": zone_id,
                "zone_name": zone_name,
                "experiment": experiment,
                "virus": virus_label,
                "arm": arm,
                "seed": seed,
                "vc": vc,
                "population": zone["N"],
                "n_places": zone["P"],
                "initial_seeds": len(seed_ids),
                "day14_sec": d_by_day[14]["secondary"],
                "day21_sec": d_by_day[21]["secondary"],
                "day30_sec": day30,
                "day30_home": res["home"],
                "day30_poi": res["poi"],
                "home_share": round(res["home"] / max(day30, 1), 4),
                "ever_symp": int(np.count_nonzero((seen & 4) != 0)),
                "ever_hosp": int(np.count_nonzero((seen & 8) != 0)),
                "ever_rem": int(np.count_nonzero((seen & 32) != 0)),
                "youth_0_17_inf": y_inf,
                "senior_65p_inf": s_inf,
                "senior_65p_hosp": s_hosp,
                "active_day30": d_by_day[30]["active"],
                "raw_pct_removed": round(raw_frac * 100.0, 3),
                "dwell_pct_removed": round(dwell_frac * 100.0, 3),
                "hours_capped": res.get("hours_capped", -1),
                "dmp_timelines": res["timeline_sources"]["dmp"],
                "fallback_timelines": res["timeline_sources"].get("fallback", 0),
                "elapsed_seconds": round(dt, 3),
            }
        )

        if demo_rows is not None:
            row_d = {"experiment": experiment, "virus": virus_label, "arm": arm, "seed": seed}
            for b, bname in [(0, "age_0_17"), (1, "age_18_44"), (2, "age_45_64"), (3, "age_65p")]:
                mb = zone["age_bin"] == b
                row_d[f"{bname}_inf"] = int(np.count_nonzero(inf_mask & mb))
                row_d[f"{bname}_hosp"] = int(np.count_nonzero(((seen & 8) != 0) & mb))
                row_d[f"{bname}_rem"] = int(np.count_nonzero(((seen & 32) != 0) & mb))
            demo_rows.append(row_d)

    mean_sec = float(np.mean(secs))
    mean_rem = float(np.mean(raw_rem_fracs))
    print(
        f"  [{experiment:12s} | {virus_label:11s}] {arm:24s} | n={len(seeds):2d} | rem={mean_rem*100:5.2f}% | "
        f"d30={mean_sec:7.1f} (SD {np.std(secs, ddof=1):5.1f}) | {time.monotonic()-t_arm:5.1f}s",
        flush=True,
    )
    return mean_rem


# ------------------------------------------------------------------ main suite

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    block_network()
    t_start = time.monotonic()

    # Enable Measles states (Exposed + Infectious_Presymptomatic) — documented upstream bug fix!
    DMP_API["state_mapping"]["Exposed"] = "INFECTED"
    DMP_API["state_mapping"]["Infectious_Presymptomatic"] = "INFECTIOUS"

    run_rows: list[dict] = []
    demo_rows: list[dict] = []
    cocirc_rows: list[dict] = []

    # =========================================================================
    # EXPERIMENTS A & C on ZONE 74 (Barnsdall-Tulsa Corridor, OK, N=42,899)
    # =========================================================================
    print("\n" + "=" * 76, flush=True)
    print("LOADING ZONE 74: Barnsdall-Tulsa Corridor, OK (N=42,899, 3,374 POIs, MINS)", flush=True)
    print("=" * 76, flush=True)
    z74 = load_zone(DATA / "zone74.bulk")
    seed_ids_74 = np.random.default_rng(20261129).choice(z74["pids"], 50, replace=False).tolist()
    pap_cap_all = make_pap_with_capacity(z74)
    top1_idx = set(np.argsort(-z74["risk_score"])[: max(1, int(0.01 * z74["P"]))].tolist())
    top5_idx = set(np.argsort(-z74["risk_score"])[: max(1, int(0.05 * z74["P"]))].tolist())
    school_idx = set(
        i for i, pid in enumerate(z74["place_ids"])
        if z74["pap"]["places"][pid].get("top_category") == "Elementary and Secondary Schools"
    )
    pap_cap_top5 = make_pap_with_capacity(z74, top5_idx)

    # Exact lock40 removal fraction from Zone 74 cap40
    LOCK40_FRAC = 0.34855

    # --- EXPERIMENT A: 4 Official DB Pathogens on Zone 74 (n=15 paired seeds) ---
    print("\n--- EXPERIMENT A: Multi-Virus DMP Comparison (Zone 74, n=15 paired seeds) ---", flush=True)
    seeds15 = list(range(201, 216))
    virus_specs = [
        ("COVID_Delta", "COVID-19", "Delta", "variant.Delta.general", 9.0),
        ("COVID_Omicron", "COVID-19", "Omicron", "variant.Omicron.general", 9.0),
        ("COVID_Default", "COVID-19", "Default", "default.general", 9.0),
        ("Measles_hiQ", "Measles", "Measles", None, 2.0),  # Measles ~4.5x higher airborne quanta + 10d latent + 4d presymptomatic!
    ]
    for v_label, d_name, var_name, m_path, vc in virus_specs:
        for arm_name, pap_use, iv in [
            ("baseline", z74["pap"], [{"time": 0, "mask": 0.0, "vaccine": 0.0, "capacity": 1.0, "lockdown": 0.0, "selfiso": 0.0}]),
            ("cap40_native", pap_cap_all, [{"time": 0, "mask": 0.0, "vaccine": 0.0, "capacity": 0.40, "lockdown": 0.0, "selfiso": 0.0}]),
            ("lock40", z74["pap"], [{"time": 0, "mask": 0.0, "vaccine": 0.0, "capacity": 1.0, "lockdown": LOCK40_FRAC, "selfiso": 0.0}]),
            ("selfiso50", z74["pap"], [{"time": 0, "mask": 0.0, "vaccine": 0.0, "capacity": 1.0, "lockdown": 0.0, "selfiso": 0.50}]),
            ("cap20_top5pct", pap_cap_top5, [{"time": 0, "mask": 0.0, "vaccine": 0.0, "capacity": 0.20, "lockdown": 0.0, "selfiso": 0.0}]),
        ]:
            run_soa_arm(
                z74, 74, "Barnsdall-Tulsa, OK", "ExpA_viruses", v_label, arm_name,
                seeds15, seed_ids_74, pap_use, z74["M"], z74["mins"],
                run_rows, demo_rows,
                disease_name=d_name, variant=var_name, model_path=m_path, vc=vc, interventions=iv,
            )

    # --- EXPERIMENT C: 5 Landmark Literature Interventions on Zone 74 (Delta, n=20 paired seeds) ---
    print("\n--- EXPERIMENT C: Five Literature-Proposed Interventions (Zone 74, Delta, n=20) ---", flush=True)
    seeds20 = list(range(201, 221))

    # C0: Baseline reference on exact same seeds20 for clean pairing
    run_soa_arm(
        z74, 74, "Barnsdall-Tulsa, OK", "ExpC_lit", "COVID_Delta", "baseline",
        seeds20, seed_ids_74, z74["pap"], z74["M"], z74["mins"], run_rows, demo_rows,
    )

    # C1: Bazant & Bush (PNAS 2021) — Targeted 3x HEPA / Air Filtration Upgrades (0% mobility loss!)
    for tag, idx_set in [("hepa_schools_3x", school_idx), ("hepa_top1pct_3x", top1_idx), ("hepa_top5pct_3x", top5_idx)]:
        pap_h = make_hepa_pap(z74, idx_set, factor=3.0)
        run_soa_arm(
            z74, 74, "Barnsdall-Tulsa, OK", "ExpC_lit", "COVID_Delta", tag,
            seeds20, seed_ids_74, pap_h, z74["M"], z74["mins"], run_rows, demo_rows,
        )
        del pap_h

    # C2: Meidan et al. (Nat. Comm. 2021) — Alternating A/B Household Cohorts at Top-5% POIs vs Matched Random Cap50
    M_ab, m_ab = build_ab_cohort_schedule(z74, top5_idx, rng_seed=20261205)
    run_soa_arm(
        z74, 74, "Barnsdall-Tulsa, OK", "ExpC_lit", "COVID_Delta", "ab_cohorts_top5pct",
        seeds20, seed_ids_74, z74["pap"], M_ab, m_ab, run_rows, demo_rows,
    )
    del M_ab, m_ab
    gc.collect()
    run_soa_arm(
        z74, 74, "Barnsdall-Tulsa, OK", "ExpC_lit", "COVID_Delta", "cap50_top5pct_cmp",
        seeds20, seed_ids_74, pap_cap_top5, z74["M"], z74["mins"], run_rows, demo_rows,
        interventions=[{"time": 0, "mask": 0.0, "vaccine": 0.0, "capacity": 0.50, "lockdown": 0.0, "selfiso": 0.0}],
    )

    # C3: Bubar et al. (Science 2021) — 20% Vaccine Supply Allocation (8,580 doses): Uniform vs Seniors 65+ vs Students & Crowded-Hub Visitors
    n_vax = int(round(0.20 * z74["N"]))  # 8,580 doses
    # Seniors-first: sort by descending age
    order_seniors = np.argsort(-z74["ages"], kind="stable")[:n_vax]
    pids_seniors = {z74["pids"][i] for i in order_seniors}
    # Students + top-5% crowded-venue frequent visitors
    top5_locs = np.array([z74["H"] + i for i in sorted(top5_idx)], dtype=z74["M"].dtype)
    hub_hrs = np.zeros(z74["N"], dtype=np.int32)
    for t in range(z74["T"]):
        hub_hrs += np.isin(z74["M"][t], top5_locs)
    # Priority: students first (3,059), then highest hub_hrs among remaining residents
    is_stu = (z74["roles"] == 1).astype(np.int32)
    order_hubs = np.lexsort((-hub_hrs, -is_stu))[:n_vax]
    pids_hubs = {z74["pids"][i] for i in order_hubs}

    vax_iv = [{"time": 0, "mask": 0.0, "vaccine": 0.20, "capacity": 1.0, "lockdown": 0.0, "selfiso": 0.0}]
    run_soa_arm(
        z74, 74, "Barnsdall-Tulsa, OK", "ExpC_lit", "COVID_Delta", "vax20_uniform",
        seeds20, seed_ids_74, z74["pap"], z74["M"], z74["mins"], run_rows, demo_rows, interventions=vax_iv,
    )
    run_soa_arm(
        z74, 74, "Barnsdall-Tulsa, OK", "ExpC_lit", "COVID_Delta", "vax20_seniors65",
        seeds20, seed_ids_74, z74["pap"], z74["M"], z74["mins"], run_rows, demo_rows, interventions=vax_iv,
        runner_cls=TargetedVaxAuditRunner, runner_kwargs={"priority_pids": pids_seniors},
    )
    run_soa_arm(
        z74, 74, "Barnsdall-Tulsa, OK", "ExpC_lit", "COVID_Delta", "vax20_students_hubs",
        seeds20, seed_ids_74, z74["pap"], z74["M"], z74["mins"], run_rows, demo_rows, interventions=vax_iv,
        runner_cls=TargetedVaxAuditRunner, runner_kwargs={"priority_pids": pids_hubs},
    )

    # C4: Aleta et al. (Nat. Hum. Behav. 2020) — Reactive Whole-Household Quarantine vs Individual Self-Isolation
    for q_pct, q_val in [(50, 0.50), (80, 0.80)]:
        run_soa_arm(
            z74, 74, "Barnsdall-Tulsa, OK", "ExpC_lit", "COVID_Delta", f"selfiso{q_pct}",
            seeds20, seed_ids_74, z74["pap"], z74["M"], z74["mins"], run_rows, demo_rows,
            interventions=[{"time": 0, "mask": 0.0, "vaccine": 0.0, "capacity": 1.0, "lockdown": 0.0, "selfiso": q_val}],
        )
        run_soa_arm(
            z74, 74, "Barnsdall-Tulsa, OK", "ExpC_lit", "COVID_Delta", f"hh_quarantine{q_pct}",
            seeds20, seed_ids_74, z74["pap"], z74["M"], z74["mins"], run_rows, demo_rows,
            interventions=[{"time": 0, "mask": 0.0, "vaccine": 0.0, "capacity": 1.0, "lockdown": 0.0, "selfiso": q_val}],
            runner_cls=HouseholdQuarantineAuditRunner, runner_kwargs={"hh_q_level": q_val},
        )

    # C5: Morris et al. (Nature 2021) — Proactive vs Delayed (Day 10) vs Adaptive Threshold-Triggered Cap40
    run_soa_arm(
        z74, 74, "Barnsdall-Tulsa, OK", "ExpC_lit", "COVID_Delta", "cap40_proactive_d0",
        seeds20, seed_ids_74, pap_cap_all, z74["M"], z74["mins"], run_rows, demo_rows,
        interventions=[{"time": 0, "mask": 0.0, "vaccine": 0.0, "capacity": 0.40, "lockdown": 0.0, "selfiso": 0.0}],
    )
    run_soa_arm(
        z74, 74, "Barnsdall-Tulsa, OK", "ExpC_lit", "COVID_Delta", "cap40_delayed_d10",
        seeds20, seed_ids_74, pap_cap_all, z74["M"], z74["mins"], run_rows, demo_rows,
        interventions=[
            {"time": 0, "mask": 0.0, "vaccine": 0.0, "capacity": 1.0, "lockdown": 0.0, "selfiso": 0.0},
            {"time": 240, "mask": 0.0, "vaccine": 0.0, "capacity": 0.40, "lockdown": 0.0, "selfiso": 0.0},
        ],
    )
    run_soa_arm(
        z74, 74, "Barnsdall-Tulsa, OK", "ExpC_lit", "COVID_Delta", "cap40_adaptive_150",
        seeds20, seed_ids_74, pap_cap_all, z74["M"], z74["mins"], run_rows, demo_rows,
        interventions=[{"time": 0, "mask": 0.0, "vaccine": 0.0, "capacity": 1.0, "lockdown": 0.0, "selfiso": 0.0}],
        runner_cls=AdaptiveCapAuditRunner, runner_kwargs={"high_thresh": 150, "low_thresh": 100, "cap_level": 0.40},
    )

    del z74, pap_cap_all, pap_cap_top5
    gc.collect()

    # =========================================================================
    # EXPERIMENT B: Simultaneous Two-Virus Co-Circulation (Delta + Omicron) on Zone 71
    # =========================================================================
    print("\n" + "=" * 76, flush=True)
    print("EXPERIMENT B: Simultaneous Delta + Omicron Co-Circulation (Zone 71, n=15)", flush=True)
    print("=" * 76, flush=True)
    z71 = load_zone(DATA / "zone71.bulk")
    seed_ids_71 = np.random.default_rng(20261129).choice(z71["pids"], 20, replace=False).tolist()
    pap71_cap = make_pap_with_capacity(z71)
    # Note: multi-variant uses legacy event-queue path (full-hour dwell, identical across all Exp B arms!)
    cocirc_specs = [
        ("baseline", z71["pap"], {"time": 0, "mask": 0.0, "vaccine": 0.0, "capacity": 1.0, "lockdown": 0.0, "selfiso": 0.0}),
        ("cap40_native", pap71_cap, {"time": 0, "mask": 0.0, "vaccine": 0.0, "capacity": 0.40, "lockdown": 0.0, "selfiso": 0.0}),
        ("lock40", z71["pap"], {"time": 0, "mask": 0.0, "vaccine": 0.0, "capacity": 1.0, "lockdown": 0.3659, "selfiso": 0.0}),
        ("selfiso50", z71["pap"], {"time": 0, "mask": 0.0, "vaccine": 0.0, "capacity": 1.0, "lockdown": 0.0, "selfiso": 0.50}),
        ("selfiso80", z71["pap"], {"time": 0, "mask": 0.0, "vaccine": 0.0, "capacity": 1.0, "lockdown": 0.0, "selfiso": 0.80}),
        ("mask50", z71["pap"], {"time": 0, "mask": 0.50, "vaccine": 0.0, "capacity": 1.0, "lockdown": 0.0, "selfiso": 0.0}),
    ]
    for arm_name, pap_use, iv in cocirc_specs:
        t_arm = time.monotonic()
        d_vals, o_vals, c_vals, sh_vals = [], [], [], []
        for seed in seeds15:
            bp_fresh = BinaryPatterns(z71["M"], z71["ts_minutes"], z71["pids"], z71["loc_ids"], z71["H"], minutes=None)
            cfg = {
                "czone_id": 71,
                "length": z71["T"] * 60,
                "random_seed": seed,
                "randseed": False,
                "initial_infected_count": 20,
                "initial_infected_ids": seed_ids_71,
                "disease_name": "COVID-19",
                "variants": ["Delta", "Omicron"],
                "model_path_by_variant": {"Delta": "variant.Delta.general", "Omicron": "variant.Omicron.general"},
                "dmp_mode": "required",
                "aggregate_transmission": True,
                "area_aware_ventilation": True,
                "ventilation_coeff": 9.0,
                "fractional_dwell": False,
                "external_foi": False,
                "external_prevalence": 0.0,
                "external_emit_factor": 1.0,
                "seed_age_spread_days": 0.0,
                "interventions": [iv],
            }
            res = CoCircRunner(cfg, enable_logging=False, output_dir="/tmp/delineo_cc", data_loader=lambda *a, **kw: (pap_use, bp_fresh)).run()
            if "error" in res:
                raise RuntimeError(f"CoCirc error {arm_name} seed={seed}: {res['error']}")
            # Secondary per variant (10 initial seeds each!)
            d_sec = res["delta_ever"] - 10
            o_sec = res["omicron_ever"] - 10
            tot_sec = max(d_sec + o_sec, 1)
            o_share = o_sec / tot_sec * 100.0
            d_vals.append(d_sec); o_vals.append(o_sec); c_vals.append(res["coinfected"]); sh_vals.append(o_share)
            cocirc_rows.append(
                {
                    "zone_id": 71,
                    "arm": arm_name,
                    "seed": seed,
                    "delta_sec": d_sec,
                    "omicron_sec": o_sec,
                    "coinfected": res["coinfected"],
                    "any_sec": res["any_ever"] - 20,
                    "omicron_share_pct": round(o_share, 2),
                    "dmp_timelines": res["sources"]["dmp"],
                    "fallback_timelines": res["sources"].get("fallback", 0),
                }
            )
        print(
            f"  [ExpB_cocirc ] {arm_name:16s} | n=15 | Delta={np.mean(d_vals):6.1f} Omicron={np.mean(o_vals):6.1f} "
            f"Coinf={np.mean(c_vals):5.1f} | Omicron_share={np.mean(sh_vals):5.1f}% | {time.monotonic()-t_arm:5.1f}s",
            flush=True,
        )
    del z71, pap71_cap
    gc.collect()

    # =========================================================================
    # EXPERIMENT D: Two New Real Cities — Des Moines, IA (Z29) & Havre, MT (Z32)
    # =========================================================================
    for zid, zname, fname, n_seeds_init in [
        (29, "Des Moines, IA", "zone29_desmoines.bulk", 30),
        (32, "Havre, MT", "zone32_havre.bulk", 15),
    ]:
        print("\n" + "=" * 76, flush=True)
        print(f"EXPERIMENT D: {zname} (Zone {zid}, n=15 paired seeds)", flush=True)
        print("=" * 76, flush=True)
        zc = load_zone(DATA / fname)
        seed_ids_c = np.random.default_rng(20261205).choice(zc["pids"], n_seeds_init, replace=False).tolist()
        pap_c_all = make_pap_with_capacity(zc)
        top5_c = set(np.argsort(-zc["risk_score"])[: max(1, int(0.05 * zc["P"]))].tolist())
        pap_c_top5 = make_pap_with_capacity(zc, top5_c)
        pap_c_hepa5 = make_hepa_pap(zc, top5_c, factor=3.0)

        run_soa_arm(zc, zid, zname, "ExpD_cities", "COVID_Delta", "baseline", seeds15, seed_ids_c, zc["pap"], zc["M"], zc["mins"], run_rows)
        for pct in (60, 40, 20):
            rem_f = run_soa_arm(
                zc, zid, zname, "ExpD_cities", "COVID_Delta", f"cap{pct}_native",
                seeds15, seed_ids_c, pap_c_all, zc["M"], zc["mins"], run_rows,
                interventions=[{"time": 0, "mask": 0.0, "vaccine": 0.0, "capacity": pct / 100.0, "lockdown": 0.0, "selfiso": 0.0}],
            )
            run_soa_arm(
                zc, zid, zname, "ExpD_cities", "COVID_Delta", f"lock{pct}",
                seeds15, seed_ids_c, zc["pap"], zc["M"], zc["mins"], run_rows,
                interventions=[{"time": 0, "mask": 0.0, "vaccine": 0.0, "capacity": 1.0, "lockdown": rem_f, "selfiso": 0.0}],
            )
        run_soa_arm(
            zc, zid, zname, "ExpD_cities", "COVID_Delta", "cap20_top5pct",
            seeds15, seed_ids_c, pap_c_top5, zc["M"], zc["mins"], run_rows,
            interventions=[{"time": 0, "mask": 0.0, "vaccine": 0.0, "capacity": 0.20, "lockdown": 0.0, "selfiso": 0.0}],
        )
        run_soa_arm(
            zc, zid, zname, "ExpD_cities", "COVID_Delta", "hepa_top5pct_3x",
            seeds15, seed_ids_c, pap_c_hepa5, zc["M"], zc["mins"], run_rows,
        )
        run_soa_arm(
            zc, zid, zname, "ExpD_cities", "COVID_Delta", "selfiso50",
            seeds15, seed_ids_c, zc["pap"], zc["M"], zc["mins"], run_rows,
            interventions=[{"time": 0, "mask": 0.0, "vaccine": 0.0, "capacity": 1.0, "lockdown": 0.0, "selfiso": 0.50}],
        )
        del zc, pap_c_all, pap_c_top5, pap_c_hepa5
        gc.collect()

    # Save all validated CSV outputs
    with (OUT / "runs.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(run_rows[0].keys()))
        w.writeheader()
        w.writerows(run_rows)

    with (OUT / "demographics_lit.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(demo_rows[0].keys()))
        w.writeheader()
        w.writerows(demo_rows)

    with (OUT / "co_circulation.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(cocirc_rows[0].keys()))
        w.writeheader()
        w.writerows(cocirc_rows)

    total_runs = len(run_rows) + len(cocirc_rows)
    total_fb = sum(r["fallback_timelines"] for r in run_rows) + sum(r["fallback_timelines"] for r in cocirc_rows)
    assert total_fb == 0

    manifest = {
        "completed_utc": datetime.now(timezone.utc).isoformat(),
        "engine_git": git_info(ENGINE),
        "dmp_db_sha256": sha256_file(ENGINE / "dmp/app/state_machine/state_machines.db"),
        "inputs_sha256": {f.name: sha256_file(f) for f in sorted(DATA.glob("*.bulk"))},
        "total_soa_runs": len(run_rows),
        "total_cocirc_runs": len(cocirc_rows),
        "total_validated_runs": total_runs,
        "total_fallback_timelines": total_fb,
        "measles_state_mapping_patched": ["Exposed->INFECTED", "Infectious_Presymptomatic->INFECTIOUS"],
        "elapsed_seconds": round(time.monotonic() - t_start, 2),
        "peak_rss_mib": round(psutil.Process().memory_info().rss / 1024**2, 1),
    }
    (OUT / "validation_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print("\n" + "=" * 76, flush=True)
    print(f"CAPSTONE SUITE DONE: {total_runs} validated runs | 0 fallbacks | {manifest['elapsed_seconds']}s | RSS {manifest['peak_rss_mib']} MiB", flush=True)
    print("=" * 76, flush=True)


if __name__ == "__main__":
    main()
