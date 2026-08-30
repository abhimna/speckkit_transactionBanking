"""Authentication seam (research R9).

The default verifier denies every request. A real platform verifier does not exist yet in this
repository; failing closed means a misconfigured deployment refuses traffic rather than silently
serving customer financial data to anyone who asks.
"""

from __future__ import annotations

from typing import Protocol

from fastapi import Header, HTTPException, status


class TokenVerifier(Protocol):
    configured: bool

    def verify(self, token: str) -> bool: ...


class DenyAllVerifier:
    """Default. Refuses every token. `configured = False` signals /ready to report not-ready."""

    configured = False

    def verify(self, token: str) -> bool:
        return False


class DevStaticVerifier:
    """Development-only verifier accepting one fixed token. Never configure this in production."""

    configured = True

    def __init__(self, expected_token: str = "dev-token") -> None:
        self._expected_token = expected_token

    def verify(self, token: str) -> bool:
        return token == self._expected_token


_VERIFIERS: dict[str, type[TokenVerifier]] = {
    "deny-all": DenyAllVerifier,
    "dev-static": DevStaticVerifier,
}

_current_verifier: TokenVerifier = DenyAllVerifier()


def configure_verifier(name: str) -> None:
    global _current_verifier
    factory = _VERIFIERS.get(name, DenyAllVerifier)
    _current_verifier = factory()


def get_current_verifier() -> TokenVerifier:
    return _current_verifier


class AuthenticationError(HTTPException):
    def __init__(self) -> None:
        super().__init__(status_code=status.HTTP_401_UNAUTHORIZED, detail="unauthorized")


async def require_auth(authorization: str | None = Header(default=None)) -> None:
    if authorization is None or not authorization.startswith("Bearer "):
        raise AuthenticationError()
    token = authorization.removeprefix("Bearer ")
    verifier = get_current_verifier()
    if not verifier.verify(token):
        raise AuthenticationError()
