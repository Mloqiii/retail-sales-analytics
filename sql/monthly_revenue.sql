WITH monthly AS (
    SELECT strftime('%Y-%m', invoice_date) AS month,
           ROUND(SUM(revenue), 2)          AS revenue,
           COUNT(DISTINCT invoice_no)      AS orders
    FROM sales
    GROUP BY month
)
SELECT month,
       revenue,
       orders,
       ROUND(100.0 * (revenue - LAG(revenue) OVER (ORDER BY month))
             / LAG(revenue) OVER (ORDER BY month), 1) AS growth_pct
FROM monthly
ORDER BY month;
