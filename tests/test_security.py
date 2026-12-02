import pytest
from app import create_app
from app.models import db, User

@pytest.fixture()
def app(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "sqlite://")
    import importlib, config; importlib.reload(config)
    a = create_app(); a.config.update(TESTING=True, WTF_CSRF_ENABLED=False)
    with a.app_context():
        db.create_all()
        owner = User(username="ads", email="a@example.com"); owner.set_password("owner-password-123")
        other = User(username="x", email="x@example.com"); other.set_password("other-password-123")
        db.session.add_all([owner, other]); db.session.commit()
    yield a

def login(c, u, p): return c.post("/login", data={"username": u, "password": p})

def test_security_headers(app):
    r = app.test_client().get("/")
    assert r.status_code == 200
    assert "frame-ancestors 'none'" in r.headers["Content-Security-Policy"]
    assert r.headers["X-Content-Type-Options"] == "nosniff"

def test_registration_closed_after_first_user(app):
    r = app.test_client().get("/register")
    assert r.status_code == 302 and "/login" in r.headers["Location"]

def test_admin_only_owner(app):
    c = app.test_client(); login(c, "x", "other-password-123")
    assert c.get("/admin/dashboard" if any(r.rule == "/admin/dashboard" for r in app.url_map.iter_rules()) else "/dashboard").status_code == 403
    c2 = app.test_client(); login(c2, "ads", "owner-password-123")
    assert c2.get("/admin/dashboard" if any(r.rule == "/admin/dashboard" for r in app.url_map.iter_rules()) else "/dashboard").status_code == 200

def test_login_rate_limit(app):
    from app.security import login_limiter; login_limiter.hits.clear()
    c = app.test_client()
    for _ in range(5): login(c, "ads", "wrong")
    assert login(c, "ads", "wrong").status_code == 429

def test_contact_honeypot_stores_nothing(app):
    from app.models import Contact
    c = app.test_client()
    c.post("/contact", data={"name": "Bot", "email": "b@example.com", "message": "buy now buy now", "website": "spam.example"})
    with app.app_context(): assert Contact.query.count() == 0
