-- KATA 6: mart_funnel_daily                                 (katas/README.md)
--
-- Build: for each received day, how many distinct browsers reached each step.
-- Grain: one row per day that had any funnel event.
--
-- Columns: day, s1_home (home_viewed), s2_restaurant (restaurant_opened),
--   s3_cart (cart_viewed), s4_checkout (checkout_viewed), s5_order (order_placed)
--
-- This is a SIMPLIFIED M4: each step is counted on its own. The real M4 in
-- docs/measurement/270-metric-queries.sql follows the same browsers from
-- step to step. Stretch goal once this passes: write the real one as a
-- second model, and explain in two sentences why the numbers differ.
--
-- To start: enabled=true, then `make kata m=mart_funnel_daily`.


select
    cast(null as date)   as day,
    cast(null as bigint) as s1_home,
    cast(null as bigint) as s2_restaurant,
    cast(null as bigint) as s3_cart,
    cast(null as bigint) as s4_checkout,
    cast(null as bigint) as s5_order
from {{ ref('stg_events_clean') }}
where false  -- TODO
