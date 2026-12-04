"""Tests for database module."""

from unittest.mock import MagicMock, patch

import pytest


class TestCreateEngine:
    """Tests for engine creation."""

    def test_engine_exists(self):
        """Engine is created and available in the database module."""
        from deskspace_backend.database import engine

        assert engine is not None

    def test_engine_url_matches_settings_database_url(self):
        """Engine URL matches the database URL from settings."""
        from sqlalchemy.engine import make_url

        from deskspace_backend.core.config import settings
        from deskspace_backend.database import engine

        assert engine.url == make_url(settings.database_url)

    def test_engine_echo_matches_debug_setting(self):
        """Engine echo parameter matches settings.debug value."""
        from deskspace_backend.core.config import settings
        from deskspace_backend.database import engine

        assert engine.echo == settings.debug

    def test_engine_pool_pre_ping_enabled(self):
        """Engine uses pool_pre_ping for connection validation."""
        from deskspace_backend.database import engine

        assert engine.pool._pre_ping is True


class TestGetSession:
    """Tests for get_session() dependency function."""

    @patch("deskspace_backend.database.Session")
    @patch("deskspace_backend.database.engine")
    def test_get_session_yields_session_instance(
        self, mock_engine, mock_session_class
    ):
        """get_session() generator yields a Session object."""
        mock_session = MagicMock()
        mock_session_class.return_value = mock_session

        from deskspace_backend.database import get_session

        generator = get_session()
        session = next(generator)

        assert session is mock_session

    @patch("deskspace_backend.database.Session")
    @patch("deskspace_backend.database.engine")
    def test_get_session_uses_correct_engine(
        self, mock_engine, mock_session_class
    ):
        """Session is created using the module's engine."""
        mock_session = MagicMock()
        mock_session_class.return_value = mock_session

        from deskspace_backend.database import get_session

        generator = get_session()
        next(generator)

        mock_session_class.assert_called_once_with(mock_engine)

    @patch("deskspace_backend.database.Session")
    @patch("deskspace_backend.database.engine")
    def test_get_session_closes_session_on_exit(
        self, mock_engine, mock_session_class
    ):
        """Session is closed after the generator exits normally."""
        mock_session = MagicMock()
        mock_session_class.return_value = mock_session

        from deskspace_backend.database import get_session

        generator = get_session()
        next(generator)

        with pytest.raises(StopIteration):
            next(generator)

        mock_session.close.assert_called_once()

    @patch("deskspace_backend.database.Session")
    @patch("deskspace_backend.database.engine")
    def test_get_session_closes_session_on_exception(
        self, mock_engine, mock_session_class
    ):
        """Session is closed when an exception occurs."""
        mock_session = MagicMock()
        mock_session_class.return_value = mock_session

        from deskspace_backend.database import get_session

        generator = get_session()
        next(generator)

        with pytest.raises(ValueError):
            generator.throw(ValueError("Test exception"))

        mock_session.close.assert_called_once()

    @patch("deskspace_backend.database.Session")
    @patch("deskspace_backend.database.engine")
    def test_get_session_does_not_call_commit_or_rollback(
        self, mock_engine, mock_session_class
    ):
        """The dependency does not explicitly commit or rollback."""
        mock_session = MagicMock()
        mock_session_class.return_value = mock_session

        from deskspace_backend.database import get_session

        generator = get_session()
        next(generator)

        with pytest.raises(StopIteration):
            next(generator)

        mock_session.commit.assert_not_called()
        mock_session.rollback.assert_not_called()
