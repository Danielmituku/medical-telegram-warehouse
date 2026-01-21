{{
    config(
        materialized='table',
        schema='marts'
    )
}}

/*
    Dimension table: Channels
    
    Contains information about each Telegram channel including:
    - Channel identifiers and metadata
    - Channel classification (pharmaceutical, cosmetics, medical)
    - Aggregate statistics
*/

with channel_stats as (
    select
        channel_name,
        channel_username,
        min(message_date) as first_post_date,
        max(message_date) as last_post_date,
        count(*) as total_posts,
        avg(view_count) as avg_views,
        sum(case when has_image then 1 else 0 end) as total_images,
        avg(message_length) as avg_message_length,
        sum(forward_count) as total_forwards
    from {{ ref('stg_telegram_messages') }}
    group by channel_name, channel_username
),

channel_classification as (
    select
        channel_name,
        channel_username,
        first_post_date,
        last_post_date,
        total_posts,
        avg_views,
        total_images,
        avg_message_length,
        total_forwards,
        
        -- Classify channel type based on name/username
        case
            when lower(channel_name) like '%pharma%' 
                 or lower(channel_username) like '%pharma%' then 'Pharmaceutical'
            when lower(channel_name) like '%cosmetic%' 
                 or lower(channel_username) like '%cosmetic%' 
                 or lower(channel_name) like '%lobelia%' then 'Cosmetics'
            when lower(channel_name) like '%doctor%' 
                 or lower(channel_name) like '%med%' 
                 or lower(channel_name) like '%health%' then 'Medical'
            else 'General'
        end as channel_type
        
    from channel_stats
)

select
    -- Surrogate key
    {{ dbt_utils.generate_surrogate_key(['channel_name']) }} as channel_key,
    
    -- Channel identifiers
    channel_name,
    channel_username,
    channel_type,
    
    -- Time range
    first_post_date,
    last_post_date,
    last_post_date - first_post_date as days_active,
    
    -- Statistics
    total_posts,
    round(avg_views::numeric, 2) as avg_views,
    total_images,
    round((total_images::float / nullif(total_posts, 0) * 100)::numeric, 2) as image_percentage,
    round(avg_message_length::numeric, 2) as avg_message_length,
    total_forwards,
    
    -- Metadata
    current_timestamp as created_at,
    current_timestamp as updated_at

from channel_classification

