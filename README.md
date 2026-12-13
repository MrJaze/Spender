# Spender

A personal expense tracker. React (Vite) frontend, Flask REST API, SQLite.

- Accounts: register, log in, reset password.
- Expenses with a title, amount, date and any number of tags.
- Overview with the total, title search and tag filters.
- Settings: tags, theme, accent color, profile, password.

## Setup

You need Python 3.10+ and Node.js 20+ with npm.

Backend:

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```

Frontend:

```bash
cd frontend
npm install
```

## Run

Use two terminals:

```bash
cd backend && source .venv/bin/activate && python run.py
```

```bash
cd frontend && npm run dev
```

Open http://localhost:5173. Vite forwards `/api` to Flask on port 5000.

With `FLASK_DEBUG=1`, as in `.env.example`, the backend restarts itself when its code
changes. Without a `.env` file you have to restart it yourself.

On first start the backend creates `backend/instance/spender.db` with all tables.
Missing tables are added on later starts, but existing tables are not altered: if
you change a column, migrate the database or delete the file.

## Configuration

Settings live in `backend/.env`; `backend/.env.example` describes each one.

- **Password reset email:** fill in the `SMTP_*` values. While `SMTP_HOST` is
  empty, the reset link is printed in the backend console.
- **Secret key:** if `SECRET_KEY` is empty, one is generated and kept in
  `backend/instance/secret_key`. Changing it logs everyone out.
- **Going live:** use a production WSGI server instead of `run.py`, serve the
  built frontend and `/api` from the same origin over HTTPS, set `SECRET_KEY`,
  `APP_URL`, `COOKIE_SECURE=1` and `FLASK_DEBUG=0`, and add rate limiting to
  `/api/auth/*` (there is none yet).

## Tests

Backend: accounts, password reset, tags, expenses, search and tag filters. Each
test uses its own temporary database.

```bash
cd backend && source .venv/bin/activate && python -m pytest
```

Frontend: text and control contrast (WCAG AA) for both themes with every accent.
Run it after changing a color.

```bash
cd frontend && npm test
```

## API

All requests and responses are JSON. Everything except `/api/auth/*` needs a login
and only ever touches the logged-in user's data. Errors look like
`{"error": "message", "code": "...", "fields": {"title": "Enter a title."}}`.

| Endpoint | What it does |
| --- | --- |
| `GET /api/auth/me` | Current user, or `null` |
| `POST /api/auth/register`, `login`, `logout` | Accounts and sessions |
| `POST /api/auth/forgot-password`, `reset-password` | Password reset |
| `PATCH /api/account` | Change username, email, theme or accent |
| `POST /api/account/password` | Change password |
| `GET`, `POST /api/tags` | List or add tags |
| `PUT`, `DELETE /api/tags/<id>` | Change or delete a tag |
| `GET /api/expenses?search=tea&tag=1&tag=2` | Expenses, newest first; both filters are optional and an expense must have all given tags |
| `POST /api/expenses` | Add an expense |
| `PUT`, `DELETE /api/expenses/<id>` | Change or delete an expense |

## Structure

```
backend/
  run.py              development entry point
  app/__init__.py     app factory; every endpoint outside auth.py requires login
  app/auth.py         /api/auth: register, login, logout, password reset
  app/account.py      /api/account: profile, appearance, password
  app/tags.py         /api/tags
  app/expenses.py     /api/expenses
  app/models.py       database tables
  tests/
frontend/src/
  App.jsx             login state and the views before login
  views/MainView.jsx  tags, expenses and view switching after login (no URL routes)
  api.js              API client
  styles.css          theme and accent variables at the top, then styles
  useExpenses.js      loads the expenses matching the search and tags
  views/, components/
frontend/tests/       contrast test
```
