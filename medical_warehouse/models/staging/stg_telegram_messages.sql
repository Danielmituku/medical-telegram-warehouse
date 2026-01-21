{{
    config(
        materialized='view',
        schema='staging'
    )
}}

/*
    Staging model for Telegram messages
    
    This model cleans and standardizes raw Telegram message data:
    - Casts data types appropriately
    - Renames columns to consistent naming conventions
    - Removes invalid records (empty messages, nulls)
    - Adds calculated fields
*/

with source as (
    select * from {{ source('raw', 'telegram_messages') }}
),

cleaned as (
    select
        -- Primary identifiers
        id as raw_id,
        message_id,
        
        -- Channel information
        channel_name,
        channel_username,
        
        -- Timestamps - cast to proper types
        message_date::timestamp with time zone as message_timestamp,
        date(message_date) as message_date,
        
        -- Message content
        coalesce(message_text, '') as message_text,
        length(coalesce(message_text, '')) as message_length,
        
        -- Media information
        coalesce(has_media, false) as has_media,
        media_type,
        image_path,
        case 
            when has_media and image_path is not null then true
            else false
        end as has_image,
        
        -- Engagement metrics - ensure non-negative
        greatest(coalesce(views, 0), 0) as view_count,
        greatest(coalesce(forwards, 0), 0) as forward_count,
        greatest(coalesce(replies, 0), 0) as reply_count,
        
        -- Edit information
        edit_date::timestamp with time zone as edit_timestamp,
        case when edit_date is not null then true else false end as was_edited,
        
        -- Metadata
        raw_json,
        scraped_at::timestamp with time zone as scraped_at,
        
        -- Row validity flag
        case
            when message_id is null then false
            when channel_name is null or channel_name = '' then false
            else true
        end as is_valid_record

    from source
),

filtered as (
    -- Only keep valid records
    select *
    from cleaned
    where is_valid_record = true
)

select * from filtered

