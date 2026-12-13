# Spender

A personal expense tracker. React (Vite) frontend, Flask REST API, SQLite.

- Accounts: register, log in, reset password.
- Expenses with a title, amount, date and any number of tags.
- Overview with this month's total and sums per tag, title search and tag filters.
- Statistics: a table of sums per day, week, month or year, with a column per tag.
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

## Run in Docker

Everything runs in one container, in which Flask serves both the API and the built
frontend:

```bash
cp .env.example .env           # then set APP_URL
docker compose up -d --build
```

Open http://localhost:2240. The port and all other settings are in `.env`, next to
`docker-compose.yml`.

The database lives in the Docker volume `spender_data`, which survives updates and
`docker compose down`, but not `docker compose down -v`. To back it up into the
current folder, even while the app is running:

```bash
docker compose exec -T spender python -c "import sqlite3; sqlite3.connect('instance/spender.db').backup(sqlite3.connect('/tmp/backup.db'))"
docker compose cp spender:/tmp/backup.db ./spender-backup.db
```

Anyone who can open the app can register, and login attempts aren't limited. Before
making it reachable from the internet, put something like Cloudflare Access in front.

## Deploy to the NAS

Every push to `master` runs `.github/workflows/deploy.yml`. It runs the tests, builds
the container and checks that it starts, then updates `/volume1/docker/Spender` on the
NAS over SSH through a Cloudflare tunnel. If a test fails, the NAS isn't touched.

Set up once:

1. In the GitHub repository, under Settings > Secrets and variables > Actions, add
   `NAS_HOST`, `NAS_USERNAME`, `NAS_PASSWORD`, `CF_CLIENT_ID` and `CF_CLIENT_SECRET`.
2. The NAS user must be able to run `git` and `docker` without `sudo`, and to write to
   `/volume1/docker`. The first deployment creates the folder.
3. After the first deployment, create `/volume1/docker/Spender/.env` from
   `.env.example`, set `APP_URL`, and run `docker compose up -d` in that folder.

## Tests

Backend: accounts, password reset, tags, expenses, filters, the monthly summary and
statistics. Each test uses its own temporary database.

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
| `GET /api/stats/current-month` | This month's total and sums per tag |
| `GET /api/stats?granularity=month&tags=1,2,3` | Sums per `day`, `week`, `month` or `year`, newest first; without `tags`, all tags |

Amounts in responses are whole cents. In both statistics, an expense with several tags
counts in full for each of them, while totals count every expense once, whatever tags
are selected. Both take an optional `today=YYYY-MM-DD`, which the frontend sends in case
the server is in another time zone.

## Structure

```
backend/
  run.py              development entry point
  app/__init__.py     app factory; every endpoint outside auth.py requires login
  app/auth.py         /api/auth: register, login, logout, password reset
  app/account.py      /api/account: profile, appearance, password
  app/tags.py         /api/tags
  app/expenses.py     /api/expenses
  app/stats.py        /api/stats: monthly summary and statistics
  app/frontend.py     serves the built frontend in Docker
  app/models.py       database tables
  tests/
frontend/src/
  App.jsx             login state and the views before login
  views/MainView.jsx  tags, expenses and view switching after login (no URL routes)
  api.js              API client
  styles.css          theme and accent variables at the top, then styles
  useApiData.js       loads data, with loading and error state
  useExpenses.js      the expenses matching the search and tags
  views/, components/
frontend/tests/       contrast test
```
