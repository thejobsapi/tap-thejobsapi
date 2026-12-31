from unittest.mock import Mock

import pytest

from tap_thejobsapi import read_jobs


def page(cursor, *ids):
    jobs = [{"id": i, "url": f"https://example.org/{i}", "country": "CA",
             "description_text": "Test job"} for i in ids]
    return Mock(status_code=200, json=lambda: {"next_cursor": cursor, "jobs": jobs})


def test_demo_keeps_keys_off_the_wire():
    get = Mock(return_value=page(None, 1))
    row, = read_jobs({"api_key": "unused"}, get)
    assert get.call_args.args[0].endswith("/demo/jobs")
    assert get.call_args.kwargs["headers"] == {}
    assert row["url"] and row["apply_url"] is None and row["description_text"] == "Test job"


def test_short_and_empty_pages():
    get = Mock(side_effect=[page("a+/=", 1), page("z"), page(None, 2, 3)])
    config = dict(live=True, api_key="example", query="nurse", country="ca", max_records=2)
    assert [r["id"] for r in read_jobs(config, get)] == ["1", "2"]
    assert get.call_args_list[1].kwargs["params"] == dict(country="CA", q="nurse", limit=2, cursor="a+/=")
    assert get.call_args.kwargs["headers"] == {"Authorization": "Bearer example"}


@pytest.mark.parametrize("config", [{"live": True}, {"country": "GB"}, {"query": "driver"}])
def test_invalid_config(config):
    get = Mock()
    with pytest.raises(ValueError):
        list(read_jobs(config, get))
    get.assert_not_called()


def test_repeated_cursor():
    with pytest.raises(ValueError, match="cursor"):
        list(read_jobs({}, Mock(return_value=page("same"))))


def test_quota_error_stops():
    get = Mock(return_value=Mock(status_code=429))
    with pytest.raises(RuntimeError, match="429"):
        list(read_jobs({}, get))
    assert get.call_count == 1


def test_incomplete_page():
    with pytest.raises(ValueError):
        list(read_jobs({}, Mock(return_value=Mock(status_code=200, json=lambda: {"jobs": []}))))
