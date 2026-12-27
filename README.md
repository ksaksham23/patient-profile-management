# Patient Profile Management System

A REST service for clinic patient records, with a separate web client. Coursework for Cloud Computing Development. **Fictional data only.**

| Folder | Contents |
| --- | --- |
| `backend/` | FastAPI service |
| `client/` | HTML, CSS and JavaScript client. It shares no code with the service |
| `tests/` | API tests |
| `docs/` | [Diagrams](docs/diagrams/README.md) and [test log](docs/test-log.md) |
| `infra/` | AWS deployment scripts. See the [deployment log](docs/deployment-log.md) |

## Run locally

Requires Python 3.12 and [uv](https://docs.astral.sh/uv/). Run from this folder.

```sh
uv venv --python 3.12 .venv
uv pip install --python .venv -r backend/requirements-dev.txt
cp backend/.env.example backend/.env    # then fill in the blank values
(cd backend && ../.venv/bin/python -m app.seed)
```

Start the service and the client in two terminals:

```sh
cd backend && ../.venv/bin/uvicorn app.main:app --port 8000 --no-access-log
```

```sh
.venv/bin/python -m http.server 5500 --bind 127.0.0.1 --directory client
```

Open <http://localhost:5500>. Sign in as `SEED_ADMIN_EMAIL`, or as `dr.shah@example.com` with `SEED_CLINICIAN_PASSWORD`. API documentation is at <http://localhost:8000/docs>.

`--no-access-log` matters: the default log records search text, which can contain patient names. The service writes its own log without it.

`python -m app.init_db` creates the tables without demonstration data. It does not alter existing tables.

## Test

```sh
.venv/bin/ruff check .
.venv/bin/pytest
```

Tests use a temporary SQLite database. To test against PostgreSQL, the database used in the cloud:

```sh
docker compose up -d
TEST_DATABASE_URL=postgresql://patients:local-only@127.0.0.1:5433/patients_test .venv/bin/pytest
```

## Point the client at another API

Change `API_BASE_URL` in `client/config.js`, and add the client's address to `ALLOWED_ORIGINS` on the service.
