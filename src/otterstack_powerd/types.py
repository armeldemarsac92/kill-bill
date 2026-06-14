"""Shared application types."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class Profile(str, Enum):
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"


@dataclass(frozen=True)
class ProfileConfig:
    low: str = "balance_power"
    normal: str = "balance_performance"
    high: str = "performance"

    def epp_for(self, profile: Profile) -> str:
        return {
            Profile.LOW: self.low,
            Profile.NORMAL: self.normal,
            Profile.HIGH: self.high,
        }[profile]


@dataclass(frozen=True)
class ThresholdConfig:
    cpu_low_percent: float = 18.0
    cpu_leave_low_percent: float = 40.0
    cpu_high_percent: float = 75.0
    load_low: float = 0.25
    load_leave_low: float = 0.50
    load_high: float = 0.85
    cpu_pressure_low: float = 1.0
    cpu_pressure_spike: float = 8.0
    cpu_pressure_high: float = 15.0
    io_pressure_low: float = 1.0
    io_pressure_spike: float = 5.0
    io_pressure_high: float = 10.0
    network_low_bytes_per_sec: float = 1_000_000.0
    network_spike_bytes_per_sec: float = 25_000_000.0
    network_high_bytes_per_sec: float = 100_000_000.0


@dataclass(frozen=True)
class TimingConfig:
    poll_interval_seconds: int = 60
    cooldown_seconds: int = 300
    enter_low_seconds: int = 600
    leave_low_seconds: int = 120
    enter_high_seconds: int = 180


@dataclass(frozen=True)
class PowerdConfig:
    policy_bias: str = "normal"
    logical_cpu_count: int | None = None
    profiles: ProfileConfig = field(default_factory=ProfileConfig)
    thresholds: ThresholdConfig = field(default_factory=ThresholdConfig)
    timing: TimingConfig = field(default_factory=TimingConfig)


@dataclass(frozen=True)
class MetricWarning:
    source: str
    message: str


@dataclass(frozen=True)
class Observation:
    timestamp: float
    cpu_utilization_percent: float | None = None
    load1: float | None = None
    normalized_load1: float | None = None
    logical_cpu_count: int | None = None
    cpu_pressure_some_avg60: float | None = None
    io_pressure_some_avg60: float | None = None
    network_bytes_per_sec: float | None = None
    warnings: tuple[MetricWarning, ...] = ()
    _cpu_total: int | None = None
    _cpu_idle: int | None = None
    _network_total_bytes: int | None = None


@dataclass(frozen=True)
class RuntimeState:
    active_profile: Profile = Profile.NORMAL
    selected_profile: Profile = Profile.NORMAL
    last_change_monotonic: float = 0.0
    idle_since_monotonic: float | None = None
    leave_low_since_monotonic: float | None = None
    high_since_monotonic: float | None = None
    previous_observation: Observation | None = None


@dataclass(frozen=True)
class PolicyDecision:
    target_profile: Profile
    reasons: tuple[str, ...]
    cooldown_remaining_seconds: float = 0.0
