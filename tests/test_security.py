import pytest

from app import create_app
from app.models import User

TEST_SECRET = 'test-only-secret'


@pytest.fixture
def make_app(tmp_path, monkeypatch):
    for name in ('SECRET_KEY', 'ADMIN_USERNAME', 'ADMIN_EMAIL', 'ADMIN_PASSWORD'):
        monkeypatch.delenv(name, raising=False)

    def _make(**env):
        for key, value in env.items():
            monkeypatch.setenv(key, value)
        return create_app({
            'TESTING': True,
            'WTF_CSRF_ENABLED': False,
            'SQLALCHEMY_DATABASE_URI': f"sqlite:///{tmp_path / 'test.db'}",
        })

    return _make


# 2. Session secret: fail closed

def test_missing_secret_key_fails_closed(make_app):
    with pytest.raises(RuntimeError, match='SECRET_KEY'):
        make_app()


def test_secret_key_comes_from_env(make_app):
    app = make_app(SECRET_KEY=TEST_SECRET)
    assert app.config['SECRET_KEY'] == TEST_SECRET


# 3. Empty DB created on start

def test_start_creates_empty_database(make_app):
    app = make_app(SECRET_KEY=TEST_SECRET)
    with app.app_context():
        assert User.query.count() == 0


# 1. No open admin registration

def test_register_route_is_gone(make_app):
    app = make_app(SECRET_KEY=TEST_SECRET)
    client = app.test_client()
    resp = client.post('/register', data={
        'username': 'attacker', 'email': 'a@example.com',
        'password': 'pw', 'confirm_password': 'pw',
    })
    assert resp.status_code == 404
    with app.app_context():
        assert User.query.count() == 0


def test_pages_render_without_register_link(make_app):
    app = make_app(SECRET_KEY=TEST_SECRET)
    client = app.test_client()
    for path in ('/', '/login'):
        resp = client.get(path)
        assert resp.status_code == 200
        assert b'/register' not in resp.data


def test_admin_dashboard_requires_login(make_app):
    app = make_app(SECRET_KEY=TEST_SECRET)
    resp = app.test_client().get('/dashboard')
    assert resp.status_code == 302
    assert '/login' in resp.headers['Location']


def test_admin_provisioned_from_env_can_log_in(make_app):
    app = make_app(SECRET_KEY=TEST_SECRET, ADMIN_USERNAME='owner',
                   ADMIN_EMAIL='owner@example.com', ADMIN_PASSWORD='first-pass')
    client = app.test_client()
    resp = client.post('/login', data={'username': 'owner', 'password': 'first-pass'})
    assert resp.status_code == 302
    assert client.get('/dashboard').status_code == 200


def test_env_password_change_rotates_admin_password(make_app):
    make_app(SECRET_KEY=TEST_SECRET, ADMIN_USERNAME='owner',
             ADMIN_EMAIL='owner@example.com', ADMIN_PASSWORD='old-pass')
    app = make_app(ADMIN_PASSWORD='new-pass')
    with app.app_context():
        assert User.query.count() == 1
        user = User.query.filter_by(username='owner').one()
        assert user.check_password('new-pass')
        assert not user.check_password('old-pass')


def test_partial_admin_env_fails_closed(make_app):
    with pytest.raises(RuntimeError, match='ADMIN_'):
        make_app(SECRET_KEY=TEST_SECRET, ADMIN_USERNAME='owner')


@pytest.mark.parametrize('name', ['ADMIN_USERNAME', 'ADMIN_EMAIL', 'ADMIN_PASSWORD'])
def test_whitespace_only_admin_value_fails_closed(make_app, name):
    env = {'SECRET_KEY': TEST_SECRET, 'ADMIN_USERNAME': 'owner',
           'ADMIN_EMAIL': 'owner@example.com', 'ADMIN_PASSWORD': 'pw'}
    env[name] = '   '
    with pytest.raises(RuntimeError, match='ADMIN_'):
        make_app(**env)


def test_admin_email_kept_in_sync(make_app):
    make_app(SECRET_KEY=TEST_SECRET, ADMIN_USERNAME='owner',
             ADMIN_EMAIL='old@example.com', ADMIN_PASSWORD='pw')
    app = make_app(ADMIN_EMAIL='new@example.com')
    with app.app_context():
        assert User.query.filter_by(username='owner').one().email == 'new@example.com'


def test_admin_email_clash_fails_closed_without_values(make_app):
    app = make_app(SECRET_KEY=TEST_SECRET)
    with app.app_context():
        from app.models import db
        other = User(username='someone', email='taken@example.com')
        other.set_password('x')
        db.session.add(other)
        db.session.commit()
    with pytest.raises(RuntimeError) as exc:
        make_app(ADMIN_USERNAME='owner', ADMIN_EMAIL='taken@example.com',
                 ADMIN_PASSWORD='secret-pw')
    message = str(exc.value)
    assert 'ADMIN_EMAIL' in message
    for value in ('taken@example.com', 'owner', 'secret-pw'):
        assert value not in message
    assert exc.value.__cause__ is None and exc.value.__context__ is None
