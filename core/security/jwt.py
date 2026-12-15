"""Checks tokens made by the auth service, with its public key.

No call to the auth service per request: the signature proves the token is real.
Even behind Nginx we check again here (zero trust): a request that skipped the
gateway must not be believed because of a header.
"""

from typing import Any

import jwt

from core.config import settings
from core.exceptions import UnauthorizedError


def decode_token(token: str) -> dict[str, Any]:
    if not settings.auth_public_key:
        raise UnauthorizedError("auth_not_configured")
    try:
        claims: dict[str, Any] = jwt.decode(
            token,
            settings.auth_public_key,
            algorithms=settings.auth_algorithms,  # fixed list: a token cannot choose "none"
            audience=settings.auth_audience,
            issuer=settings.auth_issuer,
            options={"require": ["sub", "tid", "exp"], "verify_aud": bool(settings.auth_audience)},
        )
    except jwt.ExpiredSignatureError as exc:
        raise UnauthorizedError("token_expired") from exc
    except jwt.InvalidTokenError as exc:
        raise UnauthorizedError("invalid_token") from exc
    return claims
