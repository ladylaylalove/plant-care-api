from dotenv import load_dotenv
from flask import Flask

from plant_care.admin import admin_bp
from plant_care.auth import auth_bp
from plant_care.extensions import db, migrate
from plant_care.routes import main_bp


def create_app(config_name: str = "development") -> Flask:
    """Build and return a configured Flask app."""
    # Load .env only for local environments; production hosts set real env vars
    if config_name in ("development", "testing"):
        load_dotenv()

    # Import AFTER load_dotenv: config.py reads os.environ when first imported
    from config import config_by_name

    if config_name not in config_by_name:
        raise ValueError(
            f"Unknown config '{config_name}'. Use one of: {', '.join(config_by_name)}"
        )

    app = Flask(__name__)
    app.config.from_object(config_by_name[config_name])

    # Fail fast: never start without a database (enforces DATABASE_URL in production)
    if not app.config.get("SQLALCHEMY_DATABASE_URI"):
        raise RuntimeError(
            f"SQLALCHEMY_DATABASE_URI is not set for '{config_name}'. Set DATABASE_URL."
        )

    # Fail fast: never sign tokens without a secret
    if not app.config.get("JWT_SECRET"):
        raise RuntimeError(f"JWT_SECRET is not set for '{config_name}'. Set it in .env.")

    # Attach extensions AFTER config, so they read the right database URI
    db.init_app(app)
    migrate.init_app(app, db)

    # Import models so SQLAlchemy and Flask-Migrate know about every table
    from plant_care import models  # noqa: F401

    # Register blueprints (feature areas)
    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)

    return app
