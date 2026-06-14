"""Configuration loading and validation."""

from __future__ import annotations

from dataclasses import fields, replace
from pathlib import Path
from typing import Any
import tomllib

from kill_bill.types import (
    PolicyBias,
    KillBillConfig,
    ProfileConfig,
    ThresholdConfig,
    TimingConfig,
)


class ConfigError(ValueError):
    """Raised when configuration cannot be parsed or validated."""


def load_config(path: Path) -> KillBillConfig:
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return KillBillConfig.for_bias(PolicyBias.NORMAL)
    except tomllib.TOMLDecodeError as exc:
        raise ConfigError(str(exc)) from exc

    if not isinstance(data, dict):
        raise ConfigError("config root must be a TOML table")
    return parse_config(data)


def parse_config(data: dict[str, Any]) -> KillBillConfig:
    bias = _parse_bias(data.get("policy_bias", PolicyBias.NORMAL.value))
    config = KillBillConfig.for_bias(bias)

    logical_cpu_count = data.get("logical_cpu_count")
    if logical_cpu_count is not None:
        if not isinstance(logical_cpu_count, int) or logical_cpu_count <= 0:
            raise ConfigError("logical_cpu_count must be a positive integer")
        config = replace(config, logical_cpu_count=logical_cpu_count)

    config = replace(
        config,
        profiles=_apply_table(config.profiles, data.get("profiles"), "profiles"),
        thresholds=_apply_table(config.thresholds, data.get("thresholds"), "thresholds"),
        timing=_apply_table(config.timing, data.get("timing"), "timing"),
    )
    _validate_config(config)
    return config


def _parse_bias(value: object) -> PolicyBias:
    if not isinstance(value, str):
        raise ConfigError("policy_bias must be a string")
    try:
        return PolicyBias(value)
    except ValueError as exc:
        valid = ", ".join(item.value for item in PolicyBias)
        raise ConfigError(f"policy_bias must be one of: {valid}") from exc


def _apply_table(instance: object, value: object, table_name: str) -> object:
    if value is None:
        return instance
    if not isinstance(value, dict):
        raise ConfigError(f"{table_name} must be a TOML table")

    allowed = {field.name for field in fields(instance)}
    unknown = sorted(set(value) - allowed)
    if unknown:
        raise ConfigError(f"{table_name} has unknown keys: {', '.join(unknown)}")
    return replace(instance, **value)


def _validate_config(config: KillBillConfig) -> None:
    for name in fields(ProfileConfig):
        value = getattr(config.profiles, name.name)
        if not isinstance(value, str) or not value:
            raise ConfigError(f"profiles.{name.name} must be a non-empty string")

    for name in fields(ThresholdConfig):
        value = getattr(config.thresholds, name.name)
        if not isinstance(value, int | float) or value < 0:
            raise ConfigError(f"thresholds.{name.name} must be a non-negative number")

    for name in fields(TimingConfig):
        value = getattr(config.timing, name.name)
        if not isinstance(value, int) or value <= 0:
            raise ConfigError(f"timing.{name.name} must be a positive integer")
