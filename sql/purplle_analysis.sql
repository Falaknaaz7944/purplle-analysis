-- ============================================================
-- Purplle Beauty Market Intelligence — SQL Analysis Scripts
-- Dataset: 47,289 transactions · 12 categories · 8,000 customers
-- Period: Jan 2022 – Sep 2024
-- Author: Data Analytics Team
-- ============================================================


-- ─────────────────────────────────────────────────────────────
-- 1. CATEGORY REVENUE PERFORMANCE
--    Revenue, orders, AOV and unique buyers by category
-- ─────────────────────────────────────────────────────────────

SELECT
    category,
    COUNT(DISTINCT transaction_id)              AS total_orders,
    ROUND(SUM(total_amount), 0)                 AS gross_revenue,
    ROUND(AVG(unit_price), 2)                   AS avg_unit_price,
    ROUND(AVG(total_amount), 2)                 AS avg_order_value,
    COUNT(DISTINCT customer_id)                 AS unique_buyers,
    ROUND(SUM(total_amount) * 100.0 /
          (SELECT SUM(total_amount) FROM transactions), 1)
                                                AS revenue_share_pct
FROM transactions
GROUP BY category
ORDER BY gross_revenue DESC;


-- ─────────────────────────────────────────────────────────────
-- 2. MONTHLY REVENUE TREND WITH MOM GROWTH
--    Includes month-over-month percentage change
-- ─────────────────────────────────────────────────────────────

WITH monthly_rev AS (
    SELECT
        year,
        month,
        SUM(total_amount)               AS revenue,
        COUNT(DISTINCT transaction_id)  AS orders
    FROM transactions
    GROUP BY year, month
)
SELECT
    year,
    month,
    ROUND(revenue, 0)                   AS revenue,
    orders,
    ROUND(
        (revenue - LAG(revenue) OVER (ORDER BY year, month)) * 100.0
        / NULLIF(LAG(revenue) OVER (ORDER BY year, month), 0)
    , 1)                                AS mom_growth_pct
FROM monthly_rev
ORDER BY year, month;


-- ─────────────────────────────────────────────────────────────
-- 3. SEASONAL DEMAND INDEX
--    Average revenue and order volume by calendar month
-- ─────────────────────────────────────────────────────────────

SELECT
    month,
    ROUND(AVG(monthly_rev), 0)          AS avg_monthly_revenue,
    ROUND(AVG(monthly_orders), 0)       AS avg_monthly_orders,
    ROUND(
        AVG(monthly_rev) * 100.0 /
        (SELECT AVG(sub.monthly_rev)
         FROM (
             SELECT SUM(total_amount) AS monthly_rev
             FROM transactions
             GROUP BY year, month
         ) sub)
    , 1)                                AS seasonal_index
FROM (
    SELECT year, month,
           SUM(total_amount)              AS monthly_rev,
           COUNT(DISTINCT transaction_id) AS monthly_orders
    FROM transactions
    GROUP BY year, month
) base
GROUP BY month
ORDER BY month;


-- ─────────────────────────────────────────────────────────────
-- 4. HIGH-REVENUE LOW-RATED SKUS (RETENTION RISK RADAR)
--    SKUs with revenue exposure but sub-3.5 star ratings
-- ─────────────────────────────────────────────────────────────

SELECT
    p.product_id,
    p.product_name,
    p.category,
    p.brand,
    p.rating,
    p.review_count,
    COUNT(t.transaction_id)             AS total_orders,
    ROUND(SUM(t.total_amount), 0)       AS total_revenue,
    ROUND(AVG(t.total_amount), 0)       AS avg_order_value
FROM transactions t
JOIN products p ON t.product_id = p.product_id
WHERE p.rating < 3.5
GROUP BY p.product_id
HAVING total_orders > 15
ORDER BY total_revenue DESC
LIMIT 20;


-- ─────────────────────────────────────────────────────────────
-- 5. RFM SEGMENTATION
--    Recency, Frequency, Monetary — customer value buckets
-- ─────────────────────────────────────────────────────────────

