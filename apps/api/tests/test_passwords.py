"""Tests for lumen_api.passwords: hashing and verifying admin passwords.

Pure logic, so no database: none of these tests request the engine fixture.
"""

import pytest
from argon2.exceptions import InvalidHashError

from lumen_api.passwords import hash_password, verify_password

# Generated once with argon2-cffi's PasswordHasher (default settings) for "hunter2".
# Pinned so that hashes already stored in admin_users keep verifying after library
# upgrades. Split at the last "$": settings and salt first, then the hash itself.
KNOWN_HUNTER2_HASH = (
    "$argon2id$v=19$m=65536,t=3,p=4$7mhX6L6gBzQ9b4KN8i2BVw"
    "$r9jOUygMH9YcISLihVnMd2SYdCYisc39M8xjr0fMErU"
)


def test_hash_is_argon2id() -> None:
    """The hash starts with the argon2id prefix and our expected cost settings.

    Pinning m, t and p is deliberate: this fails if a library upgrade changes them.
    """
    password_hash = hash_password("hunter2")
    assert password_hash.startswith("$argon2id$v=19$m=65536,t=3,p=4$")


def test_verify_password() -> None:
    """True for the right password; False for a wrong one and for different case."""
    password_hash = hash_password("hunter2")
    assert verify_password("hunter2", password_hash) is True
    assert verify_password("wrongpassword", password_hash) is False
    assert verify_password("Hunter2", password_hash) is False


def test_same_password_gives_different_hashes() -> None:
    """Each hash gets a fresh random salt, so hashing twice differs, yet both verify."""
    password_hash1 = hash_password("hunter2")
    password_hash2 = hash_password("hunter2")
    assert password_hash1 != password_hash2
    assert verify_password("hunter2", password_hash1) is True
    assert verify_password("hunter2", password_hash2) is True


def test_verify_password_with_known_hash() -> None:
    """A hash made earlier (pinned above) still verifies with today's library."""
    assert verify_password("hunter2", KNOWN_HUNTER2_HASH) is True
    assert verify_password("wrongpassword", KNOWN_HUNTER2_HASH) is False
    assert verify_password("Hunter2", KNOWN_HUNTER2_HASH) is False


def test_verify_password_raises_on_garbage_hash() -> None:
    """A value that isn't a hash at all raises instead of quietly returning False.

    That points to corrupted data or a bug, which should be loud, not look like
    a wrong password.
    """
    with pytest.raises(InvalidHashError):
        verify_password("hunter2", "not_a_valid_hash")
