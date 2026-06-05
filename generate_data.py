"""
generate_data.py
────────────────
Generates the full Purplle beauty market dataset:
  - 4,500+ products across 12 categories
  - 8,000 customers with acquisition metadata
  - 47,000+ transactions over 33 months (Jan 2022 – Sep 2024)

Outputs
  data/purplle.db          — SQLite database
  data/dashboard_data.json — Pre-computed analytics for dashboard

Run:  python generate_data.py
"""

import pandas as pd
import numpy as np
import sqlite3
import json
from datetime import datetime, timedelta
import random
import os

random.seed(42)
np.random.seed(42)

os.makedirs("data", exist_ok=True)

# ── CONFIG ────────────────────────────────────────────────────────────────────

CATEGORIES = [
    "Skincare", "Haircare", "Makeup", "Fragrance", "Bath & Body",
    "Nail Care", "Men's Grooming", "Wellness", "Tools & Accessories",
    "Lip Care", "Eye Care", "Sun Care"
]

BRANDS = {
    "Skincare":           ["Minimalist", "Dot & Key", "Plum", "Mamaearth", "WOW", "Lotus", "Lakme", "Neutrogena"],
    "Haircare":           ["Mamaearth", "WOW", "Biotique", "Khadi", "Pantene", "Head & Shoulders", "L'Oreal", "Indulekha"],
    "Makeup":             ["Lakme", "Maybelline", "NYX", "Swiss Beauty", "Faces Canada", "Colorbar", "Sugar", "Nykaa"],
    "Fragrance":          ["Fogg", "Engage", "Wild Stone", "Park Avenue", "Skinn", "Ajmal", "Al Haramain", "Davidoff"],
    "Bath & Body":        ["Dove", "Nivea", "Himalaya", "Fiama", "Biotique", "Forest Essentials", "WOW", "Khadi"],
    "Nail Care":          ["OPI", "Revlon", "Colorbar", "Elle18", "Faces Canada", "Nykaa", "Sugar", "Swiss Beauty"],
    "Men's Grooming":     ["Beardo", "Ustraa", "The Man Company", "Park Avenue", "Gillette", "Nivea Men", "Bombay Shaving", "Ustraa"],
    "Wellness":           ["Himalaya", "Patanjali", "Organic India", "WOW", "Kapiva", "Oziva", "Healthkart", "Vedix"],
    "Tools & Accessories":["Vega", "Havells", "Philips", "Syska", "Braun", "Panasonic", "Conair", "Wahl"],
    "Lip Care":           ["Maybelline", "Lakme", "NYX", "Swiss Beauty", "Sugar", "Colorbar", "Plum", "Nivea"],
    "Eye Care":           ["Maybelline", "Lakme", "L'Oreal", "NYX", "Faces Canada", "Colorbar", "Sugar", "Revlon"],
    "Sun Care":           ["Lotus", "Neutrogena", "Lakme", "WOW", "Minimalist", "Re'equil", "Dot & Key", "Mamaearth"]
}

PRICE_BANDS = {
    "Skincare": (149, 2499),    "Haircare": (99, 1499),
    "Makeup": (199, 1999),      "Fragrance": (299, 3999),
    "Bath & Body": (99, 999),   "Nail Care": (99, 799),
    "Men's Grooming": (199, 1499), "Wellness": (249, 1999),
    "Tools & Accessories": (399, 4999), "Lip Care": (99, 999),
    "Eye Care": (199, 1499),    "Sun Care": (149, 1299)
}

RATING_SKEW = {
    "Skincare": 3.9, "Haircare": 4.1, "Makeup": 3.8, "Fragrance": 4.3,
    "Bath & Body": 4.2, "Nail Care": 3.7, "Men's Grooming": 4.0,
    "Wellness": 3.6, "Tools & Accessories": 3.8, "Lip Care": 4.1,
    "Eye Care": 3.9, "Sun Care": 4.0
}

CITIES = ["Mumbai", "Delhi", "Bangalore", "Hyderabad", "Chennai",
          "Pune", "Kolkata", "Ahmedabad", "Jaipur", "Surat", "Lucknow", "Kochi"]

CITY_TIERS = {c: (1 if c in ["Mumbai", "Delhi", "Bangalore"]
               else (2 if c in ["Hyderabad", "Chennai", "Pune", "Kolkata"] else 3))
              for c in CITIES}


def seasonal_mult(d):
    m = d.month
    if m in [10, 11]: return 1.6
    if m in [12, 1]:  return 1.4
    if m in [2, 3]:   return 1.2
    if m in [6, 7, 8]: return 0.85
    return 1.0


# ── PRODUCTS ──────────────────────────────────────────────────────────────────

