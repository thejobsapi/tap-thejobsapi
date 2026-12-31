# tap-thejobsapi

Load a snapshot of employer postings from [The Jobs API](https://thejobsapi.com/) into a Singer target or a Meltano pipeline. A job board can use it to check job titles, employer names, descriptions, dates and application links before building a larger import.

## Try the public US sample

Use Python 3.11 or newer in a virtual environment.

```sh
python -m pip install git+https://github.com/thejobsapi/tap-thejobsapi.git
tap-thejobsapi --discover > catalog.json
tap-thejobsapi > jobs.jsonl
```

The default stream, `sample_jobs`, reads up to 100 postings without a key. Set `max_records` to 500 for the full daily US sample. Keep the original posting URL even when there is no separate application link. The sample rotates. A missing job does not establish that it closed.

## Run a search on your server

Store your own key in your server's secret manager. Set `TAP_THEJOBSAPI_API_KEY` in the environment and use a separate catalog for the live stream, `jobs`.

```sh
export TAP_THEJOBSAPI_LIVE=true
export TAP_THEJOBSAPI_COUNTRY=CA
export TAP_THEJOBSAPI_QUERY=nurse
export TAP_THEJOBSAPI_MAX_RECORDS=50
tap-thejobsapi --config ENV --discover > live-catalog.json
tap-thejobsapi --config ENV --catalog live-catalog.json > nurse-jobs.jsonl
```

The same settings work as lower-case keys in Meltano. Live mode consumes your plan's requests and job allowance. It reads one [supported country](https://thejobsapi.com/docs/jobs) per run, defaulting to US. The query is optional. Run separate jobs per country with separate destinations or upsert on country and ID. Repeated runs read a fresh snapshot. Use the [expiry feed](https://thejobsapi.com/docs) for closures.

The tap follows the server's cursor even after a short page. HTTP errors, incomplete pages and repeated cursors fail the run. Check the exit status before replacing an existing dataset. A capped snapshot may be partial. Follow the [data terms](https://thejobsapi.com/terms) when storing and displaying postings.

## Test locally

From this checkout, run `python -m pip install -e . pytest` and `python -m pytest -q`. The unit tests use simulated responses. The MIT license covers the connector code only.

## Load the US sample into DuckDB with dlt

From a checkout of this repository, run the following in a virtual environment.

```sh
python -m pip install . 'dlt[duckdb]'
tap-thejobsapi > jobs.jsonl && python examples/sample_to_duckdb.py jobs.jsonl
```

The [example](examples/sample_to_duckdb.py) prints a count of jobs and distinct employer names. It merges into `jobs_demo.duckdb` using country and job ID. Loading the same export again updates matching rows. Within one file, the last record for each key wins. The table accumulates observations across days, so its count can exceed the current sample size.

To inspect the results, open the database in DuckDB and run

```sql
SELECT organization, count(*) AS sampled_jobs
FROM hiring.sample_jobs
GROUP BY organization
ORDER BY sampled_jobs DESC, organization
LIMIT 10;
```

Keep the export and database local. The example accepts only the sample stream. It was tested with dlt 1.34.0 and DuckDB 2.0.1.
