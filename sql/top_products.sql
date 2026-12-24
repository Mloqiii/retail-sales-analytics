SELECT product,
       SUM(quantity)                              AS units,
       ROUND(SUM(revenue), 2)                     AS revenue,
       RANK() OVER (ORDER BY SUM(revenue) DESC)   AS revenue_rank
FROM sales
GROUP BY product
ORDER BY revenue_rank;
