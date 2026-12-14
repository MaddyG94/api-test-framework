import pytest

from core.assertions import assert_schema, assert_status
from schemas.reqres_schema import ERROR_SCHEMA, LOGIN_SCHEMA, REGISTER_SCHEMA

pytestmark = pytest.mark.regression


def test_register_success(auth_service):
    response = auth_service.register({"email": "eve.holt@reqres.in", "password": "pistol"})
    assert_status(response, 200)
    assert_schema(response.json(), REGISTER_SCHEMA)


@pytest.mark.negative
def test_register_missing_password(auth_service):
    response = auth_service.register({"email": "sydney@fife"})
    assert_status(response, 400)
    assert_schema(response.json(), ERROR_SCHEMA)


def test_login_success(auth_service):
    response = auth_service.login({"email": "eve.holt@reqres.in", "password": "cityslicka"})
    assert_status(response, 200)
    assert_schema(response.json(), LOGIN_SCHEMA)


@pytest.mark.negative
def test_login_missing_password(auth_service):
    response = auth_service.login({"email": "peter@klaven"})
    assert_status(response, 400)
    assert response.json() == {"error": "Missing password"}
