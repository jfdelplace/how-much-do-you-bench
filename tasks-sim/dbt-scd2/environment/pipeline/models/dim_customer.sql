{{ config(materialized='incremental') }}

select
    customer_id,
    name,
    email,
    tier,
    city,
    load_date as valid_from,
    cast(null as date) as valid_to,
    true as is_current
from {{ ref('stg_customers') }}
