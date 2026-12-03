# ADR 0017: dbt Core with dbt-duckdb is the transform layer, practised on synthetic data first

Date: 2026-12-03
Status: proposed

## Context

Order-, session- and browser-level logic lives in three Postgres views
(`analytics.orders`, `analytics.sessions`, `analytics.visitors`, ADR 0016)
and twenty metric queries (`docs/measurement/270-metric-queries.sql`), each
re-deriving what it needs. #267 recommended dbt Core with the `dbt-duckdb`
adapter for that shared logic. D11 on #265 deferred it for two reasons: it
would be the repository's first Python dependency, which is the owner's call,
and it had nowhere to run until #257's export exists.

The owner now wants the transform layer built, by hand, as practice in
analytics engineering. That answers the first reason. The second is answered
by running on synthetic data until #257 lands.

## Decision

`analytics/` holds a dbt Core 1.12 project on the `dbt-duckdb` adapter, with
versions pinned in `analytics/requirements.txt`. It reads `public.events`
columns from a Parquet file: by default a synthetic one that
`analytics/scripts/generate_synthetic.py` writes, together with answer files
worked out independently in Python. One worked model (`stg_events`) ships
enabled. Eight more ship as katas: disabled, each with a specification, unit
tests and an answer-file test, ported from the views and queries above.

A new workflow, `.github/workflows/analytics.yml`, builds the project on
synthetic data on every pull request that touches `analytics/`. It is
read-only and uses no secrets. A `.devcontainer/` lets the owner run dbt in a
Codespace from an iPad.

## Consequences

- The repository gains a Python toolchain beside Node. Only `analytics/` and
  its workflow use it; the site's build, tests and deploy are unchanged.
- Synthetic data never reaches the live store. Its files and answer seeds are
  generated, never committed (`analytics/.gitignore`).
- The learner snapshot (#257) is not enough to run these models on real
  data. Its `learner.events` view drops `id`, `received_at` and
  `is_internal`, and dedupe, R2 windowing and internal-traffic removal need
  all three. Real runs read an owner-only export instead
  (`RAW_EVENTS_PATH`, see `analytics/README.md`), and publish marts, not raw
  rows. #257's design should add that export when it is refined.
- The Postgres views stay the source of truth until a model matches its view
  row for row on real data. Retiring a view is a later ADR.
- dbt v2 (the Rust engine) bundles a DuckDB driver that cannot load the
  extensions this project uses to read Parquet yet, so the project stays on
  dbt Core 1.x until it can.

## Alternatives rejected

- **Keep the Postgres views and add more.** Nothing tests them except the
  migration suite, and every metric query still re-derives its own logic.
- **dbt on Postgres (`dbt-postgres`) against the live store.** It needs a
  credentialed connection from CI to production, which is a privilege this
  project has avoided (ADR 0005), and it would put model builds on the free
  plan's limits.
- **dbt v2 on its bundled DuckDB driver.** It cannot load the Parquet
  extension yet.
- **SQLMesh.** A good tool, but dbt is what the target job postings name.
