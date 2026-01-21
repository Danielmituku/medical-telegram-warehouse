{{
    config(
        materialized='table',
        schema='marts'
    )
}}

/*
    Dimension table: Dates
    
    Date dimension for time-based analysis. Generates a complete date
    spine from the earliest to latest message date in the data.
*/

with date_spine as (
    {{ dbt_utils.date_spine(
        datepart="day",
        start_date="cast('2024-01-01' as date)",
        end_date="cast(current_date + interval '1 day' as date)"
    ) }}
),

dates_with_attributes as (
    select
        date_day as full_date,
        
        -- Date key (YYYYMMDD format for easy joining)
        to_char(date_day, 'YYYYMMDD')::integer as date_key,
        
        -- Day attributes
        extract(day from date_day)::integer as day_of_month,
        extract(dow from date_day)::integer as day_of_week,  -- 0=Sunday, 6=Saturday
        to_char(date_day, 'Day') as day_name,
        to_char(date_day, 'Dy') as day_name_short,
        
        -- Week attributes
        extract(week from date_day)::integer as week_of_year,
        date_trunc('week', date_day)::date as week_start_date,
        (date_trunc('week', date_day) + interval '6 days')::date as week_end_date,
        
        -- Month attributes
        extract(month from date_day)::integer as month,
        to_char(date_day, 'Month') as month_name,
        to_char(date_day, 'Mon') as month_name_short,
        date_trunc('month', date_day)::date as month_start_date,
        (date_trunc('month', date_day) + interval '1 month' - interval '1 day')::date as month_end_date,
        
        -- Quarter attributes
        extract(quarter from date_day)::integer as quarter,
        'Q' || extract(quarter from date_day)::text as quarter_name,
        date_trunc('quarter', date_day)::date as quarter_start_date,
        (date_trunc('quarter', date_day) + interval '3 months' - interval '1 day')::date as quarter_end_date,
        
        -- Year attributes
        extract(year from date_day)::integer as year,
        date_trunc('year', date_day)::date as year_start_date,
        (date_trunc('year', date_day) + interval '1 year' - interval '1 day')::date as year_end_date,
        
        -- Flags
        case 
            when extract(dow from date_day) in (0, 6) then true 
            else false 
        end as is_weekend,
        
        case 
            when extract(dow from date_day) not in (0, 6) then true 
            else false 
        end as is_weekday,
        
        -- Ethiopian calendar approximation (Gregorian date - ~7-8 years)
        -- Note: This is simplified; real Ethiopian calendar is more complex
        extract(year from date_day)::integer - 8 as ethiopian_year_approx

    from date_spine
)

select * from dates_with_attributes
order by full_date

