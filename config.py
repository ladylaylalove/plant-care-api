import os


class Config:
    """Settings shared by every environment."""
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    DEBUG = False
    TESTING = False

    # JWT: secret from the environment; algorithm and lifetime shared by all environments
    JWT_SECRET = os.environ.get("JWT_SECRET")
    JWT_ALGORITHM = "HS256"
    JWT_LIFETIME_SECONDS = 600  # 10 minutes


class DevelopmentConfig(Config):
    DEBUG = True
    # Use DATABASE_URL if set; otherwise fall back to a local SQLite file
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL", "sqlite:///dev.db")


class TestingConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"  # always; tests never touch a real DB
    JWT_SECRET = "test-only-jwt-secret"  # fixed, so tests run without a .env
    JWT_LIFETIME_SECONDS = 5  # short, so expiry is easy to test


class ProductionConfig(Config):
    # No fallback: None if missing; create_app refuses to start in that case.
    # .get() (not os.environ[...]) so importing config.py never crashes dev/testing.
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL")


config_by_name = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}
