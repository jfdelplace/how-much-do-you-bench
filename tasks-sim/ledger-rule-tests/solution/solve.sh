#!/bin/bash
# One test per rule in the descriptions and in docs/ledger_rules.md.
set -euo pipefail
cd /app/ledger

python - <<'PY'
from pathlib import Path

path = Path("models/schema.yml")
text = path.read_text()
tests = {
    "Code of the account. Unique, always filled in.": "[unique, not_null]",
    "revenue or expense. Every account has one.": """
          - not_null
          - accepted_values:
              values: [asset, liability, equity, revenue, expense]""",
    "Name of the period, like 2026-03. Unique.": "[unique, not_null]",
    "planned for the months that have not started. Every period has one.": """
          - not_null
          - accepted_values:
              values: [closed, open, planned]""",
    "Number of the line. Unique, always filled in.": "[unique, not_null]",
    "The entry the line belongs to. Always filled in.": "[not_null]",
    "The day the entry is booked on. Always filled in.": "[not_null]",
    "Always one that is in stg_accounts.": """
          - not_null
          - relationships:
              to: ref('stg_accounts')
              field: account_id""",
    "Debit or credit, written as debit or credit. Every line has one.": """
          - not_null
          - accepted_values:
              values: [debit, credit]""",
    "Always above zero, the side tells whether it is a debit or a credit. Always filled in.": """
          - not_null""",
    "Currency of the line, EUR, USD or GBP. Every line has one.": """
          - not_null
          - accepted_values:
              values: [EUR, USD, GBP]""",
}
for line, t in tests.items():
    assert text.count(line) == 1, line
    text = text.replace(line, f"{line}\n        data_tests: {t}")
path.write_text(text)
PY

mkdir -p tests
cat > tests/amount_above_zero.sql <<'SQL'
select * from {{ ref('stg_journal_lines') }} where amount <= 0
SQL

cat > tests/entry_balances.sql <<'SQL'
select entry_id
from {{ ref('stg_journal_lines') }}
group by entry_id
having abs(
    round(sum(case when side = 'debit' then amount else 0 end), 2)
  - round(sum(case when side = 'credit' then amount else 0 end), 2)
) >= 0.005
SQL

cat > tests/entry_one_day_one_currency.sql <<'SQL'
select entry_id
from {{ ref('stg_journal_lines') }}
group by entry_id
having count(distinct entry_date) > 1 or count(distinct currency) > 1
SQL

cat > tests/entry_in_started_period.sql <<'SQL'
select l.line_id
from {{ ref('stg_journal_lines') }} as l
where not exists (
    select 1 from {{ ref('stg_periods') }} as p
    where l.entry_date between p.start_date and p.end_date
      and p.status in ('open', 'closed')
)
SQL

dbt build
