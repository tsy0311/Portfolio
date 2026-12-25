"""Hardening on top of the env-provisioned admin: headers, owner-only admin, rate limits, honeypot."""
import pytest
from app import create_app
from app.models import db, User, Contact

@pytest.fixture()
def app(tmp_path, monkeypatch):
    monkeypatch.setenv('SECRET_KEY', 'test-only-secret')
    for k, v in {'ADMIN_USERNAME': 'owner', 'ADMIN_EMAIL': 'o@example.com', 'ADMIN_PASSWORD': 'owner-password-123'}.items():
        monkeypatch.setenv(k, v)
    a = create_app({'TESTING': True, 'WTF_CSRF_ENABLED': False, 'SQLALCHEMY_DATABASE_URI': f"sqlite:///{tmp_path / 't.db'}"})
    with a.app_context():
        other = User(username='intruder', email='i@example.com'); other.set_password('intruder-pass-123')
        db.session.add(other); db.session.commit()
    from app.security import login_limiter, contact_limiter
    login_limiter.hits.clear(); contact_limiter.hits.clear()
    return a

def login(c, u, p): return c.post('/login', data={'username': u, 'password': p})

def test_security_headers(app):
    r = app.test_client().get('/')
    assert "frame-ancestors 'none'" in r.headers['Content-Security-Policy']
    assert r.headers['X-Content-Type-Options'] == 'nosniff'
    assert r.headers['X-Frame-Options'] == 'DENY'

def test_only_owner_reaches_admin(app):
    c = app.test_client(); login(c, 'intruder', 'intruder-pass-123')
    assert c.get('/dashboard').status_code == 403
    c2 = app.test_client(); login(c2, 'owner', 'owner-password-123')
    assert c2.get('/dashboard').status_code == 200

def test_login_rate_limit(app):
    c = app.test_client()
    for _ in range(5): login(c, 'owner', 'wrong')
    assert login(c, 'owner', 'wrong').status_code == 429

def test_logout_needs_post(app):
    c = app.test_client(); login(c, 'owner', 'owner-password-123')
    assert c.get('/logout').status_code == 405

def test_contact_honeypot_stores_nothing(app):
    c = app.test_client()
    c.post('/contact', data={'name': 'Bot', 'email': 'b@example.com', 'message': 'buy now buy now', 'website': 'spam.example'})
    with app.app_context(): assert Contact.query.count() == 0
