-- models/staging/stg_rates.sql
with source as (
    -- Đọc trực tiếp từ file JSONL đã khai báo trong source
    select * from {{ source('raw_data', 'binance_rates') }}
),

renamed as (
    select
        symbol,
        -- SỬA DÒNG NÀY:
        -- Chuyển đổi mili-giây sang giây, sau đó dùng to_timestamp
        to_timestamp(open_time / 1000) as open_time_utc,
        
        -- Ép kiểu giá về numeric
        cast(close_price as decimal(18, 8)) as close_price,
        -- Trích xuất currency từ symbol (ví dụ: BTCUSDT -> BTC)
        substring(symbol, 1, length(symbol) - 4) as currency
    from source
)

select * from renamed