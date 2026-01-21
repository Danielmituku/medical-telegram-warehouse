/*
    Custom test: Assert positive view counts
    
    This test ensures that all view counts are non-negative.
    Negative view counts are invalid and indicate data quality issues.
    
    Test passes if query returns 0 rows.
*/

select
    message_id,
    channel_name,
    view_count
from {{ ref('stg_telegram_messages') }}
where view_count < 0

