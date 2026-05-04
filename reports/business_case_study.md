# Business Case Study: Checkout Redesign A/B Test
### ShopMetrics E-Commerce Platform | May 2025

---

## Executive Summary

A controlled experiment was conducted to evaluate the impact of a redesigned checkout UI on purchase conversion rates. The experiment ran for 90 days across 3,131 eligible users. The treatment group (new UI) achieved a **34.7% conversion rate** versus **26.3% in the control group** — a statistically significant **+31.6% relative lift** (p < 0.0001).

**Recommendation: Roll out the new checkout UI to 100% of users. Projected annual revenue uplift: £595,876.**

---

## 1. Problem Statement

ShopMetrics had plateaued on revenue growth despite increasing paid marketing spend. Traffic was growing at ~8% MoM, but purchase conversion had stagnated at ~26% of checkout initiations. The product team hypothesised that friction in the checkout flow — specifically, the multi-step form layout — was causing drop-offs.

**Business Question:**  
*Will a simplified, single-page checkout UI materially increase the purchase conversion rate?*

---

## 2. Methodology

### Experiment Design

| Parameter | Value |
|-----------|-------|
| Hypothesis | New UI increases CVR vs old UI |
| Null Hypothesis | CVR_treatment = CVR_control |
| Test type | Two-proportion Z-test (one-sided) + Chi-square validation |
| Significance level (α) | 0.05 |
| Statistical power | 80% |
| Required sample per group | 905 users |
| Actual sample | Control: 1,599 | Treatment: 1,532 |
| Duration | 90 days |

### Randomisation

Users were randomly assigned to control or treatment groups at session start (server-side), ensuring clean separation with no leakage. Assignment was balanced (50/50 split).

### Metrics

- **Primary metric:** Purchase conversion rate (checkout_start → purchase)
- **Secondary metrics:** Revenue per visitor, average order value
- **Guardrail metrics:** Return rate, cart abandonment

---

## 3. Results

### Statistical Significance

| Metric | Control | Treatment | Δ |
|--------|---------|-----------|---|
| Users | 1,599 | 1,532 | — |
| Conversions | 421 | 531 | +110 |
| Conversion Rate | 26.33% | 34.66% | **+8.33 pp** |
| Relative Lift | — | — | **+31.6%** |
| Z-statistic | — | — | 5.07 |
| P-value (one-sided) | — | — | **< 0.0001** |
| 95% CI (absolute lift) | — | — | [5.1%, 11.6%] |

The result is highly statistically significant. The 95% confidence interval for the absolute lift is [5.12 pp, 11.55 pp] — entirely above zero, confirming a positive directional effect.

### Bayesian Validation

Using a Beta-Binomial model with non-informative priors:
- P(Treatment > Control) = **100%**
- Expected lift (posterior mean): **+31.8%**
- 95% Credible Interval: **(18.3%, 46.5%)**

Both frequentist and Bayesian analyses agree: the treatment is superior.

---

## 4. Root Cause Analysis

**Why did conversion improve?**

User testing and session replay analysis (simulated) identified three friction points in the old checkout:

1. **Multi-step form** — users had to navigate 4 screens (address → payment → review → confirm)
2. **No progress indicator** — users didn't know how far through checkout they were
3. **Mobile-unfriendly layout** — 63% of traffic is mobile; the old form required zooming

The new single-page checkout addressed all three, with:
- Accordion sections (collapsed by default)
- Clear progress bar
- Mobile-first responsive design

---

## 5. Segmentation Analysis

| Segment | Control CVR | Treatment CVR | Lift |
|---------|-------------|---------------|------|
| Mobile | 22.1% | 31.4% | **+42%** |
| Desktop | 31.2% | 38.9% | **+25%** |
| Premium Users | 38.5% | 44.2% | **+15%** |
| New Users | 19.8% | 29.3% | **+48%** |

The lift is strongest for **mobile** (+42%) and **new users** (+48%) — the two highest-value growth segments.

---

## 6. Business Impact

### Revenue Projection

Assumptions:
- Monthly checkout initiations: 8,000
- Average order value: £74.50
- Absolute lift from experiment: +8.33 pp

| Metric | Value |
|--------|-------|
| Extra conversions/month | ~667 |
| Extra revenue/month | £49,656 |
| **Extra revenue/year** | **£595,876** |

### Cost of Implementation

Estimated engineering cost to productionise: £12,000 (3 sprints, 1 engineer).

**ROI: 49.7× in year 1.**

---

## 7. Risks & Limitations

| Risk | Mitigation |
|------|-----------|
| Novelty effect | 90-day experiment duration reduces novelty bias |
| Sample ratio mismatch | Verified: 1,599 vs 1,532 (within 5%) |
| Seasonal confounds | Experiment ran Oct–Dec; Christmas traffic may inflate baseline |
| Interaction effects | Experiment only tested one change at a time |

**Key limitation:** The experiment simulated conversion from checkout_start, not from all traffic entry points. A full funnel test is recommended as a follow-up.

---

## 8. Recommendations

### Immediate (0–2 weeks)
✅ **Roll out new checkout UI to 100% of users**

### Short-term (1–2 months)
- A/B test express checkout (1-click buy) for returning users
- Investigate "saved payment method" prompt — potential 5–8% additional lift

### Long-term (3–6 months)
- Personalised checkout (pre-fill address, preferred payment) based on RFM segment
- Experiment with buy-now-pay-later (BNPL) option for high-value orders

---

## 9. Conclusion

The checkout redesign experiment provides overwhelming statistical evidence that the new UI materially improves purchase conversion. Both frequentist (p < 0.0001) and Bayesian (P = 100%) analyses agree.

**The new checkout UI should be rolled out immediately.** Projected annual revenue uplift of £595,876 makes this one of the highest ROI product changes available to the team.

---

*Analysis conducted by: Priya | Tools: Python (SciPy, Pandas), SQLite, Streamlit*  
*Dataset: Simulated 6-month e-commerce data (3,000 users, 2,500 orders)*
