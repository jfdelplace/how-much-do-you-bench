select
    account_id,
    name,
    type
from {{ source('raw', 'accounts') }}
