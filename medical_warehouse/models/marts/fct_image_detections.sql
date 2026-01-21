{{
    config(
        materialized='table',
        schema='marts'
    )
}}

/*
    Fact table: Image Detections
    
    Contains YOLO object detection results for images.
    Links to fct_messages via message_id and channel.
    Enables analysis of visual content patterns.
*/

with detections as (
    select * from {{ source('raw', 'yolo_detections') }}
),

messages as (
    select 
        message_id,
        channel_key,
        date_key,
        channel_name
    from {{ ref('fct_messages') }}
),

final as (
    select
        -- Detection identifier
        d.id as detection_id,
        d.message_id,
        
        -- Foreign keys from messages
        m.channel_key,
        m.date_key,
        
        -- Detection details
        d.channel_name,
        d.image_path,
        d.detected_class,
        d.confidence as confidence_score,
        
        -- Bounding box coordinates
        d.bbox_x1,
        d.bbox_y1,
        d.bbox_x2,
        d.bbox_y2,
        
        -- Calculate bounding box area (normalized if needed)
        case 
            when d.bbox_x1 is not null and d.bbox_x2 is not null 
                 and d.bbox_y1 is not null and d.bbox_y2 is not null
            then (d.bbox_x2 - d.bbox_x1) * (d.bbox_y2 - d.bbox_y1)
            else null
        end as bbox_area,
        
        -- Image categorization
        d.image_category,
        
        -- Category flags for easier analysis
        case when d.image_category = 'promotional' then 1 else 0 end as is_promotional,
        case when d.image_category = 'product_display' then 1 else 0 end as is_product_display,
        case when d.image_category = 'lifestyle' then 1 else 0 end as is_lifestyle,
        
        -- Object type flags
        case when d.detected_class = 'person' then 1 else 0 end as has_person,
        case when d.detected_class in ('bottle', 'cup', 'bowl', 'vase') then 1 else 0 end as has_container,
        
        -- Metadata
        d.detected_at,
        current_timestamp as loaded_at

    from detections d
    left join messages m 
        on d.message_id::bigint = m.message_id 
        and d.channel_name = m.channel_name
)

select * from final

