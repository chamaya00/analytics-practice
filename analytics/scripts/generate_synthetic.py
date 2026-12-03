"""Generate a synthetic copy of public.events with known answers.

Why this exists
---------------
The live store has very little traffic yet, and practice needs volume and
edge cases. This script fakes a month of visitors walking the site's funnel,
in the same columns and event shapes as `public.events`
(supabase/migrations/, src/lib/tracking.ts). It also works out the right
answers in plain Python, independently of any SQL, and writes them as dbt
seeds. Each kata's test compares your model with those answers, so a green
test means your SQL agrees with a second, separate implementation.

Planted problems (each one is something a real pipeline has to handle):

- **Internal traffic.** A few visitors have `is_internal = true` on only SOME
  of their rows. `events_clean` drops a visitor if ANY row is internal.
- **Re-delivered rows.** About 0.5% of rows appear twice with the same `id`.
  The live store's primary key refuses these, but a warehouse table loaded
  from files has no such guard, so staging dedupes on `id`.
- **Late rows.** About 2% of rows arrive 1-20 hours after they happened. The
  store accepts a row up to a day late (rule R2), so days are counted on
  `received_at`, and some rows land on the next day.
- **Skewed clocks.** About 5% of browsers have a device clock that is a few
  minutes off, so `occurred_at` disagrees with `received_at`.
- **Old clients.** About 3% of sessions come from a build before #270, with
  `seq` and `build` null.

Nothing here ever touches the live store. Output goes to analytics/data/ and
analytics/seeds/, both ignored by git.

Usage: python analytics/scripts/generate_synthetic.py [--visitors 2500]
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import uuid
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
SEED_DIR = ROOT / "seeds"

START = datetime(2026, 11, 3, tzinfo=timezone.utc)
DAYS = 28

CITIES = {
    "sf": ("USD", ["mission-taqueria", "north-beach-pizzeria", "golden-lotus-dim-sum", "bay-grain-bowls"]),
    "hcmc": ("VND", ["ben-thanh-banh-mi", "saigon-pho-quan", "com-tam-quan-nha", "bun-cha-co-ba"]),
    "la": ("USD", ["boyle-heights-taco-window", "koreatown-charcoal-house", "thai-town-boat-noodle-house", "glendale-lavash-bakery"]),
}
CITY_WEIGHTS = [("sf", 0.45), ("hcmc", 0.35), ("la", 0.20)]

# (name, referrer_host, utm_source, utm_medium, utm_campaign, weight)
SOURCES = [
    ("linkedin", "linkedin.com", "linkedin", "social", "soft_launch", 0.40),
    ("(direct)", "(none)", "(none)", "(none)", "(none)", 0.35),
    ("reddit.com", "reddit.com", "(none)", "(none)", "(none)", 0.10),
    ("google.com", "google.com", "(none)", "(none)", "(none)", 0.15),
]

# Planted step-through rates. The answers are counted from what was actually
# generated, not from these, so sampling noise can't make a test flaky.
P_RESTAURANT = 0.62
P_CART = 0.55
P_CHECKOUT = 0.65
P_ORDER = 0.50
P_RETURN = 0.35


def pick(rng: random.Random, weighted):
    r = rng.random()
    acc = 0.0
    for item in weighted:
        acc += item[-1]
        if r <= acc:
            return item
    return weighted[-1]


def new_id(rng: random.Random) -> str:
    return str(uuid.UUID(int=rng.getrandbits(128), version=4))


def iso(ts: datetime) -> str:
    return ts.strftime("%Y-%m-%d %H:%M:%S.%f")


def source_label(referrer: str, utm_source: str) -> str:
    """The same precedence as analytics.sessions.source."""
    if utm_source not in ("(none)", "(invalid)"):
        return utm_source
    if referrer in ("(self)", "(invalid)"):
        return referrer
    if referrer != "(none)":
        return referrer
    return "(direct)"


def generate(n_visitors: int, seed: int):
    rng = random.Random(seed)
    rows = []

    def emit(visitor, session, name, true_ts, props, seq):
        latency = timedelta(seconds=rng.uniform(0.2, 3.0))
        if rng.random() < 0.02:
            latency = timedelta(hours=rng.uniform(1, 20))
        received = true_ts + latency
        occurred = true_ts + visitor["skew"]
        internal = visitor["internal"] and rng.random() < 0.5
        row = {
            "id": new_id(rng),
            "visitor_id": visitor["id"],
            "session_id": session["id"],
            "event_name": name,
            "occurred_at": iso(occurred),
            "received_at": iso(received),
            "props": json.dumps(props, separators=(",", ":"), sort_keys=True),
            "variant": None,
            "is_internal": internal,
            "seq": None if session["old_client"] else seq,
            "build": None if session["old_client"] else session["build"],
        }
        rows.append(row)
        return row

    for v in range(n_visitors):
        city = pick(rng, CITY_WEIGHTS)[0]
        visitor = {
            "id": new_id(rng),
            "city": city,
            "internal": v < 3,
            "skew": timedelta(minutes=rng.uniform(-10, 3)) if rng.random() < 0.05 else timedelta(0),
            "has_ordered": False,
        }
        day = rng.randrange(DAYS)
        first = True
        while day < DAYS:
            start = START + timedelta(days=day, seconds=rng.uniform(0, 86399))
            session = {
                "id": new_id(rng),
                "old_client": rng.random() < 0.03,
                "build": "%040x" % rng.getrandbits(160),
            }
            src = pick(rng, SOURCES)
            t = start
            seq = 0

            def step(name, props, gap=(5, 90)):
                nonlocal t, seq
                seq += 1
                row = emit(visitor, session, name, t, props, seq)
                t = t + timedelta(seconds=rng.uniform(*gap))
                return row

            step("session_started", {"referrer_host": src[1], "utm_source": src[2], "utm_medium": src[3], "utm_campaign": src[4]})
            if first:
                step("location_selected", {"city": city, "is_switch": False})
            currency, slugs = CITIES[city]
            step("home_viewed", {"city": city})
            if rng.random() < P_RESTAURANT:
                slug = rng.choice(slugs)
                step("restaurant_opened", {"city": city, "restaurant_slug": slug})
                if rng.random() < P_CART:
                    items = rng.randint(1, 4)
                    amount = rng.randint(15, 65) * 100 if currency == "USD" else rng.randint(80, 450) * 1000
                    cart = {"amount_minor": amount, "city": city, "currency": currency, "item_count": items}
                    step("cart_viewed", cart)
                    if rng.random() < P_CHECKOUT:
                        step("checkout_viewed", cart)
                        if not visitor["has_ordered"]:
                            step("sign_in_prompt_shown", {"surface": "checkout"})
                        if rng.random() < P_ORDER:
                            order_id = new_id(rng)
                            visitor["has_ordered"] = True
                            placed = step("order_placed", {
                                "amount_minor": amount,
                                "applied_voucher_ids": [],
                                "city": city,
                                "currency": currency,
                                "delivery_instructions": rng.choice(["leave_at_door", "hand_to_me", "meet_downstairs", "call_on_arrival"]),
                                "drop_off_preset": rng.choice(["home", "office", "front_desk"]),
                                "item_count": items,
                                "order_id": order_id,
                                "restaurant_slug": slug,
                                "saved_amount_minor": 0,
                                "thanks_voucher_amount_minor": 0,
                                "utensils": rng.random() < 0.5,
                                "vip_level": "none",
                                "vip_saved_amount_minor": 0,
                                "wallet_paid": rng.random() < 0.8,
                            }, gap=(20, 60))
                            placed_t = t
                            step("tracker_viewed", {"order_id": order_id, "minutes_since_order": 0.5, "view_number": 1}, gap=(300, 900))
                            if rng.random() < 0.9:
                                mins = round(rng.uniform(18, 40), 1)
                                t = placed_t + timedelta(minutes=mins)
                                step("order_delivered", {"order_id": order_id, "minutes_since_order": mins}, gap=(10, 60))
                                if rng.random() < 0.5:
                                    step("rating_submitted", {"order_id": order_id, "stars": rng.randint(3, 5), "tags": []})
                                if rng.random() < 0.4:
                                    step("driver_rating_submitted", {"order_id": order_id, "stars": rng.randint(3, 5)})
                                if rng.random() < 0.3:
                                    tip = rng.choice([100, 200, 300]) if currency == "USD" else rng.choice([10000, 20000, 30000])
                                    step("tip_sent", {"currency": currency, "order_id": order_id, "tip_amount_minor": tip})
            first = False
            if rng.random() >= P_RETURN:
                break
            day += rng.randint(1, 10)

    # Re-delivered rows: same id, same content.
    dupes = [dict(r) for r in rows if rng.random() < 0.005]
    rows.extend(dupes)
    rng.shuffle(rows)
    return rows


def answers(rows):
    """The right answers, worked out in Python, independent of any SQL."""
    internal_visitors = {r["visitor_id"] for r in rows if r["is_internal"]}
    seen, clean = set(), []
    for r in sorted(rows, key=lambda r: r["received_at"]):
        if r["id"] in seen:
            continue
        seen.add(r["id"])
        if r["visitor_id"] not in internal_visitors:
            clean.append(r)
    for r in clean:
        r["day"] = r["received_at"][:10]
        r["p"] = json.loads(r["props"])
    clean.sort(key=lambda r: (r["received_at"], r["id"]))

    # k1: the clean event ids
    k1 = [{"event_id": r["id"]} for r in clean]

    # k2 / k4: orders
    orders = {}
    for r in clean:
        if r["event_name"] == "order_placed" and r["p"]["order_id"] not in orders:
            p = r["p"]
            orders[p["order_id"]] = {
                "order_id": p["order_id"], "visitor_id": r["visitor_id"], "session_id": r["session_id"],
                "placed_day": r["day"], "city": p["city"], "currency": p["currency"],
                "restaurant_slug": p["restaurant_slug"], "amount_minor": p["amount_minor"],
                "item_count": p["item_count"], "wallet_paid": str(p["wallet_paid"]).lower(),
                "restaurant_stars": None, "driver_stars": None, "tip_amount_minor": None,
            }
    firsts = {"rating_submitted": "restaurant_stars", "driver_rating_submitted": "driver_stars", "tip_sent": "tip_amount_minor"}
    for r in clean:
        col = firsts.get(r["event_name"])
        if col and r["p"]["order_id"] in orders and orders[r["p"]["order_id"]][col] is None:
            orders[r["p"]["order_id"]][col] = r["p"]["stars" if col != "tip_amount_minor" else "tip_amount_minor"]
    k2 = [{k: o[k] for k in ("order_id", "visitor_id", "session_id", "placed_day", "city", "currency", "restaurant_slug", "amount_minor", "item_count", "wallet_paid")} for o in orders.values()]
    k4 = list(orders.values())

    # k3: sessions
    sess = defaultdict(list)
    for r in clean:
        sess[r["session_id"]].append(r)
    k3 = []
    for sid, evs in sess.items():
        starts = sorted([e for e in evs if e["event_name"] == "session_started"], key=lambda e: (e["occurred_at"], e["id"]))
        src = source_label(starts[0]["p"]["referrer_host"], starts[0]["p"]["utm_source"]) if starts else "(unknown)"
        order_ids = {e["p"]["order_id"] for e in evs if e["event_name"] == "order_placed"}
        k3.append({
            "session_id": sid, "visitor_id": evs[0]["visitor_id"], "session_day": evs[0]["day"],
            "event_rows": len(evs), "source": src,
            "ordered": str(bool(order_ids)).lower(), "orders": len(order_ids),
        })

    # k5: visitors
    vis = defaultdict(list)
    for r in clean:
        vis[r["visitor_id"]].append(r)
    orders_by_visitor = defaultdict(int)
    for o in orders.values():
        orders_by_visitor[o["visitor_id"]] += 1
    k5 = []
    for vid, evs in vis.items():
        starts = sorted([e for e in evs if e["event_name"] == "session_started"], key=lambda e: (e["occurred_at"], e["id"]))
        k5.append({
            "visitor_id": vid, "first_seen_day": evs[0]["day"],
            "active_days": len({e["day"] for e in evs}),
            "sessions": len({e["session_id"] for e in evs}),
            "first_touch_source": source_label(starts[0]["p"]["referrer_host"], starts[0]["p"]["utm_source"]) if starts else "(unknown)",
            "orders": orders_by_visitor[vid],
        })

    # k6: daily funnel, distinct browsers per received day per step
    steps = [("home_viewed", "s1_home"), ("restaurant_opened", "s2_restaurant"), ("cart_viewed", "s3_cart"),
             ("checkout_viewed", "s4_checkout"), ("order_placed", "s5_order")]
    funnel = defaultdict(lambda: defaultdict(set))
    for r in clean:
        for ev, col in steps:
            if r["event_name"] == ev:
                funnel[r["day"]][col].add(r["visitor_id"])
    k6 = [{"day": d, **{col: len(funnel[d][col]) for _, col in steps}} for d in sorted(funnel)]

    # k7: returning browsers: active on D and on some day in [D-7, D-1]
    active = defaultdict(set)
    for r in clean:
        active[r["day"]].add(r["visitor_id"])
    k7 = []
    for d in sorted(active):
        dd = datetime.strptime(d, "%Y-%m-%d")
        prior = set()
        for i in range(1, 8):
            prior |= active.get((dd - timedelta(days=i)).strftime("%Y-%m-%d"), set())
        k7.append({"day": d, "active_browsers": len(active[d]), "returning_browsers": len(active[d] & prior)})

    return {"k1_clean_event_ids": k1, "k2_order_placed": k2, "k3_sessions": k3, "k4_orders": k4,
            "k5_visitors": k5, "k6_funnel_daily": k6, "k7_returning_daily": k7}


def write_csv(path: Path, rows, fieldnames):
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if r.get(k) is None else r[k]) for k in fieldnames})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--visitors", type=int, default=2500)
    ap.add_argument("--seed", type=int, default=20261203)
    args = ap.parse_args()

    rows = generate(args.visitors, args.seed)
    DATA_DIR.mkdir(exist_ok=True)
    SEED_DIR.mkdir(exist_ok=True)

    cols = ["id", "visitor_id", "session_id", "event_name", "occurred_at", "received_at", "props", "variant", "is_internal", "seq", "build"]
    csv_path = DATA_DIR / "events.csv"
    write_csv(csv_path, rows, cols)

    import duckdb  # installed with dbt-duckdb

    duckdb.sql(f"""
        copy (
          select id, visitor_id, session_id, event_name,
                 cast(occurred_at as timestamp) as occurred_at,
                 cast(received_at as timestamp) as received_at,
                 props, cast(variant as varchar) as variant,
                 cast(is_internal as boolean) as is_internal,
                 cast(seq as integer) as seq, cast(build as varchar) as build
          from read_csv('{csv_path}', header = true, all_varchar = true)
        ) to '{DATA_DIR / "events.parquet"}' (format parquet)
    """)
    csv_path.unlink()

    expected = answers(rows)
    for name, table in expected.items():
        write_csv(SEED_DIR / f"expected_{name}.csv", table, list(table[0].keys()))

    print(f"wrote {len(rows)} events to {DATA_DIR / 'events.parquet'} and {len(expected)} answer files to {SEED_DIR}")


if __name__ == "__main__":
    main()
