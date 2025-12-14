-- models/int/int_transactions_with_usd_rate.sql
with transactions as (
    select * from {{ ref('stg_transactions') }}
),

rates as (
    select * from {{ ref('stg_rates') }}
),

joined as (
    select
        t.*,
        -- Lấy tỷ giá tại giờ gần nhất với thời điểm giao dịch
        r.close_price as rate_to_usd
    from transactions t
    left join rates r
        -- Join currency với nhau
        on t.destination_currency = r.currency
        -- Join thời gian: created_at_utc phải nằm trong khoảng 1h của cây nến
        and t.created_at_utc >= r.open_time_utc
        and t.created_at_utc < date_add(r.open_time_utc, interval '1' hour)
)

select * from joined