WITH reference_date AS (
    SELECT MAX(transaction_date) AS max_date FROM transactions
),
rfm_raw AS (
    SELECT
        customer_id,
        CAST(
            julianday((SELECT max_date FROM reference_date))
            - julianday(MAX(transaction_date))
        AS INTEGER)                                 AS recency_days,
        COUNT(DISTINCT transaction_id)              AS frequency,
        ROUND(SUM(total_amount), 0)                 AS monetary
    FROM transactions
    GROUP BY customer_id
),
rfm_scores AS (
    SELECT *,
        CASE
            WHEN recency_days  <= 30  THEN 5
            WHEN recency_days  <= 60  THEN 4
            WHEN recency_days  <= 120 THEN 3
            WHEN recency_days  <= 180 THEN 2
            ELSE 1
        END AS r_score,
        CASE
            WHEN frequency >= 10 THEN 5
            WHEN frequency >= 7  THEN 4
            WHEN frequency >= 4  THEN 3
            WHEN frequency >= 2  THEN 2
            ELSE 1
        END AS f_score,
        NTILE(5) OVER (ORDER BY monetary)           AS m_score
    FROM rfm_raw
)
SELECT
    customer_id,
    recency_days,
    frequency,
    monetary,
    r_score,
    f_score,
    m_score,
    (r_score + f_score + m_score)                   AS rfm_total,
    CASE
        WHEN r_score >= 4 AND f_score >= 4          THEN 'Champions'
        WHEN r_score >= 3 AND f_score >= 3          THEN 'Loyal'
        WHEN r_score >= 4 AND f_score <= 2          THEN 'New Customer'
        WHEN r_score <= 2 AND f_score >= 3          THEN 'At Risk'
        WHEN r_score <= 2 AND f_score >= 1          THEN 'Lapsed'
        ELSE 'Needs Attention'
    END                                             AS rfm_segment
FROM rfm_scores
ORDER BY rfm_total DESC;


-- ─────────────────────────────────────────────────────────────
-- 6. SEGMENT SUMMARY WITH CLV
--    Aggregated view of each RFM segment
-- ─────────────────────────────────────────────────────────────

WITH reference_date AS (SELECT MAX(transaction_date) AS max_date FROM transactions),
rfm_raw AS (
    SELECT customer_id,
        CAST(julianday((SELECT max_date FROM reference_date))
             - julianday(MAX(transaction_date)) AS INTEGER) AS recency_days,
        COUNT(DISTINCT transaction_id) AS frequency,
        ROUND(SUM(total_amount), 0) AS monetary
    FROM transactions GROUP BY customer_id
)
SELECT
    CASE
        WHEN recency_days <= 60  THEN 'Active'
        WHEN recency_days <= 180 THEN 'At Risk'
        ELSE 'Lapsed'
    END                                     AS segment,
    COUNT(*)                                AS customer_count,
    ROUND(COUNT(*) * 100.0 /
          (SELECT COUNT(*) FROM rfm_raw), 1) AS pct_of_base,
    ROUND(AVG(frequency), 1)               AS avg_orders,
    ROUND(AVG(monetary), 0)                AS avg_clv,
    ROUND(SUM(monetary), 0)                AS total_segment_revenue
FROM rfm_raw
GROUP BY segment
ORDER BY avg_clv DESC;


-- ─────────────────────────────────────────────────────────────
-- 7. PRICE BAND ANALYSIS BY CATEGORY
--    Revenue and SKU count across four price tiers
-- ─────────────────────────────────────────────────────────────

SELECT
    p.category,
    CASE
        WHEN p.selling_price < 300  THEN '1_Budget (<300)'
        WHEN p.selling_price < 800  THEN '2_Mid (300-800)'
        WHEN p.selling_price < 1500 THEN '3_Premium (800-1500)'
        ELSE '4_Luxury (1500+)'
    END                                                 AS price_band,
    COUNT(DISTINCT p.product_id)                        AS sku_count,
    COUNT(DISTINCT t.transaction_id)                    AS orders,
    ROUND(SUM(t.total_amount), 0)                       AS revenue,
    ROUND(SUM(t.total_amount) * 100.0 /
          SUM(SUM(t.total_amount)) OVER (PARTITION BY p.category)
    , 1)                                                AS band_revenue_share_pct,
    ROUND(AVG(p.rating), 2)                             AS avg_rating
FROM transactions t
JOIN products p ON t.product_id = p.product_id
GROUP BY p.category, price_band
ORDER BY p.category, price_band;


-- ─────────────────────────────────────────────────────────────
-- 8. TOP BRAND PERFORMANCE (REVENUE + BUYER REACH)
--    Cross-category brand leaderboard
-- ─────────────────────────────────────────────────────────────

SELECT
    t.brand,
    t.category,
    COUNT(DISTINCT t.transaction_id)    AS orders,
    COUNT(DISTINCT t.customer_id)       AS unique_buyers,
    ROUND(SUM(t.total_amount), 0)       AS revenue,
    ROUND(AVG(t.total_amount), 0)       AS avg_order_value,
    ROUND(AVG(p.rating), 2)             AS avg_product_rating
FROM transactions t
JOIN products p ON t.product_id = p.product_id
GROUP BY t.brand, t.category
ORDER BY revenue DESC
LIMIT 20;


-- ─────────────────────────────────────────────────────────────
-- 9. REPEAT PURCHASE RATE BY CATEGORY
--    Share of buyers who purchased 2+ times in a category
-- ─────────────────────────────────────────────────────────────

