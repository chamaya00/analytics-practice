-- KATA 1: stg_events_clean                                  (katas/README.md)
--
-- Build: stg_events without any visitor who has at least one internal row.
-- Grain: one row per event id, like stg_events.
-- Port of: public.events_clean in
--   supabase/migrations/20261003000000_second_pass_readiness.sql
--
-- The rule that trips people up: it is not "drop the internal rows". One
-- internal row marks the whole browser as yours, so every row of that
-- browser goes, including the ones flagged false.
--
-- To start: change enabled=false to enabled=true, then run
--   make kata m=stg_events_clean
-- It fails until you finish. Done when every test on it passes.
--
-- Think about: NOT IN vs NOT EXISTS. What does NOT IN do if the subquery
-- returns a null?


select *
from {{ ref('stg_events') }}
where false  -- TODO: replace with the real filter
