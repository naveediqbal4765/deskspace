import pytest
from pydantic import ValidationError

from deskspace_backend.core.config import Settings


def test_settings_load_valid_values():
    settings = Settings(
        app_name="DeskSpace",
        debug=True,
        database_url="postgresql+psycopg://user:password@localhost:5434/deskspace",
        redis_url="redis://localhost:6379/0",
        jwt_secret_key="a" * 64,
        jwt_algorithm="HS256",
        access_token_expire_minutes=15,
        refresh_token_expire_days=7,
        _env_file=None,
    )

    assert settings.app_name == "DeskSpace"
    assert settings.debug is True
    assert settings.jwt_algorithm == "HS256"
    assert settings.access_token_expire_minutes == 15
    assert settings.refresh_token_expire_days == 7


def test_settings_reject_short_jwt_secret():
    with pytest.raises(ValidationError):
        Settings(
            app_name="DeskSpace",
            database_url="postgresql+psycopg://user:password@localhost:5434/deskspace",
            redis_url="redis://localhost:6379/0",
            jwt_secret_key="too-short",
            _env_file=None,
        )


def test_settings_load_from_environment(monkeypatch):
    monkeypatch.setenv("APP_NAME", "DeskSpace Test")
    monkeypatch.setenv("DEBUG", "true")
    monkeypatch.setenv(
        "DATABASE_URL",
        "postgresql+psycopg://user:password@localhost:5434/deskspace",
    )
    monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/0")
    monkeypatch.setenv("JWT_SECRET_KEY", "a" * 64)

    settings = Settings(_env_file=None)

    assert settings.app_name == "DeskSpace Test"
    assert settings.debug is True
    assert settings.jwt_secret_key.get_secret_value() == "a" * 64


def test_settings_reject_missing_required_values():
    with pytest.raises(ValidationError):
        Settings(_env_file=None)
