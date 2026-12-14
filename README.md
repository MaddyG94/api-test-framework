# API Test Automation Framework

An end-to-end API test framework built with **Python, Requests and Pytest**. It tests the public
[ReqRes](https://reqres.in) API (users, resources, login/register), and is designed so you can point it at
your own API by changing one config file.

It can run tests **in parallel**, **group them with markers**, **repeat them over different data sets**,
**run in Docker / the cloud**, and **run automatically from Jenkins or GitHub Actions**, producing an
**HTML report, a JUnit XML report and detailed logs** every time.

> **New here?** Read [1. The big picture](#1-the-big-picture), then jump to [4. Quick start](#4-quick-start).

---

## Table of contents
1. [The big picture](#1-the-big-picture)
2. [Folder structure](#2-folder-structure)
3. [Key concepts in plain English](#3-key-concepts-in-plain-english)
4. [Quick start](#4-quick-start)
5. [Running tests](#5-running-tests)
6. [Writing a new test (step by step)](#6-writing-a-new-test-step-by-step)
7. [Parallel execution](#7-parallel-execution)
8. [Logs](#8-logs)
9. [Reports](#9-reports)
10. [Cloud, Docker and CI/CD](#10-cloud-docker-and-cicd)
11. [Configuration reference](#11-configuration-reference)
12. [Test inventory](#12-test-inventory)
13. [Postman to pytest cheat sheet](#13-postman-to-pytest-cheat-sheet)
14. [Troubleshooting](#14-troubleshooting)
15. [Conventions and best practices](#15-conventions-and-best-practices)

---

## 1. The big picture

### What problem does it solve?
Manually calling an API with Postman is fine for exploring. It does not scale for regression testing:
you cannot run it on every commit, in parallel, against several environments, with data sets, and get a report.
This framework turns those checks into code that runs the same way on your laptop, in Docker and in CI.

### How the pieces fit together

```
                         +------------------------+
   you / Jenkins /  ---> |  pytest  (CLI options) |   --env qa  --dataset extended  -m smoke  -n auto
   GitHub Actions        +-----------+------------+
                                     |
                +--------------------v---------------------+
                |  conftest.py                              |
                |  - reads --env / --dataset                |
                |  - loads config + builds the API client   |
                |  - feeds data rows into data-driven tests |
                |  - sets up logging                        |
                +--------------------+---------------------+
                                     |
   +-----------------+   +-----------v-----------+   +-----------------------+
   |  tests/         |-->|  services/            |-->|  core/api_client.py   |--> HTTP --> ReqRes API
   |  (what to check)|   |  (API actions:        |   |  (requests.Session,   |
   |                 |   |   create_user, login) |   |   retries, logging)   |
   +--------+--------+   +-----------------------+   +-----------------------+
            |
            |  uses            +------------------------+   +-----------------+
            +----------------->|  core/assertions.py    |   |  schemas/       |
                               |  (status, headers,     |<--|  (expected JSON |
                               |   schema, timing ...)  |   |   structure)    |
                               +------------------------+   +-----------------+

   Output:  reports/report.html   reports/junit.xml   reports/logs/*.log
```

### The life of one test
Take `test_create_user` in `tests/regression/test_users.py`:

1. **pytest** finds the test and sees it needs the `users_service` fixture.
2. **`conftest.py`** builds that fixture: it loads the chosen environment from `config/environments.yaml`,
   creates an `APIClient` for that base URL, and wraps it in `UsersService`.
3. The test calls **`users_service.create_user({...})`**. The service knows the URL (`/api/users`) and HTTP method.
4. **`APIClient`** sends the request with `requests`, applies the timeout and retry policy, and **logs** the
   request and response (secrets masked).
5. The test then runs **assertions**: status is 201, the response matches the JSON schema, the echoed
   name/job match what was sent, `createdAt` is a valid timestamp.
6. pytest records pass/fail, and writes the **HTML report, JUnit XML and logs**.

The test itself never contains a URL, a header or a retry loop. That is why tests stay short and readable.

---

## 2. Folder structure

```
api-test-framework/
├── conftest.py                 Pytest setup: options, fixtures, data-driven wiring, logging
├── pytest.ini                  Markers, report settings, log format
├── requirements.txt            Python dependencies
├── .env.example                Template for local settings (copy to .env)
├── Dockerfile                  Container image used for cloud / Jenkins runs
├── Jenkinsfile                 Jenkins pipeline (parameters, nightly run, reports)
├── .github/workflows/
│   └── api-tests.yml           GitHub Actions pipeline
│
├── config/
│   ├── environments.yaml       dev / qa / stage settings (base URL, timeout, max response time)
│   └── settings.py             Loads the YAML and lets environment variables override it
│
├── core/
│   ├── api_client.py           HTTP client: session, retries, timeouts, request/response logging
│   └── assertions.py           Reusable checks: status, headers, schema, JSON contains, timing ...
│
├── services/
│   └── reqres_services.py      API actions: UsersService, ResourcesService, AuthService
│
├── schemas/
│   └── reqres_schema.py        JSON schemas describing what each response must look like
│
├── data/
│   ├── default/                Small data set (fast, runs by default)
│   │   ├── create_users.json
│   │   ├── user_lookup.json
│   │   └── login_cases.json
│   └── extended/               Bigger data set (more cases) - same file names
│
├── tests/
│   ├── smoke/                  Quick "is it alive?" checks
│   ├── regression/             Full functional coverage (users, resources, auth)
│   └── data_driven/            One test, many data rows
│
├── utils/
│   └── data_loader.py          Reads JSON/CSV files from data/<dataset>/
│
└── reports/                    Generated: report.html, junit.xml, logs/
```

| Layer | Question it answers | Change it when... |
|---|---|---|
| `tests/` | *What should be true?* | You add or change a check |
| `services/` | *How do I call this endpoint?* | An endpoint, method or payload shape changes |
| `core/` | *How do we send requests and verify results?* | You want a framework-wide behaviour (retries, a new assertion) |
| `schemas/` | *What must the response look like?* | The API contract changes |
| `data/` | *With which inputs?* | You want more cases, no code change needed |
| `config/` | *Where do we run?* | You add an environment or change a base URL |

---

## 3. Key concepts in plain English

**Service layer.** One Python class per API area (`UsersService`, `AuthService`). Each method is one API call
(`get_user(2)`, `login({...})`). If the URL changes, you fix it in one place, not in 50 tests.

**Fixture.** A pytest feature that prepares something a test needs and hands it over by name.
A test that lists `users_service` as an argument automatically receives a ready-to-use `UsersService`.
Fixtures here are created once per run (per worker), so the HTTP connection is reused.

**Marker.** A label on a test (`@pytest.mark.smoke`). You choose which labels to run:
`pytest -m smoke`. Available markers:

| Marker | Meaning | Typical use |
|---|---|---|
| `smoke` | Fast checks that the API is alive | Every commit / pull request |
| `sanity` | Key business flows | After deployments |
| `regression` | Full functional suite | Nightly / before release |
| `negative` | Invalid input and error handling | Part of regression |
| `data_driven` | Parametrized from `data/` | Part of regression |
| `slow` | Takes several seconds (e.g. the delay test) | Excluded from quick runs |

Markers are declared in `pytest.ini`, and `--strict-markers` makes a typo fail loudly.
Markers can be combined: `pytest -m "regression and not slow"`.

**Data-driven testing.** One test function runs once per row of a data file. Example: `test_login_data_driven`
takes rows from `data/<dataset>/login_cases.json`: a valid login, a missing password, and so on.
Adding a row adds a test case, with no new code.

**Data set.** A folder under `data/` with the same file names (`default`, `extended`).
Choose one with `--dataset extended`. Same tests, different inputs.

**Schema validation.** Instead of checking each field by hand, the response is compared with a JSON schema
(`LIST_USERS_SCHEMA`): required fields, correct types, nested items. One call catches missing or wrongly typed fields.

**Environment.** A named set of settings (`dev`, `qa`, `stage`) in `config/environments.yaml`.
Choose with `--env qa`. Today all three point at `https://reqres.in`; give each its own URL for a real project.

**Parallel execution.** `pytest-xdist` starts several worker processes and shares the tests between them.
Tests must be independent so that order does not matter (they are).

---

## 4. Quick start

### Prerequisites
- Python **3.10 or newer** (`python --version`)
- Internet access to `https://reqres.in`
- Optional: Docker, Jenkins, a GitHub repository (for the cloud / CI parts)

### Install
```bash
# 1. Create an isolated environment
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. (Optional) local settings
cp .env.example .env                 # Windows: copy .env.example .env
```

### First run
```bash
pytest -m smoke
```
You should see each request logged live in the console, then a summary like `2 passed`.
Open **`reports/report.html`** in a browser to see the report.

### Run everything, fast
```bash
pytest -n auto
```

---

## 5. Running tests

| Goal | Command |
|---|---|
| Everything (one at a time, live logs) | `pytest` |
| Everything in parallel | `pytest -n auto` |
| Exactly 4 workers | `pytest -n 4` |
| Keep each test file on one worker | `pytest -n 4 --dist loadscope` |
| Only smoke tests | `pytest -m smoke` |
| Only regression | `pytest -m regression` |
| Only negative tests | `pytest -m negative` |
| Regression without the slow test | `pytest -m "regression and not slow"` |
| Smoke **or** sanity | `pytest -m "smoke or sanity"` |
| Another environment | `pytest --env qa` |
| Another data set | `pytest --dataset extended` |
| One file | `pytest tests/regression/test_users.py` |
| One test by name | `pytest -k test_create_user` |
| Retry flaky failures once | `pytest --reruns 1 --reruns-delay 2` |
| More detailed logs | `pytest --log-cli-level=DEBUG` |
| List tests without running | `pytest --collect-only -q` |
| A typical CI run | `pytest -m regression -n auto --env qa --dataset extended --reruns 1` |

**Order of precedence for settings** (highest wins):
command-line flag (`--env qa`) > environment variable (`TEST_ENV=qa`) > `.env` file > built-in default (`dev`, `default`).

---

## 6. Writing a new test (step by step)

Example: add a test for `GET /api/users/{id}` returning a user's email.

### Step 1: Add the API action (only if it does not exist yet)
`services/reqres_services.py`
```python
class UsersService:
    def get_user(self, user_id):
        return self.client.get(f"/api/users/{user_id}")
```

### Step 2: Describe the response (optional but recommended)
`schemas/reqres_schema.py`
```python
SINGLE_USER_SCHEMA = {"type": "object", "required": ["data"], "properties": {"data": USER}}
```

### Step 3: Write the test
`tests/regression/test_users.py`
```python
import pytest
from core.assertions import assert_schema, assert_status
from schemas.reqres_schema import SINGLE_USER_SCHEMA

pytestmark = pytest.mark.regression          # marks every test in this file


def test_user_has_email(users_service):      # fixture is injected by name
    response = users_service.get_user(2)
    assert_status(response, 200)
    body = response.json()
    assert_schema(body, SINGLE_USER_SCHEMA)
    assert "@" in body["data"]["email"]
```

### Step 4: Run it
```bash
pytest -k test_user_has_email
```

### Making it data-driven
1. Create `data/default/my_cases.json` (and the same file under `data/extended/`):
   ```json
   [
     {"case_id": "first",  "user_id": 1},
     {"case_id": "second", "user_id": 2}
   ]
   ```
2. Register it in `conftest.py`:
   ```python
   DATA_FILES = {
       ...
       "my_case": "my_cases.json",
   }
   ```
3. Use the fixture name as a test argument. One test runs per row; `case_id` becomes the test name:
   ```python
   def test_my_cases(users_service, my_case):
       assert_status(users_service.get_user(my_case["user_id"]), 200)
   ```

### Adding a new API area (e.g. `/api/orders`)
Add an `OrdersService` class in `services/`, a fixture for it in `conftest.py`
(copy the `users_service` one), a schema in `schemas/`, and tests under `tests/`.

### Assertions you can use (`core/assertions.py`)
| Helper | Checks |
|---|---|
| `assert_status(r, 200)` | Status code (message shows URL and body on failure) |
| `assert_one_of(value, [201, 202])` | Value is in an allowed set |
| `assert_header(r, "Content-Type", contains="json")` | Header exists, optionally contains text |
| `assert_json_contains(actual, expected)` | Every expected key/value is present |
| `assert_schema(data, SCHEMA)` | Response matches a JSON schema |
| `assert_response_time(r, 3.0)` | Response arrived within N seconds |
| `assert_iso_timestamp(value)` | Value is an ISO-8601 date-time |

---

## 7. Parallel execution

```bash
pytest -n auto            # one worker per CPU core
pytest -n 4               # fixed number of workers
```

How it works: `pytest-xdist` starts N worker processes. Each worker has its own copy of the session
fixtures (its own HTTP client) and picks tests from a shared queue.

Rules that keep parallel runs safe:
- A test must not depend on another test or on execution order.
- A test creates the data it needs, or only reads fixed data.
- ReqRes does not save writes, so create/update/delete tests cannot interfere with each other.
- Shared cloud IPs and a per-IP daily limit: see [Troubleshooting](#14-troubleshooting).

---

## 8. Logs

Every HTTP call is logged by `core/api_client.py`:

```
10:15:30 | INFO    | api | [a1b2c3d4] --> POST https://reqres.in/api/users
10:15:30 | INFO    | api | [a1b2c3d4]     body    : {"name": "morpheus", "job": "leader"}
10:15:31 | INFO    | api | [a1b2c3d4] <-- 201 Created in 312 ms (84 bytes)
10:15:31 | INFO    | api | [a1b2c3d4]     response body   : {"name":"morpheus",...}
```
- The short `[a1b2c3d4]` id ties a request to its response.
- `Authorization`, `Cookie` and `x-api-key` header values are masked as `***`.
- Long bodies are truncated at 1000 characters.
- Each test is bracketed by `START <test id>` / `END <test id>` lines.

Where logs go:

| Run type | Console | Files |
|---|---|---|
| Serial (`pytest`) | Live | `reports/logs/run.log` |
| Parallel (`pytest -n 4`) | Not streamed (xdist limitation) | `reports/logs/gw0.log`, `gw1.log`, ... one per worker |
| Jenkins / GitHub Actions | Logs printed at the end of the run | Archived with the build |

Failed tests also show their captured log in the HTML report, and logs are embedded in `junit.xml`.
For more detail use `--log-cli-level=DEBUG` (adds response headers).

---

## 9. Reports

| File | For | Notes |
|---|---|---|
| `reports/report.html` | People | Self-contained single file; shows environment and data set at the top, results, durations, failure details |
| `reports/junit.xml` | CI tools | Jenkins and GitHub use it for trend graphs and test tabs; includes logs for passing tests |
| `reports/logs/*.log` | Debugging | See [Logs](#8-logs) |

They are generated on every run (configured in `pytest.ini`), so no extra flags are needed.

---

## 10. Cloud, Docker and CI/CD

### Docker (runs the same anywhere)
```bash
docker build -t api-tests .

# run smoke tests (default command)
docker run --rm api-tests

# run something else and keep the reports on your machine
docker run --rm -e TEST_ENV=qa -e API_KEY=$API_KEY \
  -v "$PWD/reports:/app/reports" \
  api-tests pytest -m regression -n auto
```
Push the image to a registry (ECR, ACR, GCR, Docker Hub) and run it on ECS/Fargate, Azure Container
Instances, Google Cloud Run or a Kubernetes Job. The image only needs outbound internet access.

### Jenkins
**One-time setup**
1. Install plugins: *Pipeline*, *Docker Pipeline*, *HTML Publisher*, *JUnit* (usually included).
2. Make sure the Jenkins agent has Docker (a cloud agent such as EC2, Azure VM or Kubernetes works well).
3. Create a **Pipeline** job: *Definition = Pipeline script from SCM*, point to this repo,
   *Script Path = `Jenkinsfile`*.
4. (Optional) Add the ReqRes key under *Manage Jenkins > Credentials* (ID `reqres-api-key`) and uncomment
   the `API_KEY` line in the `Jenkinsfile`.

**Using it**
- **Build with Parameters** lets you pick `ENV`, `MARKER` (e.g. `smoke`, `regression and not slow`),
  `DATASET` and `WORKERS`. (The very first run only registers the parameters, so run once, then use Build with Parameters.)
- A **nightly run** is scheduled (`cron('H 2 * * *')`). Use a Git webhook for commit-triggered builds.
- After each run the pipeline prints the logs, publishes the JUnit results, publishes **API Test Report**
  (the HTML report) and archives everything under `reports/`.

What the pipeline does:
```
Build Docker image  ->  pytest -m $MARKER -n $WORKERS --reruns 1  ->  print logs  ->  publish JUnit + HTML  ->  archive
```

### GitHub Actions
`.github/workflows/api-tests.yml` runs automatically on pushes to `main`, pull requests and nightly at 02:00 UTC,
and manually (*Actions > API Tests > Run workflow*, choose env and data set).
`smoke` and `regression` run as **separate parallel jobs**; each prints its logs and uploads `reports/` as an artifact.
Add `API_KEY` under *Settings > Secrets and variables > Actions* if you use one.

The same commands work in GitLab CI, Azure DevOps or CircleCI: install requirements, run `pytest ...`,
publish `reports/junit.xml`, archive `reports/`.

---

## 11. Configuration reference

### Environment variables
| Variable | Default | Purpose |
|---|---|---|
| `TEST_ENV` | `dev` | Which block of `environments.yaml` to use (same as `--env`) |
| `DATASET` | `default` | Which folder under `data/` to use (same as `--dataset`) |
| `BASE_URL` | from YAML | Override the API base URL |
| `API_KEY` | empty | Optional ReqRes project key, sent as the `x-api-key` header |
| `API_TOKEN` | empty | Optional Bearer token, sent as `Authorization: Bearer ...` |
| `API_TIMEOUT` | from YAML | Request timeout in seconds |

For local use, put these in `.env` (ignored by Git). In CI use secrets, never commit keys.

### `config/environments.yaml`
```yaml
qa:
  base_url: https://reqres.in      # where the API lives
  timeout: 15                      # seconds before a request is abandoned
  max_response_time: 3.0           # limit used by assert_response_time in smoke tests
```

### HTTP client behaviour (`core/api_client.py`)
- Reuses one connection session; default headers `Accept` and `Content-Type: application/json`.
- Retries up to 3 times with backoff on `502/503/504` for `GET/PUT/DELETE/HEAD/OPTIONS`. POST and PATCH are not retried.
- Applies the configured timeout to every request.

---

## 12. Test inventory

With the `default` data set the framework has **24 tests** (30 with `extended`).

| Area | File | What is covered | Markers |
|---|---|---|---|
| Smoke | `tests/smoke/test_smoke.py` | List users is fast and valid; login returns a token | `smoke` |
| Users | `tests/regression/test_users.py` | Pagination, pages don't overlap, single user, create, PUT, PATCH, delete (204), 404 for unknown user, delayed response | `regression`, `negative`, `slow` |
| Resources | `tests/regression/test_resources.py` | List and single resource | `regression` |
| Auth | `tests/regression/test_auth.py` | Register and login, plus missing-password errors | `regression`, `negative` |
| Data-driven | `tests/data_driven/test_data_driven.py` | Create users, user lookups, login cases, one test per data row | `data_driven`, `regression` |

---

## 13. Postman to pytest cheat sheet

| Postman | Python in this framework |
|---|---|
| `pm.response.to.have.status(200)` | `assert_status(r, 200)` |
| `pm.expect(pm.response.code).to.be.oneOf([201,202])` | `assert_one_of(r.status_code, [201, 202])` |
| `pm.response.to.have.header("Content-Type")` | `assert_header(r, "Content-Type")` |
| `pm.expect(pm.response.responseTime).to.be.below(200)` | `assert_response_time(r, 0.2)` |
| `pm.response.json()` | `r.json()` |
| `pm.expect(x).to.be.a("string")` | `assert isinstance(x, str)` |
| `pm.expect(x).to.be.null` | `assert x is None` |
| `pm.expect(arr).to.include("a")` | `assert "a" in arr` |
| `pm.expect(obj).to.deep.include({...})` | `assert_json_contains(obj, {...})` |
| `pm.response.to.have.jsonSchema(schema)` | `assert_schema(r.json(), schema)` |
| `{{baseUrl}}` collection variable | `base_url` in `config/environments.yaml` |
| Environments (Dev/QA) | `--env dev\|qa\|stage` |
| Collection Runner + data file | Data-driven tests + `--dataset` |
| Newman in CI | `pytest` in Jenkins / GitHub Actions |

---

## 14. Troubleshooting

| Symptom | Likely cause and fix |
|---|---|
| `'xyz' not found in markers configuration option` | A typo in a marker name. Add it to `pytest.ini` or fix the spelling (`--strict-markers` is on). |
| `ValueError: Unknown env 'qa2'` | The environment is not in `config/environments.yaml`. Add it or use `dev`/`qa`/`stage`. |
| `FileNotFoundError: Data file not found: data/xyz/...` | `--dataset xyz` has no folder, or a data file is missing. Each data set needs the same file names. |
| Many tests fail with `429` or HTTP errors in CI | ReqRes has a daily per-IP limit; shared cloud IPs can hit it. Create a free project at app.reqres.in and set `API_KEY`. |
| `unrecognized arguments: -n` or `--html` | Dependencies not installed in the active environment: `pip install -r requirements.txt`. |
| `TypeError` on `str \| None` | Python older than 3.10. Upgrade Python. |
| No live logs when using `-n` | Expected: xdist does not stream logs. Read `reports/logs/gw*.log`. |
| A value assertion fails on a known user (e.g. email) | ReqRes data may have changed. Update the expected values in `data/*/user_lookup.json`. |
| `test_delayed_response` is slow | It waits 3 seconds by design. Skip with `-m "not slow"`. |
| Jenkins has no "API Test Report" | Install the *HTML Publisher* plugin; check that `reports/report.html` was produced. |
| Jenkins "Build with Parameters" missing | Run the job once so Jenkins reads the `parameters` block. |
| Jenkins cannot find Docker | The agent needs Docker installed, or switch to a Docker-capable cloud agent. |

---

## 15. Conventions and best practices

- **Tests never contain URLs or raw `requests` calls.** Add a method to a service class instead.
- **One behaviour per test**, named for what it proves (`test_login_missing_password`).
- **Keep tests independent.** No test may rely on another having run first.
- **Prefer schema checks** for structure and focused assertions for values that matter.
- **Mark every test** (`pytestmark` at the top of the file) so it can be selected in CI.
- **Put inputs in `data/`**, not in code, when you want many cases.
- **Never commit secrets.** Use `.env` locally and CI secrets in pipelines.
- **Keep `smoke` tiny and fast**; it should finish in seconds and gate every commit.
- **Use `--reruns` sparingly** in CI to absorb network blips; a test that needs it often is a bug to fix.
