select
    cast(line_id as integer) as line_id,
    cast(entry_id as integer) as entry_id,
    cast(entry_date as date) as entry_date,
    account_id,
    side,
    cast(amount as double) as amount,
    currency
from {{ source('raw', 'journal_lines') }}
