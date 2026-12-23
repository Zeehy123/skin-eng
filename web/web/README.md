# Skin quiz: React frontend

Talks to the Django API in the backend zip. Needs Node.js 20 or newer.

```powershell
cd C:\dev\skincare\web
npm install
npm run dev          # http://localhost:5173
```

Start the backend first (`python manage.py runserver` in `backend/`). In development the
Vite server forwards `/api` to `http://127.0.0.1:8000`, so there is nothing to configure.

| Command | What it does |
|---|---|
| `npm run dev` | development server with live reload |
| `npm test` | unit tests (state, formatting, screen rendering) |
| `npm run build` | type-check and build to `dist/` |

## Deploying

Build with `VITE_API_URL=https://your-api.example.com npm run build`, host `dist/` on any static
host, and add the site's address to `CORS_ALLOWED_ORIGINS` in the backend `.env`.

## How it works

`src/state.ts` holds the journey (welcome, basics, your skin type, concerns, follow-ups, result)
as a small reducer. After every answer the app asks `POST /api/quiz/next/` which question comes
next, so the quiz rules live only in the backend. The brand name and colours come from
`GET /api/meta/`. Nothing is saved: answers stay in the browser until the result is built.
