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
