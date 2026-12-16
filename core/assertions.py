import allure
from jsonschema import ValidationError, validate


def assert_status(response, expected: int):
    with allure.step(f"Assert status code is {expected}"):
        assert response.status_code == expected, (
            f"Expected {expected}, got {response.status_code} for "
            f"{response.request.method} {response.url}. Body: {response.text[:500]}"
        )


def assert_schema(data, schema: dict):
    with allure.step("Assert response matches JSON schema"):
        try:
            validate(instance=data, schema=schema)
        except ValidationError as exc:
            raise AssertionError(f"Schema validation failed: {exc.message}") from exc


def assert_response_time(response, max_seconds: float):
    with allure.step(f"Assert response time <= {max_seconds}s"):
        elapsed = response.elapsed.total_seconds()
        assert elapsed <= max_seconds, f"Response took {elapsed:.2f}s (limit {max_seconds}s)"


def assert_header(response, name: str, contains: str | None = None):
    """Header present (case-insensitive); optionally check its value contains a string."""
    with allure.step(f"Assert header '{name}'" + (f" contains '{contains}'" if contains else " is present")):
        assert name in response.headers, f"Header '{name}' missing. Got: {list(response.headers)}"
        if contains is not None:
            assert contains in response.headers[name], (
                f"Header '{name}' is '{response.headers[name]}', expected it to contain '{contains}'"
            )


def assert_one_of(value, allowed):
    with allure.step(f"Assert {value!r} is one of {list(allowed)!r}"):
        assert value in allowed, f"{value!r} not in {list(allowed)!r}"


def assert_json_contains(actual: dict, expected: dict):
    """Postman's `to.deep.include`: every expected key/value must be present in actual."""
    with allure.step(f"Assert response contains {list(expected)}"):
        for key, value in expected.items():
            assert key in actual, f"Key '{key}' missing from response"
            assert actual[key] == value, f"'{key}': expected {value!r}, got {actual[key]!r}"


def assert_iso_timestamp(value):
    """createdAt / updatedAt must be ISO-8601, e.g. 2026-12-14T10:15:30.123Z."""
    from datetime import datetime

    with allure.step("Assert value is an ISO-8601 timestamp"):
        try:
            datetime.fromisoformat(value.replace("Z", "+00:00"))
        except (ValueError, AttributeError) as exc:
            raise AssertionError(f"Not an ISO-8601 timestamp: {value!r}") from exc
