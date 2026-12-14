"""Statistical bootstrap analysis for the Final Capstone Study (results/capstone/)."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results" / "capstone"
PREV = ROOT / "results" / "city-scale"


def boot_paired(ref: np.ndarray, trt: np.ndarray, n_boot: int = 20000, seed: int = 20261205) -> dict:
    r = np.asarray(ref, dtype=np.float64)
    t = np.asarray(trt, dtype=np.float64)
    assert r.size == t.size and r.size > 0
    d = r - t
    n = d.size
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n, size=(n_boot, n))
    bd = d[idx].mean(axis=1)
    br = r[idx].mean(axis=1)
    bp = np.where(br > 0, bd / br * 100.0, 0.0)
    rm, tm, dm = float(r.mean()), float(t.mean()), float(d.mean())
    return {
        "n_pairs": int(n),
        "ref_mean": round(rm, 2),
        "trt_mean": round(tm, 2),
        "mean_diff": round(dm, 2),
        "ci95_low": round(float(np.quantile(bd, 0.025)), 2),
        "ci95_high": round(float(np.quantile(bd, 0.975)), 2),
        "pct_reduction": round((dm / rm * 100.0) if rm > 0 else 0.0, 2),
        "pct_ci95_low": round(float(np.quantile(bp, 0.025)), 2),
        "pct_ci95_high": round(float(np.quantile(bp, 0.975)), 2),
        "trt_lower_seeds": int(np.sum(t < r)),
        "ties": int(np.sum(t == r)),
        "trt_higher_seeds": int(np.sum(t > r)),
    }


def pair_row(df: pd.DataFrame, group_col: str, group_val, label: str, ref_arm: str, trt_arm: str, metric: str = "day30_sec") -> dict:
    sub = df[df[group_col] == group_val]
    r_df = sub[sub["arm"] == ref_arm].set_index("seed")
    t_df = sub[sub["arm"] == trt_arm].set_index("seed")
    common = sorted(set(r_df.index) & set(t_df.index))
    assert len(common) > 0, f"No overlapping seeds for {group_val}: {ref_arm} vs {trt_arm}"
    st = boot_paired(r_df.loc[common, metric].values, t_df.loc[common, metric].values)
    return {"group": str(group_val), "label": label, "ref_arm": ref_arm, "trt_arm": trt_arm, "metric": metric, **st}


def main():
    runs = pd.read_csv(RES / "runs.csv")
    cc = pd.read_csv(RES / "co_circulation.csv")
    assert int(runs["fallback_timelines"].sum()) == 0
    assert int(cc["fallback_timelines"].sum()) == 0

    # 1. Arm summary
    arm_rows = []
    for (exp, zid, zname, virus, arm), g in runs.groupby(["experiment", "zone_id", "zone_name", "virus", "arm"], sort=False):
        pop_sus = int(g["population"].iloc[0] - g["initial_seeds"].iloc[0])
        arm_rows.append(
            {
                "experiment": exp,
                "zone_id": int(zid),
                "zone_name": zname,
                "virus": virus,
                "arm": arm,
                "n_seeds": int(len(g)),
                "raw_pct_removed": round(float(g["raw_pct_removed"].mean()), 2),
                "dwell_pct_removed": round(float(g["dwell_pct_removed"].mean()), 2),
                "day14_mean": round(float(g["day14_sec"].mean()), 1),
                "day21_mean": round(float(g["day21_sec"].mean()), 1),
                "day30_mean": round(float(g["day30_sec"].mean()), 1),
                "day30_sd": round(float(g["day30_sec"].std(ddof=1)), 1),
                "attack_rate_pct": round(float(g["day30_sec"].mean()) / pop_sus * 100.0, 3),
                "home_mean": round(float(g["day30_home"].mean()), 1),
                "poi_mean": round(float(g["day30_poi"].mean()), 1),
                "home_share_pct": round(float(g["day30_home"].sum()) / max(float(g["day30_sec"].sum()), 1.0) * 100.0, 1),
                "ever_hosp_mean": round(float(g["ever_hosp"].mean()), 1),
                "youth_0_17_mean": round(float(g["youth_0_17_inf"].mean()), 1),
                "senior_65p_mean": round(float(g["senior_65p_inf"].mean()), 1),
                "senior_65p_hosp_mean": round(float(g["senior_65p_hosp"].mean()), 2),
                "hours_capped_mean": round(float(g["hours_capped"].mean()), 1),
            }
        )
    arm_df = pd.DataFrame(arm_rows)
    arm_df.to_csv(RES / "arm_summary.csv", index=False)

    # 2. Paired contrasts
    pairs = []
    # Exp A: Multi-virus
    expA = runs[runs["experiment"] == "ExpA_viruses"]
    for v in expA["virus"].unique():
        pairs.append(pair_row(expA, "virus", v, f"{v}_lock40_vs_cap40", "lock40", "cap40_native"))
        pairs.append(pair_row(expA, "virus", v, f"{v}_base_vs_cap40", "baseline", "cap40_native"))
        pairs.append(pair_row(expA, "virus", v, f"{v}_base_vs_selfiso50", "baseline", "selfiso50"))
        pairs.append(pair_row(expA, "virus", v, f"{v}_base_vs_top5", "baseline", "cap20_top5pct"))

    # Exp C: Literature interventions (Zone 74, Delta)
    expC = runs[runs["experiment"] == "ExpC_lit"]
    for arm in [
        "hepa_schools_3x", "hepa_top1pct_3x", "hepa_top5pct_3x",
        "ab_cohorts_top5pct", "cap50_top5pct_cmp",
        "vax20_uniform", "vax20_seniors65", "vax20_students_hubs",
        "selfiso50", "hh_quarantine50", "selfiso80", "hh_quarantine80",
        "cap40_proactive_d0", "cap40_delayed_d10", "cap40_adaptive_150",
    ]:
        pairs.append(pair_row(expC, "experiment", "ExpC_lit", f"lit_base_vs_{arm}", "baseline", arm))
    # Head-to-head literature contrasts!
    pairs.append(pair_row(expC, "experiment", "ExpC_lit", "lit_cap50top5_vs_ab_cohorts", "cap50_top5pct_cmp", "ab_cohorts_top5pct"))
    pairs.append(pair_row(expC, "experiment", "ExpC_lit", "lit_vax_seniors_vs_hubs_total", "vax20_seniors65", "vax20_students_hubs", "day30_sec"))
    pairs.append(pair_row(expC, "experiment", "ExpC_lit", "lit_vax_hubs_vs_seniors_65p_inf", "vax20_students_hubs", "vax20_seniors65", "senior_65p_inf"))
    pairs.append(pair_row(expC, "experiment", "ExpC_lit", "lit_vax_hubs_vs_seniors_65p_hosp", "vax20_students_hubs", "vax20_seniors65", "senior_65p_hosp"))
    pairs.append(pair_row(expC, "experiment", "ExpC_lit", "lit_selfiso50_vs_hhq50", "selfiso50", "hh_quarantine50"))
    pairs.append(pair_row(expC, "experiment", "ExpC_lit", "lit_selfiso80_vs_hhq80", "selfiso80", "hh_quarantine80"))
    pairs.append(pair_row(expC, "experiment", "ExpC_lit", "lit_delay10_vs_adaptive150", "cap40_delayed_d10", "cap40_adaptive_150"))

    # Exp D: Des Moines (29) & Havre (32)
    expD = runs[runs["experiment"] == "ExpD_cities"]
    for zid in (29, 32):
        for pct in (60, 40, 20):
            pairs.append(pair_row(expD, "zone_id", zid, f"z{zid}_lock{pct}_vs_cap{pct}", f"lock{pct}", f"cap{pct}_native"))
        pairs.append(pair_row(expD, "zone_id", zid, f"z{zid}_base_vs_top5", "baseline", "cap20_top5pct"))
        pairs.append(pair_row(expD, "zone_id", zid, f"z{zid}_base_vs_hepa5", "baseline", "hepa_top5pct_3x"))
        pairs.append(pair_row(expD, "zone_id", zid, f"z{zid}_base_vs_selfiso50", "baseline", "selfiso50"))

    paired_df = pd.DataFrame(pairs)
    paired_df.to_csv(RES / "paired_comparisons.csv", index=False)

    # 3. Co-circulation summary (Exp B)
    cc_rows = []
    for arm, g in cc.groupby("arm", sort=False):
        cc_rows.append(
            {
                "arm": arm,
                "n_seeds": int(len(g)),
                "delta_mean": round(float(g["delta_sec"].mean()), 1),
                "delta_sd": round(float(g["delta_sec"].std(ddof=1)), 1),
                "omicron_mean": round(float(g["omicron_sec"].mean()), 1),
                "omicron_sd": round(float(g["omicron_sec"].std(ddof=1)), 1),
                "coinfected_mean": round(float(g["coinfected"].mean()), 1),
                "any_sec_mean": round(float(g["any_sec"].mean()), 1),
                "omicron_share_mean": round(float(g["omicron_share_pct"].mean()), 1),
                "omicron_share_sd": round(float(g["omicron_share_pct"].std(ddof=1)), 1),
            }
        )
    cc_df = pd.DataFrame(cc_rows)
    cc_df.to_csv(RES / "co_circulation_summary.csv", index=False)

    # Paired shift in Omicron share under selfiso50 / selfiso80 / cap40 vs baseline
    cc_base = cc[cc["arm"] == "baseline"].set_index("seed")
    cc_shifts = {}
    for arm in ["cap40_native", "lock40", "selfiso50", "selfiso80", "mask50"]:
        sub = cc[cc["arm"] == arm].set_index("seed")
        st_share = boot_paired(sub["omicron_share_pct"].values, cc_base["omicron_share_pct"].values)
        st_any = boot_paired(cc_base["any_sec"].values, sub["any_sec"].values)
        cc_shifts[arm] = {"omicron_share_shift_vs_base": st_share, "any_sec_drop_vs_base": st_any}

    (RES / "co_circulation_stats.json").write_text(json.dumps(cc_shifts, indent=2), encoding="utf-8")

    print("=== CAPSTONE ANALYSIS COMPLETE ===", flush=True)
    print("\n--- EXP A: MULTI-VIRUS (Zone 74) ---")
    for _, r in paired_df[paired_df["label"].str.startswith(("COVID_", "Measles_"))].iterrows():
        print(f"  {r['label']:32s} | ref={r['ref_mean']:6.1f} trt={r['trt_mean']:6.1f} | diff={r['mean_diff']:+6.1f} ({r['pct_reduction']:+5.1f}%) | wins {r['trt_lower_seeds']}/{r['n_pairs']}")

    print("\n--- EXP B: CO-CIRCULATION (Zone 71 Delta + Omicron) ---")
    print(cc_df.to_string(index=False))

    print("\n--- EXP C: LITERATURE INTERVENTIONS (Zone 74) ---")
    for _, r in paired_df[paired_df["label"].str.startswith("lit_")].iterrows():
        print(f"  {r['label']:36s} | ref={r['ref_mean']:6.1f} trt={r['trt_mean']:6.1f} | diff={r['mean_diff']:+6.1f} ({r['pct_reduction']:+5.1f}%) | wins {r['trt_lower_seeds']}/{r['n_pairs']}")

    print("\n--- EXP D: NEW CITIES (Des Moines IA & Havre MT) ---")
    for _, r in paired_df[paired_df["label"].str.startswith(("z29_", "z32_"))].iterrows():
        print(f"  {r['label']:32s} | ref={r['ref_mean']:6.1f} trt={r['trt_mean']:6.1f} | diff={r['mean_diff']:+6.1f} ({r['pct_reduction']:+5.1f}%) | wins {r['trt_lower_seeds']}/{r['n_pairs']}")


if __name__ == "__main__":
    main()
