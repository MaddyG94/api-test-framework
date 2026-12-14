import pytest

from core.assertions import assert_iso_timestamp, assert_json_contains, assert_schema, assert_status
from schemas.reqres_schema import (
    CREATE_USER_SCHEMA,
    LIST_USERS_SCHEMA,
    SINGLE_USER_SCHEMA,
    UPDATE_USER_SCHEMA,
)

pytestmark = pytest.mark.regression


def test_list_users_page_2(users_service):
    response = users_service.list_users(page=2)
    assert_status(response, 200)
    body = response.json()
    assert_schema(body, LIST_USERS_SCHEMA)
    assert body["page"] == 2
    assert body["per_page"] == 6 and body["total"] == 12  # "Six users per page, twelve in total"
    assert len(body["data"]) == body["per_page"]


def test_pages_do_not_overlap(users_service):
    page1 = {u["id"] for u in users_service.list_users(page=1).json()["data"]}
    page2 = {u["id"] for u in users_service.list_users(page=2).json()["data"]}
    assert page1 and page2
    assert not page1 & page2


def test_get_single_user(users_service):
    response = users_service.get_user(2)
    assert_status(response, 200)
    body = response.json()
    assert_schema(body, SINGLE_USER_SCHEMA)
    assert body["data"]["id"] == 2


@pytest.mark.negative
def test_user_not_found_returns_404_and_empty_object(users_service):
    response = users_service.get_user(23)
    assert_status(response, 404)
    assert response.json() == {}


def test_create_user(users_service):
    payload = {"name": "morpheus", "job": "leader"}
    response = users_service.create_user(payload)
    assert_status(response, 201)
    body = response.json()
    assert_schema(body, CREATE_USER_SCHEMA)
    assert_json_contains(body, payload)
    assert_iso_timestamp(body["createdAt"])


def test_update_user_put(users_service):
    payload = {"name": "morpheus", "job": "zion resident"}
    response = users_service.update_user(2, payload)
    assert_status(response, 200)
    body = response.json()
    assert_schema(body, UPDATE_USER_SCHEMA)
    assert_json_contains(body, payload)
    assert_iso_timestamp(body["updatedAt"])


def test_patch_user(users_service):
    response = users_service.patch_user(2, {"job": "zion resident"})
    assert_status(response, 200)
    body = response.json()
    assert_schema(body, UPDATE_USER_SCHEMA)
    assert body["job"] == "zion resident"
    assert_iso_timestamp(body["updatedAt"])


def test_delete_user_returns_204_with_empty_body(users_service):
    response = users_service.delete_user(2)
    assert_status(response, 204)
    assert response.content == b""


@pytest.mark.slow
def test_delayed_response(users_service):
    response = users_service.delayed_list(3)
    assert_status(response, 200)
    elapsed = response.elapsed.total_seconds()
    assert 3 <= elapsed < 10, f"delay=3 took {elapsed:.2f}s"
