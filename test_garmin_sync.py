import asyncio
import importlib
from pathlib import Path
from unittest.mock import AsyncMock, Mock

import pytest


@pytest.fixture
def garmin(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).parent / "run_page"))
    return importlib.import_module("garmin_sync")


def test_fetch_data_returns_successful_retry(garmin):
    client = garmin.Garmin.__new__(garmin.Garmin)
    client.headers = {}
    expected = [{"activityId": 42}]
    response = Mock(status_code=200)
    response.json.return_value = expected
    client.req = Mock(get=AsyncMock(side_effect=[TimeoutError(), response]))
    assert asyncio.run(client.fetch_data("https://example.invalid")) == expected
    assert client.req.get.await_count == 2


def test_fetch_data_stops_after_one_retry(garmin):
    client = garmin.Garmin.__new__(garmin.Garmin)
    client.headers = {}
    client.req = Mock(get=AsyncMock(side_effect=TimeoutError()))
    with pytest.raises(garmin.GarminConnectConnectionError):
        asyncio.run(client.fetch_data("https://example.invalid"))
    assert client.req.get.await_count == 2


def test_sync_downloads_only_new_ids_across_pages(garmin, monkeypatch):
    client = Mock()
    client.get_activities = AsyncMock(
        side_effect=[
            [{"activityId": 41}, {"activityId": 42}],
            [{"activityId": 42}, {"activityId": 43}],
            [],
        ]
    )
    client.get_activity_summary = AsyncMock(
        return_value={"activityName": "Synthetic run"}
    )
    client.req.aclose = AsyncMock()
    downloader = AsyncMock()
    monkeypatch.setattr(garmin, "Garmin", lambda *_args: client)
    monkeypatch.setattr(garmin, "download_garmin_data", downloader)
    monkeypatch.setattr(garmin, "get_garmin_summary_infos", lambda *_args: {})

    ids, titles = asyncio.run(
        garmin.download_new_activities("unused", "COM", ["41"], True, "", "gpx")
    )
    assert set(ids) == {"42", "43"}
    assert titles == {"42": "Synthetic run", "43": "Synthetic run"}
    assert {call.args[1] for call in downloader.await_args_list} == {"42", "43"}
    assert downloader.await_count == 2
    assert [call.args[0] for call in client.get_activities.await_args_list] == [
        0,
        100,
        200,
    ]
    client.req.aclose.assert_awaited_once()
