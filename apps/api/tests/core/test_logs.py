import json
import logging

import pytest
from fastapi.testclient import TestClient

from app.core.logs import JsonFormatter


def test_spec009_log_lines_are_json_with_extra_fields() -> None:
    record = logging.LogRecord("app.request", logging.INFO, "", 0, "request status=%s", (200,), None)
    record.route = "/api/health"
    record.status = 200

    line = json.loads(JsonFormatter().format(record))

    assert line["message"] == "request status=200"
    assert (line["level"], line["logger"]) == ("INFO", "app.request")
    assert (line["route"], line["status"]) == ("/api/health", 200)


def test_spec009_request_log_carries_route_status_and_ms(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO)

    client.get("/api/health")

    [record] = [record for record in caplog.records if record.name == "app.request"]
    line = json.loads(JsonFormatter().format(record))
    assert (line["method"], line["route"], line["status"]) == ("GET", "/api/health", 200)
    assert isinstance(line["ms"], float)
