"""Analisis statistik dan visualisasi sesuai Analysis Plan (Modul 10)."""
import argparse
import json
import math
import pathlib
import numpy as np
import pandas as pd
from scipy import stats
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def holm_bonferroni(pvals):
    """Koreksi Holm-Bonferroni (sesuai statsmodels.stats.multitest.multipletests method='holm')."""
    try:
        from statsmodels.stats.multitest import multipletests
        _, p_adj, _, _ = multipletests(pvals, method="holm")
        return np.asarray(p_adj, dtype=float)
    except ImportError:
        pvals = np.asarray(pvals, dtype=float)
        m = len(pvals)
        order = np.argsort(pvals)
        adj = np.empty(m, dtype=float)
        prev = 0.0
        for rank, idx in enumerate(order):
            val = min(1.0, max(prev, pvals[idx] * (m - rank)))
            adj[idx] = val
            prev = val
        return adj


def hedges_g(x, y):
    """Hedges' g untuk selisih (x - y)."""
    nx, ny = len(x), len(y)
    vx, vy = np.var(x, ddof=1), np.var(y, ddof=1)
    sp = math.sqrt(((nx - 1) * vx + (ny - 1) * vy) / (nx + ny - 2))
    if sp == 0:
        return 0.0
    d = (np.mean(x) - np.mean(y)) / sp
    j = 1.0 - 3.0 / (4.0 * (nx + ny) - 9.0)
    return d * j


def welch_diff_ci(x, y, alpha=0.05):
    """Selisih rata-rata (mean(x) - mean(y)) dan 95% CI Welch."""
    nx, ny = len(x), len(y)
    mx, my = np.mean(x), np.mean(y)
    vx, vy = np.var(x, ddof=1), np.var(y, ddof=1)
    se = math.sqrt(vx / nx + vy / ny)
    if se == 0:
        return mx - my, mx - my, mx - my
    df = (vx / nx + vy / ny) ** 2 / ((vx / nx) ** 2 / (nx - 1) + (vy / ny) ** 2 / (ny - 1))
    tcrit = stats.t.ppf(1.0 - alpha / 2.0, df)
    diff = mx - my
    return diff, diff - tcrit * se, diff + tcrit * se


def run_comparison(df_clean, metric_col="mean_ms"):
    rows = []
    for n, grp in df_clean.groupby("N"):
        x = grp[grp["mode"] == 0][metric_col].to_numpy()
        y = grp[grp["mode"] == 1][metric_col].to_numpy()
        p_sw_0 = stats.shapiro(x).pvalue if len(x) >= 3 else 1.0
        p_sw_1 = stats.shapiro(y).pvalue if len(y) >= 3 else 1.0
        normal = (p_sw_0 >= 0.05) and (p_sw_1 >= 0.05)

        if normal:
            test_name = "Welch t-test"
            stat, p_raw = stats.ttest_ind(x, y, equal_var=False)
            eff = hedges_g(x, y)
            eff_name = "Hedges g"
        else:
            test_name = "Mann-Whitney U"
            stat, p_raw = stats.mannwhitneyu(x, y, alternative="two-sided")
            # rank-biserial correlation: positif bila x > y (culling lebih cepat)
            eff = (2.0 * stat) / (len(x) * len(y)) - 1.0
            eff_name = "rank-biserial r"

        diff, ci_lo, ci_hi = welch_diff_ci(x, y)
        m0, m1 = float(np.mean(x)), float(np.mean(y))
        fps0, fps1 = 1000.0 / m0, 1000.0 / m1
        pct_time_change = ((m1 - m0) / m0) * 100.0
        pct_fps_change = ((fps1 - fps0) / fps0) * 100.0

        rows.append({
            "N": int(n),
            "n_non": len(x),
            "n_cull": len(y),
            "non_ms": m0,
            "cull_ms": m1,
            "delta_ms": diff,
            "ci95_lo": ci_lo,
            "ci95_hi": ci_hi,
            "non_fps": fps0,
            "cull_fps": fps1,
            "fps_diff": fps1 - fps0,
            "fps_change_pct": pct_fps_change,
            "time_change_pct": pct_time_change,
            "sw_p_non": p_sw_0,
            "sw_p_cull": p_sw_1,
            "test": test_name,
            "stat": float(stat),
            "p_raw": float(p_raw),
            "effect_metric": eff_name,
            "effect_size": float(eff),
            "hedges_g": float(hedges_g(x, y)),
        })

    res = pd.DataFrame(rows).sort_values("N").reset_index(drop=True)
    res["p_holm"] = holm_bonferroni(res["p_raw"].to_numpy())
    res["sig_holm"] = res["p_holm"] < 0.05
    return res


