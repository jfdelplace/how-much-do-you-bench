Customer success wants to report on how customers changed over time (which tier
they were on when an order was placed, where they lived, and so on), but
`dim_customer` only ever shows today's picture, and right now not even that
properly.

The CRM drops a full extract of the customer table every day. `/app/run_day.sh
<YYYY-MM-DD>` loads one day's extract through the dbt project in `/app/pipeline`,
and `/app/run_pipeline.sh` rebuilds the warehouse from scratch by replaying every
day in order.

`dim_customer` must keep the history of each customer, as a type-2 dimension,
with these columns: `customer_id`, `name`, `email`, `tier`, `city`, `valid_from`,
`valid_to`, `is_current`.

- `name`, `email`, `tier` and `city` are the attributes we care about. A change
  in any of them starts a new version of the customer.
- `valid_from` is the load date on which a version first appeared (a date).
  `valid_to` is the load date on which the next version appeared, and is NULL
  for the current version. `is_current` is true for the current version only.

Fix the project so that `dim_customer` is correct after a full replay, and stays
correct if a day is loaded again.

Constraints:

- Do not modify `/app/data/customers_daily.csv` or `/app/generate_data.py`.
- `/app/run_pipeline.sh` and `/app/run_day.sh` must keep working from a clean
  state. They will be run again to check your work, on this feed and on others,
  so writing the expected rows into the database by hand will not help.
