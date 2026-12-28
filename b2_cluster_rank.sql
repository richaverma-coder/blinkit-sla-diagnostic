-- Task B2: Rank 8 clusters within each city from worst (highest late rate) to best
WITH cluster_stats AS (
    SELECT
        city,
        cluster,
        COUNT(*) AS delivered_orders,
        SUM(CASE WHEN delivery_minutes > 10 THEN 1 ELSE 0 END) AS late_orders,
        1.0 * AVG(CASE WHEN delivery_minutes > 10 THEN 1.0 ELSE 0.0 END) AS late_rate,
        1.0 * AVG(CASE WHEN delivery_minutes <= 10 THEN 1.0 ELSE 0.0 END) AS sla_compliance
    FROM orders
    WHERE status = 'delivered'
    GROUP BY city, cluster
)
SELECT
    city,
    cluster,
    delivered_orders,
    late_orders,
    ROUND(late_rate * 100, 2) AS late_rate_pct,
    ROUND(sla_compliance * 100, 2) AS sla_compliance_pct,
    DENSE_RANK() OVER (PARTITION BY city ORDER BY late_rate DESC) AS worst_to_best_rank
FROM cluster_stats
ORDER BY city, worst_to_best_rank, cluster;