def find_crossover(rq1_df):
    ns = rq1_df["N"].to_numpy()
    deltas = rq1_df["delta_ms"].to_numpy()
    sigs = rq1_df["sig_holm"].to_numpy()

    n_star = None
    for i in range(len(ns)):
        if all((deltas[j] > 0) and sigs[j] for j in range(i, len(ns))):
            n_star = int(ns[i])
            break

    interp_n = None
    for i in range(len(ns) - 1):
        if deltas[i] <= 0 < deltas[i + 1]:
            log_n0, log_n1 = math.log10(ns[i]), math.log10(ns[i + 1])
            frac = (0.0 - deltas[i]) / (deltas[i + 1] - deltas[i])
            interp_n = 10.0 ** (log_n0 + frac * (log_n1 - log_n0))
            break

    status = "found_in_range"
    if n_star == int(ns[0]):
        status = f"N* <= {n_star} (already faster at smallest tested N)"
    elif n_star is None:
        status = "not_found_in_range"

    return {
        "n_star_tested": n_star,
        "status": status,
        "interpolated_zero_crossing_N": round(interp_n, 2) if interp_n is not None else None,
    }


def make_plots(cond_df, rq1_df, clean_df, fig_dir: pathlib.Path):
    fig_dir.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.family": "serif", "font.size": 10})

    # Fig 1: Frame time vs N
    fig, ax = plt.subplots(figsize=(7, 4.5))
    for mode, label, ls, mk in [(0, "Non-Culling (Baseline)", "--", "o"),
                                (1, "Frustum Culling (CPU)", "-", "s")]:
        sub = cond_df[cond_df["mode"] == mode].sort_values("N")
        ax.errorbar(sub["N"], sub["mean_ms"], yerr=sub["ci95_ms"],
                    label=label, linestyle=ls, marker=mk, capsize=3, color="black" if mode == 1 else "dimgray")
    ax.set_xscale("log")
    ax.set_xlabel("Jumlah Objek (N, skala log)")
    ax.set_ylabel("Waktu Frame Rata-rata (ms)")
    ax.set_title("Perbandingan Waktu Frame: Non-Culling vs Frustum Culling")
    ax.grid(True, which="both", linestyle=":", alpha=0.5)
    ax.legend()
    fig.tight_layout()
    fig.savefig(fig_dir / "fig1_frametime_vs_n.png", dpi=300)
    plt.close(fig)

    # Fig 2: Delta(N) vs N
    fig, ax = plt.subplots(figsize=(7, 4.5))
    yerr_lo = rq1_df["delta_ms"] - rq1_df["ci95_lo"]
    yerr_hi = rq1_df["ci95_hi"] - rq1_df["delta_ms"]
    ax.errorbar(rq1_df["N"], rq1_df["delta_ms"], yerr=[yerr_lo, yerr_hi],
                marker="o", capsize=3, color="black")
    ax.axhline(0.0, color="gray", linestyle="--", linewidth=1)
    ax.set_xscale("log")
    ax.set_xlabel("Jumlah Objek (N, skala log)")
    ax.set_ylabel("Delta Waktu Frame: T_non - T_cull (ms)")
    ax.set_title("Selisih Waktu Frame (Positif = Frustum Culling Lebih Cepat)")
    ax.grid(True, which="both", linestyle=":", alpha=0.5)
    fig.tight_layout()
    fig.savefig(fig_dir / "fig2_delta_crossover.png", dpi=300)
    plt.close(fig)

    # Fig 3: Boxplot overhead per N
    cull_runs = clean_df[clean_df["mode"] == 1].sort_values("N")
    levels = sorted(cull_runs["N"].unique())
    data_box = [cull_runs[cull_runs["N"] == n]["mean_cull_us"].to_numpy() for n in levels]
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.boxplot(data_box, tick_labels=[str(n) for n in levels], showfliers=True)
    ax.set_xlabel("Jumlah Objek (N)")
    ax.set_ylabel("Overhead Seleksi Culling (µs)")
    ax.set_title("Distribusi Overhead Seleksi Frustum Culling per Skala Objek")
    ax.tick_params(axis="x", rotation=35)
    ax.grid(True, axis="y", linestyle=":", alpha=0.5)
    fig.tight_layout()
    fig.savefig(fig_dir / "fig3_overhead_boxplot.png", dpi=300)
    plt.close(fig)

    # Fig 4: Rasio overhead (%) vs N
    cull_cond = cond_df[cond_df["mode"] == 1].sort_values("N")
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.plot(cull_cond["N"], cull_cond["overhead_pct_mean"], marker="o", color="black")
    ax.set_xscale("log")
    ax.set_xlabel("Jumlah Objek (N, skala log)")
    ax.set_ylabel("Rasio Overhead terhadap Waktu Frame (%)")
    ax.set_title("Proporsi Overhead Seleksi Culling terhadap Total Waktu Frame")
    ax.grid(True, which="both", linestyle=":", alpha=0.5)
    fig.tight_layout()
    fig.savefig(fig_dir / "fig4_overhead_ratio.png", dpi=300)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw-dir", default="data/raw")
    parser.add_argument("--proc-dir", default="data/processed")
    parser.add_argument("--fig-dir", default="results/figures")
    parser.add_argument("--expected-frames", type=int, default=600)
    args = parser.parse_args()

    root = pathlib.Path(__file__).resolve().parent.parent
    raw_dir = (root / args.raw_dir).resolve()
    proc_dir = (root / args.proc_dir).resolve()
    fig_dir = (root / args.fig_dir).resolve()
    proc_dir.mkdir(parents=True, exist_ok=True)

    files = sorted(raw_dir.glob("run_[0-9]*.csv"))
    if not files:
        raise SystemExit(f"Tidak ada file run_*.csv di {raw_dir}")

    run_rows = []
    incomplete = []
    for f in files:
        df = pd.read_csv(f)
        if len(df) != args.expected_frames:
            incomplete.append({"file": f.name, "rows": len(df)})
            continue
        mean_ms = float(df["frame_ms"].mean())
        med_ms = float(df["frame_ms"].median())
        p95_ms = float(df["frame_ms"].quantile(0.95))
        cull_us = float(df["cull_us"].mean())
        vis_mean = float(df["visible"].mean())
        n_val = int(df["N"].iloc[0])
        mode_val = int(df["mode"].iloc[0])
        rid_val = int(df["run_id"].iloc[0])
        run_rows.append({
            "run_id": rid_val,
            "mode": mode_val,
            "N": n_val,
            "mean_ms": mean_ms,
            "median_ms": med_ms,
            "p95_ms": p95_ms,
            "fps": 1000.0 / mean_ms,
            "mean_cull_us": cull_us,
            "overhead_pct": ((cull_us / 1000.0) / mean_ms) * 100.0 if mode_val == 1 else 0.0,
            "visible_mean": vis_mean,
            "visible_ratio_pct": (vis_mean / n_val) * 100.0,
            "file": f.name,
        })

    runs_df = pd.DataFrame(run_rows).sort_values(["N", "mode", "run_id"]).reset_index(drop=True)
    runs_df.to_csv(proc_dir / "per_run_summary.csv", index=False)

    # Outlier tingkat run: 3 * IQR dari median kondisi (sesuai Modul 08-10)
    keep_mask = np.ones(len(runs_df), dtype=bool)
    for (mode, n), idx in runs_df.groupby(["mode", "N"]).groups.items():
        vals = runs_df.loc[idx, "mean_ms"]
        med = vals.median()
        q1, q3 = vals.quantile(0.25), vals.quantile(0.75)
        iqr = q3 - q1
        if iqr > 0:
            bad = (vals - med).abs() > (3.0 * iqr)
            keep_mask[idx[bad]] = False

    outliers_df = runs_df[~keep_mask].copy()
    clean_df = runs_df[keep_mask].copy()
    outliers_df.to_csv(proc_dir / "outliers_removed.csv", index=False)

    # Ringkasan per kondisi
    cond_rows = []
    for (n, mode), grp in clean_df.groupby(["N", "mode"]):
        k = len(grp)
        m = float(grp["mean_ms"].mean())
        sd = float(grp["mean_ms"].std(ddof=1)) if k > 1 else 0.0
        ci95 = float(stats.t.ppf(0.975, k - 1) * sd / math.sqrt(k)) if k > 1 else 0.0
        cond_rows.append({
            "N": int(n),
            "mode": int(mode),
            "n_runs": k,
            "mean_ms": m,
            "sd_ms": sd,
            "cv_pct": (sd / m * 100.0) if m > 0 else 0.0,
            "ci95_ms": ci95,
            "fps_mean": 1000.0 / m,
            "p95_ms_mean": float(grp["p95_ms"].mean()),
            "cull_us_mean": float(grp["mean_cull_us"].mean()),
            "cull_us_sd": float(grp["mean_cull_us"].std(ddof=1)) if k > 1 else 0.0,
            "overhead_pct_mean": float(grp["overhead_pct"].mean()),
            "visible_ratio_pct": float(grp["visible_ratio_pct"].mean()),
        })
    cond_df = pd.DataFrame(cond_rows).sort_values(["N", "mode"]).reset_index(drop=True)
    cond_df.to_csv(proc_dir / "per_condition_summary.csv", index=False)

    # RQ1 & Sensitivitas (median)
    rq1_df = run_comparison(clean_df, "mean_ms")
    rq1_df.to_csv(proc_dir / "rq1_comparison.csv", index=False)
    rq1_med_df = run_comparison(clean_df, "median_ms")
    rq1_med_df.to_csv(proc_dir / "rq1_sensitivity_median.csv", index=False)

    # RQ2
    rq2 = find_crossover(rq1_df)
    rq2_med = find_crossover(rq1_med_df)
    rq2["sensitivity_median_n_star"] = rq2_med["n_star_tested"]
    (proc_dir / "rq2_crossover.json").write_text(json.dumps(rq2, indent=2), encoding="utf-8")

    # RQ3: regresi linear overhead (µs) vs N
    cull_clean = clean_df[clean_df["mode"] == 1]
    reg = stats.linregress(cull_clean["N"].to_numpy(), cull_clean["mean_cull_us"].to_numpy())
    rq3 = {
        "slope_us_per_obj": float(reg.slope),
        "slope_ns_per_obj": float(reg.slope * 1000.0),
        "intercept_us": float(reg.intercept),
        "r_squared": float(reg.rvalue ** 2),
        "p_value": float(reg.pvalue),
        "min_overhead_pct": float(cond_df[cond_df["mode"] == 1]["overhead_pct_mean"].min()),
        "max_overhead_pct": float(cond_df[cond_df["mode"] == 1]["overhead_pct_mean"].max()),
    }
    (proc_dir / "rq3_overhead_regression.json").write_text(json.dumps(rq3, indent=2), encoding="utf-8")

    make_plots(cond_df, rq1_df, clean_df, fig_dir)

    print(f"Total file valid: {len(runs_df)} | Tidak lengkap: {len(incomplete)} | Outlier dibuang: {len(outliers_df)}")
    print("\n=== RQ1 (Ringkasan) ===")
    print(rq1_df[["N", "non_ms", "cull_ms", "delta_ms", "non_fps", "cull_fps", "fps_change_pct", "test", "p_holm", "sig_holm"]].to_string(index=False))
    print("\n=== RQ2 (Crossover) ===")
    print(json.dumps(rq2, indent=2))
    print("\n=== RQ3 (Overhead Regresi) ===")
    print(json.dumps(rq3, indent=2))


if __name__ == "__main__":
    main()
