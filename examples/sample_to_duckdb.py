"""Merge a completed sample_jobs export into a local DuckDB database."""

import json
import sys
from pathlib import Path

import dlt


def sample_rows(path):
    # Validate the whole bounded sample before beginning a load.
    rows = {}
    with path.open(encoding="utf-8") as source:
        for line in source:
            message = json.loads(line)
            if message["type"] != "RECORD":
                continue
            if message["stream"] != "sample_jobs":
                raise ValueError("Expected the public sample_jobs stream")
            job = message["record"]
            rows[(job["country"], job["id"])] = job
    if not rows:
        raise ValueError("No sample jobs to load")
    return list(rows.values())


def load(path):
    rows = sample_rows(path)
    pipeline = dlt.pipeline(
        pipeline_name="jobs_demo", destination="duckdb", dataset_name="hiring"
    )
    pipeline.run(
        rows, table_name="sample_jobs", primary_key=["country", "id"],
        write_disposition="merge",
    )
    with pipeline.sql_client() as db:
        print(db.execute_sql(
            "SELECT country, count(*) AS jobs, count(DISTINCT organization) AS employers "
            "FROM hiring.sample_jobs GROUP BY country ORDER BY country"
        ))


if __name__ == "__main__":
    load(Path(sys.argv[1]))
