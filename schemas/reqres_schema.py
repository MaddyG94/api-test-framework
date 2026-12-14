_ID = {"type": ["integer", "string"]}  # ReqRes returns ids as numbers or strings depending on endpoint

USER = {
    "type": "object",
    "required": ["id", "email", "first_name", "last_name", "avatar"],
    "properties": {
        "id": {"type": "integer"},
        "email": {"type": "string"},
        "first_name": {"type": "string"},
        "last_name": {"type": "string"},
        "avatar": {"type": "string"},
    },
}

LIST_USERS_SCHEMA = {
    "type": "object",
    "required": ["page", "per_page", "total", "total_pages", "data"],
    "properties": {
        "page": {"type": "integer"},
        "per_page": {"type": "integer"},
        "total": {"type": "integer"},
        "total_pages": {"type": "integer"},
        "data": {"type": "array", "items": USER},
    },
}

SINGLE_USER_SCHEMA = {"type": "object", "required": ["data"], "properties": {"data": USER}}

CREATE_USER_SCHEMA = {
    "type": "object",
    "required": ["name", "job", "id", "createdAt"],
    "properties": {"name": {"type": "string"}, "job": {"type": "string"}, "id": _ID, "createdAt": {"type": "string"}},
}

UPDATE_USER_SCHEMA = {
    "type": "object",
    "required": ["updatedAt"],
    "properties": {"updatedAt": {"type": "string"}},
}

RESOURCE = {
    "type": "object",
    "required": ["id", "name", "year", "color", "pantone_value"],
    "properties": {
        "id": {"type": "integer"},
        "name": {"type": "string"},
        "year": {"type": "integer"},
        "color": {"type": "string"},
        "pantone_value": {"type": "string"},
    },
}

LIST_RESOURCES_SCHEMA = {
    "type": "object",
    "required": ["page", "per_page", "total", "total_pages", "data"],
    "properties": {"data": {"type": "array", "items": RESOURCE}},
}

SINGLE_RESOURCE_SCHEMA = {"type": "object", "required": ["data"], "properties": {"data": RESOURCE}}

REGISTER_SCHEMA = {
    "type": "object",
    "required": ["id", "token"],
    "properties": {"id": _ID, "token": {"type": "string", "minLength": 1}},
}

LOGIN_SCHEMA = {
    "type": "object",
    "required": ["token"],
    "properties": {"token": {"type": "string", "minLength": 1}},
}

ERROR_SCHEMA = {
    "type": "object",
    "required": ["error"],
    "properties": {"error": {"type": "string", "minLength": 1}},
}
