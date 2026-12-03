-- KATA 2: stg_order_placed                                  (katas/README.md)
--
-- Build: one row per order_id, from the order_placed events in
-- stg_events_clean, with the props pulled out into typed columns.
-- Grain: one row per order_id.
-- Port of: the `placed` and `p` CTEs of analytics.orders.
--
-- Columns: order_id, visitor_id, session_id, placed_at (received_at),
--   placed_day (received_day), city, currency, restaurant_slug,
--   amount_minor (bigint), item_count (integer), wallet_paid (boolean),
--   placed_rows (how many order_placed rows carried this order_id).
--
-- Rules:
-- - If one order_id arrives twice (a double tap), keep the first by
--   received_at, then event_id, and say how many there were in placed_rows.
-- - In DuckDB, props->>'key' gives text. Cast it.
--
-- To start: enabled=true, then `make kata m=stg_order_placed`.


select
    cast(null as varchar)   as order_id,
    cast(null as varchar)   as visitor_id,
    cast(null as varchar)   as session_id,
    cast(null as timestamp) as placed_at,
    cast(null as date)      as placed_day,
    cast(null as varchar)   as city,
    cast(null as varchar)   as currency,
    cast(null as varchar)   as restaurant_slug,
    cast(null as bigint)    as amount_minor,
    cast(null as integer)   as item_count,
    cast(null as boolean)   as wallet_paid,
    cast(null as bigint)    as placed_rows
from {{ ref('stg_events_clean') }}
where false  -- TODO
