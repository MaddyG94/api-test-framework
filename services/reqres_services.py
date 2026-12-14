class UsersService:
    """API actions for /api/users. Tests call these; they never build URLs themselves."""

    ENDPOINT = "/api/users"

    def __init__(self, client):
        self.client = client

    def list_users(self, page=None, per_page=None, delay=None):
        params = {k: v for k, v in {"page": page, "per_page": per_page, "delay": delay}.items() if v is not None}
        return self.client.get(self.ENDPOINT, params=params or None)

    def get_user(self, user_id):
        return self.client.get(f"{self.ENDPOINT}/{user_id}")

    def create_user(self, payload: dict):
        return self.client.post(self.ENDPOINT, json=payload)

    def update_user(self, user_id, payload: dict):
        return self.client.put(f"{self.ENDPOINT}/{user_id}", json=payload)

    def patch_user(self, user_id, payload: dict):
        return self.client.patch(f"{self.ENDPOINT}/{user_id}", json=payload)

    def delete_user(self, user_id):
        return self.client.delete(f"{self.ENDPOINT}/{user_id}")

    def delayed_list(self, seconds: int):
        return self.list_users(delay=seconds)


class ResourcesService:
    ENDPOINT = "/api/unknown"

    def __init__(self, client):
        self.client = client

    def list_resources(self):
        return self.client.get(self.ENDPOINT)

    def get_resource(self, resource_id):
        return self.client.get(f"{self.ENDPOINT}/{resource_id}")


class AuthService:
    def __init__(self, client):
        self.client = client

    def register(self, payload: dict):
        return self.client.post("/api/register", json=payload)

    def login(self, payload: dict):
        return self.client.post("/api/login", json=payload)
