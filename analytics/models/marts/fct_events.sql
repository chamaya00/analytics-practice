-- KATA 8: fct_events (incremental)                          (katas/README.md)
--
-- Build: every clean event, but built incrementally. The first run loads
-- everything. Later runs only process recent rows and merge them in on
-- event_id.
--
-- The catch: the store accepts a row up to a day after it happened (R2), so
-- "rows newer than the newest I have" misses late arrivals. Reprocess a
-- window instead: rows received in the day before the newest row you
-- already hold.
--
-- Already set: materialized='incremental', unique_key, delete+insert.
-- Your part: the filter inside the is_incremental() block below. In it,
-- `this` (in double curly braces) is the table as it stands before the run.
-- Comments are still Jinja: never write a Jinja tag inside one.
--
-- To start: enabled=true, then `make kata m=fct_events`. Then run it a
-- second time: the incremental branch only runs once the table exists.

{{ config(
    materialized='incremental',
    unique_key='event_id',
    incremental_strategy='delete+insert'
) }}

select * from {{ ref('stg_events_clean') }}

{% if is_incremental() %}
where true  -- TODO: only the rows a late arrival could have touched
{% endif %}
