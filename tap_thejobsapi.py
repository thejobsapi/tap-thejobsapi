"""A bounded job search snapshot for Singer targets."""

import requests
from singer_sdk import Stream, Tap

BASE = "https://api.thejobsapi.com/v1"


def read_jobs(config, fetch=requests.get):
    country = config.get("country", "US").upper()
    query = config.get("query", "").strip()
    live = config.get("live", False)
    key = config.get("api_key", "").strip()
    if live and not key:
        raise ValueError("Live searches require an API key.")
    if not live and (country != "US" or query):
        raise ValueError("The demo is an unfiltered US sample. Enable live for filters.")
    params = {"country": country} if live else {}
    if query:
        params["q"] = query
    headers = {"Authorization": f"Bearer {key}"} if live else {}
    endpoint = BASE + ("/jobs" if live else "/demo/jobs")
    remaining = config.get("max_records", 100)
    params["limit"] = min(100, remaining)
    seen = set()
    while remaining > 0:
        response = fetch(endpoint, params=dict(params), headers=headers,
                         timeout=(10, 60), allow_redirects=False)
        if response.status_code != 200:
            raise RuntimeError(f"Job search returned HTTP {response.status_code}")
        data = response.json()
        if not isinstance(data.get("jobs"), list) or "next_cursor" not in data:
            raise ValueError("Incomplete jobs response")
        for job in data["jobs"]:
            if job.get("id") is None or not job.get("url") or not job.get("country"):
                raise ValueError("Posting lacks an ID, country or original link")
            yield {field: job.get(field) for field in FIELDS} | {"id": str(job["id"])}
            remaining -= 1
            if not remaining:
                return
        cursor = data["next_cursor"]
        if cursor is None:
            return
        if not cursor or cursor in seen:
            raise ValueError("Invalid or repeated pagination cursor")
        seen.add(cursor)
        params["cursor"] = cursor


FIELDS = ("title", "organization", "country", "url", "apply_url", "posted_at",
          "updated_at", "description_text", "source", "status")


class Jobs(Stream):
    primary_keys = ("country", "id")
    schema = {
        "type": "object",
        "properties": {
            "id": {"type": "string"},
            **{field: {"type": ["string", "null"]} for field in FIELDS},
        },
    }

    def get_records(self, context):
        yield from read_jobs(self.config)


class JobsTap(Tap):
    name = "tap-thejobsapi"
    config_jsonschema = {
        "type": "object",
        "properties": {
            "live": {"type": "boolean", "default": False},
            "api_key": {"type": "string", "secret": True},
            "country": {"type": "string", "pattern": "^[A-Za-z]{2}$", "default": "US"},
            "query": {"type": "string", "default": ""},
            "max_records": {"type": "integer", "minimum": 1, "default": 100},
        },
    }

    def discover_streams(self):
        name = "jobs" if self.config.get("live") else "sample_jobs"
        return [Jobs(self, name=name)]


cli = JobsTap.cli
