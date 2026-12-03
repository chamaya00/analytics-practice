-- KATA 3: int_sessions                                      (katas/README.md)
--
-- Build: one row per tab session.
-- Port of: analytics.sessions (these columns only).
--
-- Columns:
--   session_id
--   visitor_id   the visitor on the session's first row (by received_at, event_id)
--   started_at   the earliest received_at
--   session_day  started_at's date
--   event_rows   rows in the session
--   source       from the session's first session_started row (by occurred_at,
--                event_id), in this order:
--                  no session_started row at all       -> '(unknown)'
--                  utm_source not '(none)'/'(invalid)' -> utm_source
--                  referrer_host '(self)' or '(invalid)' -> that value
--                  referrer_host not '(none)'          -> referrer_host
--                  otherwise                           -> '(direct)'
--   ordered      whether any row is order_placed
--   orders       distinct order_ids placed in the session
--
-- Why two different orderings? Read ADR 0016 rule R2: windows use the
-- server's clock, order within a browser uses the device's.
--
-- To start: enabled=true, then `make kata m=int_sessions`.


select
    cast(null as varchar)   as session_id,
    cast(null as varchar)   as visitor_id,
    cast(null as timestamp) as started_at,
    cast(null as date)      as session_day,
    cast(null as bigint)    as event_rows,
    cast(null as varchar)   as source,
    cast(null as boolean)   as ordered,
    cast(null as bigint)    as orders
from {{ ref('stg_events_clean') }}
where false  -- TODO
