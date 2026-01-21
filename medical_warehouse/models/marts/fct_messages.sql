{{
    config(
        materialized='table',
        schema='marts'
    )
}}

/*
    Fact table: Messages
    
    Central fact table containing one row per Telegram message.
    Links to dimension tables via surrogate keys.
    Contains all measurable facts about each message.
*/

with messages as (
    select * from {{ ref('stg_telegram_messages') }}
),

channels as (
    select channel_key, channel_name
    from {{ ref('dim_channels') }}
),

dates as (
    select date_key, full_date
    from {{ ref('dim_dates') }}
),

final as (
    select
        -- Natural key
        m.message_id,
        
        -- Foreign keys (surrogate)
        c.channel_key,
        d.date_key,
        
        -- Degenerate dimensions (descriptive attributes stored in fact)
        m.channel_name,
        m.channel_username,
        m.message_timestamp,
        m.message_date,
        
        -- Message content
        m.message_text,
        m.message_length,
        
        -- Media information
        m.has_media,
        m.has_image,
        m.media_type,
        m.image_path,
        
        -- Engagement metrics (measures)
        m.view_count,
        m.forward_count,
        m.reply_count,
        m.view_count + m.forward_count + m.reply_count as total_engagement,
        
        -- Edit information
        m.was_edited,
        m.edit_timestamp,
        
        -- Time-based measures
        extract(hour from m.message_timestamp)::integer as post_hour,
        extract(dow from m.message_timestamp)::integer as post_day_of_week,
        
        -- Metadata
        m.scraped_at,
        current_timestamp as loaded_at

    from messages m
    left join channels c on m.channel_name = c.channel_name
    left join dates d on m.message_date = d.full_date
)

select * from final
