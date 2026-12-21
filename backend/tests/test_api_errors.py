"""Exercise the HTTP boundary and keep internal exception text out of responses."""
import pytest
from fastapi.testclient import TestClient

from app import main
from app.algorithms.validation import DungeonValidationError
from app.api_errors import ErrorResponse
from app.generators.pipeline import GenerationFailed
from app.models.search_stats import SearchStats

URL = "/api/v1/dungeons"
client = TestClient(main.app)


def error_detail(response, status, code):
    assert response.status_code == status, response.text
    assert response.headers["content-type"].startswith("application/json")
    detail = ErrorResponse.model_validate(response.json()).detail
    assert detail.code == code
    assert detail.message
    return detail


def test_invalid_settings_never_reach_generator(monkeypatch):
    def unexpected(*args, **kwargs):
        pytest.fail("Invalid settings reached the generator")

    monkeypatch.setattr(main, "generate_dungeon", unexpected)
    response = client.post(URL, json={"rooms": 101, "max_degree": 1})
    detail = error_detail(response, 422, "invalid_request")
    assert {issue.field for issue in detail.issues} == {"rooms", "max_degree"}
    assert detail.attempts is None


def test_missing_body():
    detail = error_detail(client.post(URL), 422, "invalid_request")
    assert detail.issues[0].field == "body"


def test_malformed_json():
    response = client.post(URL, content='{"rooms":', headers={"Content-Type": "application/json"})
    detail = error_detail(response, 422, "invalid_request")
    assert detail.issues[0].field == "body"


def test_generation_failure_counts_attempts(monkeypatch):
    def fail(*args, **kwargs):
        raise GenerationFailed([SearchStats(), SearchStats()])

    monkeypatch.setattr(main, "generate_dungeon", fail)
    detail = error_detail(client.post(URL, json={}), 409, "generation_failed")
    assert detail.attempts == 2


@pytest.mark.parametrize("error,code", [
    (DungeonValidationError, "invalid_dungeon"),
    (RuntimeError, "internal_error"),
])
def test_internal_details_stay_on_server(monkeypatch, error, code):
    def fail(*args, **kwargs):
        raise error("internal diagnostic 12345")

    monkeypatch.setattr(main, "generate_dungeon", fail)
    # Inspect the actual HTTP 500 instead of re-raising the server exception.
    with TestClient(main.app, raise_server_exceptions=False) as browser:
        response = browser.post(URL, json={})
    error_detail(response, 500, code)
    assert "internal diagnostic 12345" not in response.text
    assert "Traceback" not in response.text


def test_documented_errors():
    responses = client.get("/openapi.json").json()["paths"][URL]["post"]["responses"]
    for status in ("409", "422", "500"):
        schema = responses[status]["content"]["application/json"]["schema"]
        assert schema["$ref"].endswith("/ErrorResponse")

def test_invalid_relaxation_level():

    response = client.post(
        URL,
        json={
            "rooms": 20,
            "level": "impossible"
        }
    )

    data = response.json()

    assert response.status_code == 422

    assert data["detail"]["code"] == "invalid_request"
    # TODO: Verify the error code equals "invalid_request".
    assert data["detail"]["issues"][0]["field"] == "level"
    # TODO: Verify the first issue's field equals "level".