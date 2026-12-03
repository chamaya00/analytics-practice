-- KATA 7: mart_returning_daily                              (katas/README.md)
--
-- Build: M3, returning browsers per day.
-- Rule (ADR 0016, R6): a browser returns on day D if it is active on D and
-- active on some day in [D-7, D-1]. "Active" = any row received that day.
-- Grain: one row per day with any activity.
--
-- Columns: day, active_browsers, returning_browsers
--
-- Why not "seen before, ever"? Read ADR 0016: that version drifts upward as
-- the store ages, and Safari resets a browser after 7 idle days anyway.
--
-- To start: enabled=true, then `make kata m=mart_returning_daily`.


select
    cast(null as date)   as day,
    cast(null as bigint) as active_browsers,
    cast(null as bigint) as returning_browsers
from {{ ref('stg_events_clean') }}
where false  -- TODO
