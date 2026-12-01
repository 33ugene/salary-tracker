# Salary Tracker

A multi-user web app for tracking irregular income (tutoring, freelance work, events) in Malaysian Ringgit. Each user records income entries, filters and searches them, sees monthly and yearly totals on a dashboard, and exports their data to CSV.

**Live demo:** https://7salary-tracker.up.railway.app
**Demo login:** username: testuser password: Difficult123Password

![Dashboard](docs/dashboard.png)
![Records](docs/records.png)
![Add](docs/add.png)

## Features

- **Accounts:** registration with password-strength checking (zxcvbn), login, and logout that invalidates the session on the server.
- **Income records:** add, edit and delete entries (date, category, description, quantity, rate per unit).
- **Dashboard:** this month's and this year's earnings, record count, average per record, the 10 most recent entries and a monthly income chart (Chart.js).
- **Records page:** filter by category and month, search descriptions, sort (newest, oldest, highest, lowest) and paginate (20 per page).
- **CSV export:** per year, with optional month and keyword filters. Cells that start with `=`, `+`, `-` or `@` are neutralised so spreadsheets do not run them as formulas.
- **Per-user data:** every query is scoped to the logged-in user, so one user cannot read, edit or delete another user's records.

## Tech stack

Python, Flask, SQLite (`sqlite3`), Jinja2, Bootstrap 5.3, Bootstrap Icons, Chart.js, gunicorn, pytest.

## Run it locally

Requires Python 3.11 or newer.

```bash
git clone https://github.com/33ugene/salary-tracker
cd salary-tracker

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt

cp .env.example .env
# Put a random key after SECRET_KEY= in .env. Generate one with:
python -c "import secrets; print(secrets.token_hex(32))"

python init_db.py                # creates database/salary_dev.db
flask --app app run --debug      # http://127.0.0.1:5000
```

`seed.py` is an optional local helper for sample data and is not part of the deployed app.

## Run the tests

```bash
pytest
```

The tests build a temporary database for each test and set their own `SECRET_KEY` and `APP_ENV`, so they never touch your development data and need no `.env` file. They cover registration and login, the login throttle, session invalidation after logout, CSRF rejection, cross-user record isolation, CSV formula neutralising, and input validation.

## Configuration

| Variable | Required | Purpose |
|---|---|---|
| `SECRET_KEY` | yes | Signs session cookies. Use a different random value in each environment and never commit it. |
| `APP_ENV` | yes | `development` or `production`. Anything else stops the app at startup. Production turns on the `Secure` cookie flag. |
| `DATABASE` | production only | Path to the SQLite file. Defaults to `/data/salary.db`, so mount persistent storage there. Development always uses `database/salary_dev.db`. |

## Deploy

1. Provision persistent storage mounted at `/data` (or set `DATABASE` to wherever it is mounted).
2. Set `SECRET_KEY` and `APP_ENV=production` in the host's environment settings.
3. Run `python init_db.py` once to create the tables.
4. Start the app with `gunicorn app:app`. The host must terminate HTTPS.

Schema changes to an existing database are described in [MIGRATIONS.md](MIGRATIONS.md), because `CREATE TABLE IF NOT EXISTS` never alters existing tables.

## Design decisions

- **SQLite instead of PostgreSQL.** One small app with a handful of users and low write volume. SQLite needs no separate server, and backing it up means copying one file. The limit is a single app instance, which is fine here.
- **Money stored as integer sen.** `RM25.50` is stored as `2550`, and input is parsed with `Decimal`, so there is no floating-point rounding in stored totals.
- **Server-side session revocation.** Flask cookies are signed, not encrypted, so logging out bumps a `session_version` on the user row. Any older cookie for that user stops working. Sessions last two hours.
- **CSRF protection by hand.** A per-session token is checked on every POST with a constant-time comparison. Cookies are `HttpOnly` and `SameSite=Lax`.
- **Brute-force throttle.** After 5 failed logins for the same username and IP within 15 minutes, further attempts get HTTP 429. A dummy password hash is checked for unknown usernames, so response time does not reveal which usernames exist.
- **Parameterised SQL everywhere.** Sort order comes from a fixed allow-list rather than user input.

## Known limitations

- Registration is not rate-limited.
- Old failed-login rows are only cleared after a successful login for that user.
- Single SQLite file: no horizontal scaling.
- Chart.js loads from a CDN, so the dashboard chart needs internet access.

## Project layout

```text
app.py           routes, security headers, CSRF, session handling
config.py        environment configuration, fails fast if misconfigured
validators.py    income form validation
init_db.py       creates tables from database/schema.sql
database/        schema.sql
templates/       Jinja2 pages
static/css/      styles
tests/           pytest suite
```
