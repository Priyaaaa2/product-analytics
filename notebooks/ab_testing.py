"""
Week 5: A/B Testing System
==========================
Hypothesis: New checkout UI (treatment) increases purchase conversion rate
            vs old UI (control).

Null Hypothesis (H₀):    conversion_treatment == conversion_control
Alternative (H₁):        conversion_treatment  > conversion_control

Methods:
  - Two-proportion Z-test
  - Chi-square test
  - Bayesian A/B test (Beta-Binomial)
  - Effect size (Cohen's h)
  - Confidence intervals
  - Sample size / power analysis
"""

import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
import warnings
warnings.filterwarnings("ignore")

DB_PATH = Path(__file__).parent.parent / "data" / "ecommerce.db"

# ── Load Data ──────────────────────────────────────────────────────────────────

def load_ab_data() -> pd.DataFrame:
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql("SELECT * FROM ab_experiment", conn)
    conn.close()
    return df


# ── Summarise Groups ───────────────────────────────────────────────────────────

def summarise(df: pd.DataFrame) -> pd.DataFrame:
    summary = (
        df.groupby("variant")
        .agg(
            n           = ("converted", "count"),
            conversions = ("converted", "sum"),
        )
        .assign(
            conversion_rate = lambda x: x["conversions"] / x["n"],
            non_conversions = lambda x: x["n"] - x["conversions"],
        )
    )
    return summary


# ── Frequentist: Two-Proportion Z-Test ────────────────────────────────────────

def two_proportion_z_test(df: pd.DataFrame):
    ctrl = df[df["variant"] == "control"]
    trt  = df[df["variant"] == "treatment"]

    n_c, conv_c = len(ctrl), ctrl["converted"].sum()
    n_t, conv_t = len(trt),  trt["converted"].sum()

    p_c = conv_c / n_c
    p_t = conv_t / n_t
    p_pool = (conv_c + conv_t) / (n_c + n_t)

    se = np.sqrt(p_pool * (1 - p_pool) * (1/n_c + 1/n_t))
    z  = (p_t - p_c) / se
    p_value = 1 - stats.norm.cdf(z)   # one-sided test

    # 95% CI for the difference
    se_diff = np.sqrt(p_c*(1-p_c)/n_c + p_t*(1-p_t)/n_t)
    ci_lo   = (p_t - p_c) - 1.96 * se_diff
    ci_hi   = (p_t - p_c) + 1.96 * se_diff

    # Relative lift
    lift_pct = (p_t - p_c) / p_c * 100

    # Cohen's h effect size
    h = 2 * np.arcsin(np.sqrt(p_t)) - 2 * np.arcsin(np.sqrt(p_c))

    return {
        "n_control":        n_c,
        "n_treatment":      n_t,
        "conv_control":     conv_c,
        "conv_treatment":   conv_t,
        "rate_control":     round(p_c * 100, 4),
        "rate_treatment":   round(p_t * 100, 4),
        "absolute_lift":    round((p_t - p_c) * 100, 4),
        "relative_lift_pct": round(lift_pct, 2),
        "z_statistic":      round(z, 4),
        "p_value":          round(p_value, 6),
        "significant":      p_value < 0.05,
        "ci_95_lo":         round(ci_lo * 100, 4),
        "ci_95_hi":         round(ci_hi * 100, 4),
        "cohens_h":         round(h, 4),
    }


# ── Chi-Square Test ────────────────────────────────────────────────────────────

def chi_square_test(df: pd.DataFrame):
    contingency = pd.crosstab(df["variant"], df["converted"])
    chi2, p, dof, expected = stats.chi2_contingency(contingency)
    return {
        "chi2_statistic": round(chi2, 4),
        "p_value":        round(p, 6),
        "dof":            dof,
        "significant":    p < 0.05,
    }


# ── Bayesian A/B Test (Beta-Binomial) ─────────────────────────────────────────

def bayesian_ab_test(df: pd.DataFrame, n_samples: int = 100_000):
    ctrl = df[df["variant"] == "control"]
    trt  = df[df["variant"] == "treatment"]

    # Beta posterior: Beta(alpha=1+conversions, beta=1+non-conversions)
    alpha_c = 1 + ctrl["converted"].sum()
    beta_c  = 1 + (len(ctrl) - ctrl["converted"].sum())
    alpha_t = 1 + trt["converted"].sum()
    beta_t  = 1 + (len(trt)  - trt["converted"].sum())

    samples_c = np.random.beta(alpha_c, beta_c, n_samples)
    samples_t = np.random.beta(alpha_t, beta_t, n_samples)

    prob_treatment_better = (samples_t > samples_c).mean()
    expected_lift = np.mean((samples_t - samples_c) / samples_c * 100)

    # 95% credible interval for the lift
    lifts = (samples_t - samples_c) / samples_c * 100
    ci_lo, ci_hi = np.percentile(lifts, [2.5, 97.5])

    return {
        "prob_treatment_better": round(prob_treatment_better * 100, 2),
        "expected_lift_pct":     round(expected_lift, 2),
        "credible_interval_95":  (round(ci_lo, 2), round(ci_hi, 2)),
        "posterior_mean_control":   round(alpha_c / (alpha_c + beta_c) * 100, 4),
        "posterior_mean_treatment": round(alpha_t / (alpha_t + beta_t) * 100, 4),
    }


# ── Sample Size / Power Analysis ──────────────────────────────────────────────

