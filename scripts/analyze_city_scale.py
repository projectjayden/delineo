"""Statistical analysis & bootstrap inference for the city-scale upscaling study.

Reads validated simulation outputs in results/city-scale/ and produces clean
summary tables, paired bootstrap CIs (20,000 resamples), NAICS category risk
decompositions, demographic/clinical summaries, CBG spatial equity metrics,
and a single master analysis_summary.json used by the report and slide deck.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results" / "city-scale"

COUNTY_NAMES = {
    "40113": "Osage (Barnsdall)",
    "40143": "Tulsa (N. Metro)",
    "40147": "Washington (Bartlesville)",
    "40131": "Rogers",
    "40035": "Craig",
    "40109": "Oklahoma",
}


def gini(x: np.ndarray) -> float:
    a = np.asarray(x, dtype=np.float64)
    if a.size == 0 or a.sum() <= 0:
        return 0.0
    s = np.sort(a)
    n = s.size
    return float((n + 1 - 2.0 * np.sum(np.cumsum(s)) / np.sum(s)) / n)


def boot_paired(ref: np.ndarray, trt: np.ndarray, n_boot: int = 20000, seed: int = 20261129) -> dict:
    """Paired bootstrap over simulation seeds (positive diff = trt lower than ref)."""
    r = np.asarray(ref, dtype=np.float64)
    t = np.asarray(trt, dtype=np.float64)
    assert r.size == t.size and r.size > 0
    d = r - t
    n = d.size
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n, size=(n_boot, n))
    boot_d = d[idx].mean(axis=1)
    boot_r = r[idx].mean(axis=1)
    boot_pct = np.where(boot_r > 0, boot_d / boot_r * 100.0, 0.0)

    ref_mean = float(r.mean())
    trt_mean = float(t.mean())
    diff_mean = float(d.mean())
    sd_diff = float(d.std(ddof=1)) if n > 1 else 0.0
    return {
        "n_pairs": int(n),
        "ref_mean": round(ref_mean, 2),
        "trt_mean": round(trt_mean, 2),
        "mean_diff": round(diff_mean, 2),
        "sd_diff": round(sd_diff, 2),
        "mcse_diff": round(sd_diff / np.sqrt(n), 2),
        "ci95_low": round(float(np.quantile(boot_d, 0.025)), 2),
        "ci95_high": round(float(np.quantile(boot_d, 0.975)), 2),
        "pct_reduction": round((diff_mean / ref_mean * 100.0) if ref_mean > 0 else 0.0, 2),
        "pct_ci95_low": round(float(np.quantile(boot_pct, 0.025)), 2),
        "pct_ci95_high": round(float(np.quantile(boot_pct, 0.975)), 2),
        "trt_lower_seeds": int(np.sum(t < r)),
        "ties": int(np.sum(t == r)),
        "trt_higher_seeds": int(np.sum(t > r)),
    }


def make_paired_row(runs: pd.DataFrame, zone_id: int, category: str, label: str, ref_arm: str, trt_arm: str) -> dict:
    sub = runs[runs["zone_id"] == zone_id]
    r_df = sub[sub["arm"] == ref_arm].set_index("seed")
    t_df = sub[sub["arm"] == trt_arm].set_index("seed")
    common = sorted(set(r_df.index) & set(t_df.index))
    assert len(common) > 0, f"No overlapping seeds for Z{zone_id} {ref_arm} vs {trt_arm}"
    r_s = r_df.loc[common]
    t_s = t_df.loc[common]
    stats = boot_paired(r_s["day30_sec"].values, t_s["day30_sec"].values)
    home_diff = float((r_s["day30_home"] - t_s["day30_home"]).mean())
    poi_diff = float((r_s["day30_poi"] - t_s["day30_poi"]).mean())
    d21_diff = float((r_s["day21_sec"] - t_s["day21_sec"]).mean())
    return {
        "zone_id": zone_id,
        "category": category,
        "label": label,
        "ref_arm": ref_arm,
        "trt_arm": trt_arm,
        **stats,
        "day21_mean_diff": round(d21_diff, 2),
        "home_diff": round(home_diff, 2),
        "poi_diff": round(poi_diff, 2),
        "ref_raw_rem_pct": round(float(r_s["raw_pct_removed"].mean()), 2),
        "trt_raw_rem_pct": round(float(t_s["raw_pct_removed"].mean()), 2),
        "ref_dwell_rem_pct": round(float(r_s["dwell_pct_removed"].mean()), 2),
        "trt_dwell_rem_pct": round(float(t_s["dwell_pct_removed"].mean()), 2),
    }


def main():
    runs = pd.read_csv(RES / "runs.csv")
    daily = pd.read_csv(RES / "daily.csv")
    manifest = json.loads((RES / "validation_manifest.json").read_text(encoding="utf-8"))

    # Strict audit checks
    assert int(runs["fallback_timelines"].sum()) == 0, "Nonzero fallback timelines!"
    assert ((runs["day30_home"] + runs["day30_poi"]) == runs["day30_sec"]).all(), "Incidence sum mismatch!"

    # 1. Arm summary
    arm_rows = []
    for (zid, zname, mod, arm), g in runs.groupby(["zone_id", "zone_name", "module", "arm"], sort=False):
        pop_sus = int(g["population"].iloc[0] - g["initial_seeds"].iloc[0])
        arm_rows.append(
            {
                "zone_id": int(zid),
                "zone_name": zname,
                "module": mod,
                "arm": arm,
                "n_seeds": int(len(g)),
                "vc": float(g["vc"].iloc[0]),
                "fractional_dwell": bool(g["fractional_dwell"].iloc[0]),
                "external_foi": bool(g["external_foi"].iloc[0]),
                "raw_pct_removed": round(float(g["raw_pct_removed"].mean()), 2),
                "dwell_pct_removed": round(float(g["dwell_pct_removed"].mean()), 2),
                "day14_mean": round(float(g["day14_sec"].mean()), 1),
                "day21_mean": round(float(g["day21_sec"].mean()), 1),
                "day30_mean": round(float(g["day30_sec"].mean()), 1),
                "day30_sd": round(float(g["day30_sec"].std(ddof=1)), 1),
                "day30_median": round(float(g["day30_sec"].median()), 1),
                "day30_q025": round(float(g["day30_sec"].quantile(0.025)), 1),
                "day30_q975": round(float(g["day30_sec"].quantile(0.975)), 1),
                "day30_min": int(g["day30_sec"].min()),
                "day30_max": int(g["day30_sec"].max()),
                "attack_rate_pct": round(float(g["day30_sec"].mean()) / pop_sus * 100.0, 3),
                "home_mean": round(float(g["day30_home"].mean()), 1),
                "poi_mean": round(float(g["day30_poi"].mean()), 1),
                "home_share_pct": round(float(g["day30_home"].sum()) / max(float(g["day30_sec"].sum()), 1.0) * 100.0, 1),
                "peak_inf_mean": round(float(g["peak_infectious"].mean()), 1),
                "ever_symp_mean": round(float(g["ever_symptomatic"].mean()), 1),
                "ever_hosp_mean": round(float(g["ever_hospitalized"].mean()), 1),
                "ever_rem_mean": round(float(g["ever_removed"].mean()), 2),
                "active_day30_mean": round(float(g["active_day30"].mean()), 1),
                "top1_poi_share_mean": round(float(g["top1pct_poi_share"].mean()), 1),
                "top5_poi_share_mean": round(float(g["top5pct_poi_share"].mean()), 1),
                "top10_poi_share_mean": round(float(g["top10pct_poi_share"].mean()), 1),
                "active_pois_mean": round(float(g["active_infected_pois"].mean()), 1),
                "poi_gini_mean": round(float(g["poi_gini"].mean()), 4),
            }
        )
    arm_df = pd.DataFrame(arm_rows)
    arm_df.to_csv(RES / "arm_summary.csv", index=False)

    # 2. Paired comparisons
    pairs = []
    # Zone 74 Frontier (all 7 cap levels vs matched lockdown + 3 vs matched hourly uniform)
    for pct in (80, 60, 50, 40, 30, 20, 10):
        cat = "PRIMARY" if pct in (40, 20) else "frontier"
        pairs.append(make_paired_row(runs, 74, cat, f"z74_lock{pct}_minus_cap{pct}", f"lock{pct}", f"cap{pct}_native"))
        pairs.append(make_paired_row(runs, 74, "vs_baseline", f"z74_base_minus_cap{pct}", "baseline", f"cap{pct}_native"))
    for pct in (60, 40, 20):
        cat = "PRIMARY" if pct in (40, 20) else "frontier"
        pairs.append(make_paired_row(runs, 74, cat, f"z74_unif{pct}_minus_cap{pct}", f"uniform{pct}_hourly", f"cap{pct}_native"))
        pairs.append(make_paired_row(runs, 74, "uniform_mode", f"z74_lock{pct}_minus_unif{pct}", f"lock{pct}", f"uniform{pct}_hourly"))

    # Zone 74 Admission rules at 40% and 20%
    for pct in (40, 20):
        for mode in ("native", "fixed_id", "regulars_freq", "daily_lottery", "hourly_random"):
            arm = f"cap{pct}_{mode}"
            pairs.append(make_paired_row(runs, 74, f"admission_{pct}", f"z74_unif{pct}_minus_{arm}", f"uniform{pct}_hourly", arm))
            pairs.append(make_paired_row(runs, 74, f"admission_{pct}_lock", f"z74_lock{pct}_minus_{arm}", f"lock{pct}", arm))
            if mode != "hourly_random":
                pairs.append(make_paired_row(runs, 74, f"admission_{pct}_vs_hr", f"z74_cap{pct}_hr_minus_{mode}", f"cap{pct}_hourly_random", arm))

    # Zone 74 Targeted & Non-mobility vs baseline and vs cap40/lock40
    for arm in (
        "close_schools", "cap20_top1pct", "close_top1pct", "cap20_top5pct",
        "mask50", "selfiso50", "top1_cap20_selfiso50", "top5_cap20_selfiso50",
    ):
        pairs.append(make_paired_row(runs, 74, "targeted_vs_base", f"z74_base_minus_{arm}", "baseline", arm))
        pairs.append(make_paired_row(runs, 74, "targeted_vs_lock40", f"z74_lock40_minus_{arm}", "lock40", arm))

    # Zone 74 Fractional Dwell ablation
    pairs.append(make_paired_row(runs, 74, "frac_dwell", "z74_nofd_minus_fd_baseline", "baseline_nofd", "baseline"))
    pairs.append(make_paired_row(runs, 74, "frac_dwell", "z74_nofd_lock40_minus_cap40", "lock40_nofd", "cap40_nofd"))
    pairs.append(make_paired_row(runs, 74, "frac_dwell", "z74_nofd_lock20_minus_cap20", "lock20_nofd", "cap20_nofd"))

    # Zone 74 Ventilation sensitivity
    for tag in ("q4.5", "q18"):
        pairs.append(make_paired_row(runs, 74, "ventilation", f"z74_{tag}_lock40_minus_cap40", f"lock40_{tag}", f"cap40_{tag}"))
        pairs.append(make_paired_row(runs, 74, "ventilation", f"z74_{tag}_lock20_minus_cap20", f"lock20_{tag}", f"cap20_{tag}"))

    # Zone 74 External FOI
    pairs.append(make_paired_row(runs, 74, "ext_foi", "z74_extfoi_base_vs_closed", "baseline_extfoi", "baseline"))
    pairs.append(make_paired_row(runs, 74, "ext_foi", "z74_extfoi_lock40_minus_cap40", "lock40_extfoi", "cap40_extfoi"))
    pairs.append(make_paired_row(runs, 74, "ext_foi", "z74_extfoi_lock20_minus_cap20", "lock20_extfoi", "cap20_extfoi"))

    # Zone 71 Barnsdall Core
    for pct in (60, 40, 20):
        pairs.append(make_paired_row(runs, 71, "z71_cross_city", f"z71_lock{pct}_minus_cap{pct}", f"lock{pct}", f"cap{pct}_native"))
        pairs.append(make_paired_row(runs, 71, "z71_vs_base", f"z71_base_minus_cap{pct}", "baseline", f"cap{pct}_native"))
    for pct in (40, 20):
        pairs.append(make_paired_row(runs, 71, "z71_cross_city", f"z71_unif{pct}_minus_cap{pct}", f"uniform{pct}_hourly", f"cap{pct}_native"))
    pairs.append(make_paired_row(runs, 71, "z71_targeted", "z71_base_minus_top5", "baseline", "cap20_top5pct"))
    pairs.append(make_paired_row(runs, 71, "z71_targeted", "z71_base_minus_schools", "baseline", "close_schools"))

    # Zone 68 Brooklyn / Baltimore MD
    for pct in (60, 40, 20):
        pairs.append(make_paired_row(runs, 68, "z68_cross_city", f"z68_lock{pct}_minus_cap{pct}", f"lock{pct}", f"cap{pct}_native"))
        pairs.append(make_paired_row(runs, 68, "z68_vs_base", f"z68_base_minus_cap{pct}", "baseline", f"cap{pct}_native"))
    pairs.append(make_paired_row(runs, 68, "z68_targeted", "z68_base_minus_top5", "baseline", "cap20_top5pct"))
    pairs.append(make_paired_row(runs, 68, "z68_targeted", "z68_base_minus_selfiso50", "baseline", "selfiso50"))

    paired_df = pd.DataFrame(pairs)
    paired_df.to_csv(RES / "paired_comparisons.csv", index=False)

    # 3. Zone 74 NAICS Category risk decomposition
    poi74 = pd.read_csv(RES / "poi_incidence_z74.csv")
    tot_base_inf = poi74["mean_inf_baseline"].sum()
    tot_nofd_inf = poi74["mean_inf_baseline_nofd"].sum()
    tot_dwell = poi74["dwell_poi_hours"].sum()
    cat_g = poi74.groupby("top_category", as_index=False).agg(
        n_pois=("place_id", "count"),
        raw_poi_hours=("raw_poi_hours", "sum"),
        dwell_poi_hours=("dwell_poi_hours", "sum"),
        median_area=("area_clamped", "median"),
        mean_peak=("peak_occupancy", "mean"),
        max_peak=("peak_occupancy", "max"),
        inf_baseline=("mean_inf_baseline", "sum"),
        inf_baseline_nofd=("mean_inf_baseline_nofd", "sum"),
        inf_cap40=("mean_inf_cap40_native", "sum"),
        inf_lock40=("mean_inf_lock40", "sum"),
        inf_cap20=("mean_inf_cap20_native", "sum"),
        inf_close_schools=("mean_inf_close_schools", "sum"),
        inf_top5=("mean_inf_cap20_top5pct", "sum"),
    )
    cat_g["mean_dwell_min"] = (cat_g["dwell_poi_hours"] / cat_g["raw_poi_hours"].clip(lower=1) * 60.0).round(1)
    cat_g["dwell_share_pct"] = (cat_g["dwell_poi_hours"] / tot_dwell * 100.0).round(2)
    cat_g["inf_share_fd_pct"] = (cat_g["inf_baseline"] / max(tot_base_inf, 1e-9) * 100.0).round(2)
    cat_g["inf_share_nofd_pct"] = (cat_g["inf_baseline_nofd"] / max(tot_nofd_inf, 1e-9) * 100.0).round(2)
    cat_g["inf_per_100k_dwell_hrs"] = (cat_g["inf_baseline"] / cat_g["dwell_poi_hours"].clip(lower=1) * 1e5).round(2)
    cat_g["fd_drop_pct"] = ((1.0 - cat_g["inf_baseline"] / cat_g["inf_baseline_nofd"].clip(lower=1e-9)) * 100.0).round(1)
    cat_g = cat_g.sort_values("inf_baseline", ascending=False)
    cat_g.to_csv(RES / "category_summary_z74.csv", index=False)

    # Also compute exact multi-seed-averaged Lorenz concentration across all 3 zones
    lorenz_summary = {}
    for zid, fname in [(74, "poi_incidence_z74.csv"), (71, "poi_incidence_z71.csv"), (68, "poi_incidence_z68.csv")]:
        p = pd.read_csv(RES / fname)
        v = np.sort(p["mean_inf_baseline"].values)[::-1]
        tot = v.sum()
        P = len(v)
        lorenz_summary[f"z{zid}"] = {
            "n_pois": int(P),
            "mean_total_poi_inf": round(float(tot), 1),
            "top1pct_n": max(1, int(0.01 * P)),
            "top1pct_share": round(float(v[: max(1, int(0.01 * P))].sum() / max(tot, 1e-9) * 100.0), 1),
            "top5pct_share": round(float(v[: max(1, int(0.05 * P))].sum() / max(tot, 1e-9) * 100.0), 1),
            "top10pct_share": round(float(v[: max(1, int(0.10 * P))].sum() / max(tot, 1e-9) * 100.0), 1),
            "gini_mean_poi": round(gini(v), 4),
            "pois_ever_infected_any_seed": int((v > 0).sum()),
        }

    # 4. Demographics summary (Zone 74)
    demo = pd.read_csv(RES / "demographics_z74.csv")
    denoms = manifest["zone74_demographic_denominators"]
    demo_rows = []
    for arm, g in demo.groupby("arm", sort=False):
        row = {"arm": arm, "n_seeds": int(len(g))}
        for grp in ("age_0_17", "age_18_44", "age_45_64", "age_65p"):
            n_pop = denoms[grp]
            row[f"{grp}_inf_mean"] = round(float(g[f"{grp}_inf"].mean()), 1)
            row[f"{grp}_rate_per_1k"] = round(float(g[f"{grp}_inf"].mean()) / n_pop * 1000.0, 2)
            row[f"{grp}_hosp_mean"] = round(float(g[f"{grp}_hosp"].mean()), 2)
            row[f"{grp}_rem_mean"] = round(float(g[f"{grp}_rem"].mean()), 2)
        for grp in ("student", "worker", "other"):
            n_pop = denoms[grp]
            row[f"{grp}_inf_mean"] = round(float(g[f"{grp}_inf"].mean()), 1)
            row[f"{grp}_rate_per_1k"] = round(float(g[f"{grp}_inf"].mean()) / n_pop * 1000.0, 2)
        demo_rows.append(row)
    demo_df = pd.DataFrame(demo_rows)
    demo_df.to_csv(RES / "demographics_summary_z74.csv", index=False)

    # 5. CBG spatial equity summary (Zone 74)
    cbg = pd.read_csv(RES / "cbg_z74.csv")
    cbg["county_name"] = cbg["county_fips"].astype(str).map(lambda x: COUNTY_NAMES.get(x, x))
    cbg_arms = [c.replace("mean_inf_", "") for c in cbg.columns if c.startswith("mean_inf_")]
    equity_rows = []
    for a in cbg_arms:
        rates = cbg[f"mean_inf_{a}"].values / cbg["population"].values * 1000.0
        cbg[f"rate1k_{a}"] = np.round(rates, 2)
        equity_rows.append(
            {
                "arm": a,
                "cbg_rate_mean_per_1k": round(float(rates.mean()), 2),
                "cbg_rate_sd": round(float(rates.std(ddof=1)), 2),
                "cbg_rate_min": round(float(rates.min()), 2),
                "cbg_rate_max": round(float(rates.max()), 2),
                "cbg_p90_p10_ratio": round(float(np.quantile(rates, 0.90) / max(np.quantile(rates, 0.10), 1e-6)), 2),
                "cbg_gini": round(gini(rates), 4),
            }
        )
    cbg.to_csv(RES / "cbg_rates_z74.csv", index=False)
    pd.DataFrame(equity_rows).to_csv(RES / "cbg_equity_z74.csv", index=False)

    # 6. Schedule sensitivity variance decomposition (4 independent daily-lottery seeds at 40% cap, seeds 201-210)
    z74_sub = runs[(runs["zone_id"] == 74) & (runs["seed"].between(201, 210))]
    sched_arms = ["cap40_daily_lottery", "cap40_daily_sched2", "cap40_daily_sched3", "cap40_daily_sched4"]
    u40_10 = z74_sub[z74_sub["arm"] == "uniform40_hourly"].set_index("seed")["day30_sec"]
    sched_means = []
    within_sds = []
    sched_details = []
    for sa in sched_arms:
        s_ser = z74_sub[z74_sub["arm"] == sa].set_index("seed")["day30_sec"]
        diff = (u40_10 - s_ser).dropna()
        sched_means.append(float(diff.mean()))
        within_sds.append(float(diff.std(ddof=1)))
        sched_details.append({"arm": sa, "cap_mean": round(float(s_ser.mean()), 1), "lead_vs_unif40": round(float(diff.mean()), 1), "within_sd": round(float(diff.std(ddof=1)), 1)})
    sched_summary = {
        "n_schedules": len(sched_arms),
        "n_epidemic_seeds_per_schedule": 10,
        "between_schedule_sd_of_lead": round(float(np.std(sched_means, ddof=1)), 2),
        "mean_within_schedule_sd": round(float(np.mean(within_sds)), 2),
        "schedules": sched_details,
    }
    (RES / "schedule_variance_z74.json").write_text(json.dumps(sched_summary, indent=2), encoding="utf-8")

    # 7. Master summary digest
    summary = {
        "manifest": manifest,
        "lorenz": lorenz_summary,
        "schedule_variance": sched_summary,
        "top10_categories_z74": cat_g.head(10).to_dict(orient="records"),
        "top10_pois_z74": poi74.sort_values("mean_inf_baseline", ascending=False).head(10)[
            ["place_id", "label", "top_category", "area_clamped", "peak_occupancy", "mean_dwell_min", "mean_inf_baseline", "mean_inf_cap40_native", "mean_inf_cap20_native"]
        ].to_dict(orient="records"),
    }
    (RES / "analysis_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    # Print key headline digest
    print("=== ANALYSIS COMPLETE ===", flush=True)
    print(f"Total validated runs in runs.csv: {len(runs)} (0 fallbacks)", flush=True)
    print("\nKEY PAIRED CONTRASTS:")
    key_labels = [
        "z74_lock60_minus_cap60", "z74_unif60_minus_cap60",
        "z74_lock40_minus_cap40", "z74_unif40_minus_cap40",
        "z74_lock20_minus_cap20", "z74_unif20_minus_cap20",
        "z74_unif40_minus_cap40_fixed_id", "z74_unif40_minus_cap40_regulars_freq",
        "z74_unif40_minus_cap40_native", "z74_unif40_minus_cap40_daily_lottery", "z74_unif40_minus_cap40_hourly_random",
        "z74_nofd_minus_fd_baseline", "z74_nofd_lock40_minus_cap40",
        "z74_q4.5_lock40_minus_cap40", "z74_q18_lock40_minus_cap40",
        "z74_extfoi_lock40_minus_cap40",
        "z71_lock40_minus_cap40", "z71_unif40_minus_cap40",
        "z68_lock40_minus_cap40", "z68_lock20_minus_cap20",
    ]
    subp = paired_df[paired_df["label"].isin(key_labels)]
    for _, r in subp.iterrows():
        print(
            f"  {r['label']:38s} | ref={r['ref_mean']:6.1f} trt={r['trt_mean']:6.1f} | "
            f"diff={r['mean_diff']:+6.1f} ({r['ci95_low']:+6.1f}..{r['ci95_high']:+6.1f}) | "
            f"{r['pct_reduction']:+5.1f}% | wins {r['trt_lower_seeds']}/{r['n_pairs']}",
            flush=True,
        )


if __name__ == "__main__":
    main()
