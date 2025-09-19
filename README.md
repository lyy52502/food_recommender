# Food Recommender (scaffold)

Run locally:

1. Copy `.env.example` -> `.env` and set keys
2. Install deps: `pip install -r requirements.txt`
3. Start server: `uvicorn app.main:app --reload`
4. POST to `/recommend` with JSON matching `Prefs` schema

Tests:
```
pytest -q
```
