from flask import Flask, render_template
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_migrate import Migrate
from werkzeug.middleware.proxy_fix import ProxyFix
from flask_wtf.csrf import CSRFProtect
from .models import db, User
from .security import init_security

csrf = CSRFProtect()

def create_app():
    app = Flask(__name__, instance_relative_config=True)
    
    # Load the default configuration
    app.config.from_object('config.Config')

    # Behind Render's proxy: trust one hop for client IP and https
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)
    init_security(app)
    csrf.init_app(app)

    # Initialize extensions
    db.init_app(app)

    login_manager = LoginManager()
    login_manager.login_view = 'auth.login'
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    migrate = Migrate(app, db)
    
    # Register blueprints
    from .routes import main, auth, admin
    app.register_blueprint(main)
    app.register_blueprint(auth)
    app.register_blueprint(admin)

    @app.errorhandler(403)
    def forbidden(e):
        return render_template('error.html', code=403, msg="You don't have access to this page."), 403

    @app.errorhandler(404)
    def not_found(e):
        return render_template('error.html', code=404, msg="Page not found."), 404

    @app.errorhandler(429)
    def too_many(e):
        return render_template('error.html', code=429, msg="Too many attempts. Please wait a few minutes."), 429

    return app
