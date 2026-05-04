"""
E-Commerce Data Generator v2
Generates realistic synthetic data with ~2,000+ orders over 180 days.
"""
import random, sqlite3, uuid
from datetime import datetime, timedelta
from pathlib import Path
import numpy as np
import pandas as pd

random.seed(42); np.random.seed(42)

N_USERS    = 3_000
N_ORDERS   = 2_500   # target order volume
N_DAYS     = 180
START_DATE = datetime(2025, 11, 1)
END_DATE   = START_DATE + timedelta(days=N_DAYS)

PRODUCT_NAMES = {
    "Electronics":    ["Wireless Headphones","Bluetooth Speaker","Smart Watch","USB-C Hub","Laptop Stand"],
    "Clothing":       ["Slim-Fit Jeans","Cotton T-Shirt","Puffer Jacket","Running Shorts","Wool Sweater"],
    "Home & Kitchen": ["Air Fryer","Coffee Maker","Knife Set","Blender","Instant Pot"],
    "Books":          ["Python for Data Analysis","Atomic Habits","The Lean Startup","Deep Work","Zero to One"],
    "Sports":         ["Yoga Mat","Resistance Bands","Foam Roller","Jump Rope","Pull-Up Bar"],
    "Beauty":         ["Face Serum","Moisturiser","Eye Cream","Lip Balm","Sunscreen SPF50"],
}
CHANNELS  = ["organic","paid_search","social_media","email","referral","direct"]
DEVICES   = ["mobile","desktop","tablet"]
COUNTRIES = ["UK"]*60 + ["US"]*20 + ["DE"]*8 + ["FR"]*6 + ["CA"]*6
DATA_DIR  = Path(__file__).parent
DB_PATH   = DATA_DIR / "ecommerce.db"

def rand_date(start, end):
    delta = end - start
    return start + timedelta(seconds=random.randint(0, int(delta.total_seconds())))

def generate_users():
    print(f"  Generating {N_USERS:,} users …")
    rows = []
    for _ in range(N_USERS):
        uid = str(uuid.uuid4())
        sd  = rand_date(START_DATE, END_DATE - timedelta(days=7))
        rows.append({"user_id": uid, "email": f"user_{uid[:8]}@example.com",
                     "country": random.choice(COUNTRIES),
                     "acquisition_channel": random.choice(CHANNELS),
                     "device": random.choice(DEVICES),
                     "is_premium": int(random.random() < 0.12),
                     "age_group": random.choice(["18-24","25-34","35-44","45-54","55+"]),
                     "signup_date": sd.strftime("%Y-%m-%d %H:%M:%S"),
                     "created_at":  sd.strftime("%Y-%m-%d %H:%M:%S")})
    return pd.DataFrame(rows)

def generate_products():
    rows = []
    for cat, names in PRODUCT_NAMES.items():
        for name in names:
            price = round(random.uniform(8, 280), 2)
            rows.append({"product_id": str(uuid.uuid4()), "name": name, "category": cat,
                         "price_gbp": price, "cost_gbp": round(price * random.uniform(0.3, 0.55), 2),
                         "is_active": 1})
    return pd.DataFrame(rows)

def seasonal_weight(dt):
    """Higher demand Nov–Jan (Christmas) and lower in summer."""
    doy = dt.timetuple().tm_yday
    return 1 + 0.4 * np.cos(2 * np.pi * (doy - 355) / 365)

def generate_orders_payments(users, products):
    print(f"  Generating {N_ORDERS:,} orders …")
    user_ids    = users["user_id"].tolist()
    prod_ids    = products["product_id"].tolist()
    prod_prices = products.set_index("product_id")["price_gbp"]
    prod_costs  = products.set_index("product_id")["cost_gbp"]

    # Build date weights for seasonal distribution
    all_dates   = [START_DATE + timedelta(days=i) for i in range(N_DAYS)]
    weights     = [seasonal_weight(d) * (1.35 if d.weekday() >= 5 else 1.0) for d in all_dates]
    weights     = np.array(weights) / sum(weights)

    orders, payments = [], []
    # Each user may have purchased multiple times; sample with replacement
    for _ in range(N_ORDERS):
        uid    = random.choice(user_ids)
        pid    = random.choice(prod_ids)
        dt     = np.random.choice(all_dates, p=weights)
        dt_obj = datetime(dt.year, dt.month, dt.day,
                          random.randint(7, 22), random.randint(0, 59))
        qty       = random.randint(1, 3)
        price     = prod_prices[pid]
        subtotal  = round(price * qty, 2)
        disc_rate = random.choices([0,0,0,0.05,0.10,0.15], weights=[50,20,10,10,6,4])[0]
        discount  = round(subtotal * disc_rate, 2)
        total     = round(subtotal - discount, 2)
        status    = random.choices(["completed","returned","cancelled"], weights=[88,8,4])[0]
        oid       = str(uuid.uuid4())
        ts        = dt_obj.strftime("%Y-%m-%d %H:%M:%S")
        orders.append({"order_id": oid, "user_id": uid, "product_id": pid,
                       "session_id": str(uuid.uuid4()), "quantity": qty,
                       "unit_price_gbp": price, "subtotal_gbp": subtotal,
                       "discount_gbp": discount, "total_gbp": total,
                       "status": status, "created_at": ts})
        payments.append({"payment_id": str(uuid.uuid4()), "order_id": oid,
                         "amount_gbp": total,
                         "method": random.choices(["card","paypal","apple_pay","bank_transfer"],
                                                   weights=[55,25,15,5])[0],
                         "status": "succeeded", "created_at": ts})

    return pd.DataFrame(orders), pd.DataFrame(payments)

