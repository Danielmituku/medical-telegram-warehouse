/*
    Custom test: Assert messages have content
    
    This test ensures that messages with no media 
    have at least some text content.
    Messages with no content and no media are likely invalid.
    
    Test passes if query returns 0 rows.
*/

select
    message_id,
    channel_name,
    message_text,
    has_media
from {{ ref('stg_telegram_messages') }}
where has_media = false 
  and (message_text is null or trim(message_text) = '')