WITH buyer_orders AS (
    SELECT category,
           customer_id,
           COUNT(DISTINCT transaction_id) AS order_count
    FROM transactions
    GROUP BY category, customer_id
)
SELECT
    category,
    COUNT(*)                            AS total_buyers,
    SUM(CASE WHEN order_count >= 2 THEN 1 ELSE 0 END) AS repeat_buyers,
    ROUND(
        SUM(CASE WHEN order_count >= 2 THEN 1 ELSE 0 END) * 100.0 / COUNT(*)
    , 1)                                AS repeat_rate_pct,
    ROUND(AVG(order_count), 2)          AS avg_orders_per_buyer
FROM buyer_orders
GROUP BY category
ORDER BY repeat_rate_pct DESC;


-- ─────────────────────────────────────────────────────────────
-- 10. CUSTOMER ACQUISITION CHANNEL vs. LIFETIME VALUE
--     Which channels bring the highest-value customers?
-- ─────────────────────────────────────────────────────────────

SELECT
    c.acquisition_channel,
    COUNT(DISTINCT c.customer_id)       AS customers,
    ROUND(AVG(buyer_clv.clv), 0)        AS avg_clv,
    ROUND(AVG(buyer_clv.order_count), 1) AS avg_orders,
    ROUND(MIN(buyer_clv.clv), 0)        AS min_clv,
    ROUND(MAX(buyer_clv.clv), 0)        AS max_clv
FROM customers c
JOIN (
    SELECT customer_id,
           COUNT(DISTINCT transaction_id)   AS order_count,
           ROUND(SUM(total_amount), 0)      AS clv
    FROM transactions
    GROUP BY customer_id
) buyer_clv ON c.customer_id = buyer_clv.customer_id
GROUP BY c.acquisition_channel
ORDER BY avg_clv DESC;


-- ─────────────────────────────────────────────────────────────
-- 11. DISCOUNT DEPTH vs. CONVERSION (PRICE ELASTICITY PROXY)
--     Does higher discount correlate with more orders?
-- ─────────────────────────────────────────────────────────────

SELECT
    CASE
        WHEN p.discount_pct = 0        THEN '0% (Full Price)'
        WHEN p.discount_pct <= 10      THEN '1-10%'
        WHEN p.discount_pct <= 20      THEN '11-20%'
        WHEN p.discount_pct <= 30      THEN '21-30%'
        ELSE '31%+'
    END                                             AS discount_tier,
    COUNT(DISTINCT p.product_id)                    AS sku_count,
    COUNT(DISTINCT t.transaction_id)                AS orders,
    ROUND(AVG(t.total_amount), 0)                   AS avg_order_value,
    ROUND(AVG(p.rating), 2)                         AS avg_rating,
    ROUND(COUNT(DISTINCT t.transaction_id) * 1.0
          / COUNT(DISTINCT p.product_id), 1)        AS orders_per_sku
FROM products p
LEFT JOIN transactions t ON p.product_id = t.product_id
GROUP BY discount_tier
ORDER BY discount_tier;


-- ─────────────────────────────────────────────────────────────
-- 12. LAPSED CUSTOMER WIN-BACK TARGETING LIST
--     Customers inactive 180+ days, sorted by CLV
-- ─────────────────────────────────────────────────────────────

WITH reference_date AS (SELECT MAX(transaction_date) AS max_date FROM transactions),
customer_activity AS (
    SELECT
        t.customer_id,
        MAX(t.transaction_date)         AS last_purchase_date,
        COUNT(DISTINCT t.transaction_id) AS lifetime_orders,
        ROUND(SUM(t.total_amount), 0)   AS lifetime_value,
        -- Most-purchased category for personalisation
        (SELECT t2.category
         FROM transactions t2
         WHERE t2.customer_id = t.customer_id
         GROUP BY t2.category
         ORDER BY COUNT(*) DESC
         LIMIT 1)                       AS top_category
    FROM transactions t
    GROUP BY t.customer_id
)
SELECT
    ca.customer_id,
    c.city,
    c.acquisition_channel,
    ca.last_purchase_date,
    CAST(
        julianday((SELECT max_date FROM reference_date))
        - julianday(ca.last_purchase_date)
    AS INTEGER)                         AS days_since_purchase,
    ca.lifetime_orders,
    ca.lifetime_value,
    ca.top_category
FROM customer_activity ca
JOIN customers c ON ca.customer_id = c.customer_id
WHERE CAST(
    julianday((SELECT max_date FROM reference_date))
    - julianday(ca.last_purchase_date)
AS INTEGER) > 180
ORDER BY ca.lifetime_value DESC
LIMIT 500;

-- ============================================================
-- END OF ANALYSIS SCRIPTS
-- ============================================================