def generate_events(users, products, orders):
    """Build events including a realistic funnel leading up to each purchase."""
    print("  Generating events …")
    prod_ids = products["product_id"].tolist()
    rows = []

    # 1. Organic sessions (browse-only) — ~5 per user on average
    for _, user in users.iterrows():
        signup = datetime.strptime(user["signup_date"], "%Y-%m-%d %H:%M:%S")
        for _ in range(max(1, int(np.random.poisson(4)))):
            sid = str(uuid.uuid4())
            t   = rand_date(signup + timedelta(hours=1), END_DATE)
            rows.append({"event_id": str(uuid.uuid4()), "user_id": user["user_id"],
                         "session_id": sid, "event_type": "page_view",
                         "product_id": None, "page": random.choice(["/","/products","/deals"]),
                         "device": user["device"], "country": user["country"],
                         "created_at": t.strftime("%Y-%m-%d %H:%M:%S")})
            if random.random() < 0.6:
                t += timedelta(seconds=random.randint(10, 120))
                rows.append({"event_id": str(uuid.uuid4()), "user_id": user["user_id"],
                             "session_id": sid, "event_type": "product_view",
                             "product_id": random.choice(prod_ids), "page": "/product",
                             "device": user["device"], "country": user["country"],
                             "created_at": t.strftime("%Y-%m-%d %H:%M:%S")})

    # 2. Purchase funnel events from actual orders
    users_map = users.set_index("user_id")[["device","country"]].to_dict("index")
    for _, order in orders.iterrows():
        sid = order["session_id"]
        uid = order["user_id"]
        pid = order["product_id"]
        base_t = datetime.strptime(order["created_at"], "%Y-%m-%d %H:%M:%S")
        u_info  = users_map.get(uid, {"device": "mobile", "country": "UK"})

        for etype, delta in [("page_view",-600), ("product_view",-480),
                              ("add_to_cart",-240), ("checkout_start",-60),
                              ("purchase",0)]:
            rows.append({"event_id": str(uuid.uuid4()), "user_id": uid,
                         "session_id": sid, "event_type": etype,
                         "product_id": pid if etype != "page_view" else None,
                         "page": "/" if etype == "page_view" else f"/product/{pid[:8]}",
                         "device": u_info["device"], "country": u_info["country"],
                         "created_at": (base_t + timedelta(seconds=delta)).strftime("%Y-%m-%d %H:%M:%S")})

    df = pd.DataFrame(rows)
    print(f"    → {len(df):,} events")
    return df

def generate_ab_experiment(users, orders):
    print("  Generating A/B experiment …")
    cutoff  = (END_DATE - timedelta(days=90)).strftime("%Y-%m-%d")
    eligible = users[users["signup_date"] >= cutoff]["user_id"].tolist()
    random.shuffle(eligible)
    mid = len(eligible) // 2
    control, treatment = eligible[:mid], eligible[mid:]

    # Simulate checkout_starts from order sessions
    rows = []
    for uid in control + treatment:
        variant  = "control" if uid in control else "treatment"
        base_cvr = 0.28 if variant == "control" else 0.332  # +4.2% relative lift
        n_visits = max(1, int(np.random.poisson(2)))
        for _ in range(n_visits):
            rows.append({"experiment_user_id": str(uuid.uuid4()), "user_id": uid,
                         "variant": variant, "session_id": str(uuid.uuid4()),
                         "converted": int(random.random() < base_cvr),
                         "created_at": rand_date(
                             END_DATE - timedelta(days=90), END_DATE
                         ).strftime("%Y-%m-%d %H:%M:%S")})
    return pd.DataFrame(rows)

def save_all(users, products, events, orders, payments, ab_exp):
    csv_dir = DATA_DIR / "csv"
    csv_dir.mkdir(exist_ok=True)
    for df, name in [(users,"users"),(products,"products"),(events,"events"),
                     (orders,"orders"),(payments,"payments"),(ab_exp,"ab_experiment")]:
        df.to_csv(csv_dir / f"{name}.csv", index=False)
    conn = sqlite3.connect(DB_PATH)
    for df, name in [(users,"users"),(products,"products"),(events,"events"),
                     (orders,"orders"),(payments,"payments"),(ab_exp,"ab_experiment")]:
        df.to_sql(name, conn, if_exists="replace", index=False)
    conn.close()
    print(f"  ✅  DB: {DB_PATH}")

if __name__ == "__main__":
    print("🚀 Generating e-commerce dataset …\n")
    users    = generate_users()
    products = generate_products()
    orders, payments = generate_orders_payments(users, products)
    events   = generate_events(users, products, orders)
    ab_exp   = generate_ab_experiment(users, orders)
    save_all(users, products, events, orders, payments, ab_exp)
    print(f"\n📊 Summary:")
    for df, name in [(users,"Users"),(products,"Products"),(events,"Events"),
                     (orders,"Orders"),(payments,"Payments"),(ab_exp,"AB rows")]:
        print(f"   {name:<12} {len(df):>7,}")
