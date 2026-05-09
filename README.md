# WIG20 AI Agent

A modular WIG20 assistant built with:
- FastAPI (API layer)
- MCP server (tool layer)
- Scraper (data ingestion)
- MySQL (storage)
- Ollama (LLM backend)

## Project Structure

- `wig20_agent/api` - HTTP API, request models, assistant service, integrations
- `wig20_agent/mcp` - MCP server app and DB repository
- `wig20_agent/scraper` - scraping parser/service/loop
- `wig20_agent/db` - DB write operations
- `wig20_agent/core` - shared configuration
- `migrations` - SQL schema initialization scripts

## Prerequisites

- Docker + Docker Compose
- (Optional for local run) Python 3.11+

## Run With Docker (Recommended)

1. Create/update your `.env` file in the project root:

```env
MYSQL_ROOT_PASSWORD=your_root_password
MYSQL_DATABASE=wig20
MYSQL_USER=wig20_user
MYSQL_PASSWORD=your_user_password
```

2. Start services:

```bash
docker compose up --build -d
```

3. API should be available at:
- `http://localhost:8000`

4. Ollama should be available at:
- `http://localhost:11434`

### Important: DB Migration Behavior

SQL files from `migrations/` are mounted to `/docker-entrypoint-initdb.d` and run only when MySQL initializes a fresh data volume.

If you already have an existing `mysql_data` volume and want to re-run initialization:

```bash
docker compose down -v
docker compose up --build -d
```

## Local Module Runs (Without Docker)

Install dependencies:

```bash
python3 -m pip install .
```

Install development dependencies (testing):

```bash
python3 -m pip install ".[dev]"
```

Run API:

```bash
uvicorn wig20_agent.api.app:app --host 0.0.0.0 --port 8000
```

Run MCP server:

```bash
uvicorn wig20_agent.mcp.app:app --host 0.0.0.0 --port 8001
```

Run scraper loop:

```bash
python3 -m wig20_agent.scraper
```

Run CLI client:

```bash
python3 -m wig20_agent.cli
```

Run tests:

```bash
python3 -m pytest
```

## Python Best Practices Used In This Project

- Testing with `pytest`:
	Tests are located in `tests/` and cover parser logic and model validation.
- Data validation with Pydantic:
	Request and parsing models enforce constraints (`UserQuery`, `QuoteRecord`).
- Type hinting:
	Core functions include explicit type annotations for readability and static analysis.
- Dependency management:
	Runtime and dev dependencies are managed in `pyproject.toml`.
- Exception handling (`try` / `except` / `finally`):
	DB write flow uses guarded transaction handling with rollback on failure.
- Context managers:
	DB cursor/connection lifecycle is managed using `@contextmanager`.
- Configuration management (`.env`):
	Settings are centralized in `wig20_agent/core/config.py` via Pydantic settings.
- Async / await:
	API flow is asynchronous end-to-end, including async calls to Ollama via `httpx.AsyncClient`.

## Notes

- Environment variables are centralized in `wig20_agent/core/config.py`.
- API, MCP, and scraper are now run directly from package modules (no duplicated root wrapper files).
