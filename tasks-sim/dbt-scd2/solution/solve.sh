#!/bin/bash
# Reference solution. The staging view only holds today's extract, so keep an
# append-only history of daily snapshots (idempotent per customer+day), and
# derive the type-2 versions from it: a new version only where a tracked
# attribute differs from the previous snapshot (null-safe).
set -euo pipefail

cat > /app/pipeline/models/customer_snapshots.sql <<'SQL'
{{ config(materialized='incremental', unique_key=['customer_id', 'load_date'], incremental_strategy='delete+insert') }}

select customer_id, load_date, name, email, tier, city
from {{ ref('stg_customers') }}
SQL

cat > /app/pipeline/models/dim_customer.sql <<'SQL'
{{ config(materialized='table') }}

with s as (
    select
        *,
        lag(name)  over w as p_name,
        lag(email) over w as p_email,
        lag(tier)  over w as p_tier,
        lag(city)  over w as p_city,
        row_number() over w as rn
    from {{ ref('customer_snapshots') }}
    window w as (partition by customer_id order by load_date)
),

changes as (
    select *
    from s
    where rn = 1
       or name  is distinct from p_name
       or email is distinct from p_email
       or tier  is distinct from p_tier
       or city  is distinct from p_city
)

select
    customer_id, name, email, tier, city,
    load_date as valid_from,
    lead(load_date) over (partition by customer_id order by load_date) as valid_to,
    lead(load_date) over (partition by customer_id order by load_date) is null as is_current
from changes
SQL

bash /app/run_pipeline.sh
