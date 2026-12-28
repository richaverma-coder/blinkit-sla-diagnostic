-- Task B1: Day-part SLA compliance on delivered orders
SELECT
    CASE
        WHEN CAST(STRFTIME('%H', order_ts) AS INTEGER) BETWEEN 6 AND 10 THEN 'Morning'
        WHEN CAST(STRFTIME('%H', order_ts) AS INTEGER) BETWEEN 11 AND 13 THEN 'Midday'
        WHEN CAST(STRFTIME('%H', order_ts) AS INTEGER) BETWEEN 14 AND 17 THEN 'Afternoon'
        WHEN CAST(STRFTIME('%H', order_ts) AS INTEGER) BETWEEN 18 AND 21 THEN 'Evening'
        ELSE 'Night'
    END AS daypart,
    COUNT(*) AS delivered_orders,
    SUM(CASE WHEN delivery_minutes > 10 THEN 1 ELSE 0 END) AS late_orders,
    ROUND(100.0 * AVG(CASE WHEN delivery_minutes > 10 THEN 1.0 ELSE 0.0 END), 2) AS late_rate_pct,
    ROUND(100.0 * AVG(CASE WHEN delivery_minutes <= 10 THEN 1.0 ELSE 0.0 END), 2) AS sla_compliance_pct
FROM orders
WHERE status = 'delivered'
GROUP BY daypart
ORDER BY late_rate_pct DESC;