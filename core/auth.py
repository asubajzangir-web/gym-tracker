import base64
import hashlib
import hmac
import json
import os
import secrets
import time


PBKDF2_ITERATIONS = 310_000
TOKEN_LIFETIME_SECONDS = 3600


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS)
    return "$".join((
        "pbkdf2_sha256",
        str(PBKDF2_ITERATIONS),
        base64.urlsafe_b64encode(salt).decode("ascii").rstrip("="),
        base64.urlsafe_b64encode(digest).decode("ascii").rstrip("="),
    ))


def verify_password(password: str, encoded: str | None) -> bool:
    if not encoded:
        return False
    try:
        algorithm, raw_iterations, raw_salt, raw_digest = encoded.split("$", 3)
        if algorithm != "pbkdf2_sha256":
            return False
        iterations = int(raw_iterations)
        if iterations < 100_000 or iterations > 2_000_000:
            return False
        salt = _decode(raw_salt)
        expected = _decode(raw_digest)
        actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
        return hmac.compare_digest(actual, expected)
    except (TypeError, ValueError):
        return False


def create_access_token(user_id: int) -> tuple[str, int]:
    secret = _token_secret()
    ttl = int(os.getenv("JWT_TTL_SECONDS", str(TOKEN_LIFETIME_SECONDS)))
    if ttl < 60 or ttl > 86_400:
        raise ValueError("JWT_TTL_SECONDS must be between 60 and 86400")
    now = int(time.time())
    header = _encode(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode())
    payload = _encode(json.dumps({"sub": str(user_id), "iat": now, "exp": now + ttl}, separators=(",", ":")).encode())
    signing_input = f"{header}.{payload}".encode("ascii")
    signature = _encode(hmac.new(secret, signing_input, hashlib.sha256).digest())
    return f"{header}.{payload}.{signature}", ttl


def verify_access_token(token: str) -> int:
    secret = _token_secret()
    try:
        header_part, payload_part, signature_part = token.split(".", 2)
        header = json.loads(_decode(header_part))
        payload = json.loads(_decode(payload_part))
        if header != {"alg": "HS256", "typ": "JWT"}:
            raise ValueError("Unsupported token header")
        signing_input = f"{header_part}.{payload_part}".encode("ascii")
        expected = hmac.new(secret, signing_input, hashlib.sha256).digest()
        if not hmac.compare_digest(expected, _decode(signature_part)):
            raise ValueError("Invalid signature")
        user_id = int(payload["sub"])
        if user_id < 1 or int(payload["exp"]) <= int(time.time()):
            raise ValueError("Expired or invalid token")
        return user_id
    except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
        raise ValueError("Invalid or expired bearer token") from exc


def _token_secret() -> bytes:
    secret = os.getenv("JWT_SECRET", "")
    if len(secret.encode("utf-8")) < 32:
        raise RuntimeError("JWT_SECRET must be set to a random value of at least 32 characters")
    return secret.encode("utf-8")


def _encode(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).decode("ascii").rstrip("=")


def _decode(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))
