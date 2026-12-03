-- KATA 5: dim_visitors                                      (katas/README.md)
--
-- Build: one row per browser.
-- Port of: analytics.visitors (these columns).
--
-- Columns:
--   visitor_id
--   first_seen_at, first_seen_day   earliest received_at, and its date
--   active_days          distinct received days
--   sessions             distinct session_ids
--   first_touch_source   source of the browser's first session_started (by
--                        occurred_at, event_id), same precedence as kata 3;
--                        '(unknown)' if it never sent one
--   orders               rows in fct_orders; 0, not null, if none
--
-- Reuse: the source rule now lives in two models. Once this passes, move it
-- into a macro (macros/) and call it from both. That is what a macro is for.
--
-- To start: enabled=true, then `make kata m=dim_visitors`.


select
    cast(null as varchar)   as visitor_id,
    cast(null as timestamp) as first_seen_at,
    cast(null as date)      as first_seen_day,
    cast(null as bigint)    as active_days,
    cast(null as bigint)    as sessions,
    cast(null as varchar)   as first_touch_source,
    cast(null as bigint)    as orders
from {{ ref('stg_events_clean') }}
where false  -- TODO (you will also need ref('fct_orders'))
