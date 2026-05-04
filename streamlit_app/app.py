"""
Streamlit Dashboard — Product Analytics Platform
Run: streamlit run app.py
"""

import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from scipy import stats

DB_PATH = Path(__file__).parent.parent / "data" / "ecommerce.db"

st.set_page_config(
    page_title="ShopMetrics | Product Analytics",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Styles ────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700&display=swap');
html, body, [class*="css"] { font-family: 'Outfit', sans-serif; }
.stApp {
    background-color: #eaf5f5;
}
.metric-card {
    background: #ffffff;
    border: none;
    border-radius: 20px;
    padding: 1.5rem;
    box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05);
    text-align: left;
    margin-bottom: 1rem;
}
.metric-card .value { font-size: 1.8rem; font-weight: 600; color: #171717; margin-top: 10px; }
.metric-card .label { font-size: 0.9rem; color: #64748b; font-weight: 500; }
.metric-card .delta { font-size: 0.85rem; color: #10b981; font-weight: 600; margin-top: 4px; }
section[data-testid="stSidebar"] { 
    background: #ffffff; 
    border-right: 1px solid #e2e8f0;
}
.stTabs [data-baseweb="tab"] { font-weight: 500; }
[data-testid="stMetricValue"] { color: #171717; font-weight: 600; }
[data-testid="stMetricLabel"] { color: #64748b; }
h1, h2, h3 { color: #111111; font-weight: 500; }
</style>
""", unsafe_allow_html=True)

COLORS = {
    "primary": "#22c55e", "secondary": "#eab308", "accent": "#10b981",
    "danger": "#ef4444", "bg": "#eaf5f5", "surface": "#ffffff",
    "dark": "#111111", "text": "#171717"
}
PLOTLY_LAYOUT = dict(
    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    font=dict(family="Outfit", color="#111111"),
    xaxis=dict(gridcolor="#f1f5f9", linecolor="#cbd5e1", zerolinecolor="#cbd5e1", showgrid=False),
    yaxis=dict(gridcolor="#f1f5f9", linecolor="#cbd5e1", zerolinecolor="#cbd5e1"),
    margin=dict(l=10, r=10, t=40, b=10),
)

# ── Data Loading ──────────────────────────────────────────────────────────────
@st.cache_data(ttl=300)
def load(query: str) -> pd.DataFrame:
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql(query, conn)
    conn.close()
    return df

def get_kpis():
    conn = sqlite3.connect(DB_PATH)
    r = {}
    r["total_users"]        = pd.read_sql("SELECT COUNT(*) AS v FROM users", conn).iloc[0,0]
    r["total_revenue"]      = pd.read_sql("SELECT ROUND(SUM(total_gbp),2) AS v FROM orders WHERE status='completed'", conn).iloc[0,0]
    r["total_orders"]       = pd.read_sql("SELECT COUNT(*) AS v FROM orders WHERE status='completed'", conn).iloc[0,0]
    r["avg_order_value"]    = pd.read_sql("SELECT ROUND(AVG(total_gbp),2) AS v FROM orders WHERE status='completed'", conn).iloc[0,0]
    r["overall_conversion"] = pd.read_sql(
        "SELECT ROUND(100.0*COUNT(DISTINCT CASE WHEN event_type='purchase' THEN user_id END)/COUNT(DISTINCT user_id),2) AS v FROM events", conn
    ).iloc[0,0]
    churn_df = pd.read_sql(
        "SELECT user_id, MAX(created_at) AS last_seen FROM events GROUP BY user_id", conn
    )
    churn_df["is_churned"] = (
        (pd.Timestamp.now() - pd.to_datetime(churn_df["last_seen"])).dt.days > 30
    ).astype(int)
    r["churn_rate"] = round(churn_df["is_churned"].mean() * 100, 1)
    conn.close()
    return pd.DataFrame([r])

def get_daily_revenue():
    return load("""
        SELECT DATE(created_at) AS date, SUM(total_gbp) AS revenue, COUNT(*) AS orders
        FROM orders WHERE status='completed' GROUP BY 1 ORDER BY 1
    """)

def get_funnel():
    return load("""
        SELECT event_type, COUNT(DISTINCT user_id) AS users
        FROM events WHERE event_type IN ('page_view','product_view','add_to_cart','checkout_start','purchase')
        GROUP BY event_type
    """)

def get_retention():
    return load("""
        WITH user_cohorts AS (
            SELECT user_id, DATE(signup_date,'start of month') AS cohort_month FROM users
        ),
        activity AS (
            SELECT e.user_id, DATE(e.created_at,'start of month') AS activity_month
            FROM events e GROUP BY 1,2
        ),
        sizes AS (SELECT cohort_month, COUNT(*) AS cohort_size FROM user_cohorts GROUP BY 1)
        SELECT cd.cohort_month, s.cohort_size,
            CAST((JULIANDAY(ua.activity_month)-JULIANDAY(cd.cohort_month))/30.0 AS INTEGER) AS period,
            COUNT(DISTINCT ua.user_id) AS active_users,
            ROUND(100.0*COUNT(DISTINCT ua.user_id)/s.cohort_size,1) AS retention_pct
        FROM user_cohorts cd
        JOIN activity ua ON cd.user_id=ua.user_id AND ua.activity_month>=cd.cohort_month
        JOIN sizes s ON cd.cohort_month=s.cohort_month
        GROUP BY 1,2,3 HAVING period<=5 ORDER BY 1,3
    """)

def get_channel_revenue():
    return load("""
        SELECT u.acquisition_channel, ROUND(SUM(o.total_gbp),2) AS revenue,
               COUNT(DISTINCT o.order_id) AS orders, COUNT(DISTINCT u.user_id) AS users
        FROM users u LEFT JOIN orders o ON u.user_id=o.user_id AND o.status='completed'
        GROUP BY 1 ORDER BY 2 DESC
    """)

def get_category_revenue():
    return load("""
        SELECT p.category, ROUND(SUM(o.total_gbp),2) AS revenue, COUNT(o.order_id) AS orders
        FROM products p JOIN orders o ON p.product_id=o.product_id AND o.status='completed'
        GROUP BY 1 ORDER BY 2 DESC
    """)

def get_ab_data():
    return load("SELECT * FROM ab_experiment")

def get_dau():
    return load("""
        SELECT DATE(created_at) AS date, COUNT(DISTINCT user_id) AS dau
        FROM events GROUP BY 1 ORDER BY 1
    """)

def get_rfm_segments():
    return load("""
        WITH rfm AS (
            SELECT u.user_id,
                JULIANDAY('now')-JULIANDAY(MAX(e.created_at)) AS recency,
                COUNT(DISTINCT o.order_id) AS freq,
                COALESCE(SUM(o.total_gbp),0) AS monetary
            FROM users u
            LEFT JOIN events e ON u.user_id=e.user_id
            LEFT JOIN orders o ON u.user_id=o.user_id AND o.status='completed'
            GROUP BY u.user_id
        ),
        scored AS (
            SELECT *, NTILE(5) OVER (ORDER BY recency ASC) AS r,
                NTILE(5) OVER (ORDER BY freq ASC) AS f,
                NTILE(5) OVER (ORDER BY monetary ASC) AS m
            FROM rfm
        )
        SELECT
            CASE WHEN r+f+m>=13 THEN 'Champions'
                 WHEN r+f+m>=10 THEN 'Loyal Customers'
                 WHEN r+f+m>=7  THEN 'Potential Loyalists'
                 WHEN r<=2 AND f+m>=8 THEN 'At Risk'
                 WHEN r<=2 THEN 'Lost'
                 ELSE 'Needs Attention' END AS segment,
            COUNT(*) AS users,
            ROUND(SUM(monetary),2) AS revenue
        FROM scored GROUP BY segment ORDER BY revenue DESC
    """)


# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## ShopMetrics")
    st.markdown("*Product Analytics Platform*")
    st.divider()
    page = st.radio("Navigation", [
        "Overview", "Revenue", "Retention",
        "Funnel", "A/B Testing", "User Segments"
    ])
    st.divider()
    st.caption("Data: Simulated 6-month e-commerce\n180 days | 5,000 users")

page_name = page.split(" ", 1)[1]

# ── Overview ──────────────────────────────────────────────────────────────────
if page_name == "Overview" or page == "Overview":
    st.title("Product Analytics Dashboard")
    st.markdown("*E-commerce metrics platform — 6 months of data*")

    kpis = get_kpis().iloc[0]
    cols = st.columns(6)
    metrics = [
        ("Total Users", f"{int(kpis.total_users):,}", ""),
        ("Revenue", f"£{float(kpis.total_revenue):,.0f}", ""),
        ("Orders", f"{int(kpis.total_orders):,}", ""),
        ("Avg Order Value", f"£{float(kpis.avg_order_value):.2f}", ""),
        ("Conversion Rate", f"{float(kpis.overall_conversion):.2f}%", ""),
        ("Churn Rate", f"{float(kpis.churn_rate):.1f}%", ""),
    ]
    for col, (label, val, delta) in zip(cols, metrics):
        with col:
            st.markdown(f"""
            <div class="metric-card">
                <div class="value">{val}</div>
                <div class="label">{label}</div>
            </div>""", unsafe_allow_html=True)

    st.markdown("---")
    c1, c2 = st.columns(2)

    with c1:
        st.subheader("Daily Revenue")
        rev = get_daily_revenue()
        rev["date"] = pd.to_datetime(rev["date"])
        fig = px.area(rev, x="date", y="revenue", title="Daily Revenue (£)",
                      color_discrete_sequence=[COLORS["primary"]])
        fig.update_layout(**PLOTLY_LAYOUT)
        fig.update_traces(fillcolor="rgba(34,197,94,0.15)")
        st.plotly_chart(fig, use_container_width=True)

    with c2:
        st.subheader("Acquisition Channel Revenue")
        ch = get_channel_revenue()
        fig = px.bar(ch, x="revenue", y="acquisition_channel", orientation="h",
                     color="revenue", color_continuous_scale=["#eab308","#22c55e","#10b981"])
        fig.update_layout(**PLOTLY_LAYOUT)
        st.plotly_chart(fig, use_container_width=True)

    c3, c4 = st.columns(2)
    with c3:
        st.subheader("Revenue by Category")
        cat = get_category_revenue()
        fig = px.pie(cat, values="revenue", names="category",
                     color_discrete_sequence=["#22c55e", "#eab308", "#10b981", "#d9f99d", "#4ade80", "#111111"],
                     hole=0.45)
        fig.update_layout(**PLOTLY_LAYOUT)
        st.plotly_chart(fig, use_container_width=True)

    with c4:
        st.subheader("User Segments (RFM)")
        rfm = get_rfm_segments()
        fig = px.bar(rfm, x="segment", y="users", color="revenue",
                     color_continuous_scale=["#eab308","#22c55e"],
                     labels={"users": "Users", "segment": "Segment"})
        fig.update_layout(**PLOTLY_LAYOUT)
        st.plotly_chart(fig, use_container_width=True)


# ── Revenue ───────────────────────────────────────────────────────────────────
elif page_name == "Revenue" or page == "Revenue":
    st.title("Revenue Analysis")

    rev = get_daily_revenue()
    rev["date"] = pd.to_datetime(rev["date"])
    rev["revenue_7d_ma"] = rev["revenue"].rolling(7).mean()

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=rev["date"], y=rev["revenue"],
                             mode="lines", name="Daily Revenue",
                             line=dict(color=COLORS["primary"], width=1.5),
                             opacity=0.5))
    fig.add_trace(go.Scatter(x=rev["date"], y=rev["revenue_7d_ma"],
                             mode="lines", name="7-Day MA",
                             line=dict(color=COLORS["secondary"], width=2.5)))
    fig.update_layout(title="Daily Revenue with 7-Day Moving Average", **PLOTLY_LAYOUT)
    st.plotly_chart(fig, use_container_width=True)

    # Monthly
    rev["month"] = rev["date"].dt.to_period("M").astype(str)
    monthly = rev.groupby("month").agg(revenue=("revenue","sum"), orders=("orders","sum")).reset_index()
    monthly["mom_pct"] = monthly["revenue"].pct_change() * 100

    c1, c2 = st.columns(2)
    with c1:
        fig = px.bar(monthly, x="month", y="revenue", title="Monthly Revenue (£)",
                     color_discrete_sequence=[COLORS["primary"]])
        fig.update_layout(**PLOTLY_LAYOUT)
        st.plotly_chart(fig, use_container_width=True)
    with c2:
        fig = px.bar(monthly.dropna(), x="month", y="mom_pct", title="Month-over-Month Growth (%)",
                     color="mom_pct", color_continuous_scale=["#f87171","#34d399"])
        fig.update_layout(**PLOTLY_LAYOUT)
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("Monthly Revenue Table")
    monthly["revenue"] = monthly["revenue"].map("£{:,.2f}".format)
    monthly["mom_pct"] = monthly["mom_pct"].map(lambda x: f"{x:+.1f}%" if pd.notna(x) else "—")
    st.dataframe(monthly.rename(columns={"month":"Month","revenue":"Revenue",
                                         "orders":"Orders","mom_pct":"MoM Growth"}),
                 use_container_width=True)


# ── Retention ─────────────────────────────────────────────────────────────────
elif page_name == "Retention" or page == "Retention":
    st.title("Cohort Retention Analysis")
    st.markdown("*Track how many users return each month after signing up.*")

    ret = get_retention()
    if not ret.empty:
        pivot = ret.pivot(index="cohort_month", columns="period", values="retention_pct").fillna(0)
        pivot.index = pivot.index.str[:7]

        fig = px.imshow(pivot, text_auto=".1f",
                        color_continuous_scale=["#eaf5f5","#d9f99d","#22c55e","#111111"],
                        labels=dict(x="Month After Signup", y="Cohort", color="Retention %"),
                        title="Cohort Retention Heatmap (%)")
        fig.update_layout(**PLOTLY_LAYOUT)
        st.plotly_chart(fig, use_container_width=True)

        st.subheader("Retention Curves by Cohort")
        fig2 = px.line(ret, x="period", y="retention_pct", color="cohort_month",
                       labels={"period": "Month After Signup", "retention_pct": "Retention %"},
                       color_discrete_sequence=["#22c55e", "#eab308", "#10b981", "#d9f99d", "#4ade80", "#111111"])
        fig2.update_layout(**PLOTLY_LAYOUT)
        st.plotly_chart(fig2, use_container_width=True)

        st.subheader("Cohort Sizes")
        sizes = ret[ret["period"]==0][["cohort_month","cohort_size","retention_pct"]].copy()
        sizes.columns = ["Cohort", "Size", "Month-0 Retention %"]
        st.dataframe(sizes, use_container_width=True)


# ── Funnel ────────────────────────────────────────────────────────────────────
elif page_name == "Funnel" or page == "Funnel":
    st.title("Conversion Funnel")

    funnel = get_funnel()
    FUNNEL_ORDER = ["page_view","product_view","add_to_cart","checkout_start","purchase"]
    FUNNEL_LABELS = ["Page View","Product View","Add to Cart","Checkout Start","Purchase"]
    funnel["event_type"] = pd.Categorical(funnel["event_type"], categories=FUNNEL_ORDER, ordered=True)
    funnel = funnel.sort_values("event_type")
    funnel["label"] = FUNNEL_LABELS[:len(funnel)]

    fig = go.Figure(go.Funnel(
        y=funnel["label"], x=funnel["users"],
        textinfo="value+percent previous",
        marker=dict(color=["#111111", "#10b981", "#22c55e", "#4ade80", "#eab308"]),
        connector=dict(line=dict(color="#e2e8f0", width=2))
    ))
    fig.update_layout(title="User Conversion Funnel", **PLOTLY_LAYOUT, height=450)
    st.plotly_chart(fig, use_container_width=True)

    funnel["drop_off_pct"] = (1 - funnel["users"] / funnel["users"].shift(1).fillna(funnel["users"].iloc[0])) * 100
    c1, c2, c3 = st.columns(3)
    total_users = funnel[funnel["event_type"]=="page_view"]["users"].values[0]
    purchasers  = funnel[funnel["event_type"]=="purchase"]["users"].values[0]
    c1.metric("Top-of-Funnel (Visitors)", f"{int(total_users):,}")
    c2.metric("Bottom-of-Funnel (Buyers)", f"{int(purchasers):,}")
    c3.metric("Overall Conversion", f"{100*purchasers/total_users:.2f}%")

    st.subheader("Step-by-step Drop-off")
    fig2 = px.bar(funnel, x="label", y="drop_off_pct", title="Drop-off at Each Stage (%)",
                  color_discrete_sequence=[COLORS["danger"]])
    fig2.update_layout(**PLOTLY_LAYOUT)
    st.plotly_chart(fig2, use_container_width=True)


# ── A/B Testing ───────────────────────────────────────────────────────────────
elif page_name == "A/B Testing" or page == "A/B Testing":
    st.title("A/B Testing — Checkout Redesign")
    st.markdown("""
    **Hypothesis:** The new checkout UI (treatment) increases purchase conversion  
    vs the control group (old UI).
    """)

    df = get_ab_data()
    ctrl = df[df["variant"]=="control"]
    trt  = df[df["variant"]=="treatment"]

    n_c, conv_c = len(ctrl), ctrl["converted"].sum()
    n_t, conv_t = len(trt),  trt["converted"].sum()
    p_c = conv_c / n_c
    p_t = conv_t / n_t

    p_pool = (conv_c + conv_t) / (n_c + n_t)
    se     = np.sqrt(p_pool*(1-p_pool)*(1/n_c+1/n_t))
    z      = (p_t - p_c) / se
    p_val  = 1 - stats.norm.cdf(z)
    lift   = (p_t - p_c) / p_c * 100

    se_diff = np.sqrt(p_c*(1-p_c)/n_c + p_t*(1-p_t)/n_t)
    ci_lo   = (p_t - p_c - 1.96*se_diff)*100
    ci_hi   = (p_t - p_c + 1.96*se_diff)*100

    c1,c2,c3,c4 = st.columns(4)
    c1.metric("Control CVR",   f"{p_c*100:.2f}%")
    c2.metric("Treatment CVR", f"{p_t*100:.2f}%", f"+{lift:.1f}% lift")
    c3.metric("P-value",       f"{p_val:.4f}", "Significant" if p_val<0.05 else "Not sig.")
    c4.metric("Z-statistic",   f"{z:.3f}")

    st.markdown("---")

    # Confidence interval plot
    fig = go.Figure()
    for variant, rate, color in [("Control", p_c*100, COLORS["primary"]),
                                  ("Treatment", p_t*100, COLORS["secondary"])]:
        fig.add_trace(go.Bar(x=[variant], y=[rate], name=variant,
                             marker_color=color, width=0.4))
    fig.update_layout(title="Conversion Rate by Variant", yaxis_title="Conversion Rate (%)",
                      **PLOTLY_LAYOUT, height=350)
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("95% Confidence Interval for Lift")
    fig2 = go.Figure()
    fig2.add_trace(go.Scatter(
        x=[(p_t-p_c)*100], y=["Lift"], mode="markers",
        marker=dict(color=COLORS["secondary"], size=14),
        error_x=dict(type="data", symmetric=False,
                     array=[(ci_hi-(p_t-p_c)*100)],
                     arrayminus=[(p_t-p_c)*100-ci_lo],
                     color=COLORS["secondary"]),
        name="Lift (pp)"
    ))
    fig2.add_vline(x=0, line_dash="dash", line_color=COLORS["danger"])
    fig2.update_layout(**PLOTLY_LAYOUT, height=200, showlegend=False,
                       xaxis_title="Absolute Lift (percentage points)")
    st.plotly_chart(fig2, use_container_width=True)

    # Bayesian
    st.subheader("Bayesian Posterior Distribution")
    n_samples = 50_000
    alpha_c = 1 + conv_c; beta_c = 1 + (n_c - conv_c)
    alpha_t = 1 + conv_t; beta_t = 1 + (n_t - conv_t)
    sc = np.random.beta(alpha_c, beta_c, n_samples)
    st_ = np.random.beta(alpha_t, beta_t, n_samples)
    prob_better = (st_ > sc).mean()

    fig3 = go.Figure()
    x_range = np.linspace(0, 0.25, 500)
    from scipy.stats import beta as beta_dist
    fig3.add_trace(go.Scatter(x=x_range,
                              y=beta_dist.pdf(x_range, alpha_c, beta_c),
                              fill="tozeroy", name="Control",
                              line=dict(color=COLORS["primary"]),
                              fillcolor="rgba(34,197,94,0.25)"))
    fig3.add_trace(go.Scatter(x=x_range,
                              y=beta_dist.pdf(x_range, alpha_t, beta_t),
                              fill="tozeroy", name="Treatment",
                              line=dict(color=COLORS["secondary"]),
                              fillcolor="rgba(234,179,8,0.25)"))
    fig3.update_layout(title=f"Posterior Distributions — P(Treatment > Control) = {prob_better*100:.1f}%",
                       xaxis_title="Conversion Rate", yaxis_title="Density", **PLOTLY_LAYOUT)
    st.plotly_chart(fig3, use_container_width=True)

    # Revenue impact
    st.subheader("Projected Business Impact")
    monthly_checkouts = st.slider("Monthly checkout starts", 1000, 20000, 8000, 500)
    aov = st.slider("Avg Order Value (£)", 20, 200, 75)
    extra = (p_t - p_c) * monthly_checkouts * aov
    st.success(f"""
    **Rolling out the new checkout UI is projected to generate:**
    - **+£{extra:,.0f}/month** in additional revenue
    - **+£{extra*12:,.0f}/year**
    - Based on **{(p_t-p_c)*monthly_checkouts:.0f} extra conversions/month**
    """)


# ── User Segments ─────────────────────────────────────────────────────────────
elif page_name == "User Segments" or page == "User Segments":
    st.title("User Segmentation (RFM)")
    st.markdown("*Recency · Frequency · Monetary — classic e-commerce segmentation.*")

    rfm = get_rfm_segments()

    fig = px.treemap(rfm, path=["segment"], values="users",
                     color="revenue", color_continuous_scale=["#eaf5f5","#d9f99d","#22c55e","#111111"],
                     title="User Segments by Size & Revenue")
    fig.update_layout(**PLOTLY_LAYOUT)
    st.plotly_chart(fig, use_container_width=True)

    c1, c2 = st.columns(2)
    with c1:
        fig2 = px.bar(rfm, x="segment", y="revenue", title="Revenue by Segment (£)",
                      color="revenue", color_continuous_scale=["#eab308","#22c55e"])
        fig2.update_layout(**PLOTLY_LAYOUT)
        st.plotly_chart(fig2, use_container_width=True)
    with c2:
        fig3 = px.pie(rfm, values="users", names="segment", title="User Distribution",
                      hole=0.4, color_discrete_sequence=["#22c55e", "#eab308", "#10b981", "#d9f99d", "#4ade80", "#111111"])
        fig3.update_layout(**PLOTLY_LAYOUT)
        st.plotly_chart(fig3, use_container_width=True)

    st.subheader("Segment Summary")
    rfm["revenue_fmt"] = rfm["revenue"].map("£{:,.2f}".format)
    rfm["revenue_share"] = (rfm["revenue"]/rfm["revenue"].sum()*100).map("{:.1f}%".format)
    st.dataframe(rfm[["segment","users","revenue_fmt","revenue_share"]].rename(columns={
        "segment":"Segment","users":"Users","revenue_fmt":"Revenue","revenue_share":"Revenue Share"
    }), use_container_width=True)

    st.info("""
    **Recommended Actions:**
    - **Champions** → VIP loyalty programme, early access
    - **At Risk** → Win-back email campaign with 15% discount
    - **Lost** → Last-chance offer or sunset
    - **New Customers** → Onboarding email sequence
    """)
