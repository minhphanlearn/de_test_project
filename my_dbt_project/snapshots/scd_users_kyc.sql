-- snapshots/scd_users_kyc.sql
{% snapshot scd_users_kyc %}

{{
    config(
      target_schema='snapshots',
      strategy='check',
      unique_key='user_id',
      check_cols=['kyc_level'],
    )
}}

-- Chúng ta snapshot bảng staging users
select * from {{ ref('stg_users') }}

{% endsnapshot %}