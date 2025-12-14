-- models/staging/stg_users.sql
with source as (
    select * from {{ ref('users') }}
),

renamed as (
    select
        user_id,
        kyc_level,
        cast(created_at as timestamp) as created_at_utc,
        cast(updated_at as timestamp) as updated_at_utc
    from source
)

select * from renamed