print("Generating products...")
products = []
for cat in CATEGORIES:
    lo, hi = PRICE_BANDS[cat]
    brands = BRANDS[cat]
    n = random.randint(280, 520)
    for i in range(n):
        brand = random.choice(brands)
        price = round(np.random.lognormal(np.log((lo + hi) / 2), 0.4), -1)
        price = float(max(lo, min(hi, price)))
        rating = round(float(np.clip(np.random.normal(RATING_SKEW[cat], 0.5), 1.0, 5.0)), 1)
        review_count = int(np.random.lognormal(4.5, 1.2))
        discount_pct = int(np.random.choice(
            [0, 5, 10, 15, 20, 25, 30, 40, 50],
            p=[0.15, 0.10, 0.15, 0.15, 0.15, 0.10, 0.10, 0.07, 0.03]))
        mrp = round(price / (1 - discount_pct / 100) if discount_pct > 0 else price, -1)
        suffix = ''.join(random.choices('ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789', k=4))
        products.append({
            "product_id":    f"PRD{len(products)+1:05d}",
            "product_name":  f"{brand} {cat} {suffix}",
            "category":      cat,
            "brand":         brand,
            "selling_price": price,
            "mrp":           mrp,
            "discount_pct":  discount_pct,
            "rating":        rating,
            "review_count":  review_count,
            "is_exclusive":  int(random.random() < 0.12),
            "in_stock":      int(random.random() < 0.88)
        })

products_df = pd.DataFrame(products)
print(f"  {len(products_df):,} products created")

# ── CUSTOMERS ─────────────────────────────────────────────────────────────────

print("Generating customers...")
customers = []
for i in range(8000):
    city = random.choice(CITIES)
    age  = int(np.clip(np.random.normal(28, 7), 18, 55))
    gender = str(np.random.choice(["F", "M", "O"], p=[0.62, 0.35, 0.03]))
    signup = datetime(2022, 1, 1) + timedelta(days=random.randint(0, 850))
    customers.append({
        "customer_id":          f"CST{i+1:05d}",
        "city":                 city,
        "tier":                 CITY_TIERS[city],
        "age":                  age,
        "gender":               gender,
        "signup_date":          signup.strftime("%Y-%m-%d"),
        "acquisition_channel":  str(np.random.choice(
            ["Organic", "Google Ads", "Instagram", "Influencer", "Referral", "Email"],
            p=[0.22, 0.28, 0.20, 0.12, 0.10, 0.08]))
    })

customers_df = pd.DataFrame(customers)
print(f"  {len(customers_df):,} customers created")

# ── TRANSACTIONS ──────────────────────────────────────────────────────────────

print("Generating transactions...")
start_date = datetime(2022, 1, 1)
end_date   = datetime(2024, 9, 30)
days_range = (end_date - start_date).days

cust_ids = customers_df["customer_id"].tolist()
prod_records = products_df.to_dict(orient="records")

transactions = []
tid = 1
for _ in range(52000):
    cust = random.choice(cust_ids)
    prod = random.choice(prod_records)
    tx_date = start_date + timedelta(days=random.randint(0, days_range))
    if random.random() > seasonal_mult(tx_date) * 0.9:
        continue
    qty = int(np.random.choice([1, 2, 3, 4, 5], p=[0.60, 0.22, 0.10, 0.05, 0.03]))
    transactions.append({
        "transaction_id":   f"TXN{tid:07d}",
        "customer_id":      cust,
        "product_id":       prod["product_id"],
        "category":         prod["category"],
        "brand":            prod["brand"],
        "quantity":         qty,
        "unit_price":       prod["selling_price"],
        "total_amount":     round(prod["selling_price"] * qty, 2),
        "transaction_date": tx_date.strftime("%Y-%m-%d"),
        "year":             tx_date.year,
        "month":            tx_date.month,
        "quarter":          (tx_date.month - 1) // 3 + 1,
        "payment_method":   str(np.random.choice(
            ["UPI", "Card", "NetBanking", "COD", "Wallet"],
            p=[0.38, 0.28, 0.12, 0.14, 0.08]))
    })
    tid += 1

transactions_df = pd.DataFrame(transactions)
print(f"  {len(transactions_df):,} transactions created")

# ── DATABASE ──────────────────────────────────────────────────────────────────

print("\nWriting SQLite database...")
conn = sqlite3.connect("data/purplle.db")
products_df.to_sql("products", conn, if_exists="replace", index=False)
customers_df.to_sql("customers", conn, if_exists="replace", index=False)
transactions_df.to_sql("transactions", conn, if_exists="replace", index=False)

conn.execute("CREATE INDEX IF NOT EXISTS idx_txn_customer ON transactions(customer_id)")
conn.execute("CREATE INDEX IF NOT EXISTS idx_txn_product  ON transactions(product_id)")
conn.execute("CREATE INDEX IF NOT EXISTS idx_txn_date     ON transactions(transaction_date)")
conn.execute("CREATE INDEX IF NOT EXISTS idx_txn_category ON transactions(category)")
conn.commit()

