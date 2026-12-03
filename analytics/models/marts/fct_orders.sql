-- KATA 4: fct_orders                                        (katas/README.md)
--
-- Build: one row per order, with what happened after it was placed.
-- Port of: analytics.orders (a subset of its columns).
--
-- Columns: everything in stg_order_placed except placed_rows, plus
--   restaurant_stars  stars on the order's FIRST rating_submitted
--   driver_stars      stars on its FIRST driver_rating_submitted
--   tip_amount_minor  amount on its FIRST tip_sent
-- "First" means by received_at, then event_id. An order nobody rated
-- keeps nulls.
--
-- Watch for fan-out: if an order has two ratings and you join both, the
-- order shows up twice. The unique test on order_id will tell you.
--
-- To start: enabled=true, then `make kata m=fct_orders`.


select
    o.* exclude (placed_rows),
    cast(null as integer) as restaurant_stars,
    cast(null as integer) as driver_stars,
    cast(null as bigint)  as tip_amount_minor
from {{ ref('stg_order_placed') }} o
where false  -- TODO
