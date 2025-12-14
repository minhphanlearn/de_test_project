-- models/staging/stg_transactions.sql
with source as (
    select * from {{ ref('transactions') }} -- ref('transactions') vì chúng ta đã seed nó
),

renamed as (
    select
        txn_id as tx_id,
        user_id,
        source_currency,
        destination_currency,
        source_amount,
        case
            when destination_amount = 'null' then null
            else cast(destination_amount as decimal(18, 8))
        end as destination_amount,
        
        -- ép kiểu timestamp về dạng chuẩn
        cast(created_at as timestamp) as created_at_utc,
        status
    from source
)

select * from renamed