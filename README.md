# ADS Portfolio
Personal portfolio of Teo Say Yong (ADS): projects, blog, contact form and a small admin area. Flask + SQLAlchemy, deployed on Render.

## Run locally
```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt -r requirements-dev.txt
cp .env.example .env                                 # then edit SECRET_KEY
flask --app run run
```
There is no public sign-up. The admin account comes from `ADMIN_USERNAME`, `ADMIN_EMAIL` and `ADMIN_PASSWORD`: change `ADMIN_PASSWORD` and restart to rotate it. `SECRET_KEY` is required.

## Security
- CSRF protection on every form, plus POST-only logout
- No public registration; admin pages limited to the env-provisioned owner account
- Login rate limit (5 failed tries / 15 min per IP) and a new session on login
- Contact form: length limits, a honeypot field and a rate limit
- Security headers: CSP, X-Frame-Options, nosniff, Referrer-Policy, HSTS on HTTPS
- Secure, HttpOnly, SameSite cookies in production
- Secrets come only from environment variables; `.env`, databases and virtualenvs are git-ignored

## Tests
`pytest -q`, which also runs on every push via GitHub Actions.

## Deploy (Render)
`render.yaml` installs dependencies and starts gunicorn; tables are created on start. It generates `SECRET_KEY`; set `ADMIN_USERNAME`, `ADMIN_EMAIL` and `ADMIN_PASSWORD` in the Render dashboard. Set `DATABASE_URL` to a Postgres URL: the free plan's disk is wiped on every deploy, so SQLite data won't last.
