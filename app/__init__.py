import os

from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_migrate import Migrate
from .models import db, User

ADMIN_ENV = ('ADMIN_USERNAME', 'ADMIN_EMAIL', 'ADMIN_PASSWORD')


def provision_admin():
    """Create or update the single admin account from ADMIN_* env vars.

    Unset: no account is touched. Partly set or blank: refuse to start.
    The env values are authoritative: changing ADMIN_PASSWORD or ADMIN_EMAIL
    and restarting updates the account. Error messages never include values.
    """
    values = {name: os.environ.get(name, '') for name in ADMIN_ENV}
    if not any(values.values()):
        return
    if not all(value.strip() for value in values.values()):
        raise RuntimeError('Set all of ADMIN_USERNAME, ADMIN_EMAIL and ADMIN_PASSWORD '
                           '(non-blank), or none.')
    username = values['ADMIN_USERNAME'].strip()
    email = values['ADMIN_EMAIL'].strip()
    user = User.query.filter_by(username=username).first()
    clash = User.query.filter(User.email == email, User.username != username).first()
    if clash is not None:
        raise RuntimeError('ADMIN_EMAIL is already used by another account; '
                           'choose a different ADMIN_EMAIL or remove that account.')
    if user is None:
        user = User(username=username)
        db.session.add(user)
    user.email = email
    user.set_password(values['ADMIN_PASSWORD'])
    db.session.commit()


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)

    # Load the default configuration
    app.config.from_object('config.Config')
    if test_config:
        app.config.update(test_config)

    # Fail closed: no built-in fallback for the session secret
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY')
    if not app.config['SECRET_KEY']:
        raise RuntimeError('SECRET_KEY environment variable is required.')

    # Initialize extensions
    db.init_app(app)

    login_manager = LoginManager()
    login_manager.login_view = 'auth.login'
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    migrate = Migrate(app, db)

    # Register blueprints
    from .routes import main, auth, admin
    app.register_blueprint(main)
    app.register_blueprint(auth)
    app.register_blueprint(admin)

    # The database is not shipped with the code: create an empty one on start
    os.makedirs(app.instance_path, exist_ok=True)
    with app.app_context():
        db.create_all()
        provision_admin()

    return app
