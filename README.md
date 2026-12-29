Setup: `python -m venv .venv`, activate it, then `pip install -r requirements.txt`.
Create demo firms and API keys (printed once): `python -m app.seed`.
Run: `uvicorn app.main:create_app --factory`, then open http://127.0.0.1:8000/docs (send the key as `X-API-Key`).
Upload files to `POST /files`, named like `finance_2026_12_01_073000.csv` (.csv, .txt or .json).
Tests: `python -m pytest`.
