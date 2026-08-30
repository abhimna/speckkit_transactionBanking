"""Field access that works uniformly whether a raw transaction arrived as a dict (the normal
case, since JSON parses to dicts) or as an attribute-bearing object (used in some tests)."""

from __future__ import annotations

from typing import Any


def field(raw: Any, name: str) -> Any:
    if isinstance(raw, dict):
        return raw.get(name, None)
    return getattr(raw, name, None)
