# Skincare quiz and recommendation engine (demo)

A skin-type and skin-concern quiz that recommends a skincare routine, with reasons, from
rules that a brand can edit. Built as a demo to pitch to skincare brands.

**All skincare content and products in the seed are sample data, not medical advice.**
Have a dermatologist or licensed esthetician review the questions, rules and red-flag logic
before any real customer sees them.

## What is here

| Folder | What it is |
|---|---|
| `engine/` | Pure-Python rules engine. No Django, no database. Fully tested. |
| `backend/` | Django + DRF: database models, admin (content editing), seed loader, public API. |
| `seed/` | `skincare_seed_v1.json`: demo brand, rules, quizzes, fictional products, test cases. |
| `web/` | React frontend (in the other zip). |

## Run the backend (Windows PowerShell)

```powershell
cd C:\dev\skincare
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements/dev.txt

cd backend
copy .env.example .env          # then put a long random value in SECRET_KEY
python manage.py migrate
python manage.py load_seed
python manage.py createsuperuser
python manage.py runserver
```

* API docs: http://127.0.0.1:8000/api/docs/
* Admin (edit content): http://127.0.0.1:8000/admin/

Without `DATABASE_URL` in `.env` it uses SQLite. For PostgreSQL run `docker compose up -d`
and set the `DATABASE_URL` line shown in `.env.example`.

## Tests

```powershell
python -m pytest engine          # the rules engine
cd backend; python -m pytest     # models, admin, seed loader, API, DB-vs-seed parity
python -m ruff check .
```

## How it fits together

1. `load_seed` fills the database from the seed (safe to run again).
2. The backend builds an engine `Snapshot` from the database for each request.
3. `POST /api/quiz/next/` says which question to ask next. `POST /api/recommend/` returns the
   skin profile, routine (one product per step with reasons), tips, and why other products
   were left out. Answers are never stored.
4. A parity test proves the database gives the engine the same data, and the same results,
   as the seed file.

## Editing the quiz

Quizzes are versioned. A **published quiz is frozen**. In the admin: open *Quizzes*, select a
quiz, choose **Duplicate as a new draft**, edit the draft, then choose **Publish selected
drafts**. Publishing checks every rule name (flags, skin types, caution groups, steps) first,
and archives the version it replaces.

## API

| Endpoint | Purpose |
|---|---|
| `GET /api/meta/` | brand, skin types, concerns, step names, disclaimer |
| `POST /api/quiz/next/` | next question for `{answers, concerns, declared_skin_type?}` |
| `POST /api/recommend/` | full result for the same body |
| `GET /api/health/` | liveness check |

`answers` maps a question code to a list of option codes. Send `[]` to skip an optional question.

## Not built yet

Cart, checkout and payments (Paystack/Flutterwave), customer accounts, saving results,
analytics events, a React quiz-builder for brand editors (the Django admin is used for now),
CSV product import, and expert-reviewed content.
