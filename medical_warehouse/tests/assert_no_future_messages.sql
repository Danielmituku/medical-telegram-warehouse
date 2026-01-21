/*
    Custom test: Assert no future messages
    
    This test ensures that no messages have dates in the future.
    Messages with future dates indicate data quality issues
    (incorrect timestamps, timezone problems, etc.)
    
    Test passes if query returns 0 rows.
*/

select
    message_id,
    channel_name,
    message_timestamp,
    current_timestamp as check_timestamp
from {{ ref('stg_telegram_messages') }}
where message_timestamp > current_timestamp

