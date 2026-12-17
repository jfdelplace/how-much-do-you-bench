{{ config(materialized='view') }}

-- Today's extract only: run_day.sh points raw_customers at a single load_date.
select
    cast(load_date as date) as load_date,
    customer_id,
    name,
    nullif(email, '') as email,
    tier,
    city,
    cast(last_login_at as timestamp) as last_login_at,
    loyalty_points
from raw_customers
