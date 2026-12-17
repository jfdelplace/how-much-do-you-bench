select
    entry_id,
    min(entry_date) as entry_date,
    min(currency) as currency,
    count(*) as n_lines,
    round(sum(case when side = 'debit' then amount else 0 end), 2) as debit_total,
    round(sum(case when side = 'credit' then amount else 0 end), 2) as credit_total
from {{ ref('stg_journal_lines') }}
group by entry_id
