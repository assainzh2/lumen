"""Command line: create an admin user for the dashboard.

Usage, from apps/api with .env loaded (set -a; source ../../.env; set +a):
    uv run --python 3.12 python -m lumen_api.create_admin --email you@example.com

The password is asked for twice with getpass: hidden while typing and never part
of the command, so it never lands in shell history. Exit code 0 means created,
1 means refused (with the reason on stderr).
"""

import argparse
import getpass
import sys

import psycopg
import sqlalchemy as sa
from sqlalchemy.exc import IntegrityError

from lumen_api.db import create_engine_from_env
from lumen_api.passwords import hash_password

MIN_PASSWORD_LENGTH = 15  # NIST SP 800-63B rev. 4, password as the only factor


def create_admin(conn: sa.Connection, email: str, password: str) -> int:
    """Insert one admin and return its id.

    The email is stripped and lowercased before it is stored; only the hash of
    the password is stored. A duplicate email is not checked here: the unique
    index on LOWER(email) refuses it, and the IntegrityError reaches the caller.
    """
    email_clean = email.strip().lower()
    password_hash = hash_password(password)
    result = conn.execute(
        sa.text(
            "INSERT INTO admin_users (email, password_hash) VALUES (:email, :password_hash) RETURNING id"
        ),
        {"email": email_clean, "password_hash": password_hash},
    )
    return result.scalar_one()


def main(argv: list[str] | None = None) -> int:
    """Parse the arguments, ask for the password, create the admin. Returns the exit code.

    argv is None when run from the terminal (argparse then reads sys.argv);
    tests pass a list instead.
    """
    parser = argparse.ArgumentParser(
        description="Create an admin user for the Lumen dashboard."
    )
    parser.add_argument("--email", required=True, help="the admin's email address")
    args = parser.parse_args(argv)

    if "@" not in args.email:
        print("Refused: that doesn't look like an email address.", file=sys.stderr)
        return 1

    password = getpass.getpass("Password: ")
    if len(password) < MIN_PASSWORD_LENGTH:
        print(
            f"Refused: use at least {MIN_PASSWORD_LENGTH} characters.", file=sys.stderr
        )
        return 1
    if getpass.getpass("Repeat password: ") != password:
        print("Refused: the two passwords don't match.", file=sys.stderr)
        return 1

    engine = create_engine_from_env()
    try:
        # One transaction: commits on success, rolls back on any error.
        with engine.begin() as conn:
            admin_id = create_admin(conn, args.email, password)
    except IntegrityError as e:
        if isinstance(e.orig, psycopg.errors.UniqueViolation):
            print(
                f"Refused: an admin with email {args.email!r} already exists.",
                file=sys.stderr,
            )
            return 1
        raise  # any other database error is a bug: let it crash loudly
    finally:
        engine.dispose()

    print(f"Created admin {admin_id}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
