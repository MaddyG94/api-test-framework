import os
from pathlib import Path

import yaml
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")


def load_config(env: str) -> dict:
    """Load environment config, letting environment variables override it."""
    with open(ROOT / "config" / "environments.yaml", encoding="utf-8") as f:
        environments = yaml.safe_load(f)

    if env not in environments:
        raise ValueError(f"Unknown env '{env}'. Available: {list(environments)}")

    cfg = dict(environments[env])
    cfg["env"] = env
    cfg["base_url"] = os.getenv("BASE_URL", cfg["base_url"])
    cfg["timeout"] = int(os.getenv("API_TIMEOUT", cfg.get("timeout", 10)))
    cfg["max_response_time"] = float(cfg.get("max_response_time", 5.0))
    cfg["api_token"] = os.getenv("API_TOKEN", "")  # optional Bearer token
    # Optional ReqRes project key (sent as x-api-key). Classic endpoints work without it but have a
    # daily per-IP limit, so use a key for shared CI runners. Never commit it.
    cfg["api_key"] = os.getenv("API_KEY", "")
    return cfg
