"""Adaptive profile policy."""

from __future__ import annotations

from dataclasses import replace

from kill_bill.types import Observation, PolicyDecision, KillBillConfig, Profile, RuntimeState


_PROFILE_RANK = {
    Profile.LOW: 0,
    Profile.NORMAL: 1,
    Profile.HIGH: 2,
}


class AdaptivePolicy:
    def decide(
        self,
        config: KillBillConfig,
        state: RuntimeState,
        observation: Observation,
    ) -> PolicyDecision:
        now = observation.timestamp
        idle = self._is_idle(config, observation)
        leave_low = self._should_leave_low(config, observation)
        high = self._is_high(config, observation)

        idle_since = _mark_since(state.idle_since_monotonic, idle, now)
        leave_low_since = _mark_since(state.leave_low_since_monotonic, leave_low, now)
        high_since = _mark_since(state.high_since_monotonic, high, now)

        idle_ready = _elapsed(idle_since, now) >= config.timing.enter_low_seconds
        leave_low_ready = _elapsed(leave_low_since, now) >= config.timing.leave_low_seconds
        high_ready = _elapsed(high_since, now) >= config.timing.enter_high_seconds

        target = Profile.NORMAL
        reasons: list[str] = []

        if high_ready:
            target = Profile.HIGH
            reasons.append("high demand sustained")
        elif state.active_profile is Profile.LOW and idle:
            target = Profile.LOW
            reasons.append("remaining low; idle demand still proven")
        elif idle_ready:
            target = Profile.LOW
            reasons.append("idle demand sustained")
        elif state.active_profile is Profile.LOW and leave_low_ready:
            target = Profile.NORMAL
            reasons.append("leave-low demand sustained")
        elif state.active_profile is Profile.LOW:
            target = Profile.NORMAL
            reasons.append("leaving low; idle demand not proven")
        else:
            target = Profile.NORMAL
            reasons.append("normal baseline")

        if observation.warnings and target is Profile.LOW:
            target = Profile.NORMAL
            reasons.append("metric warnings prevent low profile")

        cooldown_remaining = self._cooldown_remaining(config, state, now)
        if _is_downward_change(state.active_profile, target) and cooldown_remaining > 0:
            reasons.append(f"cooldown blocks downward change for {cooldown_remaining:.0f}s")
            target = state.active_profile

        next_state = replace(
            state,
            selected_profile=target,
            idle_since_monotonic=idle_since,
            leave_low_since_monotonic=leave_low_since,
            high_since_monotonic=high_since,
            previous_observation=observation,
        )
        return PolicyDecision(
            target_profile=target,
            reasons=tuple(reasons),
            next_state=next_state,
            cooldown_remaining_seconds=cooldown_remaining,
        )

    def _is_idle(self, config: KillBillConfig, observation: Observation) -> bool:
        thresholds = config.thresholds
        checks = (
            _under(observation.cpu_utilization_percent, thresholds.cpu_low_percent),
            _under(observation.normalized_load1, thresholds.load_low),
            _under(observation.cpu_pressure_some_avg60, thresholds.cpu_pressure_low),
            _under(observation.io_pressure_some_avg60, thresholds.io_pressure_low),
            _under(observation.network_bytes_per_sec, thresholds.network_low_bytes_per_sec),
        )
        return all(checks)

    def _should_leave_low(self, config: KillBillConfig, observation: Observation) -> bool:
        thresholds = config.thresholds
        checks = (
            _over(observation.cpu_utilization_percent, thresholds.cpu_leave_low_percent),
            _over(observation.normalized_load1, thresholds.load_leave_low),
            _over(observation.cpu_pressure_some_avg60, thresholds.cpu_pressure_spike),
            _over(observation.io_pressure_some_avg60, thresholds.io_pressure_spike),
            _over(observation.network_bytes_per_sec, thresholds.network_spike_bytes_per_sec),
        )
        return any(checks) or bool(observation.warnings)

    def _is_high(self, config: KillBillConfig, observation: Observation) -> bool:
        thresholds = config.thresholds
        checks = (
            _over(observation.cpu_utilization_percent, thresholds.cpu_high_percent),
            _over(observation.normalized_load1, thresholds.load_high),
            _over(observation.cpu_pressure_some_avg60, thresholds.cpu_pressure_high),
            _over(observation.io_pressure_some_avg60, thresholds.io_pressure_high),
            _over(observation.network_bytes_per_sec, thresholds.network_high_bytes_per_sec),
        )
        return any(checks)

    def _cooldown_remaining(self, config: KillBillConfig, state: RuntimeState, now: float) -> float:
        elapsed = now - state.last_change_monotonic
        if elapsed >= config.timing.cooldown_seconds:
            return 0.0
        return config.timing.cooldown_seconds - elapsed


def applied_state(state: RuntimeState, profile: Profile, monotonic_now: float) -> RuntimeState:
    if state.active_profile is profile:
        return state
    return replace(
        state,
        active_profile=profile,
        last_change_monotonic=monotonic_now,
    )


def _mark_since(previous: float | None, condition: bool, now: float) -> float | None:
    if not condition:
        return None
    return previous if previous is not None else now


def _elapsed(since: float | None, now: float) -> float:
    if since is None:
        return 0.0
    return now - since


def _under(value: float | None, threshold: float) -> bool:
    return value is not None and value < threshold


def _over(value: float | None, threshold: float) -> bool:
    return value is not None and value > threshold


def _is_downward_change(current: Profile, target: Profile) -> bool:
    return _PROFILE_RANK[target] < _PROFILE_RANK[current]