# ── ANALYTICS QUERIES ─────────────────────────────────────────────────────────

print("Running analytics queries...")

cat_rev = pd.read_sql("""
    SELECT category,
           COUNT(DISTINCT transaction_id) AS orders,
           SUM(total_amount)              AS revenue,
           AVG(unit_price)               AS avg_price,
           AVG(total_amount)             AS aov,
           COUNT(DISTINCT customer_id)   AS unique_buyers
    FROM transactions
    GROUP BY category ORDER BY revenue DESC
""", conn)

monthly = pd.read_sql("""
    SELECT year, month,
           SUM(total_amount)               AS revenue,
           COUNT(DISTINCT transaction_id)  AS orders
    FROM transactions
    GROUP BY year, month ORDER BY year, month
""", conn)

risk_skus = pd.read_sql("""
    SELECT p.product_name, p.category, p.brand,
           p.rating, p.review_count,
           SUM(t.total_amount)          AS revenue,
           COUNT(t.transaction_id)      AS orders
    FROM transactions t
    JOIN products p ON t.product_id = p.product_id
    WHERE p.rating < 3.5
    GROUP BY p.product_id
    HAVING orders > 15
    ORDER BY revenue DESC LIMIT 10
""", conn)

rfm = pd.read_sql("""
    WITH latest AS (SELECT MAX(transaction_date) AS max_date FROM transactions),
    rfm_raw AS (
        SELECT customer_id,
               CAST(julianday((SELECT max_date FROM latest))
                    - julianday(MAX(transaction_date)) AS INT) AS recency,
               COUNT(DISTINCT transaction_id) AS frequency,
               SUM(total_amount)              AS monetary
        FROM transactions GROUP BY customer_id
    )
    SELECT CASE WHEN recency <= 60  THEN 'Active'
                WHEN recency <= 180 THEN 'At Risk'
                ELSE 'Lapsed' END AS segment,
           COUNT(*)                AS customers,
           ROUND(AVG(frequency),1) AS avg_orders,
           ROUND(AVG(monetary),0)  AS avg_clv
    FROM rfm_raw GROUP BY segment
""", conn)

brand_rev = pd.read_sql("""
    SELECT t.brand, t.category,
           SUM(t.total_amount)          AS revenue,
           COUNT(DISTINCT t.customer_id) AS buyers
    FROM transactions t
    GROUP BY t.brand, t.category
    ORDER BY revenue DESC LIMIT 15
""", conn)

seasonal = pd.read_sql("""
    SELECT month,
           SUM(total_amount)               AS revenue,
           COUNT(DISTINCT transaction_id)  AS orders
    FROM transactions GROUP BY month ORDER BY month
""", conn)

price_perf = pd.read_sql("""
    SELECT p.category,
           CASE WHEN p.selling_price < 300  THEN 'Budget'
                WHEN p.selling_price < 800  THEN 'Mid'
                WHEN p.selling_price < 1500 THEN 'Premium'
                ELSE 'Luxury' END AS band,
           COUNT(DISTINCT t.transaction_id) AS orders,
           SUM(t.total_amount)              AS revenue
    FROM transactions t
    JOIN products p ON t.product_id = p.product_id
    GROUP BY p.category, band ORDER BY revenue DESC
""", conn)

conn.close()

# ── EXPORT JSON ───────────────────────────────────────────────────────────────

data = {
    "cat_rev":    cat_rev.to_dict(orient="records"),
    "monthly":    monthly.to_dict(orient="records"),
    "risk_skus":  risk_skus.to_dict(orient="records"),
    "rfm":        rfm.to_dict(orient="records"),
    "brand_rev":  brand_rev.to_dict(orient="records"),
    "seasonal":   seasonal.to_dict(orient="records"),
    "price_perf": price_perf.to_dict(orient="records"),
    "summary": {
        "total_revenue":   round(float(transactions_df["total_amount"].sum()), 0),
        "total_orders":    len(transactions_df),
        "total_customers": int(transactions_df["customer_id"].nunique()),
        "total_skus":      int(products_df["in_stock"].sum()),
        "avg_order_value": round(float(transactions_df["total_amount"].mean()), 2)
    }
}

with open("data/dashboard_data.json", "w") as f:
    json.dump(data, f, indent=2)

print("\n✓ data/purplle.db")
print("✓ data/dashboard_data.json")
print(f"\nSummary: ₹{data['summary']['total_revenue']/10000000:.2f} Cr revenue "
      f"| {data['summary']['total_orders']:,} orders "
      f"| {data['summary']['total_customers']:,} customers")
print("\nDone. Run generate_report.py next.")
