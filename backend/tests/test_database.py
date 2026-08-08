from unittest.mock import MagicMock, patch

from app.db.session import check_database_connection, get_db


def test_get_db_yields_and_closes_session() -> None:
    mock_session = MagicMock()

    with patch("app.db.session.SessionLocal", return_value=mock_session):
        generator = get_db()
        session = next(generator)
        assert session is mock_session

        generator.close()
        mock_session.close.assert_called_once()


def test_check_database_connection_success() -> None:
    mock_connection = MagicMock()
    mock_engine = MagicMock()
    mock_engine.connect.return_value.__enter__.return_value = mock_connection

    with patch("app.db.session.engine", mock_engine):
        assert check_database_connection() is True
        mock_connection.execute.assert_called_once()


def test_check_database_connection_failure() -> None:
    mock_engine = MagicMock()
    mock_engine.connect.side_effect = RuntimeError("boom")

    with patch("app.db.session.engine", mock_engine):
        assert check_database_connection() is False
