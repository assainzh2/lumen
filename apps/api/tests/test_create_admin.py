"""Tests for lumen_api.create_admin: the INSERT (create_admin) and the CLI (main).

These need the database: they request the engine fixture, which gives a freshly
migrated, empty _test database.
"""

import pytest
import sqlalchemy as sa
from sqlalchemy.exc import IntegrityError

from lumen_api.create_admin import create_admin, main
from lumen_api.passwords import verify_password


def fake_getpass(monkeypatch: pytest.MonkeyPatch, *answers: str) -> None:
    """Make getpass.getpass return these answers in order instead of reading the keyboard."""
    replies = iter(answers)
    monkeypatch.setattr("getpass.getpass", lambda prompt="": next(replies))


def test_create_admin_inserts_user(engine: sa.Engine) -> None:
    """create_admin inserts one admin and returns its id. The email is lowercased and
    stripped, and only the hash of the password is stored.
    """
    with engine.begin() as conn:
        admin_id = create_admin(conn, "  Test@example.com ", "hunter2")
        row = conn.execute(
            sa.text("SELECT email, password_hash FROM admin_users WHERE id = :id"),
            {"id": admin_id},
        ).one()

    assert row.email == "test@example.com"
    assert row.password_hash != "hunter2"
    assert verify_password("hunter2", row.password_hash)


def test_create_admin_rejects_duplicate_email(engine: sa.Engine) -> None:
    """create_admin raises IntegrityError on a duplicate email (case-insensitive)."""
    # First transaction: it commits when this block ends.
    with engine.begin() as conn:
        create_admin(conn, "test@example.com", "hunter2")

    # Second transaction: starts only after the first one is finished.
    with pytest.raises(IntegrityError):
        with engine.begin() as conn:
            create_admin(conn, "TEST@example.com", "hunter2")


def test_main_creates_admin(
    engine: sa.Engine, test_db_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A valid run exits 0 and stores exactly one admin, with the email cleaned up."""
    # 1. Arrange: point main() at the test database and pre-type both passwords.
    monkeypatch.setenv("DATABASE_URL", test_db_url)
    fake_getpass(monkeypatch, "calm widget rotates facts", "calm widget rotates facts")

    # 2. Act: run the CLI exactly as `python -m lumen_api.create_admin --email ...` would.
    exit_code = main(["--email", "  Admin@Example.com "])

    # 3. Assert: the exit code, and what actually landed in the database.
    assert exit_code == 0
    with engine.connect() as conn:
        emails = conn.execute(sa.text("SELECT email FROM admin_users")).scalars().all()
    assert emails == ["admin@example.com"]


def test_main_refuses_short_password(engine, test_db_url: str, monkeypatch: pytest.MonkeyPatch) -> None:
    """A password shorter than MIN_PASSWORD_LENGTH is refused with exit code 1 and stores nothing."""
    monkeypatch.setenv("DATABASE_URL", test_db_url)
    fake_getpass(monkeypatch, "short")
    exit_code = main(["--email", "  admin@example.com "])
    assert exit_code == 1
    with engine.connect() as conn:
        count = conn.execute(sa.text("SELECT COUNT(*) FROM admin_users")).scalar_one()
    assert count == 0


def test_main_passwords_mismatch(engine, test_db_url: str, monkeypatch: pytest.MonkeyPatch) -> None:
    """Two different passwords are refused with exit code 1 and stores nothing."""
    monkeypatch.setenv("DATABASE_URL", test_db_url)
    fake_getpass(monkeypatch, "long enough password", "different password")
    exit_code = main(["--email", "admin@example.com"])
    assert exit_code == 1
    with engine.connect() as conn:
        count = conn.execute(sa.text("SELECT COUNT(*) FROM admin_users")).scalar_one()
    assert count == 0


def test_main_duplicate_email(engine, test_db_url: str, monkeypatch: pytest.MonkeyPatch) -> None:
    """Two runs with the same email are refused with exit code 1 and store only one admin."""
    monkeypatch.setenv("DATABASE_URL", test_db_url)
    fake_getpass(monkeypatch, "long enough password", "long enough password", "long enough password", "long enough password")
    exit_code1 = main(["--email", "admin@example.com"])
    assert exit_code1 == 0
    exit_code2 = main(["--email", "admin@example.com"])
    assert exit_code2 == 1
    with engine.begin() as conn:
        count = conn.execute(sa.text("SELECT COUNT(*) FROM admin_users")).scalar_one()
    assert count == 1