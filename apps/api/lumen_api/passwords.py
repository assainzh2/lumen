"""Password hashing for admin users: turn a password into an argon2id hash, and check one.

Pure functions: no database, no environment, no network. The CLI (create_admin)
and, in slice 4, the login endpoint both use these two functions, so the
hashing rules live in exactly one place.
"""

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

# One hasher for the module: it only holds the cost settings (argon2-cffi defaults).
_HASHER = PasswordHasher()


def hash_password(password: str) -> str:
    """Return an argon2id hash string for the password, with a fresh random salt.

    The string carries everything needed to verify later (algorithm, cost
    settings, salt, hash), so it is the only thing stored in admin_users.
    """
    return _HASHER.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    """Return True if the password matches the stored hash, False if it doesn't.

    Raises if password_hash is not a valid argon2 hash: that is corrupted data
    or a bug, not a wrong password.
    """
    try:
        return _HASHER.verify(password_hash, password)
    except VerifyMismatchError:
        return False
