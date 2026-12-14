import pytest

from core.assertions import assert_json_contains, assert_status

pytestmark = [pytest.mark.data_driven, pytest.mark.regression]


def test_create_user_data_driven(users_service, create_data):
    response = users_service.create_user(create_data["payload"])
    assert_status(response, 201)
    assert_json_contains(response.json(), create_data["payload"])


def test_user_lookup_data_driven(users_service, lookup_data):
    response = users_service.get_user(lookup_data["user_id"])
    assert_status(response, lookup_data["expected_status"])
    if lookup_data["expected_status"] == 200:
        user = response.json()["data"]
        assert user["id"] == lookup_data["user_id"]
        if "expected_email" in lookup_data:
            assert user["email"] == lookup_data["expected_email"]
    else:
        assert response.json() == {}


def test_login_data_driven(auth_service, login_data):
    response = auth_service.login(login_data["payload"])
    assert_status(response, login_data["expected_status"])
    body = response.json()
    assert login_data["expect_key"] in body
    if "expected_error" in login_data:
        assert body["error"] == login_data["expected_error"]
