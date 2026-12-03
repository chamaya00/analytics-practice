# analytics/: the dbt project

This folder turns `public.events` into tested tables: staging, then
intermediate, then marts. It runs on synthetic data until the real export
exists (ADR 0017). It is also a practice set: eight of its models ship as
**katas** that you write yourself, with tests that tell you when you're right.

## Run it

**In a Codespace (works on an iPad):** on GitHub, open this repository, then
Code > Codespaces > Create codespace. Setup installs dbt and makes the
synthetic data. Then, in the terminal (it opens in `analytics/`):

```
make build      # make data, load the answer files, build everything enabled, run every test
make kata m=stg_events_clean   # build one kata and what it reads, run its tests
```

Stop the Codespace when you're done: free hours are counted while it runs.

**From your phone, without a terminal:** push a branch, open a pull request,
and the `analytics` check runs `dbt build` on synthetic data. Pass or fail
shows in the GitHub app, with the failing test's name in the log.

**On a laptop:** `python3 -m pip install -r requirements.txt`, then the
same `make` commands from this folder.

## How a kata works

1. Open the kata's `.sql` file and read the header: what to build, the
   grain, the columns, the rules, and which Postgres view it ports.
2. In the kata's `.yml` file, set **every** `enabled: false` to `true`.
   There is one for the model and one per unit test.
3. Run `make kata m=<model>`. It fails: the file is a stub.
4. Write the SQL until every test passes. Two kinds of test check you:
   - **Unit tests** (`unit_tests:` in the `.yml`): a handful of made-up rows
     for one edge case each. Their names say which case. They run first.
   - **The answer check** (`matches_expected`): your whole model against
     the answer file the generator wrote. A failure lists `missing` rows (in
     the answer, not in yours) and `unexpected` rows (in yours, not in the
     answer). The first few usually name the bug.
5. Open a pull request. CI runs the same build.

There are no solutions in the repository. When a kata passes, ask Claude for
a review of the diff: correct is the floor, not the bar.

| # | Model | Layer | What it teaches |
|---|---|---|---|
| 0 | `stg_events` (done, read it first) | staging | What staging is for; dedupe on a retry key |
| 1 | `stg_events_clean` | staging | Excluding by any-row rules; NOT IN vs NOT EXISTS |
| 2 | `stg_order_placed` | staging | JSON props to typed columns; one row per business key |
| 3 | `int_sessions` | intermediate | Grain, first-row picks, R2's two clocks, source precedence |
| 4 | `fct_orders` | marts | Joining facts without fan-out |
| 5 | `dim_visitors` | marts | First touch; zero vs null; moving shared logic into a macro |
| 6 | `mart_funnel_daily` | marts | Distinct counts per day; then the real M4 |
| 7 | `mart_returning_daily` | marts | Rolling windows; M3's 7-day lookback |
| 8 | `fct_events` | marts | Incremental models and late-arriving rows |

## The synthetic data

`scripts/generate_synthetic.py` fakes a month of about 2,500 browsers
walking the funnel, with the same columns and event shapes as
`public.events`. It plants the problems a real pipeline meets: internal
traffic flagged on only some rows, re-delivered rows, rows up to 20 hours
late, skewed device clocks, and old clients with no `seq`. Then it works
out every kata's answer in plain Python, separately from any SQL, and
writes the answers as dbt seeds.

The files go to `data/` and `seeds/`, and git ignores both. Nothing in this
folder ever writes to the live store.

## Running on real data

Not yet. Two things are needed first:

1. The store switched on (ADR 0005, owner checklist steps 1-5).
2. An owner-only export of `public.events` with every column. The learner
   snapshot (#257) drops `id`, `received_at` and `is_internal`, which
   dedupe, R2 and `events_clean` all need, so it can't feed these models.

Then: `RAW_EVENTS_PATH=/path/to/events.parquet dbt build --target live`.
Never commit that file: its rows carry real visitor and session ids.
