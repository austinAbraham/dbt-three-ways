select
    id,
    amuont
from {{ ref('orders') }}
