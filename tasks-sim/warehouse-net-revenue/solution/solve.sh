#!/bin/bash
# Pre-aggregate lines and refunds per order, so the joins cannot fan out, then
# convert with the last rate on or before the order day.
set -euo pipefail

cat > /app/report.sql <<'SQL'
WITH gross AS (
  SELECT order_id, sum(quantity * unit_price * (1 - coalesce(discount, 0))) AS gross
  FROM order_lines
  GROUP BY order_id
), refunded AS (
  SELECT order_id, sum(amount) AS refunded
  FROM refunds
  GROUP BY order_id
), counted AS (
  SELECT o.order_id, o.order_date, o.channel, o.currency,
         g.gross - coalesce(r.refunded, 0) AS net
  FROM orders o
  JOIN gross g USING (order_id)
  LEFT JOIN refunded r USING (order_id)
  WHERE o.status <> 'cancelled'
    AND o.customer_id NOT IN (SELECT customer_id FROM dim_customers WHERE is_internal)
), rated AS (
  SELECT c.*, CASE WHEN c.currency = 'EUR' THEN 1.0 ELSE f.eur_per_unit END AS rate
  FROM counted c
  ASOF LEFT JOIN fx_rates f
    ON f.currency = c.currency AND c.order_date >= f.rate_date
)
SELECT
  strftime(order_date, '%Y-%m') AS month,
  channel,
  count(*) AS orders,
  round(sum(net * rate), 2) AS net_revenue
FROM rated
GROUP BY 1, 2
ORDER BY 1, 2;
SQL

bash /app/run_report.sh
