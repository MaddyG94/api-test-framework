import json
import logging
import uuid
from urllib.parse import urljoin

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

logger = logging.getLogger("api")

SENSITIVE = {"authorization", "cookie", "x-api-key", "proxy-authorization"}
MAX_BODY_LOG = 1000


def _mask(headers) -> dict:
    return {k: ("***" if k.lower() in SENSITIVE else v) for k, v in dict(headers).items()}


def _short(value) -> str:
    text = value if isinstance(value, str) else json.dumps(value, default=str)
    return text if len(text) <= MAX_BODY_LOG else text[:MAX_BODY_LOG] + f"... [{len(text)} chars]"


class APIClient:
    """requests.Session wrapper: base URL, auth, retries, timeouts and request/response logging."""

    def __init__(self, base_url: str, timeout: int = 10, token: str = "", api_key: str = ""):
        self.base_url = base_url.rstrip("/") + "/"
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update(
            {"Accept": "application/json", "Content-Type": "application/json"}
        )
        if token:
            self.session.headers["Authorization"] = f"Bearer {token}"
        if api_key:
            self.session.headers["x-api-key"] = api_key

        # Retry only on transient gateway errors and only for idempotent methods
        retry = Retry(
            total=3,
            backoff_factor=0.5,
            status_forcelist=[502, 503, 504],
            allowed_methods=["GET", "PUT", "DELETE", "HEAD", "OPTIONS"],
        )
        adapter = HTTPAdapter(max_retries=retry)
        self.session.mount("https://", adapter)
        self.session.mount("http://", adapter)

    def request(self, method: str, endpoint: str, **kwargs) -> requests.Response:
        url = urljoin(self.base_url, endpoint.lstrip("/"))
        kwargs.setdefault("timeout", self.timeout)
        req_id = uuid.uuid4().hex[:8]

        logger.info("[%s] --> %s %s", req_id, method, url)
        if kwargs.get("params"):
            logger.info("[%s]     params  : %s", req_id, kwargs["params"])
        if kwargs.get("headers"):
            logger.info("[%s]     headers : %s", req_id, _mask(kwargs["headers"]))
        for key in ("json", "data"):
            if kwargs.get(key) is not None:
                logger.info("[%s]     body    : %s", req_id, _short(kwargs[key]))

        try:
            response = self.session.request(method, url, **kwargs)
        except requests.RequestException as exc:
            logger.error("[%s] !!! %s %s failed: %s", req_id, method, url, exc)
            raise

        logger.info(
            "[%s] <-- %s %s in %.0f ms (%d bytes)",
            req_id, response.status_code, response.reason,
            response.elapsed.total_seconds() * 1000, len(response.content),
        )
        logger.debug("[%s]     response headers: %s", req_id, _mask(response.headers))
        logger.info("[%s]     response body   : %s", req_id, _short(response.text))
        return response

    def get(self, endpoint, **kwargs):
        return self.request("GET", endpoint, **kwargs)

    def post(self, endpoint, **kwargs):
        return self.request("POST", endpoint, **kwargs)

    def put(self, endpoint, **kwargs):
        return self.request("PUT", endpoint, **kwargs)

    def patch(self, endpoint, **kwargs):
        return self.request("PATCH", endpoint, **kwargs)

    def delete(self, endpoint, **kwargs):
        return self.request("DELETE", endpoint, **kwargs)
