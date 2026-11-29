"""
Cryptographic Password Hashing and Verification
Supports Argon2id (primary) with bcrypt fallback and secure salt handling.
"""
import base64
import hashlib
import hmac
import os
from typing import Tuple

try:
    from argon2 import PasswordHasher
    from argon2.exceptions import VerifyMismatchError
    _HAS_ARGON2 = True
    _argon2_hasher = PasswordHasher(
        time_cost=3,
        memory_cost=65536,  # 64 MB
        parallelism=4,
        hash_len=32,
        salt_len=16,
    )
except ImportError:
    _HAS_ARGON2 = False

try:
    import bcrypt
    _HAS_BCRYPT = True
except ImportError:
    _HAS_BCRYPT = False


def hash_password(password: str) -> str:
    """
    Hashes password using Argon2id if available, otherwise bcrypt,
    or PBKDF2-HMAC-SHA256 with 600,000 iterations as robust standard library fallback.
    """
    if not password:
        raise ValueError("Password cannot be empty.")

    if len(password) < 8:
        raise ValueError("Password must be at least 8 characters.")

    if _HAS_ARGON2:
        return f"argon2id${_argon2_hasher.hash(password)}"

    if _HAS_BCRYPT:
        salt = bcrypt.gensalt(rounds=12)
        hashed = bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")
        return f"bcrypt${hashed}"

    # Pure standard library PBKDF2 fallback (high iteration count)
    salt = os.urandom(16)
    key = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 600_000)
    salt_b64 = base64.b64encode(salt).decode("utf-8")
    key_b64 = base64.b64encode(key).decode("utf-8")
    return f"pbkdf2_sha256$600000${salt_b64}${key_b64}"


def verify_password(password: str, hashed_password: str) -> bool:
    """Verifies a plaintext password against a stored hashed string."""
    if not password or not hashed_password:
        return False

    try:
        if hashed_password.startswith("argon2id$") and _HAS_ARGON2:
            raw_hash = hashed_password[len("argon2id$"):]
            try:
                return _argon2_hasher.verify(raw_hash, password)
            except VerifyMismatchError:
                return False

        elif hashed_password.startswith("bcrypt$") and _HAS_BCRYPT:
            raw_hash = hashed_password[len("bcrypt$"):].encode("utf-8")
            return bcrypt.checkpw(password.encode("utf-8"), raw_hash)

        elif hashed_password.startswith("pbkdf2_sha256$"):
            parts = hashed_password.split("$")
            if len(parts) != 4:
                return False
            iterations = int(parts[1])
            salt = base64.b64decode(parts[2].encode("utf-8"))
            expected_key = base64.b64decode(parts[3].encode("utf-8"))
            actual_key = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
            return hmac.compare_digest(actual_key, expected_key)

        elif _HAS_BCRYPT and hashed_password.startswith("$2"):
            # Standard bcrypt format
            return bcrypt.checkpw(password.encode("utf-8"), hashed_password.encode("utf-8"))

        return False
    except Exception:
        return False


class PasswordManager:
    @staticmethod
    def hash_password(password: str) -> str:
        return hash_password(password)

    @staticmethod
    def verify_password(password: str, hashed_password: str) -> bool:
        return verify_password(password, hashed_password)


