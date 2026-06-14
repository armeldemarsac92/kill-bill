"""Sysfs EPP writer."""

from __future__ import annotations

from pathlib import Path

from otterstack_powerd.fs import FileSystem
from otterstack_powerd.types import Profile, ProfileConfig


class EppError(RuntimeError):
    """Raised when EPP state cannot be safely changed."""


class SysfsEppWriter:
    def __init__(self, fs: FileSystem, sys_root: Path = Path("/sys")) -> None:
        self._fs = fs
        self._sys_root = sys_root

    def policy_paths(self) -> list[Path]:
        pattern = str(
            self._sys_root
            / "devices/system/cpu/cpufreq/policy*/energy_performance_preference"
        )
        return self._fs.glob(pattern)

    def read_current(self) -> dict[Path, str]:
        current: dict[Path, str] = {}
        for path in self.policy_paths():
            try:
                current[path] = self._fs.read_text(path).strip()
            except OSError as exc:
                raise EppError(f"cannot read {path}: {exc}") from exc
        return current

    def available_preferences(self) -> set[str]:
        pattern = str(
            self._sys_root
            / "devices/system/cpu/cpufreq/policy*/energy_performance_available_preferences"
        )
        preference_sets: list[set[str]] = []
        for path in self._fs.glob(pattern):
            try:
                values = set(self._fs.read_text(path).split())
            except OSError as exc:
                raise EppError(f"cannot read {path}: {exc}") from exc
            if values:
                preference_sets.append(values)

        if not preference_sets:
            return set()
        shared = preference_sets[0].copy()
        for values in preference_sets[1:]:
            shared &= values
        return shared

    def apply(self, epp_value: str, dry_run: bool) -> list[Path]:
        current = self.read_current()
        if not current:
            return []

        available = self.available_preferences()
        if available and epp_value not in available:
            choices = ", ".join(sorted(available))
            raise EppError(f"EPP value {epp_value!r} is not available; choices: {choices}")

        changed: list[Path] = []
        for path, current_value in current.items():
            if current_value == epp_value:
                continue
            changed.append(path)
            if not dry_run:
                try:
                    self._fs.write_text(path, f"{epp_value}\n")
                except OSError as exc:
                    raise EppError(f"cannot write {path}: {exc}") from exc
        return changed


def detect_profile(current: dict[Path, str], profiles: ProfileConfig) -> Profile | None:
    if not current:
        return None
    unique_values = set(current.values())
    if len(unique_values) != 1:
        return None

    value = next(iter(unique_values))
    for profile in Profile:
        if profiles.epp_for(profile) == value:
            return profile
    return None
