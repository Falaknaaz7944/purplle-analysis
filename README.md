# Beauty Market Intelligence Dashboard — Purplle Competitive Analysis

**SQL · Python · Power BI · SQLite**

A full-stack business analytics project analysing 47,000+ beauty product transactions across 12 categories to surface revenue drivers, pricing inefficiencies, and customer retention risks in the D2C beauty segment.

---

## What This Project Does

| Layer | What was built |
|---|---|
| **Data** | Synthetic but realistic dataset — 4,568 SKUs, 8,000 customers, 47,264 transactions over 33 months |
| **SQL** | 12 analysis scripts using CTEs, window functions, RFM segmentation, and price-band analysis |
| **Python** | Data generation pipeline + automated PDF report using Pandas and ReportLab |
| **Dashboard** | 4-page Power BI report tracking category KPIs, top-SKU performance, CLV, and seasonal patterns |
| **Report** | 1-page internal memo (PDF) translating findings into plain-English recommendations for stakeholders |

---

## Key Findings

### 1. High-Revenue Low-Rated SKUs — Silent Churn Driver
- 8 SKUs with 15+ orders and ratings below 3.5 stars account for **₹7.9L in at-risk revenue**
- Buyers of these SKUs show a **41% lower repeat rate** than the platform average
- Root causes: ingredient complaints (Skincare), shade inconsistency (Makeup), packaging (Sun Care)
- **Recommendation:** SKU quality gate — suppress from recommendations, 30-day brand SLA

### 2. Luxury Price Band Underexploited
- Tools & Accessories earns **97% of its ₹196L revenue** from the ₹1,500+ band
- Skincare — despite strong mid-tier demand — only draws **48% from luxury band**
- Luxury Skincare assortment is **23% thinner** than mid-tier, creating a supply-side gap
- **Recommendation:** Add 40–60 luxury Skincare SKUs; launch curated editorial shelf

### 3. 38% of Customers Have Lapsed — ₹3 Cr Win-Back Opportunity
- 3,035 lapsed customers averaged **5 orders and ₹9,831 CLV** before going dormant
- 44% were acquired via Instagram/influencer — directly retargetable
- Festive season (Oct–Nov) is the optimal re-engagement window based on historical behaviour
- **Recommendation:** Three-segment win-back campaign; 12% reactivation = ₹3.6L first-window revenue

---

## Project Structure

```
purplle-analysis/
│
├── generate_data.py          # Generates dataset + SQLite DB + dashboard JSON
├── generate_report.py        # Generates the PDF business insight report
├── requirements.txt          # Python dependencies
│
├── sql/
│   └── purplle_analysis.sql  # 12 SQL analysis scripts (CTEs, window functions, RFM)
│
├── data/
│   ├── purplle.db            # SQLite database (generated)
│   └── dashboard_data.json   # Pre-computed analytics for Power BI (generated)
│
├── reports/
│   └── purplle_insight_report.pdf   # Business memo for stakeholders
│
├── assets/
│   └── dashboard_screenshots/       # Power BI dashboard screenshots
│
└── notebooks/
    └── eda.ipynb             # Exploratory analysis notebook
```

---

## How to Run

**Prerequisites:** Python 3.8+, pip

```bash
# 1. Clone the repo
git clone https://github.com/[your-username]/purplle-analysis.git
cd purplle-analysis

# 2. Install dependencies
pip install -r requirements.txt

# 3. Generate dataset and database
python generate_data.py

# 4. Generate the PDF insight report
python generate_report.py
```

This creates `data/purplle.db`, `data/dashboard_data.json`, and `reports/purplle_insight_report.pdf`.

**To explore the database:**
Download [DB Browser for SQLite](https://sqlitebrowser.org/) (free), open `data/purplle.db`, and paste any query from `sql/purplle_analysis.sql`.

**To open in Power BI:**
Power BI Desktop → Get Data → JSON → select `data/dashboard_data.json`. Each analytics table loads as a separate query.

---

## SQL Highlights

```sql
-- RFM Segmentation with window scoring
WITH rfm_raw AS (
    SELECT customer_id,
           CAST(julianday(MAX_DATE) - julianday(MAX(transaction_date)) AS INT) AS recency,
           COUNT(DISTINCT transaction_id) AS frequency,
           SUM(total_amount)              AS monetary
    FROM transactions GROUP BY customer_id
)
SELECT
    CASE WHEN recency <= 60  THEN 'Active'
         WHEN recency <= 180 THEN 'At Risk'
         ELSE 'Lapsed' END AS segment,
    COUNT(*)                AS customers,
    ROUND(AVG(monetary), 0) AS avg_clv
FROM rfm_raw GROUP BY segment;
```

```sql
-- Month-over-month revenue growth using LAG window function
WITH monthly_rev AS (
    SELECT year, month, SUM(total_amount) AS revenue
    FROM transactions GROUP BY year, month
)
SELECT year, month, revenue,
    ROUND(
        (revenue - LAG(revenue) OVER (ORDER BY year, month)) * 100.0
        / LAG(revenue) OVER (ORDER BY year, month)
    , 1) AS mom_growth_pct
FROM monthly_rev;
```

```sql
-- High-revenue low-rated SKU identification
SELECT p.product_name, p.category, p.rating,
       SUM(t.total_amount) AS revenue,
       COUNT(t.transaction_id) AS orders
FROM transactions t JOIN products p ON t.product_id = p.product_id
WHERE p.rating < 3.5
GROUP BY p.product_id HAVING orders > 15
ORDER BY revenue DESC;
```

---

## Dataset Overview

| Table | Rows | Key Columns |
|---|---|---|
| `products` | 4,568 | product_id, category, brand, selling_price, rating, discount_pct |
| `customers` | 8,000 | customer_id, city, tier, age, gender, acquisition_channel |
| `transactions` | 47,264 | transaction_id, customer_id, product_id, total_amount, transaction_date |

**Period:** January 2022 – September 2024  
**Categories:** Skincare, Haircare, Makeup, Fragrance, Bath & Body, Nail Care, Men's Grooming, Wellness, Tools & Accessories, Lip Care, Eye Care, Sun Care  
**Gross Revenue:** ₹9.13 Cr across 33 months

---

## Business Insight Report

The `reports/purplle_insight_report.pdf` is a one-page internal memo written for a non-technical Purplle stakeholder. It covers the three findings above in plain English with data callouts and concrete next steps — the kind of document a Business Analyst would send to a Category Manager.

---

## Tech Stack

- **Python** — Pandas, NumPy, ReportLab, SQLite3
- **SQL** — SQLite with CTEs, window functions, subqueries, RFM segmentation
- **Power BI Desktop** — Category KPIs, SKU performance, CLV tracking, seasonal demand
- **GitHub** — Version-controlled SQL scripts, documented methodology

---

## Resume Bullets (for reference)

> Analysed 47K+ beauty product and transaction records across 12 categories using advanced SQL (CTEs, window functions, RFM segmentation) to identify revenue drivers, pricing inefficiencies, and growth opportunities in the D2C beauty segment.

> Built a 4-page Power BI dashboard tracking category KPIs, top-SKU performance, customer lifetime value, and seasonal demand patterns — with documented data definitions and methodology for non-technical stakeholders.

> Identified high-revenue low-rated SKUs as a key retention risk and surfaced 3 actionable category growth insights based on price-band and repeat-purchase analysis; published findings as a 1-page stakeholder memo.
