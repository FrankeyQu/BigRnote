# BigRNote Backend

## Local setup

1. Create a virtual environment and install dependencies.
   `python -m venv .venv`
   `.\.venv\Scripts\activate`
   `pip install -r requirements.txt`

2. Create your local environment file.
   `Copy-Item .env.example .env`

3. Fill in the required keys in `.env`.
   `MINIMAX_API_KEY`
   `DATA_API_KEY`
   `DATA_API_URL`
   Recommended Just One base URL: `https://api.justoneapi.com`

4. Run the preflight checks before starting the API.
   `python scripts/preflight.py`

5. Optionally probe local PostgreSQL and Redis.
   `python scripts/preflight.py --check-services --include-extended-imports`

6. Start the backend.
   `uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload`

## What the preflight checks

- Whether `.env` exists
- Whether required runtime files are present
- Whether required environment variables are missing or still placeholders
- Whether core Python packages are installed
- Whether local PostgreSQL and Redis sockets are reachable when `--check-services` is used

## Recommended local workflow

1. Start PostgreSQL and Redis first.
2. Run `python scripts/preflight.py --check-services --include-extended-imports`.
3. Run `python -m unittest discover -s tests -p "test_*.py"`.
4. Start `uvicorn` only after preflight and tests pass.
