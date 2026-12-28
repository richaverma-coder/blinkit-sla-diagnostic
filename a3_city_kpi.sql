-- Task A3: City-wise SLA compliance on delivered orders
SELECT
    city,
    COUNT(*) AS delivered_orders,
    SUM(CASE WHEN delivery_minutes <= 10 THEN 1 ELSE 0 END) AS on_time_orders,
    SUM(CASE WHEN delivery_minutes > 10 THEN 1 ELSE 0 END) AS late_orders,
    ROUND(100.0 * AVG(CASE WHEN delivery_minutes <= 10 THEN 1.0 ELSE 0.0 END), 2) AS sla_compliance_pct
FROM orders
WHERE status = 'delivered'
GROUP BY city
ORDER BY sla_compliance_pct ASC;