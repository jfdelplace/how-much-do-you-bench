-- Net revenue per month and channel.
SELECT
  strftime(o.order_date, '%Y-%m') AS month,
  o.channel,
  count(*) AS orders,
  sum(l.quantity * l.unit_price) - coalesce(sum(r.amount), 0) AS net_revenue
FROM orders o
JOIN order_lines l ON l.order_id = o.order_id
LEFT JOIN refunds r ON r.order_id = o.order_id
GROUP BY 1, 2
ORDER BY 1, 2;
