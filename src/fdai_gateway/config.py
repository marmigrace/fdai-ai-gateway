"""Load and validate the policy configuration. All values are samples."""

from __future__ import annotations

import json
from dataclasses import dataclass
from importlib import resources
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator


@dataclass(frozen=True)
class ModelConfig:
    name: str
    model_class: str
    capability: str
    backends: tuple[str, ...]


@dataclass(frozen=True)
class AppConfig:
    app_id: str
    token: str
    capabilities: frozenset[str]
    model_classes: frozenset[str]
    token_quota: int


@dataclass(frozen=True)
class PolicyConfig:
    max_input_chars: int
    max_attempts: int
    backend_timeout_seconds: float
    blocked_terms: tuple[str, ...]
    models: dict[str, ModelConfig]
    applications: dict[str, AppConfig]


def _schema() -> dict[str, Any]:
    text = resources.files("fdai_gateway").joinpath("policy.schema.json").read_text("utf-8")
    schema: dict[str, Any] = json.loads(text)
    return schema


def parse_policy(raw: dict[str, Any]) -> PolicyConfig:
    """Validate against the JSON Schema, then build typed config. Raises ValueError."""
    errors = sorted(Draft202012Validator(_schema()).iter_errors(raw), key=lambda e: list(e.path))
    if errors:
        # Path and keyword only: e.message can quote configured values such as tokens.
        raise ValueError(
            "; ".join(f"{'/'.join(map(str, e.path))}: failed '{e.validator}'" for e in errors)
        )
    tokens = [a["token"] for a in raw["applications"].values()]
    if len(set(tokens)) != len(tokens):
        raise ValueError("applications: duplicate token")
    models = {
        name: ModelConfig(name, m["class"], m["capability"], tuple(m["backends"]))
        for name, m in raw["models"].items()
    }
    apps = {
        app_id: AppConfig(
            app_id,
            a["token"],
            frozenset(a["capabilities"]),
            frozenset(a["model_classes"]),
            a["token_quota"],
        )
        for app_id, a in raw["applications"].items()
    }
    return PolicyConfig(
        raw["max_input_chars"],
        raw["max_attempts"],
        raw["backend_timeout_seconds"],
        tuple(t.lower() for t in raw["blocked_terms"]),
        models,
        apps,
    )


def load_policy(path: Path) -> PolicyConfig:
    return parse_policy(json.loads(path.read_text("utf-8")))
