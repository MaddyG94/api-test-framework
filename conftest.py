import logging
import os
from pathlib import Path

import pytest

from config.settings import load_config
from core.api_client import APIClient
from services.reqres_services import AuthService, ResourcesService, UsersService
from utils.data_loader import load_data

LOG_DIR = Path(__file__).parent / "reports" / "logs"
log = logging.getLogger("tests")

# fixture name used in a test  ->  data file inside data/<dataset>/
DATA_FILES = {
    "create_data": "create_users.json",
    "lookup_data": "user_lookup.json",
    "login_data": "login_cases.json",
}


def pytest_addoption(parser):
    parser.addoption("--env", default=os.getenv("TEST_ENV", "dev"), help="dev | qa | stage")
    parser.addoption("--dataset", default=os.getenv("DATASET", "default"), help="folder under data/")


def pytest_configure(config):
    """Write logs to files: one per xdist worker (gw0.log, gw1.log ...) or run.log when serial."""
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    fmt = "%(asctime)s | %(levelname)-7s | %(name)s | %(message)s"
    worker = os.getenv("PYTEST_XDIST_WORKER")
    if worker:
        handler = logging.FileHandler(LOG_DIR / f"{worker}.log", mode="w", encoding="utf-8")
        handler.setFormatter(logging.Formatter(fmt))
        root = logging.getLogger()
        root.addHandler(handler)
        root.setLevel(logging.INFO)
    elif not config.getoption("numprocesses", default=None):
        config.option.log_file = str(LOG_DIR / "run.log")
        config.option.log_file_level = "INFO"


@pytest.hookimpl(optionalhook=True)
def pytest_metadata(metadata, config):
    """Show environment and data set at the top of the HTML report."""
    metadata["Environment"] = config.getoption("--env")
    metadata["Dataset"] = config.getoption("--dataset")


def pytest_generate_tests(metafunc):
    """Parametrize any test that asks for a fixture listed in DATA_FILES."""
    dataset = metafunc.config.getoption("--dataset")
    for fixture_name, filename in DATA_FILES.items():
        if fixture_name in metafunc.fixturenames:
            rows = load_data(dataset, filename)
            ids = [str(row.get("case_id", i)) for i, row in enumerate(rows)]
            metafunc.parametrize(fixture_name, rows, ids=ids)


@pytest.fixture(autouse=True)
def _log_test_boundaries(request):
    log.info("START %s", request.node.nodeid)
    yield
    log.info("END   %s", request.node.nodeid)


@pytest.fixture(scope="session")
def config(request):
    return load_config(request.config.getoption("--env"))


@pytest.fixture(scope="session")
def api_client(config):
    client = APIClient(config["base_url"], config["timeout"], config["api_token"], config["api_key"])
    yield client
    client.session.close()


@pytest.fixture(scope="session")
def users_service(api_client):
    return UsersService(api_client)


@pytest.fixture(scope="session")
def resources_service(api_client):
    return ResourcesService(api_client)


@pytest.fixture(scope="session")
def auth_service(api_client):
    return AuthService(api_client)
