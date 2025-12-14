-- models/marts/fct_transactions.sql
with transactions_with_rates as (
    select * from {{ ref('int_transactions_with_usd_rate') }}
),

users_snapshot as (
    select * from {{ ref('scd_users_kyc') }} -- ref tới snapshot
),

final as (
    select
        -- Keys
        tr.tx_id,
        tr.user_id,

        -- Transaction Info
        tr.source_currency,
        tr.destination_currency,
        tr.source_amount,
        tr.destination_amount,
        tr.status,

        -- USD Value Calculation (Business Question #1)
        -- Nếu currency là USDT/VND thì coi như giá trị đích là USD.
        -- Nếu không, dùng tỷ giá đã join được.
        coalesce(
            tr.destination_amount * tr.rate_to_usd,
            case 
                when tr.destination_currency in ('USDT', 'VND') then tr.destination_amount
                else 0 -- Hoặc NULL tùy vào logic bạn muốn
            end
        ) as destination_amount_usd,
        
        -- User Info at the time of transaction (Business Question #2 and #3)
        us.kyc_level,

        -- Timestamps
        tr.created_at_utc,
        us.dbt_valid_from as user_kyc_valid_from,
        us.dbt_valid_to as user_kyc_valid_to

    from transactions_with_rates tr
    
    -- THE MOST IMPORTANT JOIN: Join với snapshot để lấy kyc_level đúng thời điểm
    left join users_snapshot us
        on tr.user_id = us.user_id
        and tr.created_at_utc >= us.dbt_valid_from
        and tr.created_at_utc < coalesce(us.dbt_valid_to, '9999-12-31')
)

select * from final