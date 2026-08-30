"""Settings sourced from environment configuration. No secrets are hardcoded here."""

from __future__ import annotations

import os
from dataclasses import dataclass

DEFAULT_TRANSACTION_LIMIT = 10_000


@dataclass(frozen=True)
class Settings:
    summary_generator: str = "deterministic"
    transaction_limit: int = DEFAULT_TRANSACTION_LIMIT
    auth_verifier: str = "deny-all"
    log_level: str = "INFO"

    @classmethod
    def from_env(cls) -> Settings:
        return cls(
            summary_generator=os.environ.get("SUMMARY_GENERATOR", "deterministic"),
            transaction_limit=int(os.environ.get("TRANSACTION_LIMIT", DEFAULT_TRANSACTION_LIMIT)),
            auth_verifier=os.environ.get("AUTH_VERIFIER", "deny-all"),
            log_level=os.environ.get("LOG_LEVEL", "INFO"),
        )


def get_settings() -> Settings:
    return Settings.from_env()
