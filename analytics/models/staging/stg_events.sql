-- stg_events: the worked example. Read this before the katas.
--
-- Grain: one row per event id.
--
-- A staging model does three things and nothing else:
--   1. renames and types columns,
--   2. removes rows that are copies of other rows,
--   3. adds columns everyone downstream would otherwise re-derive.
-- No joins and no business logic. Those belong in intermediate and marts.

with source as (

    select * from {{ source('raw', 'events') }}

),

typed as (

    select
        id                                  as event_id,
        visitor_id,
        session_id,
        event_name,
        cast(occurred_at as timestamp)      as occurred_at,
        cast(received_at as timestamp)      as received_at,
        -- Rule R2: a day is the server's day, never the device's.
        cast(received_at as date)           as received_day,
        cast(props as json)                 as props,
        variant,
        coalesce(is_internal, false)        as is_internal,
        seq,
        build
    from source

),

deduped as (

    -- The live store's primary key refuses a second row with the same id,
    -- but a table loaded from files has no such guard. Keep the first
    -- arrival. Ordering by received_at, then event_id, makes the choice
    -- deterministic: the same input always keeps the same row.
    select *
    from typed
    qualify row_number() over (
        partition by event_id
        order by received_at, event_id
    ) = 1

)

select * from deduped
