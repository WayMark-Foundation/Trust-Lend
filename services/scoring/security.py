import base64
import os

import jwt
from fastapi import Header

JWT_ISSUER = "trustlend-identity"
JWT_AUDIENCE = "trustlend"
ALLOWED_SERVICE = "lending"


class ApiError(Exception):
    """An error that main.py turns into the standard error body."""

    def __init__(self, status_code: int, code: str, message: str):
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message


def _public_key_pem() -> str:
    encoded = os.environ.get("JWT_PUBLIC_KEY_B64", "")
    if not encoded:
        # Misconfiguration: fail closed with a 500, never let requests through.
        raise RuntimeError("JWT_PUBLIC_KEY_B64 is not set")
    return base64.b64decode(encoded).decode("utf-8")


def require_lending_service(authorization: str | None = Header(default=None)) -> None:
    scheme, _, token = (authorization or "").partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise ApiError(401, "UNAUTHORIZED", "Missing bearer token")

    try:
        claims = jwt.decode(
            token,
            _public_key_pem(),
            algorithms=["RS256"],
            issuer=JWT_ISSUER,
            audience=JWT_AUDIENCE,
            options={"require": ["exp", "sub"]},
        )
    except jwt.PyJWTError:
        raise ApiError(401, "UNAUTHORIZED", "Invalid or expired token")

    if claims.get("role") != "service" or claims.get("sub") != ALLOWED_SERVICE:
        raise ApiError(403, "FORBIDDEN", "This caller is not allowed to use the scoring service")