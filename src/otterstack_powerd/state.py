"""Runtime state persistence."""

from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
import json

from otterstack_powerd.fs import FileSystem
from otterstack_powerd.types import MetricWarning, Observation, Profile, RuntimeState


class JsonStateStore:
    def __init__(self, fs: FileSystem, path: Path = Path("/run/otterstack-powerd/state.json")) -> None:
        self._fs = fs
        self._path = path

    def load(self) -> RuntimeState:
        try:
            data = json.loads(self._fs.read_text(self._path))
        except (OSError, json.JSONDecodeError):
            return RuntimeState()

        try:
            return RuntimeState(
                active_profile=Profile(data.get("active_profile", Profile.NORMAL.value)),
                selected_profile=Profile(data.get("selected_profile", Profile.NORMAL.value)),
                last_change_monotonic=float(data.get("last_change_monotonic", 0.0)),
                idle_since_monotonic=_optional_float(data.get("idle_since_monotonic")),
                leave_low_since_monotonic=_optional_float(data.get("leave_low_since_monotonic")),
                high_since_monotonic=_optional_float(data.get("high_since_monotonic")),
                previous_observation=_observation_from_json(data.get("previous_observation")),
            )
        except (TypeError, ValueError):
            return RuntimeState()

    def save(self, state: RuntimeState) -> None:
        self._fs.mkdir(self._path.parent)
        self._fs.write_text(self._path, json.dumps(_state_to_json(state), indent=2, sort_keys=True))


def _optional_float(value: object) -> float | None:
    if value is None:
        return None
    return float(value)


def _state_to_json(state: RuntimeState) -> dict[str, object]:
    data = asdict(state)
    data["active_profile"] = state.active_profile.value
    data["selected_profile"] = state.selected_profile.value
    data["previous_observation"] = (
        _observation_to_json(state.previous_observation)
        if state.previous_observation is not None
        else None
    )
    return data


def _observation_to_json(observation: Observation) -> dict[str, object]:
    data = asdict(observation)
    data["warnings"] = [asdict(warning) for warning in observation.warnings]
    return data


def _observation_from_json(value: object) -> Observation | None:
    if value is None:
        return None
    if not isinstance(value, dict):
        raise ValueError("previous_observation must be an object")

    warnings = tuple(
        MetricWarning(source=str(item["source"]), message=str(item["message"]))
        for item in value.get("warnings", ())
    )
    return Observation(
        timestamp=float(value["timestamp"]),
        cpu_utilization_percent=_optional_float(value.get("cpu_utilization_percent")),
        load1=_optional_float(value.get("load1")),
        normalized_load1=_optional_float(value.get("normalized_load1")),
        logical_cpu_count=(
            int(value["logical_cpu_count"]) if value.get("logical_cpu_count") is not None else None
        ),
        cpu_pressure_some_avg60=_optional_float(value.get("cpu_pressure_some_avg60")),
        io_pressure_some_avg60=_optional_float(value.get("io_pressure_some_avg60")),
        network_bytes_per_sec=_optional_float(value.get("network_bytes_per_sec")),
        warnings=warnings,
        _cpu_total=(
            int(value["_cpu_total"]) if value.get("_cpu_total") is not None else None
        ),
        _cpu_idle=int(value["_cpu_idle"]) if value.get("_cpu_idle") is not None else None,
        _network_total_bytes=(
            int(value["_network_total_bytes"])
            if value.get("_network_total_bytes") is not None
            else None
        ),
    )
