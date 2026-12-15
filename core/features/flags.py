"""Which features exist, and which plans have them by default.

Modules declare their features in setup():
    register_feature("ai_assistant", "Chat with the AI assistant", plans={"pro", "enterprise"})

A tenant can be switched on or off for one feature regardless of plan (store.py):
a trial, a beta tester, a client who paid for one extra.
"""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Feature:
    key: str
    description: str
    plans: frozenset[str] = field(default_factory=frozenset)


_features: dict[str, Feature] = {}


def register_feature(key: str, description: str, plans: set[str]) -> Feature:
    feature = Feature(key, description, frozenset(plans))
    _features[key] = feature
    return feature


def get_feature(key: str) -> Feature:
    try:
        return _features[key]
    except KeyError as exc:
        raise LookupError(f"unknown feature {key!r}; register it in a module's setup()") from exc


def all_features() -> list[Feature]:
    return list(_features.values())


def default_for(key: str, plan: str) -> bool:
    return plan in get_feature(key).plans
