# Shortcuts. Run from analytics/. Each line is the plain command too.
export DBT_PROFILES_DIR := .

data:        ## make synthetic events and the answer files
	python scripts/generate_synthetic.py

build: data  ## load answers, build every enabled model, run every test
	dbt build

kata:        ## build one model, what it reads, and its tests: make kata m=stg_events_clean
	dbt seed && dbt build --select +$(m)

clean:
	rm -rf target logs data/*.duckdb
