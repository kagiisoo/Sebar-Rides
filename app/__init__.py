import os

from flask import Flask
from flask_login import LoginManager
from flask_wtf.csrf import CSRFProtect

from .models import User, db

login_manager = LoginManager()
login_manager.login_view = "main.login"
csrf = CSRFProtect()


def create_app():
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-only-change-me")
    db_url = os.environ.get("DATABASE_URL", "sqlite:///villagerides.db")
    if db_url.startswith("postgres://"):  # some hosts still use the old scheme
        db_url = db_url.replace("postgres://", "postgresql://", 1)
    app.config["SQLALCHEMY_DATABASE_URI"] = db_url
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    from .routes import bp

    app.register_blueprint(bp)

    with app.app_context():
        db.create_all()
        # On a free host the database can be wiped on restart, so the demo
        # accounts are re-created automatically when AUTO_SEED=1 is set.
        if os.environ.get("AUTO_SEED") == "1":
            from .seed import seed

            seed()

    return app


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))
