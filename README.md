# ADS Portfolio
Personal portfolio of Teo Say Yong (ADS): projects, blog, contact form and a small admin area. Flask + SQLAlchemy, deployed on Render.

## Run locally
```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt -r requirements-dev.txt
cp .env.example .env                                 # then edit SECRET_KEY
flask --app run db upgrade
flask --app run run
```
The first account you register becomes the admin. Registration then closes (set `ALLOW_REGISTRATION=1` to reopen it temporarily).

## Security
- CSRF protection on every form, plus POST-only logout
- Admin pages limited to the owner account (id 1)
- Login rate limit (5 failed tries / 15 min per IP) and a new session on login
- Contact form: length limits, a honeypot field and a rate limit
- Security headers: CSP, X-Frame-Options, nosniff, Referrer-Policy, HSTS on HTTPS
- Secure, HttpOnly, SameSite cookies in production
- Secrets come only from environment variables; `.env`, databases and virtualenvs are git-ignored

## Tests
`pytest -q`, which also runs on every push via GitHub Actions.

## Deploy (Render)
`render.yaml` installs dependencies, runs migrations and starts gunicorn. It generates `SECRET_KEY` automatically. Set `DATABASE_URL` to a Postgres URL: the free plan's disk is wiped on every deploy, so SQLite data won't last.