def power_analysis(baseline_rate: float, mde: float = 0.042,
                   alpha: float = 0.05, power: float = 0.80) -> int:
    """
    Minimum Detectable Effect (MDE) = 4.2 percentage points (our designed lift).
    Returns required sample size per group.
    """
    p1 = baseline_rate
    p2 = baseline_rate + mde
    h  = abs(2*np.arcsin(np.sqrt(p2)) - 2*np.arcsin(np.sqrt(p1)))  # Cohen's h

    z_alpha = stats.norm.ppf(1 - alpha/2)
    z_beta  = stats.norm.ppf(power)

    n = ((z_alpha + z_beta) / h) ** 2
    return int(np.ceil(n))


# ── Revenue Impact Projection ─────────────────────────────────────────────────

def revenue_impact(df_result: dict, monthly_checkouts: int = 8_000,
                   avg_order_value_gbp: float = 74.50):
    lift_pp = df_result["absolute_lift"] / 100
    extra_conversions_monthly = monthly_checkouts * lift_pp
    extra_revenue_monthly     = extra_conversions_monthly * avg_order_value_gbp
    extra_revenue_annual      = extra_revenue_monthly * 12
    return {
        "extra_conversions_monthly": round(extra_conversions_monthly),
        "extra_revenue_monthly_gbp": round(extra_revenue_monthly, 2),
        "extra_revenue_annual_gbp":  round(extra_revenue_annual, 2),
    }


# ── Main Report ───────────────────────────────────────────────────────────────

def run_experiment_report():
    df = load_ab_data()
    summary = summarise(df)

    z_result  = two_proportion_z_test(df)
    chi_result = chi_square_test(df)
    bayes     = bayesian_ab_test(df)
    n_needed  = power_analysis(z_result["rate_control"] / 100)
    revenue   = revenue_impact(z_result)

    sep = "=" * 65

    print(f"\n{sep}")
    print("  A/B TEST REPORT — Checkout Redesign Experiment")
    print(f"{sep}\n")

    print("📋  EXPERIMENT SUMMARY")
    print(summary.to_string())

    print(f"\n{sep}")
    print("📐  FREQUENTIST ANALYSIS (Two-Proportion Z-Test)")
    print(f"{sep}")
    print(f"  Control   conversion rate : {z_result['rate_control']:.2f}%")
    print(f"  Treatment conversion rate : {z_result['rate_treatment']:.2f}%")
    print(f"  Absolute lift             : +{z_result['absolute_lift']:.2f} pp")
    print(f"  Relative lift             : +{z_result['relative_lift_pct']:.1f}%")
    print(f"  95% CI for absolute lift  : [{z_result['ci_95_lo']:.2f}%, {z_result['ci_95_hi']:.2f}%]")
    print(f"  Z-statistic               : {z_result['z_statistic']:.4f}")
    print(f"  P-value (one-sided)       : {z_result['p_value']:.6f}")
    print(f"  Statistically significant : {'✅  YES (p < 0.05)' if z_result['significant'] else '❌  NO'}")
    print(f"  Cohen's h                 : {z_result['cohens_h']:.4f}")

    print(f"\n{sep}")
    print("📊  CHI-SQUARE VALIDATION")
    print(f"{sep}")
    print(f"  Chi² = {chi_result['chi2_statistic']}, p = {chi_result['p_value']}")
    print(f"  Significant: {'YES' if chi_result['significant'] else 'NO'}")

    print(f"\n{sep}")
    print("🎲  BAYESIAN ANALYSIS (Beta-Binomial)")
    print(f"{sep}")
    print(f"  P(Treatment > Control)    : {bayes['prob_treatment_better']}%")
    print(f"  Expected lift             : +{bayes['expected_lift_pct']:.1f}%")
    print(f"  95% Credible Interval     : {bayes['credible_interval_95']}")

    print(f"\n{sep}")
    print("⚡  POWER ANALYSIS")
    print(f"{sep}")
    print(f"  Required sample per group : {n_needed:,} (for 80% power, α=0.05)")
    print(f"  Actual sample — Control   : {z_result['n_control']:,}")
    print(f"  Actual sample — Treatment : {z_result['n_treatment']:,}")
    print(f"  Study is {'ADEQUATELY' if z_result['n_control'] >= n_needed else 'UNDER'} powered")

    print(f"\n{sep}")
    print("💰  PROJECTED REVENUE IMPACT (if rolled out fully)")
    print(f"{sep}")
    print(f"  Extra conversions/month   : ~{revenue['extra_conversions_monthly']:,}")
    print(f"  Extra revenue/month       : £{revenue['extra_revenue_monthly_gbp']:,.2f}")
    print(f"  Extra revenue/year        : £{revenue['extra_revenue_annual_gbp']:,.2f}")
    print(f"\n  📌  RECOMMENDATION: Feature increased conversion by")
    print(f"      {z_result['relative_lift_pct']:.1f}% (p = {z_result['p_value']:.4f}).")
    print(f"      Roll out to 100% of users — projected +£{revenue['extra_revenue_annual_gbp']:,.0f}")
    print(f"      annual revenue uplift.")
    print(f"\n{sep}\n")

    return {
        "z_result": z_result,
        "chi_result": chi_result,
        "bayes": bayes,
        "revenue": revenue,
    }


if __name__ == "__main__":
    results = run_experiment_report()
