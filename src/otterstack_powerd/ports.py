"""Ports used by the application core.

Production code depends on these protocols instead of concrete Linux adapters.
Tests can inject fakes for deterministic behavior.
"""

from __future__ import annotations

from pathlib import Path
from typing import Protocol

from otterstack_powerd.types import Observation, PolicyDecision, PowerdConfig, RuntimeState


class Clock(Protocol):
    def monotonic(self) -> float:
        """Return a monotonic timestamp in seconds."""

    def wall_time(self) -> float:
        """Return a wall-clock timestamp in seconds."""


class MetricsReader(Protocol):
    def read(self, previous: Observation | None) -> Observation:
        """Return the latest host demand observation."""


class Policy(Protocol):
    def decide(
        self,
        config: PowerdConfig,
        state: RuntimeState,
        observation: Observation,
    ) -> PolicyDecision:
        """Select the target profile from current demand and prior state."""


class EppWriter(Protocol):
    def policy_paths(self) -> list[Path]:
        """Return managed EPP policy paths."""

    def read_current(self) -> dict[Path, str]:
        """Read current EPP values by policy path."""

    def apply(self, epp_value: str, dry_run: bool) -> list[Path]:
        """Apply an EPP value and return paths that would change or changed."""

    def available_preferences(self) -> set[str]:
        """Return supported EPP values from sysfs."""


class StateStore(Protocol):
    def load(self) -> RuntimeState:
        """Load runtime state."""

    def save(self, state: RuntimeState) -> None:
        """Persist runtime state."""


class Reporter(Protocol):
    def write(self, message: str) -> None:
        """Emit human-readable output."""
