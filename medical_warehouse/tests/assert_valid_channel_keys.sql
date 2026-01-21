/*
    Custom test: Assert valid channel keys
    
    This test ensures that all messages in the fact table
    have valid channel keys that exist in the dimension table.
    
    Test passes if query returns 0 rows.
*/

select
    f.message_id,
    f.channel_name,
    f.channel_key
from {{ ref('fct_messages') }} f
left join {{ ref('dim_channels') }} d on f.channel_key = d.channel_key
where d.channel_key is null
