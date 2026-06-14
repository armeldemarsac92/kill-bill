"""Shared application types."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class Profile(str, Enum):
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"


class PolicyBias(str, Enum):
    POWER = "power"
    NORMAL = "normal"
    PERFORMANCE = "performance"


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

    @classmethod
    def for_bias(cls, bias: PolicyBias) -> "ThresholdConfig":
        if bias is PolicyBias.POWER:
            return cls(
                cpu_low_percent=25.0,
                cpu_leave_low_percent=45.0,
                cpu_high_percent=85.0,
                load_low=0.35,
                load_leave_low=0.60,
                load_high=1.00,
                cpu_pressure_low=2.0,
                cpu_pressure_spike=10.0,
                cpu_pressure_high=20.0,
                io_pressure_low=2.0,
                io_pressure_spike=7.0,
                io_pressure_high=15.0,
                network_low_bytes_per_sec=2_000_000.0,
                network_spike_bytes_per_sec=40_000_000.0,
                network_high_bytes_per_sec=150_000_000.0,
            )
        if bias is PolicyBias.PERFORMANCE:
            return cls(
                cpu_low_percent=10.0,
                cpu_leave_low_percent=25.0,
                cpu_high_percent=65.0,
                load_low=0.15,
                load_leave_low=0.35,
                load_high=0.65,
                cpu_pressure_low=0.5,
                cpu_pressure_spike=5.0,
                cpu_pressure_high=10.0,
                io_pressure_low=0.5,
                io_pressure_spike=3.0,
                io_pressure_high=6.0,
                network_low_bytes_per_sec=500_000.0,
                network_spike_bytes_per_sec=10_000_000.0,
                network_high_bytes_per_sec=50_000_000.0,
            )
        return cls()


@dataclass(frozen=True)
class TimingConfig:
    poll_interval_seconds: int = 60
    cooldown_seconds: int = 300
    enter_low_seconds: int = 600
    leave_low_seconds: int = 120
    enter_high_seconds: int = 180

    @classmethod
    def for_bias(cls, bias: PolicyBias) -> "TimingConfig":
        if bias is PolicyBias.POWER:
            return cls(
                poll_interval_seconds=60,
                cooldown_seconds=300,
                enter_low_seconds=300,
                leave_low_seconds=120,
                enter_high_seconds=240,
            )
        if bias is PolicyBias.PERFORMANCE:
            return cls(
                poll_interval_seconds=60,
                cooldown_seconds=300,
                enter_low_seconds=1_200,
                leave_low_seconds=60,
                enter_high_seconds=120,
            )
        return cls()


@dataclass(frozen=True)
class KillBillConfig:
    policy_bias: PolicyBias = PolicyBias.NORMAL
    logical_cpu_count: int | None = None
    profiles: ProfileConfig = field(default_factory=ProfileConfig)
    thresholds: ThresholdConfig = field(default_factory=ThresholdConfig)
    timing: TimingConfig = field(default_factory=TimingConfig)

    @classmethod
    def for_bias(cls, bias: PolicyBias) -> "KillBillConfig":
        return cls(
            policy_bias=bias,
            thresholds=ThresholdConfig.for_bias(bias),
            timing=TimingConfig.for_bias(bias),
        )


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
    next_state: RuntimeState
    cooldown_remaining_seconds: float = 0.0
