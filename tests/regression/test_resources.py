import pytest

from core.assertions import assert_schema, assert_status
from schemas.reqres_schema import LIST_RESOURCES_SCHEMA, SINGLE_RESOURCE_SCHEMA

pytestmark = pytest.mark.regression


def test_list_resources(resources_service):
    response = resources_service.list_resources()
    assert_status(response, 200)
    body = response.json()
    assert_schema(body, LIST_RESOURCES_SCHEMA)
    assert body["data"], "expected at least one resource"


def test_get_single_resource(resources_service):
    response = resources_service.get_resource(2)
    assert_status(response, 200)
    body = response.json()
    assert_schema(body, SINGLE_RESOURCE_SCHEMA)
    assert body["data"]["id"] == 2
