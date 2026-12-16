import json
import logging
import os
import platform
import shutil
from pathlib import Path

import allure
import pytest

from config.settings import load_config
from core.api_client import APIClient
from services.reqres_services import AuthService, ResourcesService, UsersService
from utils.data_loader import load_data

ROOT = Path(__file__).parent
LOG_DIR = ROOT / "reports" / "logs"
ALLURE_DIR = ROOT / "reports" / "allure-results"
REPORT_NAME = os.getenv("REPORT_NAME", "Madhan.API.TestReport")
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


def pytest_sessionfinish(session, exitstatus):
    """Add the Environment widget and failure categories to the Allure results."""
    if os.getenv("PYTEST_XDIST_WORKER"):  # only the main process writes these
        return
    try:
        ALLURE_DIR.mkdir(parents=True, exist_ok=True)
        cfg = load_config(session.config.getoption("--env"))
        props = {
            "Environment": cfg["env"],
            "Dataset": session.config.getoption("--dataset"),
            "Base.URL": cfg["base_url"],
            "Python": platform.python_version(),
            "OS": platform.platform(),
        }
        (ALLURE_DIR / "environment.properties").write_text(
            "\n".join(f"{k}={v}" for k, v in props.items()) + "\n", encoding="utf-8"
        )
        shutil.copy(ROOT / "config" / "allure" / "categories.json", ALLURE_DIR / "categories.json")
        # Gives the Allure report its name (shown as the report title on the Overview page)
        (ALLURE_DIR / "executor.json").write_text(
            json.dumps({
                "name": REPORT_NAME,
                "type": "pytest",
                "reportName": REPORT_NAME,
                "buildName": f"{cfg['env']} / {session.config.getoption('--dataset')}",
            }),
            encoding="utf-8",
        )
    except Exception as exc:  # reporting extras must never fail the run
        log.warning("Could not write Allure environment/categories: %s", exc)


@pytest.hookimpl(optionalhook=True)
def pytest_metadata(metadata, config):
    """Show environment and data set at the top of the HTML report."""
    metadata["Environment"] = config.getoption("--env")
    metadata["Dataset"] = config.getoption("--dataset")


def pytest_html_report_title(report):
    """Title of the simple pytest-html report."""
    report.title = REPORT_NAME


def pytest_generate_tests(metafunc):
    """Parametrize any test that asks for a fixture listed in DATA_FILES."""
    dataset = metafunc.config.getoption("--dataset")
    for fixture_name, filename in DATA_FILES.items():
        if fixture_name in metafunc.fixturenames:
            rows = load_data(dataset, filename)
            ids = [str(row.get("case_id", i)) for i, row in enumerate(rows)]
            metafunc.parametrize(fixture_name, rows, ids=ids)


FEATURES = {
    "test_smoke": "Smoke checks",
    "test_users": "Users",
    "test_resources": "Resources",
    "test_auth": "Authentication",
    "test_data_driven": "Data-driven",
}


@pytest.fixture(autouse=True)
def _allure_labels(request):
    """Group tests in Allure by epic / feature and give each a severity derived from its markers."""
    module = request.node.module.__name__.rsplit(".", 1)[-1]
    marks = {m.name for m in request.node.iter_markers()}
    allure.dynamic.epic("ReqRes API")
    allure.dynamic.feature(FEATURES.get(module, module))
    if "smoke" in marks:
        severity = allure.severity_level.CRITICAL
    elif "slow" in marks:
        severity = allure.severity_level.MINOR
    else:
        severity = allure.severity_level.NORMAL
    allure.dynamic.severity(severity)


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
