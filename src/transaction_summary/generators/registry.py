"""Name-keyed generator registry. Selection is a configuration value, not a code change (FR-025)."""

from __future__ import annotations

from collections.abc import Callable

from transaction_summary.generators.base import SummaryGenerator
from transaction_summary.generators.deterministic import DeterministicGenerator

_REGISTRY: dict[str, Callable[[], SummaryGenerator]] = {
    "deterministic": DeterministicGenerator,
}


def register(name: str, factory: Callable[[], SummaryGenerator]) -> None:
    _REGISTRY[name] = factory


def get_generator(name: str) -> SummaryGenerator:
    try:
        factory = _REGISTRY[name]
    except KeyError as exc:
        raise ValueError(
            f"'{name}' is not a registered summary generator. Registered: {sorted(_REGISTRY)}."
        ) from exc
    return factory()


def available() -> list[str]:
    return sorted(_REGISTRY)
