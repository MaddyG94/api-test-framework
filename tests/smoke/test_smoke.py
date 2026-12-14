import pytest

from core.assertions import assert_response_time, assert_schema, assert_status
from schemas.reqres_schema import LIST_USERS_SCHEMA, LOGIN_SCHEMA

pytestmark = pytest.mark.smoke


def test_list_users_returns_200_within_limit(users_service, config):
    response = users_service.list_users(page=2)
    assert_status(response, 200)
    assert_response_time(response, config["max_response_time"])
    assert_schema(response.json(), LIST_USERS_SCHEMA)


def test_login_returns_token(auth_service):
    response = auth_service.login({"email": "eve.holt@reqres.in", "password": "cityslicka"})
    assert_status(response, 200)
    assert_schema(response.json(), LOGIN_SCHEMA)
